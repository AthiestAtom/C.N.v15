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

The front end matches observations only by normalized exact corridor name and
passes the matched rows in `mobility_model_input.context.historical_traffic_prior`.
The prototype emits their historical metrics separately from current/live values.
These observations have not been temporally adjusted and must not be presented as
current 2026 traffic or as evidence that the proprietary CITYNEXUS model has been
calibrated.
