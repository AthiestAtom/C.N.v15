import logging
import json
import os
import secrets
import sys
import subprocess
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader

from mobility_model_api.model.mobility_model_input import MobilityModelInput
from mobility_model_api.simulation.model_input import derive_input_file_path, store_input_file
from mobility_model_api.simulation.model_output import load_as_geodf, load_result_zip

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)
app = FastAPI(title="CITYNEXUS Mobility Model API", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",")], allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])

MODEL_BIN_PATH = Path(os.getenv("MODEL_BIN_PATH", "/run_mobility_model"))
MODEL_INPUT_BASE_PATH = Path(os.getenv("MODEL_INPUT_BASE_PATH", "/model_input"))
MODEL_OUTPUT_BASE_PATH = Path(os.getenv("MODEL_OUTPUT_BASE_PATH", "/model_output"))
MODEL_TIMEOUT_SECONDS = int(os.getenv("MODEL_TIMEOUT_SECONDS", "1800"))
MAX_CONCURRENT_JOBS = max(1, int(os.getenv("MAX_CONCURRENT_JOBS", "1")))
USE_PROTOTYPE_MODEL = os.getenv("USE_PROTOTYPE_MODEL", "false").lower() == "true"
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT_JOBS)
jobs: dict[str, dict[str, Any]] = {}
jobs_lock = threading.Lock()


def require_api_key(api_key: str | None = Depends(api_key_header)) -> None:
    expected = os.getenv("CITYNEXUS_API_KEY")
    if not expected:
        raise HTTPException(status_code=503, detail="API key authentication is not configured on this server.")
    if api_key is None or not secrets.compare_digest(api_key, expected):
        raise HTTPException(status_code=401, detail="Missing or invalid API key.")


def _validate_model_input(model_input: dict[str, Any]) -> None:
    required = {"road_network", "grid", "scenario"}
    missing = sorted(required.difference(model_input))
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing model sections: {', '.join(missing)}")
    if not all(isinstance(model_input[name], dict) for name in required):
        raise HTTPException(status_code=422, detail="road_network, grid, and scenario must be objects.")
    if not model_input["road_network"]:
        raise HTTPException(status_code=422, detail="road_network must contain acquired road features.")
    scenario = model_input["scenario"]
    missing_scenario = sorted({"day type", "time slots"}.difference(scenario))
    if missing_scenario:
        raise HTTPException(status_code=422, detail=f"Missing scenario fields: {', '.join(missing_scenario)}")
    if not isinstance(scenario["day type"], list) or not isinstance(scenario["time slots"], list):
        raise HTTPException(status_code=422, detail="scenario day type and time slots must be lists.")


def _set_job(job_id: str, **values: Any) -> None:
    with jobs_lock:
        jobs[job_id].update(values)


def _summarize_result(output_path: Path) -> dict[str, Any] | None:
    prototype_file = output_path / "prototype_kpis.json"
    if prototype_file.exists():
        return json.loads(prototype_file.read_text(encoding="utf-8"))
    zips = list(output_path.glob("*.zip"))
    if not zips:
        return None
    result_zip = max(zips, key=lambda item: item.stat().st_mtime)
    frame = load_result_zip(result_zip, load_as_geodf)
    result: dict[str, Any] = {"rows": int(len(frame)), "file": str(result_zip)}
    for name in ("occupancy", "speed", "no2", "co2"):
        if name in frame:
            values = frame[name].dropna()
            result[name] = float(values.mean()) if name in {"occupancy", "speed"} else float(values.sum())
    return result


def _run_job(job_id: str, payload: MobilityModelInput) -> None:
    output_path = MODEL_OUTPUT_BASE_PATH / payload.simulation_id.user_id / "predictions" / payload.simulation_id.prediction_id
    input_file = derive_input_file_path(payload.simulation_id)
    try:
        _set_job(job_id, status="running")
        store_input_file(input_file, payload.mobility_model_input)
        if MODEL_BIN_PATH.exists() and MODEL_BIN_PATH.is_file():
            command = [str(MODEL_BIN_PATH.absolute()), "--json-path", str(input_file.absolute()), "--output-path", str(output_path.absolute())]
        elif USE_PROTOTYPE_MODEL:
            prototype_path = os.getenv("PROTOTYPE_MODEL_PATH", str(Path(__file__).resolve().parents[2] / "prototype_simulator.py"))
            command = [os.getenv("PYTHON", sys.executable), prototype_path, "--json-path", str(input_file.absolute()), "--output-path", str(output_path.absolute())]
        else:
            raise FileNotFoundError(f"Mobility model binary not available at {MODEL_BIN_PATH}")
        if payload.create_trajectories:
            command += ["--return-od", "true"]
        output_path.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(command, capture_output=True, text=True, timeout=MODEL_TIMEOUT_SECONDS)
        if proc.returncode:
            detail = (proc.stderr or proc.stdout or "").strip()[-1000:]
            raise RuntimeError(f"Model exited with code {proc.returncode}: {detail}")
        _set_job(job_id, status="completed", result=_summarize_result(output_path), output_path=str(output_path))
    except subprocess.TimeoutExpired:
        _set_job(job_id, status="failed", error=f"Model exceeded {MODEL_TIMEOUT_SECONDS} seconds.")
    except Exception as exc:
        logger.exception("Simulation job %s failed", job_id)
        _set_job(job_id, status="failed", error=str(exc))


@app.get("/health")
def health() -> dict[str, Any]:
    available = MODEL_BIN_PATH.exists() and MODEL_BIN_PATH.is_file()
    return {"service": "citynexus-mobility-model-api", "status": "ok" if available or USE_PROTOTYPE_MODEL else "degraded", "model_binary_path": str(MODEL_BIN_PATH), "model_binary_available": available, "prototype_model_enabled": USE_PROTOTYPE_MODEL, "queued_jobs": sum(job["status"] == "queued" for job in jobs.values())}


@app.post("/simulate", status_code=202)
def simulate(payload: MobilityModelInput, _: None = Depends(require_api_key)) -> dict[str, Any]:
    if payload.flood_model_input:
        raise HTTPException(status_code=501, detail="Flood-model input is not implemented.")
    if payload.xai_input is not None:
        raise HTTPException(status_code=501, detail="XAI simulation requests are not implemented.")
    _validate_model_input(payload.mobility_model_input)
    job_id = uuid.uuid4().hex
    with jobs_lock:
        jobs[job_id] = {"job_id": job_id, "simulation_id": payload.simulation_id.model_dump(), "status": "queued"}
    executor.submit(_run_job, job_id, payload)
    return {"job_id": job_id, "status": "queued", "status_url": f"/simulate/{job_id}"}


@app.get("/simulate/{job_id}")
def simulation_status(job_id: str, _: None = Depends(require_api_key)) -> dict[str, Any]:
    with jobs_lock:
        job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Simulation job not found.")
    return job


def run() -> None:
    uvicorn.run("mobility_model_api.api.app:app", host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "8000")), reload=False)

