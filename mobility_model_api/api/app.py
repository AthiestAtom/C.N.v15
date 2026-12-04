import os
import secrets
import subprocess
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import APIKeyHeader

from mobility_model_api.model.mobility_model_input import MobilityModelInput
from mobility_model_api.simulation.model_input import derive_input_file_path, store_input_file
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="CITYNEXUS Mobility Model API", version="0.1.14")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
MODEL_BIN_PATH = Path(os.getenv("MODEL_BIN_PATH", "/run_mobility_model"))
MODEL_OUTPUT_BASE_PATH = Path(os.getenv("MODEL_OUTPUT_BASE_PATH", "/model_output"))
MODEL_TIMEOUT_SECONDS = int(os.getenv("MODEL_TIMEOUT_SECONDS", "1800"))
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(api_key: str | None = Depends(api_key_header)) -> None:
    """Require the server-side API key for simulation requests."""
    expected_api_key = os.getenv("CITYNEXUS_API_KEY")
    if not expected_api_key:
        raise HTTPException(
            status_code=503,
            detail="API key authentication is not configured on this server.",
        )
    if api_key is None or not secrets.compare_digest(api_key, expected_api_key):
        raise HTTPException(status_code=401, detail="Missing or invalid API key.")


def _binary_available() -> bool:
    return MODEL_BIN_PATH.exists() and MODEL_BIN_PATH.is_file()


def _validate_model_input(model_input: dict) -> None:
    required = {"road_network", "grid", "scenario"}
    missing = sorted(required.difference(model_input))
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"mobility_model_input is missing required sections: {', '.join(missing)}",
        )
    if not all(isinstance(model_input[name], dict) for name in required):
        raise HTTPException(status_code=422, detail="road_network, grid, and scenario must be objects.")
    missing_scenario = sorted({"day type", "time slots"}.difference(model_input["scenario"]))
    if missing_scenario:
        raise HTTPException(
            status_code=422,
            detail=f"scenario is missing required fields: {', '.join(missing_scenario)}",
        )


@app.get("/health")
def health() -> dict:
    binary_available = _binary_available()
    return {
        "service": "citynexus-mobility-model-api",
        "status": "ok" if binary_available else "degraded",
        "model_binary_path": str(MODEL_BIN_PATH),
        "model_binary_available": binary_available,
    }


@app.post("/simulate")
def simulate(
    payload: MobilityModelInput,
    _: None = Depends(require_api_key),
) -> dict:
    if payload.flood_model_input:
        raise HTTPException(status_code=501, detail="Flood-model input is not implemented by this API.")
    if payload.xai_input is not None:
        raise HTTPException(status_code=501, detail="XAI simulation requests are not implemented by this API.")
    if not _binary_available():
        raise HTTPException(
            status_code=503,
            detail=(
                f"Mobility model binary not available at {MODEL_BIN_PATH}. "
                "Set MODEL_BIN_PATH to a valid run_mobility_model executable."
            ),
        )

    _validate_model_input(payload.mobility_model_input)
    input_file = derive_input_file_path(payload.simulation_id)
    output_path = (
        MODEL_OUTPUT_BASE_PATH
        / payload.simulation_id.user_id
        / "predictions"
        / payload.simulation_id.prediction_id
    )
    store_input_file(input_file, payload.mobility_model_input)
    run_cmd = [
        str(MODEL_BIN_PATH.absolute()),
        "--json-path",
        str(input_file.absolute()),
        "--output-path",
        str(output_path.absolute()),
    ]
    if payload.create_trajectories:
        run_cmd += ["--return-od", "true"]
    output_path.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(run_cmd, capture_output=True, text=True, timeout=MODEL_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=504,
            detail=f"Mobility model exceeded the {MODEL_TIMEOUT_SECONDS}-second timeout.",
        ) from exc
    return_code = proc.returncode
    status = "completed" if return_code == 0 else "failed"
    return {
        "simulation_id": payload.simulation_id.model_dump(),
        "status": status,
        "return_code": return_code,
        "input_file": str(input_file),
        "output_path": str(output_path),
        "stderr": proc.stderr[-4000:] if proc.stderr else "",
    }


def run() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("mobility_model_api.api.app:app", host=host, port=port, reload=False)

