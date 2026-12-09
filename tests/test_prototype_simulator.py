import json
from pathlib import Path

from prototype_simulator import (
    summarize_air_quality_reference,
    summarize_historical_traffic_prior,
    summarize_speed_reference,
)


def test_historical_prior_generates_matched_corridor_outputs():
    dataset_path = Path(__file__).parents[1] / "web" / "data" / "historical_traffic_priors.json"
    datasets = json.loads(dataset_path.read_text(encoding="utf-8"))["datasets"]
    matched_datasets = [
        {
            **dataset,
            "observations": [row for row in dataset["observations"] if row["road"] == "Udyog Path"],
        }
        for dataset in datasets
    ]
    matched_datasets = [dataset for dataset in matched_datasets if dataset["observations"]]

    summary = summarize_historical_traffic_prior(
        {
            "status": "historical-observations-matched",
            "matched_corridors": ["Udyog Path"],
            "matched_road_feature_count": 1,
            "observation_count": sum(len(dataset["observations"]) for dataset in matched_datasets),
            "datasets": matched_datasets,
        }
    )

    assert summary["current_measurements"] is False
    assert summary["matched_corridors"] == ["Udyog Path"]
    assert summary["observation_count"] == 5
    rows_2011, rows_2018 = summary["datasets"]
    assert rows_2011["mean_morning_peak_pcu_h"] == 2986.0
    assert rows_2018["peak_pcu_per_hour"] == 2792.0
    assert rows_2018["peak_vc_ratio"] == 0.9


def test_bundled_speed_and_cpcb_references_produce_historical_outputs():
    dataset_path = Path(__file__).parents[1] / "web" / "data" / "historical_traffic_priors.json"
    data = json.loads(dataset_path.read_text(encoding="utf-8"))

    speed = summarize_speed_reference(data["speed_reference"])
    air_quality = summarize_air_quality_reference(data["air_quality_reference"])

    assert speed["study_year"] == 2018
    assert speed["observation_count"] == 6
    assert speed["mean_85th_percentile_speed_kmh"] == 57.4
    assert speed["current_measurements"] is False
    assert air_quality["study_year"] == 2017
    assert air_quality["station_count"] == 5
    assert air_quality["mean_annual_no2_ug_m3"] == 16.2
    assert air_quality["current_measurements"] is False


def test_full_reference_datasets_are_summarized_without_corridor_matches():
    dataset_path = Path(__file__).parents[1] / "web" / "data" / "historical_traffic_priors.json"
    data = json.loads(dataset_path.read_text(encoding="utf-8"))

    traffic = summarize_historical_traffic_prior(
        {"status": "historical-reference-summary", "datasets": data["datasets"]}
    )
    speed = summarize_speed_reference(data["speed_reference"])
    air_quality = summarize_air_quality_reference(data["air_quality_reference"])

    assert traffic["matched_corridors"] == []
    assert traffic["current_measurements"] is False
    assert sum(dataset["observation_count"] for dataset in traffic["datasets"]) == 28
    assert speed["observation_count"] == 6
    assert air_quality["station_count"] == 5
