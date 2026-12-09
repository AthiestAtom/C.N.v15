# CITYNEXUS Chandigarh: data-readiness work

> **Scope:** This document describes source-data preparation only. It does not
> imply that a CITYNEXUS model is available or that Chandigarh simulation
> results have been generated. DestinE has confirmed that the CITYNEXUS core is
> not open source or portable by design; execution remains subject to provider
> authorization.

This small companion bundle advances the Chandigarh-specific data pipeline while
the genuine `run_mobility_model` executable remains unavailable.

## Fetch a real road-network snapshot
Run from the repository root:
```bash
python fetch_chandigarh_roads.py
```
It queries OpenStreetMap's Overpass API for administrative areas named Chandigarh
and their highway ways, then saves the raw response and retrieval metadata under
`data/chandigarh_osm/`. Internet access is required. Check the matched boundary and
inspect the snapshot before using it.

## Important limitations
- This is raw OSM source data, not a finished CITYNEXUS `road_network`/`grid` input.
- OSM road classes are not observed traffic speeds. Current traffic, OD matrices,
  population, pollution, and emissions are not inferred from OSM tags.
- `web/data/historical_traffic_priors.json` contains the Chandigarh historical
  traffic observations bundled in `CITYNEXUS_Chandigarh_Hybrid_v18.zip`:
  RITES primary-survey 2011 counts and MetroCount/Radar-Gun 2018 peak-hour
  observations, plus 2018 corridor speed references and 2017 CPCB NO2 station
  observations. The frontend displays their dataset-wide historical summaries
  and source rows without requiring location, a simulation API key, or road
  acquisition. When OSM road names exactly match a surveyed corridor, the
  simulation request includes the matching traffic and speed records and the
  citywide air-quality reference separately. The prototype outputs these
  historical summaries as source-year values, not current readings or validated
  predictions.
- The frontend tries two public Overpass instances and can use a locally saved
  central-Chandigarh road snapshot for up to 30 days when those services are
  unavailable. Location permission centers road acquisition; the simulation API
  key only authorizes the simulation endpoint. These are separate from the
  bundled historical observations. Road geometry is not traffic data; without
  usable road features, a new simulation cannot be submitted, but historical
  output remains available.
- The [Zirakpur 2031 Master Plan report](https://www.gmada.in/documents/mp-doc-zirakpur-2031-report)
  is a relevant historical source for peak-hour counts and volume/capacity ratios at
  Patiala Chowk. The [Punjab PWD traffic-census information](https://pwssb.punjab.gov.in/wp-content/uploads/2018/03/M4.pdf)
  confirms census collection on plan and other district roads, but does not provide
  machine-readable count observations at that link. The Zirakpur report's numeric
  table, observation date, units, directions, and vehicle classes have not been
  verified or digitized into this repository, so its values are not applied. Do not
  treat this location-specific historical source as current Chandigarh traffic or
  assume region-wide traffic volumes are equivalent.
- The similarly named “Traffic Summary 2024” source is for Punjab, Pakistan and is
  not valid data for Chandigarh, India.
- No impact KPI is claimed; the model is not calibrated or validated for current
  conditions.
- Next data tasks: verify boundary selection; construct line geometries keyed by OSM
  way ID; obtain defensible speed/demand/population sources; document each source,
  timestamp, units, coverage and limitations; only then implement the model adapter.

