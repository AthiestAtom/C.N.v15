#!/usr/bin/env python3
"""Transparent, non-CITYNEXUS Chandigarh prototype simulator.

Reads the repository API input JSON and writes a JSON KPI summary. It uses only
OSM tags plus explicit scenario assumptions; it does not claim calibrated traffic
predictions.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-path", required=True)
    parser.add_argument("--output-path", required=True)
    args = parser.parse_args()
    payload = json.loads(Path(args.json_path).read_text(encoding="utf-8"))
    model_input = payload.get("mobility_model_input", payload)
    roads = model_input.get("road_network", {})
    closed = 0
    lengths = 0
    speed_limits = []
    signal_count = 0
    for road in roads.values():
        if not isinstance(road, dict):
            continue
        if road.get("closed") is True:
            closed += 1
        tags = road.get("tags") or {}
        if road.get("traffic_signal") is True or tags.get("highway") == "traffic_signals":
            signal_count += 1
        geometry = road.get("geometry") or []
        lengths += max(0, len(geometry) - 1)
        raw_speed = road.get("maxspeed") or road.get("speed_limit")
        try:
            speed_limits.append(float(str(raw_speed).split()[0]))
        except (ValueError, IndexError, AttributeError):
            pass
    count = len(roads)
    result = {
        "model": "citynexus-chandigarh-transparent-prototype",
        "validated": False,
        "assumptions": {"unknown_speeds_excluded": True, "demand_data_available": False},
        "context": model_input.get("context") or {},
        "signal_features": {"mapped_signal_count": signal_count, "timing_data_available": False},
        "road_count": count,
        "closed_road_count": closed,
        "geometry_segment_count": lengths,
        "tagged_speed_mean": sum(speed_limits) / len(speed_limits) if speed_limits else None,
        "metrics": {"closure_fraction": closed / count if count else 0.0},
    }
    out = Path(args.output_path); out.mkdir(parents=True, exist_ok=True)
    (out / "prototype_kpis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()

