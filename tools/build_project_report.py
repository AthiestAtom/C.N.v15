#!/usr/bin/env python3
"""Build the 40-page CITYNEXUS Chandigarh project report using local tools only."""
from __future__ import annotations

import html
import re
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TITLE = "CITYNEXUS Chandigarh"
REPORT_DATE = "09 December 2026"
REVISION = "674452d075f533b4b176ef1d7673a4591fbb5c85"


def page(title, lead, paragraphs=(), bullets=(), callout=None, table=None, chart=None, part="PROJECT REPORT"):
    return {
        "title": title,
        "lead": lead,
        "paragraphs": list(paragraphs),
        "bullets": list(bullets),
        "callout": callout,
        "table": table,
        "chart": chart,
        "part": part,
    }


PAGES = [
    page(
        "CITYNEXUS Chandigarh",
        "A project report on the v15 research integration prototype",
        paragraphs=[
            "A 40-page technical and project report describing the web interface, road-network acquisition, historical traffic evidence, API integration, prototype outputs, deployment record, verification, limitations, and a responsible path to operational traffic estimation.",
            "Prepared from the AthiestAtom/C.N.v15 repository and its recorded deployment evidence. The report distinguishes implemented software from data not available and from functions that remain dependent on authorized provider access.",
        ],
        bullets=[
            "Project: CITYNEXUS Chandigarh v15",
            "Report cut-off: 09 December 2026",
            f"Repository revision: {REVISION}",
            "Primary deliverable: a deployed research frontend and API integration shell",
        ],
        callout="Research prototype only. This repository does not contain the proprietary CITYNEXUS model executable, and this report does not claim calibrated or current traffic predictions.",
        part="COVER",
    ),
    page(
        "Document control and reading guide",
        "The report is an evidence-led snapshot, not an endorsement of predictive accuracy.",
        paragraphs=[
            "The document is organized so readers can move from the project question to the system architecture, data lineage, implementation, verification, and next-step decisions. Each page is designed as a standalone report page; the accompanying PDF is checked to contain exactly 40 pages.",
            "The evidence cut-off is the repository state at revision 674452d, plus GitHub Actions run 48224620911. Files and outcomes are described only to the extent they are visible in the repository or deployment record. External service availability was not independently probed for this report.",
        ],
        bullets=[
            "Opening pages: executive overview, project context, goals, and boundaries.",
            "System pages: architecture, user flow, OSM acquisition, and the empty-road defect.",
            "Data pages: historical traffic evidence, matching, aggregation, and provenance.",
            "Implementation pages: API, model boundary, prototype, verification, deployment, and operations.",
            "Closing pages: limitations, risk, data plan, roadmap, conclusions, and references.",
        ],
        callout="Status labels: implemented means present in the repository; verified means covered by a focused test or a recorded workflow; planned means not yet established as operational.",
    ),
    page(
        "Executive summary",
        "The v15 work converts a broken frontend and unusable empty-road submission into a functioning, transparent integration prototype.",
        paragraphs=[
            "The project is a Chandigarh-focused research prototype around a CITYNEXUS mobility-model interface. The frontend is deployed through GitHub Pages; a FastAPI service accepts authenticated simulation requests and queues work. The core provider-controlled executable is not included. Therefore, deployment of the interface is not equivalent to delivery of genuine CITYNEXUS simulation results.",
            "The interface now obtains OpenStreetMap road geometry around central Chandigarh by default, blocks submissions when there are no acquired road features, and supplies historical observations when OSM road names match surveyed corridors. Historical summaries are reported separately from current/live values. Health and job responses are presented as readable status text rather than raw JSON.",
        ],
        bullets=[
            "Historical inputs: 16 RITES 2011 site records and 12 2018 directional peak records.",
            "Historical matching: normalized exact corridor-name match, not spatial or fuzzy matching.",
            "Prototype output: descriptive metrics and provenance, not traffic flow prediction.",
            "Latest Pages deployment: run 48224620911 completed successfully for revision 674452d.",
        ],
        callout="The most important unresolved dependency is authorized access to the actual model runtime and valid local demand/grid inputs.",
    ),
    page(
        "Project status at a glance",
        "The status matrix separates the working integration surface from the unavailable model and unverified live measurements.",
        table={
            "headers": ["Area", "Evidence-based status", "Interpretation"],
            "rows": [
                ["Frontend", "Deployed", "Pages workflow run 48224620911 succeeded."],
                ["Road geography", "Implemented", "OSM ways acquired for a bounded Chandigarh-area request."],
                ["Historical traffic", "Integrated as prior", "2011 and 2018 observations can be matched and summarized."],
                ["API integration", "Implemented", "FastAPI health, authenticated submit, and job status endpoints."],
                ["CITYNEXUS runtime", "Unavailable here", "No provider binary is present in the repository."],
                ["Current calibrated output", "Not established", "No current count/GPS calibration or validation evidence."],
            ],
        },
        paragraphs=[
            "This project is at a research-integration stage. It demonstrates how data, request handling, and user-facing results can be connected without disguising gaps in the evidence. It does not represent an official government traffic service or an official DestinE service.",
        ],
        callout="A successful Pages deployment validates publishing of frontend files. It does not validate the backend runtime, traffic model, or any transport KPI.",
    ),
    page(
        "Background and project context",
        "The work adapts a mobility-model integration contract to a Chandigarh research use case.",
        paragraphs=[
            "The repository contains Python input/output adapters, a FastAPI wrapper, a browser map and simulation form, a transparent prototype simulator, historical traffic files, and deployment workflows. The initial intent was to connect Chandigarh road inputs to an existing CITYNEXUS mobility model and show model outputs in a dashboard.",
            "A key architectural fact changes how the project must be described: provider documentation says the CITYNEXUS model core is not open source or portable by design. The repository has an integration shell and reference contracts, not the proprietary executable. That distinction governs the report's claims, test approach, UI wording, and recommendations.",
        ],
        bullets=[
            "Geographic focus: Chandigarh and nearby corridors where project data explicitly supports a match.",
            "Primary audience: project maintainers, academic reviewers, and data collaborators.",
            "Technical concern: connect observed and sourced inputs without converting them into unsupported live estimates.",
        ],
    ),
    page(
        "Problem statement and user need",
        "Users need useful traffic-related outputs, but the available data and runtime do not support an honest live simulation claim.",
        paragraphs=[
            "The practical need is to understand corridor conditions and test possible mobility scenarios. Users expect a map, a clear path to submit a request, and interpretable results. The first implementation had frontend parsing/visibility problems and could submit an empty road network when location was not supplied, causing the API validation error `road_network must contain acquired road features`.",
            "The data problem is separate: there was no verified statewide live Punjab feed that could be treated as Chandigarh traffic. A location-specific Zirakpur report and a Punjab PWD census description were not sufficient to fabricate numeric current traffic. Instead, the repository's Chandigarh-specific historical observations provide defensible, bounded reference outputs.",
        ],
        bullets=[
            "Make the interface usable and prevent invalid submissions.",
            "Use historical values as historical values, with year, source, units, and caveats.",
            "Keep current traffic, historical reference data, and model-generated predictions distinct.",
        ],
        callout="The project solves the integration and transparency problem first. It does not solve the absence of an authorized model binary or current traffic observations.",
    ),
    page(
        "Objectives and measurable outcomes",
        "The implementation targets reliability and traceability rather than claiming predictive performance.",
        paragraphs=[
            "The completed frontend changes repair a JavaScript parsing failure, expose the result area when appropriate, acquire default Chandigarh road features, and give readable status messages. The data change bundles the available observations, performs deterministic corridor matching, and summarizes metrics through the prototype path.",
            "Verification focuses on whether the correct input shape and status are produced, whether historical rows are matched and summarized as expected, and whether the site can deploy. There is no benchmark against a current observed traffic dataset, so model accuracy metrics such as MAE or RMSE are not reported.",
        ],
        bullets=[
            "Acceptance: empty acquired-road input is stopped before API submission.",
            "Acceptance: matched historical values retain source year and are not labeled current.",
            "Acceptance: UI does not expose raw health or job JSON.",
            "Acceptance: the Pages workflow for the final frontend revision succeeds.",
        ],
    ),
    page(
        "Scope and exclusions",
        "The scope is the v15 integration prototype and its Chandigarh-specific historical traffic output.",
        paragraphs=[
            "In scope are browser-side OSM road acquisition, API request validation, historical-prior matching, prototype summaries, user-facing status/results, and GitHub Pages deployment. The backend code provides authenticated queued execution and attempts to invoke either the model executable or the explicitly enabled prototype.",
            "Out of scope are acquiring proprietary binaries, bypassing provider controls, producing current traffic estimates from old observations, creating an unsupported Punjab-wide extrapolation, or claiming government authorization. XAI/flood endpoints and a production persistent queue are also not delivered as complete end-to-end features.",
        ],
        bullets=[
            "Included: road geography and historical count data.",
            "Not included: a validated OD matrix, time-updated traffic sensor feed, or validated emissions model.",
            "Not included: verified numeric digitization of the Zirakpur report table.",
        ],
        callout="The prototype's historical traffic summary is useful output, but it is not a substitute for a live or calibrated prediction.",
    ),
    page(
        "System context and components",
        "The system is a browser-to-API integration with two possible execution paths behind the API.",
        paragraphs=[
            "The browser loads the static application from GitHub Pages. It requests road geometry from the OpenStreetMap Overpass service, optionally obtains location/weather context, reads historical-prior JSON from the same site, and sends a structured request to the configured API. The API requires a runtime API key for simulation submission and status polling.",
            "The worker stores the payload to the model-input path and selects the proprietary executable when present. If not present, it can select the transparent prototype only when `USE_PROTOTYPE_MODEL=true`; otherwise the job fails explicitly. This dual path must remain visible in operational descriptions.",
        ],
        bullets=[
            "Browser: `web/index.html`, `web/app.js`, `web/styles.css`, and data assets.",
            "Service: `mobility_model_api/api/app.py` and input/output adapters.",
            "Prototype: `prototype_simulator.py`; never represented as the genuine model.",
            "External services: Overpass, optional Open-Meteo, GitHub Pages, configured API host.",
        ],
    ),
    page(
        "Architecture at a glance",
        "A small integration architecture is easier to explain when each boundary is explicit.",
        chart={"title": "Request and result path", "items": [
            ("Browser UI", 100, "map, form, historical panel"),
            ("OSM + prior data", 82, "road geometry and source observations"),
            ("FastAPI", 67, "validate, authenticate, queue"),
            ("Worker path", 48, "provider binary OR opt-in prototype"),
            ("Dashboard", 31, "summaries, status, provenance"),
        ]},
        paragraphs=[
            "The map and request flow do not directly calculate traffic assignment. The frontend prepares a road-feature object, a scenario, and context. The API validates required sections, writes the input file, and schedules execution. The worker produces a result summary from a prototype JSON file or a model ZIP archive.",
            "Each arrow has a contract and failure mode. OSM failures leave no road features; API-key configuration can block submission; queue state is held in memory; the model binary may not exist; ZIP outputs may not exist; historical names may not match the OSM data.",
        ],
        callout="Keep source acquisition, simulation execution, and UI visualization as separate layers in future extensions.",
    ),
    page(
        "Frontend interaction flow",
        "The interface supports backend health checks and explicit simulation requests.",
        paragraphs=[
            "The page displays the configured API base URL, a health-check action, a Chandigarh map, device-location controls, a source note, a runtime-entered API key, a simulation action, and a results dashboard. The key is typed at runtime and is not embedded in static `config.js` or stored by the page.",
            "Before submission the app prepares a non-empty road map, loads the historical dataset, finds matching corridors, and renders the historical summary. It then posts the request and polls the job endpoint. The health and job panels show short status/error text, while the result dashboard displays summary cards and matched historical observations as a table.",
        ],
        bullets=[
            "Health state: concise backend status and runtime availability.",
            "Simulation state: preparing, queued, running, completed, failed, or status-retrieval error.",
            "Result state: model/prototype summary and a separate historical-prior section.",
        ],
    ),
    page(
        "Map and road-network representation",
        "OpenStreetMap contributes road geography, not traffic measurements.",
        paragraphs=[
            "The browser requests highway ways with geometry from Overpass, creates stable request keys such as `osm_way_<way id>`, and retains OSM identifiers, road names, highway classes, speed tags, and coordinate arrays. The map draws line features and uses tagged speed/closure styling where available.",
            "The displayed road geometry is a basemap/input scaffold. A speed tag is not an observed travel speed; road class is not traffic volume; the presence of a mapped traffic signal is not signal timing. The page labels the map as road geography and explicitly avoids implying that OSM supplies live traffic.",
        ],
        bullets=[
            "Default acquisition center: central Chandigarh coordinates in the frontend.",
            "Query extent: a bounding box derived from an approximate 5 km offset.",
            "Device-location mode filters features by midpoint distance within 5 km.",
            "User-provided road JSON is supported through advanced inputs.",
        ],
        callout="OSM map coverage and tags should be quality-checked before any model input is treated as authoritative.",
    ),
    page(
        "Road acquisition and input preparation",
        "Default acquisition removes the dependency on location permission for obtaining a first road network.",
        paragraphs=[
            "On application startup, the frontend requests roads around central Chandigarh. Before a simulation it checks the acquired road object; if empty, it performs another attempt around either the user's location or the default center. Road inputs are filtered around device location when that location is active.",
            "The payload includes the `road_network`, `grid`, and `scenario` sections. The current browser supplies an empty grid when there is no device location or a small location context when there is one. The backend requires those top-level sections to be dictionaries and requires scenario `day type` and `time slots` lists.",
        ],
        bullets=[
            "Road object keys are derived from OSM way identifiers.",
            "Scenario day and hour are derived from the browser's local clock.",
            "Historical priors are attached under context for transparent reporting.",
            "The backend validates that at least one road feature is present.",
        ],
    ),
    page(
        "The empty-road defect and its resolution",
        "The reported validation error was caused by a missing acquisition path, not by an incorrect API key.",
        paragraphs=[
            "Earlier, road acquisition depended on device geolocation. A user who entered the API key but did not grant location could reach submission with an empty `road_network`. The FastAPI validator correctly rejected that request with HTTP 422 and the detail `road_network must contain acquired road features`.",
            "The frontend now starts with central Chandigarh acquisition, retries before submission if necessary, and refuses to call the API when the road map is still empty. It gives an actionable message to retry OSM acquisition or import acquired road JSON. The backend validator remains in place as a defense-in-depth contract check.",
        ],
        bullets=[
            "Root cause: no default roads when device geolocation was absent.",
            "Frontend correction: default OSM retrieval plus a pre-submit non-empty check.",
            "Backend protection: reject empty road feature objects.",
            "Verification: focused browser-side harness covered acquisition and empty-network behavior.",
        ],
        callout="The input error is addressed at both the source and API boundary; a temporary key cannot substitute for roads.",
    ),
    page(
        "Historical data strategy",
        "Historical observations are used to generate historical outputs, not to masquerade as current demand.",
        paragraphs=[
            "The project bundles Chandigarh traffic records from two study periods. Exact normalized road-name matches connect observations to OSM road features. The matched observations are passed as explicit historical context; the frontend shows the matched count, study years, volume/peak/V/C metrics, and table rows.",
            "The prototype summarizes those source records. It does not time-adjust them, infer missing demand, train a predictive model, or convert an historical PCU value into a current 2026 value. This separation is the principal data-integrity rule for the project.",
        ],
        bullets=[
            "2011: RITES Primary Survey records reproduced in the Chandigarh Metro Rail DPR traffic-demand chapter.",
            "2018: MetroCount/Radar-Gun directional peak observations for Chandigarh V-2 roads.",
            "Unit: PCU/h for peak/directional volumes; capacity and V/C fields only in 2018 rows.",
        ],
        callout="Historical priors contribute concrete, source-labeled output. They do not prove the proprietary CITYNEXUS engine consumes or calibrates on arbitrary context fields.",
    ),
    page(
        "2011 RITES count dataset",
        "The local data file contains 16 RITES primary-survey records with site-level daily and peak information.",
        paragraphs=[
            "Each record identifies a road and a count location, 16-hour vehicle and PCU totals, morning and evening peak PCU per hour, and a peak-direction share. The dataset includes Jan Marg, Himalaya Marg, Sarovar Path, Madhya Marg, Udyog Path, Dakshin Marg, Mohali, Sarangpur, and Panchkula sites.",
            "Across all 16 rows, the descriptive arithmetic mean is 49,690.38 vehicles per 16 hours and 41,404.94 PCU per 16 hours. The mean morning peak is 3,583.81 PCU/h and the mean evening peak is 3,886.31 PCU/h. These are row-level summaries, not weighted network totals or a representative present-day average.",
        ],
        chart={"title": "Mean peak volumes across 16 2011 rows", "items": [
            ("Morning peak", 3584, "3,583.81 PCU/h"),
            ("Evening peak", 3886, "3,886.31 PCU/h"),
        ]},
        callout="The count dates, sampling design, and exact observation timing need source-document verification before trend or forecast use.",
    ),
    page(
        "2018 directional peak dataset",
        "The 2018 file contains 12 directional observations on Madhya Marg, Purv Marg, and Udyog Path.",
        paragraphs=[
            "Rows include a direction, an identified morning or evening time window, PCU per hour, lane count, design capacity, V/C ratio, and Level of Service. Across the 12 records, the mean volume is 2,092.42 PCU/h; the minimum is 1,405 and the maximum is 2,792 PCU/h. The arithmetic mean V/C is 0.62, ranging from 0.4 to 0.9.",
            "LOS row counts are six C, four D, one B, and one E. These counts describe the bundled dataset only. Time windows vary by corridor and direction, so a dataset-wide average should not be read as a synchronized peak snapshot.",
        ],
        table={
            "headers": ["Study field", "Observed summary", "Interpretive limit"],
            "rows": [
                ["Records", "12 directional rows", "Not 12 distinct intersections."],
                ["Volume", "Mean 2,092.42 PCU/h", "Arithmetic row mean."],
                ["V/C", "Mean 0.62; range 0.4-0.9", "Capacity basis is source-specific."],
                ["LOS", "C:6, D:4, B:1, E:1", "No current-year interpretation."],
            ],
        },
    ),
    page(
        "Comparability and unit discipline",
        "The 2011 and 2018 datasets are complementary but should not be concatenated as if they were one survey.",
        paragraphs=[
            "The 2011 file emphasizes count-site and daily totals plus peak-hour values. The 2018 file provides direction-specific PCU/h and capacity/LOS fields. Their methods, dates, locations, and time-window definitions differ. The project keeps them in separate dataset objects and computes year-specific summaries.",
            "PCU (passenger car unit) is a normalized traffic-volume unit, not a count of individual vehicles. A V/C ratio compares volume with capacity under a stated capacity assumption; it is not a directly observed congestion time. LOS is a categorical source result, not a universal traffic score independent of methodology.",
        ],
        bullets=[
            "Do not add 2011 PCU totals to 2018 directional rates.",
            "Do not infer annual growth from two non-equivalent dataset snapshots.",
            "Do not re-label historical count records as current traffic.",
            "Preserve study year, direction/site, period, and source with any display.",
        ],
        callout="The dashboard's 2011 and 2018 cards are separate descriptive summaries, not a merged time series.",
    ),
    page(
        "Provenance and data lineage",
        "Data lineage is intentionally traceable from bundled source files to visible historical outputs.",
        paragraphs=[
            "The project archive `CITYNEXUS_Chandigarh_Hybrid_v18.zip` contains source CSVs under `v18work/data/calibration/`. The repository JSON is a transcription of 16 RITES 2011 records and 12 MetroCount/Radar-Gun 2018 rows. `web/data/README.md` documents the source families, units, caveats, and corridor-matching behavior.",
            "On load, the browser fetches `web/data/historical_traffic_priors.json`. It filters each dataset to observations whose normalized corridor names match names in the acquired road features. The matched object is inserted into request context and is also rendered on the results screen. The prototype emits a year-specific summary of the matched rows.",
        ],
        bullets=[
            "Source archive: `CITYNEXUS_Chandigarh_Hybrid_v18.zip`.",
            "Normalized data: `web/data/historical_traffic_priors.json`.",
            "Method documentation: `web/data/README.md`.",
            "Summary logic: `summarize_historical_traffic_prior()` in `prototype_simulator.py`.",
        ],
    ),
    page(
        "Corridor matching method",
        "Matching is deterministic, lightweight, and deliberately conservative.",
        paragraphs=[
            "The frontend lowercases names, replaces runs of non-ASCII letters/digits with spaces, trims the result, and compares normalized equality. A prior row is included only when its `road` field matches an OSM feature's `name`. Matched corridor names and the count of matched road features are included in the prior object.",
            "This mechanism is not spatial conflation. It does not compare the survey site's coordinates with the OSM line, does not account for renamed corridors, and does not disambiguate duplicated names across different locations. A name match means a candidate corridor-level association, not proof that the count station lies on every matched OSM segment.",
        ],
        bullets=[
            "Strength: avoids broad fuzzy matches that could silently attach counts to unrelated roads.",
            "Weakness: misses spelling variants, abbreviations, and renamed routes.",
            "Next step: add reviewed alias mappings and site coordinates with explicit provenance.",
            "Acceptance check: report both matched corridor and matched feature counts.",
        ],
        callout="Exact normalized name matching reduces false positives but cannot establish segment-level spatial identity.",
    ),
    page(
        "Example: Udyog Path historical outputs",
        "A concrete Udyog Path match demonstrates what the prototype currently produces from source records.",
        paragraphs=[
            "The 2011 data contains one Udyog Path count site between Sector-27 and Sector-30: 2,986 PCU/h in the morning peak and 2,941 PCU/h in the evening peak. In the 2018 file, four directional records are associated with Udyog Path. The largest listed directional rate is 2,792 PCU/h toward ISBT in the 09:00-10:00 morning period, with V/C 0.9 and LOS E.",
            "When the OSM road network includes a matching Udyog Path name, the current prototype test expects five matched observations across the two years, 2,986 as the 2011 mean morning peak for this corridor, and the 2018 maximum volume/V/C values above. These are source-record summaries, not estimated 2026 conditions.",
        ],
        table={
            "headers": ["Source year", "Record", "Reported value", "Status"],
            "rows": [
                ["2011", "Sector-27/30 site morning peak", "2,986 PCU/h", "Historical count"],
                ["2011", "Sector-27/30 site evening peak", "2,941 PCU/h", "Historical count"],
                ["2018", "Toward ISBT, 09:00-10:00", "2,792 PCU/h", "Historical directional record"],
                ["2018", "Same directional row", "V/C 0.9; LOS E", "Source capacity classification"],
            ],
        },
        callout="The focused test in `tests/test_prototype_simulator.py` checks this Udyog Path aggregation.",
    ),
    page(
        "Punjab sources and a rejected shortcut",
        "Punjab sources are useful research context, but they do not supply defensible statewide current traffic values here.",
        paragraphs=[
            "Punjab PWD material confirms traffic censuses on plan and district roads. The Zirakpur 2031 Master Plan report is relevant to historical peak counts and V/C near Patiala Chowk, including Chandigarh-facing routes. The numeric table, observation metadata, and machine-readable values were not verified and transcribed into this repository.",
            "A search result titled “Traffic Summary 2024” was identified as Punjab, Pakistan, not Punjab, India. It is not appropriate for Chandigarh. Even a verified Zirakpur count would be a location- and time-specific historical observation; it would not prove equivalent traffic across Punjab or Chandigarh.",
        ],
        bullets=[
            "Punjab PWD census information: collection context; not a usable count API in the cited document.",
            "Zirakpur 2031 plan: historical reference; numeric table not digitized in this prototype.",
            "Punjab/Pakistan traffic summary: excluded as geographically incorrect.",
            "Applied data: Chandigarh RITES 2011 and MetroCount/Radar-Gun 2018 rows bundled in the project archive.",
        ],
        callout="No Zirakpur numbers are fabricated or applied. The available Chandigarh observations generate the current historical summary outputs.",
    ),
    page(
        "API surface and request lifecycle",
        "The service exposes a public health endpoint and API-key-protected job submission/status endpoints.",
        paragraphs=[
            "`GET /health` reports whether the configured model binary exists, whether the prototype mode is enabled, and how many jobs are queued. `POST /simulate` accepts the simulation envelope, authenticates `X-API-Key`, validates the required model sections, creates a job identifier, and returns HTTP 202. `GET /simulate/{job_id}` exposes job state using the same API key.",
            "The worker runs asynchronously in a `ThreadPoolExecutor`. It stores the model input JSON, invokes the binary or prototype path, and updates in-memory state. If execution succeeds, the service looks for prototype KPI JSON first, then a result ZIP; if neither exists, the completed job can have no result summary.",
        ],
        bullets=[
            "Statuses in the current API worker: queued, running, completed, failed.",
            "Simulation response includes a job ID and status URL.",
            "Unknown job IDs return 404.",
            "Flood-model and XAI request paths return 501 in this API wrapper.",
        ],
    ),
    page(
        "Input contract and validation",
        "Input validation prevents structurally invalid runs from reaching the worker.",
        paragraphs=[
            "The outer Pydantic payload includes `simulation_id` (user and prediction identifiers), `mobility_model_input`, and optional flags. Identifier strings are restricted to letters, digits, underscore, and hyphen with length bounds. The inner mobility payload must contain dictionary-valued `road_network`, `grid`, and `scenario` sections.",
            "The backend requires a non-empty road network. The scenario must contain list-valued `day type` and `time slots`. The web client currently fills the day/hour from browser-local time and sends location/weather/signal/prior context alongside the model sections.",
        ],
        table={
            "headers": ["Field", "Requirement", "Project note"],
            "rows": [
                ["road_network", "Object with >=1 feature", "Acquired OSM/user input; empty rejected."],
                ["grid", "Object", "Current client uses limited context, not a full demand grid."],
                ["scenario", "Object with day/time lists", "Browser-local hour/day in current UI."],
                ["simulation_id", "Validated ID pair", "Used in deterministic input/output paths."],
                ["X-API-Key", "Required for submit/status", "Runtime-entered; never ship as a static key."],
            ],
        },
    ),
    page(
        "Asynchronous jobs and state",
        "The job queue is intentionally simple but is not yet a durable production queue.",
        paragraphs=[
            "Job metadata is held in a process-local dictionary protected by a threading lock, and work runs in a thread pool. The default maximum concurrency is one. A process restart loses queued and completed job records; multiple service replicas would not share state. There is no persistent task broker or durable result index in the current app.",
            "The browser polls the job status endpoint at a two-second interval for up to 30 attempts. It summarizes each status and stops on completed or failed. Network errors and unsuccessful HTTP responses are surfaced to the user rather than presenting response JSON.",
        ],
        bullets=[
            "Useful for a single-instance prototype and integration testing.",
            "Not sufficient for horizontally scaled or restart-resilient job processing.",
            "Future production design should use a durable queue and shared job store.",
            "Apply expiry, access control, and output retention rules before public scale-up.",
        ],
    ),
    page(
        "Authentication and data protection",
        "Simulation requests fail closed when server-side API-key configuration is missing.",
        paragraphs=[
            "The API compares the supplied `X-API-Key` to `CITYNEXUS_API_KEY` using constant-time comparison. If the server key is not configured, simulation access returns HTTP 503; missing or invalid client keys return HTTP 401. Health remains public. CORS origins are configurable through `CORS_ORIGINS`, though the current default is permissive.",
            "The frontend prompts for a key at runtime and does not put a secret in `web/config.js`. This is a necessary baseline, not a complete security architecture: rate limits, per-user identity, secret rotation, audit policy, and persistent job authorization require operational design.",
        ],
        bullets=[
            "Keep real secrets in the hosting platform's secret manager.",
            "Use an explicit Pages origin in CORS for a restricted deployment.",
            "Do not log API keys or include them in report artifacts.",
            "Review user-location consent, retention, and external API disclosure.",
        ],
    ),
    page(
        "Input/output adapters",
        "The repository preserves the file-based adapter contract expected by the mobility model.",
        paragraphs=[
            "`store_input_file()` creates parent directories and serializes JSON. `derive_input_file_path()` uses simulation identifiers to form a stable input path. Output helpers can inspect result ZIP archives, read GeoJSON into a GeoDataFrame, filter by time window, locate the newest result, and filter spatial extents.",
            "These adapters prepare interoperability; they do not recreate the model. The real output path is only usable when an actual result ZIP exists. In the prototype branch, the service reads `prototype_kpis.json` generated by the separate transparent script.",
        ],
        bullets=[
            "Input: road changes, grid, scenario, and context.",
            "Reference result fields in model documentation: occupancy, speed, NO2, CO2, time window, geometry.",
            "Prototype result fields are different and explicitly identify the prototype.",
            "Do not mix prototype KPIs with genuine model result schema without explicit labeling.",
        ],
    ),
    page(
        "The proprietary model boundary",
        "The repository cannot claim to execute the real CITYNEXUS model without the provider-controlled binary.",
        paragraphs=[
            "The API default path expects `MODEL_BIN_PATH`, defaulting to `/run_mobility_model`. The checked-in Dockerfile sets that path but does not copy an executable into the image. Project documentation states the core is not open source/portable by design and that provider authorization is required.",
            "When the binary is absent and prototype mode is disabled, worker execution fails with a clear missing-file condition. That failure is a truthful signal. A successful frontend deployment, valid API response, or historical summary is not evidence that genuine model execution occurred.",
        ],
        bullets=[
            "Do not attempt to bypass access controls or extract unauthorized provider artifacts.",
            "Request an authorized runtime, license, documented API, or approved deployment from the provider.",
            "Until then, label outputs as prototype/historical and avoid genuine-model claims.",
        ],
        callout="The missing runtime is a project dependency and governance boundary, not a frontend defect.",
    ),
    page(
        "Transparent prototype behavior",
        "The prototype computes descriptive network and historical summaries from the request; it is not a traffic assignment engine.",
        paragraphs=[
            "`prototype_simulator.py` counts road features, closed roads, geometry segments, and mapped signals; it computes a closure fraction and a mean of available OSM speed tags. It records that current traffic is unavailable and that outputs are unvalidated. It summarizes matched historical source rows by year, including means, peaks, V/C, and LOS counts.",
            "Unknown speed tags are excluded rather than imputed. The prototype does not predict speed from live conditions, generate demand, simulate vehicle paths, estimate emissions, or claim calibration. Its purpose is to exercise the API-to-output path and generate honest summary data from available inputs.",
        ],
        bullets=[
            "Model identifier: `citynexus-chandigarh-transparent-prototype`.",
            "Validation flag: false.",
            "Current measurements available: false.",
            "Historical prior available: true only when matched observations exist.",
        ],
    ),
    page(
        "Results presentation and raw-response removal",
        "The UI now favors user-facing status and explanatory tables over machine-oriented JSON dumps.",
        paragraphs=[
            "The health action parses the response internally and renders a small status summary, model-runtime availability, and prototype-enabled state. Simulation submission and polling show readable queued/running/completed/failed messages and concise error details. The visible raw response disclosure and raw JSON output containers have been removed.",
            "Matched source observations now render as a table with year, corridor, site or direction, period, volume, V/C, and LOS. The page uses live-region status semantics for assistive technology. The prototype note explicitly warns that its estimate is not calibrated or validated traffic output.",
        ],
        bullets=[
            "Raw backend JSON is still exchanged over HTTP but is not printed as page output.",
            "Historical data remains inspectable in human-readable form.",
            "Errors retain relevant status/detail without dumping the entire response object.",
            "The API key is a password input and is not persisted by the frontend.",
        ],
    ),
    page(
        "Verification and test evidence",
        "Verification combines focused Python tests, frontend smoke checks, syntax checks, and a real Pages deployment.",
        paragraphs=[
            "The focused prototype test selects Udyog Path observations and verifies the historical flag, corridor match, observation count, 2011 mean morning peak, 2018 peak volume, and V/C. API health tests cover degraded status when the binary is absent and healthy status when a test file is present.",
            "Frontend validation checked JavaScript syntax, HTML structure, absence of the raw response containers, and a mocked health/simulation flow. The UI smoke test confirmed that health and completed-job output are summarized and historical observations render as a table. These checks do not replace browser testing against production services or model-output validation.",
        ],
        bullets=[
            "Verified: matched prior aggregation and expected Udyog Path values.",
            "Verified: frontend status output does not show raw JSON.",
            "Verified: historical observations are a table, not a JSON block.",
            "Verified: deployment workflow jobs and final run succeeded.",
        ],
    ),
    page(
        "Frontend reliability improvements",
        "Several small repairs resolved user-visible breakage accumulated across prior frontend changes.",
        paragraphs=[
            "The repository history records fixes to a malformed escaped newline that prevented JavaScript parsing, an output display style that kept results hidden, default road acquisition, and raw-response removal. The site also includes cache-busted CSS/JS URLs so updated frontend assets are not silently masked by stale browser cache.",
            "Each repair addresses a distinct failure mode: parsing, visibility, missing data, output readability. They should be tested independently in future edits. A healthy map load does not imply a successful API; an accepted job does not imply model success; a displayed historical row does not imply current traffic availability.",
        ],
        bullets=[
            "Keep build/runtime console errors visible during browser QA.",
            "Test the no-location path and failed-Overpass path.",
            "Test successful and failing health/API responses.",
            "Ensure status text remains truthful through polling timeouts.",
        ],
    ),
    page(
        "Deployment architecture",
        "The static frontend and backend container have separate deployment workflows and operational states.",
        paragraphs=[
            "The Pages workflow triggers on changes under `web/**` or its workflow file, packages the `web` directory, and deploys it to the GitHub Pages environment. The backend-container workflow validates Python, compiles modules, builds a container, and pushes to GHCR on eligible pushes when package permissions permit.",
            "The README identifies a Render API URL and GitHub Pages site. This report verifies the Pages workflow run supplied by the user; it does not independently verify the current Render service response. Backend hosting still requires a persistent platform configuration, environment secrets, a valid model runtime or explicit prototype mode, and production monitoring.",
        ],
        bullets=[
            "Frontend: static hosting; public files cannot contain secrets.",
            "Backend: container image and a separately configured host.",
            "Model runtime: must be available to the backend host, not the browser.",
        ],
    ),
    page(
        "GitHub Pages workflow evidence",
        "The supplied run confirms deployment of the raw-response cleanup revision.",
        paragraphs=[
            "GitHub Actions run 48224620911 is titled “Hide raw JSON responses in frontend,” uses workflow `.github/workflows/pages.yml`, and completed with conclusion `success`. It ran on `main` at commit `674452d075f533b4b176ef1d7673a4591fbb5c85` (short SHA 674452d). The run used attempt 2.",
            "The run had two jobs. `build` completed checkout, Pages configuration, and Pages artifact upload successfully. `deploy` completed the GitHub Pages deployment step successfully. The run started at 03:58:39 UTC and completed at 03:59:04 UTC on 09 December 2026, according to the run record.",
        ],
        table={
            "headers": ["Workflow evidence", "Value"],
            "rows": [
                ["Run", "48224620911; attempt 2"],
                ["Commit", "674452d075f533b4b176ef1d7673a4591fbb5c85"],
                ["Build job", "success"],
                ["Deploy job", "success"],
                ["Conclusion", "success"],
            ],
        },
        callout="This verifies the static site deployment workflow, not live API health or the existence of the model binary.",
    ),
    page(
        "Operational readiness and what was not checked",
        "Production readiness requires more evidence than a green frontend deployment.",
        paragraphs=[
            "The Pages run proves that the current `web` artifact was accepted and deployed. It does not prove that the configured Render URL is responsive, that CORS and key configuration are correct, that Overpass is reachable from each user's browser, or that a model job can complete. Those are independent runtime checks.",
            "The README says the backend is hosted on Render, but the report does not call the live URL. The report therefore records the deployment claim as repository documentation, not as a fresh service probe. This distinction prevents a dated report from implying continuous monitoring.",
        ],
        bullets=[
            "Perform health and authenticated test requests in an authorized environment.",
            "Confirm CORS origin, key rotation, queue behavior, and job retention.",
            "Verify prototype mode or authorized model runtime explicitly.",
            "Record uptime and failure metrics before describing production reliability.",
        ],
    ),
    page(
        "Limitations and interpretation rules",
        "The current data and software do not support claims of real-time prediction or model validation.",
        paragraphs=[
            "The principal limitations are old and sparse counts, exact-name-only matching, uncertain site geometry, no current observed speed/volume feed, no full Chandigarh demand grid, no verified time-aligned signal timing, and no calibration/holdout evaluation. The prototype summarizes observed historical rows but does not infer a live traffic state.",
            "A user-facing number can look authoritative even when its source is historical. Each output must retain year, source, unit, corridor, direction/period where available, and uncertainty. Any future prediction should have independent data, a disclosed training window, held-out validation, and error measures.",
        ],
        bullets=[
            "No current traffic values are measured by this repository.",
            "No model accuracy score is available.",
            "No statewide Punjab value is transferred to Chandigarh.",
            "No emissions or environmental impact claim is supported by prototype outputs.",
        ],
        callout="Avoid phrases such as live traffic, calibrated prediction, or validated impact until measured evidence supports them.",
    ),
    page(
        "Risk register and controls",
        "Risks are manageable if output labels, dependencies, and operational boundaries remain explicit.",
        table={
            "headers": ["Risk", "Impact", "Control / next action"],
            "rows": [
                ["Historical data read as current", "Misleading decisions", "Show year/source/unit and current_measurements=false."],
                ["OSM name false match", "Wrong corridor association", "Review aliases; add site coordinates and spatial QA."],
                ["Binary unavailable", "No genuine simulation", "State blocker; request authorized provider runtime."],
                ["In-memory job loss", "Lost job status/results", "Adopt durable queue/store before scaling."],
                ["API key exposure", "Unauthorized submissions", "Server secret, runtime prompt, rotation, rate limits."],
                ["External service outage", "No roads/weather context", "Graceful error, cache reviewed data, avoid false success."],
            ],
        },
        paragraphs=[
            "The most serious project risk is a semantic one: users may interpret historical summaries as live predictions. The UI caveat and report boundary reduce but do not eliminate that risk. A future design should display “historical source record” at the point where each value appears.",
        ],
    ),
    page(
        "Data collection and calibration plan",
        "A valid calibration program begins with repeated, traceable observations tied to stable road identifiers.",
        paragraphs=[
            "For a data-driven speed baseline, the repository roadmap specifies one observation row per road/time observation, including road ID, observed speed, observed volume, hour, and weekday; optional weather and signal context may be added when measured. Labels must come from field counts, an authorized traffic feed, or GPS observations, not invented data.",
            "Match each measurement to an OSM road ID, document equipment and sampling periods, retain missingness, and separate training from later holdout observations. Evaluate MAE/RMSE and prediction intervals by corridor/time slice. Do not mix the validation set into model fitting or tune against the evaluation period.",
        ],
        bullets=[
            "Start with a small set of stable count sites and repeated observations.",
            "Record units, direction, time zone, instrument, quality flags, and source permissions.",
            "Use a temporal holdout and compare with a simple baseline.",
            "Publish only metrics with sample counts and uncertainty.",
        ],
    ),
    page(
        "Prioritized implementation roadmap",
        "The next work should reduce data uncertainty before adding model complexity.",
        table={
            "headers": ["Priority", "Work item", "Exit evidence"],
            "rows": [
                ["1", "Authorized model/runtime decision", "Documented access and successful controlled test."],
                ["2", "Current observations", "Reviewed measurements mapped to stable road IDs."],
                ["3", "Historical site geospatial QA", "Coordinates, aliases, and match review."],
                ["4", "Durable API operations", "Persistent jobs, auth, logs, retention, health monitoring."],
                ["5", "Model validation", "Temporal holdout results with error metrics."],
                ["6", "UI decision support", "Clear provenance, status, uncertainty, and user feedback."],
            ],
        },
        paragraphs=[
            "In parallel, complete a manual review of the available historical report sources. If the Zirakpur table can be accessed and verified, transcribe it with study date, site, direction, vehicle classes, PCU conversion, and table/page reference. Include it only as a distinct source dataset after quality review.",
        ],
    ),
    page(
        "Conclusions and recommendations",
        "The project now has a more reliable and honest integration surface, while substantive model validation remains future work.",
        paragraphs=[
            "The frontend no longer depends solely on device location to acquire roads; empty submissions are blocked; historical Chandigarh data produces actual historical summary outputs; and raw API JSON is replaced with readable status and source tables. These changes improve usability and reproducibility without inventing traffic values.",
            "The work is best described as a deployed research prototype and integration shell. The successful Pages workflow demonstrates publication of the frontend revision. The missing provider runtime, incomplete demand inputs, and absence of current calibration data prevent claims of genuine current traffic prediction.",
        ],
        bullets=[
            "Maintain the distinction between historical priors, prototype summaries, and genuine model outputs.",
            "Prioritize authorized runtime access and measured local observations.",
            "Improve corridor/site matching with reviewed spatial evidence.",
            "Use independent temporal validation before publishing predictive claims.",
        ],
        callout="Recommendation: continue development, but keep the product language evidence-based until the runtime and validation gaps close.",
    ),
    page(
        "Appendix A: glossary",
        "Terms used in this report.",
        table={
            "headers": ["Term", "Meaning in this project"],
            "rows": [
                ["API", "Application programming interface; here, the FastAPI service."],
                ["CORS", "Browser cross-origin request policy configured by the service."],
                ["LOS", "Level of Service category included in 2018 source observations."],
                ["OSM", "OpenStreetMap road geometry and descriptive tags."],
                ["PCU", "Passenger car unit, a normalized traffic-volume measure."],
                ["V/C", "Volume-to-capacity ratio as recorded in source data."],
                ["Prior", "Historical observation passed/displayed as context, not current measurement."],
                ["Prototype", "Transparent non-CITYNEXUS summary script in this repository."],
                ["Holdout", "Observations reserved for evaluation, not training."],
            ],
        },
        paragraphs=[
            "“Current” refers to a contemporaneous measurement; “historical” refers to a source observation from its stated study year. “Prediction” is reserved for output from a model with a defined predictive target and validation evidence.",
        ],
    ),
    page(
        "Appendix B: repository map",
        "The following paths provide the primary evidence for the implementation described in this report.",
        table={
            "headers": ["Path", "Role"],
            "rows": [
                ["README.md", "Project status and deployment configuration."],
                ["web/app.js", "OSM acquisition, historical matching, API flow, result UI."],
                ["web/index.html / styles.css", "Frontend structure, copy, and presentation."],
                ["web/data/historical_traffic_priors.json", "Bundled 2011 and 2018 observations."],
                ["web/data/README.md", "Data provenance and interpretation limits."],
                ["mobility_model_api/api/app.py", "Health, authentication, validation, jobs, execution."],
                ["prototype_simulator.py", "Transparent historical/network summary path."],
                ["tests/", "Focused API and historical-summary tests."],
                [".github/workflows/pages.yml", "Static site build and deployment workflow."],
            ],
        },
    ),
    page(
        "Appendix C: API and data reference",
        "This page summarizes the principal contracts without reproducing provider documentation.",
        paragraphs=[
            "Simulation request: an outer object with `simulation_id` and `mobility_model_input`. The inner object requires `road_network`, `grid`, and `scenario`; scenario includes list-valued `day type` and `time slots`. The current browser adds `context` fields for local time, weather status, signal status, and historical traffic prior.",
            "Historical 2011 rows carry vehicle and PCU totals, peak PCU/h, and direction share. 2018 rows carry direction, period, PCU/h, lane count, design capacity, V/C, and LOS. The API key belongs in a server secret and is sent only at request time.",
        ],
        bullets=[
            "Health: `GET /health` (public).",
            "Submit: `POST /simulate` (API key; returns queued job).",
            "Status: `GET /simulate/{job_id}` (API key).",
            "Historical data file: `web/data/historical_traffic_priors.json`.",
        ],
    ),
    page(
        "Appendix D: reference sources and evidence",
        "Project documentation, data files, and deployment records used to prepare this report.",
        bullets=[
            "Repository: https://github.com/AthiestAtom/C.N.v15",
            "Pages workflow run: https://github.com/AthiestAtom/C.N.v15/actions/runs/48224620911",
            "Zirakpur 2031 Master Plan: https://www.gmada.in/documents/mp-doc-zirakpur-2031-report",
            "Punjab PWD census information: https://pwssb.punjab.gov.in/wp-content/uploads/2018/03/M4.pdf",
            "Project source archive: `CITYNEXUS_Chandigarh_Hybrid_v18.zip` (RITES 2011 and MetroCount/Radar-Gun 2018 calibration files).",
            "Local data/method references: `web/data/README.md`, `README_CHANDIGARH_DATA_READINESS.md`, and `TRAFFIC_ML_ROADMAP.md`.",
        ],
        paragraphs=[
            "The numeric table in the Zirakpur report was not verified or digitized for this project; Punjab PWD material is context rather than a machine-readable count feed. The “Traffic Summary 2024” result for Punjab, Pakistan was excluded. All traffic figures printed in this report are computed from the bundled Chandigarh JSON observations.",
        ],
    ),
    page(
        "Appendix E: reproducibility and final status",
        "The report source and PDF are generated from the same page definitions.",
        paragraphs=[
            "Run `python tools/build_project_report.py` from the repository root to regenerate the report source, print-ready HTML, and PDF. The generator uses only Python's standard library and the locally available Google Chrome binary. It verifies that the generated PDF contains exactly 40 page objects.",
            "The committed report should be read alongside the current code and its caveats. Data, deployment status, and provider access can change after the cut-off date. Update the report whenever material changes affect the model runtime, data lineage, validation evidence, or deployment behavior.",
        ],
        bullets=[
            "Report date: 09 December 2026.",
            f"Evidence revision: {REVISION}.",
            "Pages deployment evidence: run 48224620911, conclusion success.",
            "Model-validation status: not established.",
        ],
        callout="Final interpretation: working frontend + traceable historical summaries + integration API; no validated live Chandigarh traffic model yet.",
    ),
]


