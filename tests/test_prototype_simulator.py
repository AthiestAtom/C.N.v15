import json
from pathlib import Path

from prototype_simulator import summarize_historical_traffic_prior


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
