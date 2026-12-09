# Historical traffic priors

`historical_traffic_priors.json` transcribes two datasets bundled in
`CITYNEXUS_Chandigarh_Hybrid_v18.zip`:

- `v18work/data/calibration/traffic_rides_2011.csv`: RITES Primary Survey 2011,
  reproduced in the Chandigarh Metro Rail DPR traffic-demand chapter. Fields
  include 16-hour vehicle/PCU counts, morning/evening peak PCU per hour, and
  peak-direction share.
- `v18work/data/calibration/v2_traffic_peak_2018.csv`: 2018 MetroCount/Radar-Gun
  study of Chandigarh V-2 roads. Fields include directional peak PCU per hour,
  lane count, design capacity, V/C ratio, and LOS.
- `v18work/data/calibration/speed_reference_2018.csv`: 2018 corridor-level
  average 85th-percentile speeds for six Chandigarh roads.
- `v18work/data/air_quality/cpcb_no2_2017.csv`: CPCB NAAQM annual NO2
  observations and monitoring-day counts for five Chandigarh stations.

The front end displays dataset-wide summaries and all source observations as soon
as this JSON loads; that reference view does not depend on location permission, an
API key, or OSM availability. For a simulation, traffic-count and speed records
are matched only by normalized exact corridor name and passed in separate
`historical_traffic_prior` and `historical_speed_reference` context fields.
Citywide air-quality reference observations are passed separately and are not
claimed as location-matched to a road. The prototype emits the historical
summaries separately from current/live values. None of these observations has
been temporally adjusted or independently validated, and they must not be
presented as current 2026 readings or as evidence that the proprietary CITYNEXUS
model has been calibrated.