def merge_report_pages() -> None:
    merges = [
        ("Executive summary", "Project status at a glance"),
        ("Objectives and measurable outcomes", "Scope and exclusions"),
        ("Road acquisition and input preparation", "The empty-road defect and its resolution"),
        ("2018 directional peak dataset", "Comparability and unit discipline"),
        ("GitHub Pages workflow evidence", "Operational readiness and what was not checked"),
    ]
    for target_title, source_title in merges:
        target = next(item for item in PAGES if item["title"] == target_title)
        source = next(item for item in PAGES if item["title"] == source_title)
        target["paragraphs"].append(f"{source_title}: {source['lead']}")
        target["paragraphs"].extend(source["paragraphs"])
        target["bullets"].extend(source["bullets"])
        if source["table"]:
            if target["table"] is None:
                target["table"] = source["table"]
            else:
                target["table"]["rows"].extend(source["table"]["rows"])
        if source["chart"] and target["chart"] is None:
            target["chart"] = source["chart"]
        if source["callout"]:
            target["callout"] = " ".join(filter(None, [target["callout"], source["callout"]]))
        PAGES.remove(source)


merge_report_pages()


def inline_html(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def render_chart(chart: dict) -> str:
    maximum = max(item[1] for item in chart["items"]) or 1
    bars = []
    for label, value, note in chart["items"]:
        width = max(2, value / maximum * 100)
        bars.append(
            '<div class="bar-row"><div class="bar-label">'
            f"{html.escape(label)} <strong>{html.escape(note)}</strong></div>"
            f'<div class="bar-track"><span style="width:{width:.1f}%"></span></div></div>'
        )
    return f'<figure class="chart"><figcaption>{html.escape(chart["title"])}</figcaption>{"".join(bars)}</figure>'


def render_html_page(index: int, data: dict) -> str:
    parts = [
        '<section class="page" data-page="{}">'.format(index),
        '<header><span>CITYNEXUS / CHANDIGARH</span><span>{}</span></header>'.format(
            html.escape(data["part"])
        ),
        '<main class="content">',
        '<p class="eyebrow">PAGE {:02d} / 40</p>'.format(index),
        "<h1>{}</h1>".format(inline_html(data["title"])),
        '<p class="lead">{}</p>'.format(inline_html(data["lead"])),
    ]
    for paragraph in data["paragraphs"]:
        parts.append("<p>{}</p>".format(inline_html(paragraph)))
    if data["chart"]:
        parts.append(render_chart(data["chart"]))
    if data["table"]:
        table = data["table"]
        rows = ["<table><thead><tr>"]
        rows.extend("<th>{}</th>".format(inline_html(cell)) for cell in table["headers"])
        rows.append("</tr></thead><tbody>")
        for row in table["rows"]:
            rows.append("<tr>{}</tr>".format("".join("<td>{}</td>".format(inline_html(cell)) for cell in row)))
        rows.append("</tbody></table>")
        parts.append("".join(rows))
    if data["bullets"]:
        parts.append("<ul>{}</ul>".format("".join("<li>{}</li>".format(inline_html(item)) for item in data["bullets"])))
    if data["callout"]:
        parts.append('<aside class="callout">{}</aside>'.format(inline_html(data["callout"])))
    parts.extend(["</main>", '<footer><span>Project report | 09 Dec 2026 | 674452d</span><span>{:02d} / 40</span></footer>'.format(index), "</section>"])
    return "\n".join(parts)


def render_markdown_page(index: int, data: dict) -> str:
    lines = [f"# Page {index:02d} of 40 - {data['title']}", "", f"> {data['lead']}", ""]
    lines.extend(data["paragraphs"])
    if data["table"]:
        table = data["table"]
        lines.extend(["", "| " + " | ".join(table["headers"]) + " |", "| " + " | ".join("---" for _ in table["headers"]) + " |"])
        lines.extend("| " + " | ".join(row) + " |" for row in table["rows"])
    if data["chart"]:
        lines.extend(["", f"**{data['chart']['title']}**"])
        lines.extend(f"- {label}: {note}" for label, _, note in data["chart"]["items"])
    if data["bullets"]:
        lines.extend(["", *[f"- {item}" for item in data["bullets"]]])
    if data["callout"]:
        lines.extend(["", f"> **Project note:** {data['callout']}"])
    lines.extend(["", "<!-- page break -->", ""])
    return "\n".join(lines)


def build_documents() -> tuple[Path, Path, Path]:
    if len(PAGES) != 40:
        raise ValueError(f"Expected 40 report pages, found {len(PAGES)}.")
    DOCS.mkdir(parents=True, exist_ok=True)
    html_path = DOCS / "CITYNEXUS_Chandigarh_Project_Report_40p.html"
    markdown_path = DOCS / "CITYNEXUS_Chandigarh_Project_Report_40p.md"
    pdf_path = DOCS / "CITYNEXUS_Chandigarh_Project_Report_40p.pdf"
    styles = """
<style>
@page { size: Letter; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; color: #172436; font-family: Arial, Helvetica, sans-serif; }
body { background: #e8edf2; }
.page { position: relative; width: 8.5in; height: 11in; padding: .56in .72in .56in; margin: 18px auto;
  background: #fff; box-shadow: 0 4px 18px #18283a22; page-break-after: always; break-after: page; overflow: hidden; }
.page:last-child { page-break-after: auto; break-after: auto; }
header { height: .27in; display:flex; justify-content:space-between; color:#536579; font-size:8pt; letter-spacing:.12em;
  border-bottom:1px solid #dce5ec; padding-bottom:.1in; font-weight:700; }
.content { height:9.55in; overflow:hidden; padding-top:.13in; }
.eyebrow { color:#087e8b; text-transform:uppercase; font-weight:700; font-size:8pt; letter-spacing:.14em; margin:.05in 0 .11in; }
h1 { color:#10243a; font-size:24pt; line-height:1.12; margin:0 0 .16in; letter-spacing:-.02em; }
.lead { color:#087e8b; font-size:12pt; font-weight:600; line-height:1.32; border-left:3px solid #20a4a8; padding-left:.13in; margin:0 0 .18in; }
p { font-size:10.1pt; line-height:1.38; margin:0 0 .13in; }
ul { margin:.04in 0 .16in; padding-left:.22in; }
li { font-size:9.8pt; line-height:1.32; margin:0 0 .06in; padding-left:.02in; }
code { font-family:Consolas, "Courier New", monospace; font-size:9pt; color:#155f68; background:#eef5f7; padding:0 2px; }
.callout { background:#e9f5f4; border-left:3px solid #087e8b; padding:.12in .15in; margin:.13in 0 0; font-size:9.6pt; line-height:1.35; color:#194653; }
table { width:100%; border-collapse:collapse; margin:.08in 0 .15in; font-size:8.6pt; line-height:1.22; }
th { text-align:left; color:#fff; background:#173b55; font-size:8.2pt; }
th, td { padding:.065in .075in; border:1px solid #d9e2e8; vertical-align:top; }
tr:nth-child(even) td { background:#f4f7f9; }
.chart { border:1px solid #dce5ec; border-radius:5px; padding:.12in .15in; margin:.08in 0 .16in; }
.chart figcaption { font-size:9pt; font-weight:700; margin-bottom:.1in; color:#173b55; }
.bar-row { margin:.06in 0; }
.bar-label { display:flex; justify-content:space-between; font-size:8.4pt; margin-bottom:3px; }
.bar-label strong { color:#087e8b; }
.bar-track { height:8px; background:#e8eef2; border-radius:5px; overflow:hidden; }
.bar-track span { display:block; height:100%; background:#20a4a8; border-radius:5px; }
footer { position:absolute; bottom:.28in; left:.72in; right:.72in; padding-top:.08in; border-top:1px solid #dce5ec;
  display:flex; justify-content:space-between; color:#728295; font-size:7.5pt; letter-spacing:.04em; }
.page[data-page="1"] { color:#fff; background:linear-gradient(145deg,#10243a 0%,#174b60 66%,#087e8b 100%); }
.page[data-page="1"] header { color:#c8e8e9; border-color:#ffffff44; }
.page[data-page="1"] .content { display:flex; flex-direction:column; justify-content:center; height:9.4in; padding:0 .25in; }
.page[data-page="1"] .eyebrow { color:#8ee0da; }
.page[data-page="1"] h1 { color:#fff; font-size:42pt; max-width:6in; }
.page[data-page="1"] .lead { color:#bfe7e7; border-color:#8ee0da; font-size:17pt; max-width:6.2in; }
.page[data-page="1"] p, .page[data-page="1"] li { color:#edf7f8; font-size:11pt; }
.page[data-page="1"] .callout { background:#ffffff18; border-color:#8ee0da; color:#fff; font-size:10pt; }
.page[data-page="1"] footer { color:#d5eeee; border-color:#ffffff44; }
@media print { body { background:#fff; } .page { margin:0; box-shadow:none; } }
@media screen { .page { margin-bottom:18px; } }
</style>
"""
    page_html = "\n".join(render_html_page(i, item) for i, item in enumerate(PAGES, start=1))
    document = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{TITLE} - 40-page project report</title>{styles}</head><body>"
        f"{page_html}"
        "<script>window.addEventListener('load',()=>{const bad=[...document.querySelectorAll('.page')].filter(p=>{"
        "const c=p.querySelector('.content');return c.scrollHeight>c.clientHeight+2;});"
        "document.documentElement.dataset.reportOverflow=bad.map(p=>p.dataset.page).join(',');});</script>"
        "</body></html>"
    )
    html_path.write_text(document, encoding="utf-8")
    markdown = (
        f"# {TITLE} - Project Report\n\n"
        f"**40-page report | {REPORT_DATE} | Revision `{REVISION}`**\n\n"
        "> Research integration prototype. The repository does not contain the proprietary CITYNEXUS model binary; "
        "no current calibrated traffic prediction is claimed.\n\n"
        + "\n".join(render_markdown_page(i, item) for i, item in enumerate(PAGES, start=1))
    )
    markdown_path.write_text(markdown, encoding="utf-8")
    return html_path, markdown_path, pdf_path


def build_pdf(html_path: Path, pdf_path: Path) -> None:
    chrome = shutil.which("google-chrome")
    if not chrome:
        raise RuntimeError("Google Chrome is required to print the report PDF.")
    subprocess.run(
        [
            chrome,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=120,
    )
    contents = pdf_path.read_bytes()
    page_count = len(re.findall(rb"/Type\s*/Page\b", contents))
    if page_count != 40:
        raise RuntimeError(f"Expected a 40-page PDF, generated {page_count} pages.")


def main() -> None:
    html_path, markdown_path, pdf_path = build_documents()
    build_pdf(html_path, pdf_path)
    print(f"Generated exactly 40 pages: {pdf_path}")
    print(f"Editable sources: {markdown_path} and {html_path}")


if __name__ == "__main__":
    main()
