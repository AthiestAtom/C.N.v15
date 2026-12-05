# Data-driven traffic model direction

This extends the existing API, OSM road ingestion, job queue, and map instead of replacing them.

## Training data contract

Create an observed CSV with one row per road/time observation:

```csv
road_id,observed_speed_kmh,observed_volume_vph,hour,weekday
osm_way_123,31.5,420,9,1
```

`road_id` must match an OSM road in `landran_sector93_road_network.json`. Speeds and volumes must come from field counts, an authorised traffic feed, or GPS observations—not invented labels.

## Baseline model

`traffic_ml.py` extracts OSM/type/time features and fits a transparent NumPy baseline for observed speed. It requires at least eight matched observations and writes a portable JSON model. This is the first replaceable baseline; later versions can use gradient boosting, temporal models, or deep learning once the dataset is large enough.

## How values improve

1. Collect repeated counts and travel times at selected roads and hours.
2. Match observations to OSM road IDs.
3. Train and hold out later observations for validation.
4. Report MAE/RMSE and prediction intervals.
5. Serve predictions through the existing API and render them as map layers.

The existing prototype remains available for map/data plumbing, but it is not treated as a trained traffic model.

