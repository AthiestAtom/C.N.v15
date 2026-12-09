#!/usr/bin/env python3
"""Transparent, non-CITYNEXUS Chandigarh prototype simulator.

Reads the repository API input JSON and writes a JSON KPI summary. It uses only
OSM tags plus explicit scenario assumptions; it does not claim calibrated traffic
predictions.
"""
from __future__ import annotations
import argparse, json
from collections import Counter
from statistics import mean
from pathlib import Path


def summarize_historical_traffic_prior(prior: dict | None) -> dict | None:
    if not prior:
        return None

    datasets = []
    for dataset in prior.get("datasets", []):
        observations = dataset.get("observations", [])
        summary = {
            "study_year": dataset.get("study_year"),
            "source": dataset.get("source"),
            "observation_count": len(observations),
        }
        if dataset.get("study_year") == 2011:
            for key in ("morning_peak_pcu_h", "evening_peak_pcu_h", "pcu_16h"):
                values = [float(row[key]) for row in observations if row.get(key) is not None]
                summary[f"mean_{key}"] = round(mean(values), 2) if values else None
        elif dataset.get("study_year") == 2018:
            volumes = [float(row["pcu_per_hour"]) for row in observations if row.get("pcu_per_hour") is not None]
            ratios = [float(row["vc_ratio"]) for row in observations if row.get("vc_ratio") is not None]
            summary["mean_pcu_per_hour"] = round(mean(volumes), 2) if volumes else None
            summary["peak_pcu_per_hour"] = max(volumes) if volumes else None
            summary["mean_vc_ratio"] = round(mean(ratios), 3) if ratios else None
            summary["peak_vc_ratio"] = max(ratios) if ratios else None
            summary["los_counts"] = dict(Counter(row["los"] for row in observations if row.get("los")))
        datasets.append(summary)

    return {
        "status": prior.get("status", "unspecified"),
        "matched_corridors": prior.get("matched_corridors", []),
        "matched_road_feature_count": prior.get("matched_road_feature_count", 0),
        "observation_count": prior.get("observation_count", 0),
        "current_measurements": False,
        "datasets": datasets,
    }


def summarize_speed_reference(reference: dict | None) -> dict | None:
    if not reference:
        return None
    observations = reference.get("observations", [])
    speeds = [
        float(row["average_85th_percentile_speed_kmh"])
        for row in observations
        if row.get("average_85th_percentile_speed_kmh") is not None
    ]
    return {
        "study_year": reference.get("study_year"),
        "source": reference.get("source"),
        "metric": reference.get("metric"),
        "observation_count": len(observations),
        "mean_85th_percentile_speed_kmh": round(mean(speeds), 2) if speeds else None,
        "current_measurements": False,
        "observations": observations,
    }


def summarize_air_quality_reference(reference: dict | None) -> dict | None:
    if not reference:
        return None
    observations = reference.get("observations", [])
    annual_averages = [
        float(row["no2_annual_avg_ug_m3"])
        for row in observations
        if row.get("no2_annual_avg_ug_m3") is not None
    ]
    return {
        "study_year": reference.get("study_year"),
        "source": reference.get("source"),
        "metric": reference.get("metric"),
        "station_count": len(observations),
        "mean_annual_no2_ug_m3": round(mean(annual_averages), 2) if annual_averages else None,
        "current_measurements": False,
        "observations": observations,
    }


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
    historical_prior = summarize_historical_traffic_prior(
        (model_input.get("context") or {}).get("historical_traffic_prior")
    )
    context = model_input.get("context") or {}
    historical_traffic_reference = summarize_historical_traffic_prior(
        context.get("historical_traffic_reference")
    )
    historical_speed_reference = summarize_speed_reference(context.get("historical_speed_reference"))
    matched_historical_speed_reference = summarize_speed_reference(
        context.get("matched_historical_speed_reference")
    )
    historical_air_quality_reference = summarize_air_quality_reference(context.get("historical_air_quality_reference"))
    result = {
        "model": "citynexus-chandigarh-transparent-prototype",
        "validated": False,
        "assumptions": {
            "unknown_speeds_excluded": True,
            "current_traffic_data_available": False,
            "historical_traffic_prior_available": bool(historical_prior and historical_prior["observation_count"]),
        },
        "context": context,
        "historical_traffic_prior": historical_prior,
        "historical_traffic_reference": historical_traffic_reference,
        "historical_speed_reference": historical_speed_reference,
        "matched_historical_speed_reference": matched_historical_speed_reference,
        "historical_air_quality_reference": historical_air_quality_reference,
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

