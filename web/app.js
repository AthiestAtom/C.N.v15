const configuredBaseUrl = (window.CITYNEXUS_CONFIG?.apiBaseUrl || "").trim();
const apiBaseLabel = document.getElementById("api-base");
const resultNode = document.getElementById("health-result");
const healthButton = document.getElementById("health-check");
const simulationButton = document.getElementById("simulate");
const simulationNode = document.getElementById("request-status");
const resultsDashboard = document.getElementById("results-dashboard");
const resultStatus = document.getElementById("result-status");
const kpiCards = document.getElementById("kpi-cards");
const resultNote = document.getElementById("result-note");
const inputPreset = document.getElementById("input-preset");
const locateButton = document.getElementById("locate-device");
const locationNode = document.getElementById("location-result");
const mapLiveStatus = document.getElementById("map-live-status");
const weatherStatus = document.getElementById("weather-status");
const DEFAULT_TRAFFIC_CENTER = [30.7333, 76.7794];
const historicalPriorPanel = document.getElementById("historical-prior-panel");
const historicalPriorStatus = document.getElementById("historical-prior-status");
const historicalPriorCards = document.getElementById("historical-prior-cards");
const historicalPriorObservations = document.getElementById("historical-prior-observations");
const historicalReferenceElements = {
  panel: document.getElementById("historical-reference-panel"),
  status: document.getElementById("historical-reference-status"),
  cards: document.getElementById("historical-reference-cards"),
  observations: document.getElementById("historical-reference-observations"),
};
const matchedPriorElements = {
  panel: historicalPriorPanel,
  status: historicalPriorStatus,
  cards: historicalPriorCards,
  observations: historicalPriorObservations,
};
const ROAD_CACHE_KEY = "citynexus-central-chandigarh-roads-v1";
const ROAD_CACHE_MAX_AGE_MS = 30 * 24 * 60 * 60 * 1000;
const OVERPASS_ENDPOINTS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
];
let activeHistoricalTrafficPrior = null;
const historicalTrafficDataPromise = fetch("./data/historical_traffic_priors.json", { cache: "no-store" })
  .then(async (response) => {
    if (!response.ok) throw new Error(`Historical traffic dataset returned ${response.status}`);
    return response.json();
  })
  .catch((error) => {
    console.error("Historical traffic dataset unavailable.", error);
    return null;
  });
historicalTrafficDataPromise.then((data) => {
  if (!data?.datasets) {
    if (historicalReferenceElements.status) {
      historicalReferenceElements.status.textContent = "Historical traffic data could not be loaded.";
    }
    return;
  }
  renderHistoricalTrafficPrior(buildHistoricalTrafficReference(data), historicalReferenceElements);
});
let mapInstance;
let roadLayer;
let allRoads = {};
let currentLocation = null;
let currentWeather = null;
let lastRoadQuery = null;
let roadLoadPromise = null;

function distanceKm(a, b) {
  const rad = Math.PI / 180;
  const dLat = (b[0] - a[0]) * rad;
  const dLon = (b[1] - a[1]) * rad;
  const x = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(x), Math.sqrt(1 - x));
}

function drawRoadNetwork(roads, centre = null) {
  if (!roads || typeof roads !== "object") return;
  allRoads = roads;
  if (!mapInstance) return;
  if (roadLayer) roadLayer.clearLayers();
  roadLayer = L.layerGroup().addTo(mapInstance);
  for (const road of Object.values(roads)) {
    const geometry = road?.geometry;
    if (!Array.isArray(geometry) || geometry.length < 2) continue;
    if (centre) {
      const midpoint = geometry[Math.floor(geometry.length / 2)];
      if (distanceKm(centre, midpoint) > 5) continue;
    }
    const speed = Number.parseFloat(String(road.maxspeed || road.speed_limit || ""));
    const color = road.closed ? "#dc2626" : Number.isFinite(speed) && speed >= 50 ? "#16a34a" : Number.isFinite(speed) && speed >= 30 ? "#f59e0b" : "#2563eb";
    L.polyline(geometry, { color, weight: 3, opacity: 0.8 })
      .bindTooltip(road.name || road.highway || "OSM road")
      .addTo(roadLayer);
  }
}

function nearbyRoadCount(roads, centre) {
  if (!centre) return 0;
  return Object.values(roads).filter((road) => {
    const geometry = road?.geometry;
    return Array.isArray(geometry) && geometry.length > 1 && distanceKm(centre, geometry[Math.floor(geometry.length / 2)]) <= 5;
  }).length;
}

function roadsWithinRadius(roads, centre, radiusKm = 5) {
  if (!centre) return roads;
  return Object.fromEntries(Object.entries(roads).filter(([, road]) => {
    const geometry = road?.geometry;
    return Array.isArray(geometry) && geometry.length > 1 && distanceKm(centre, geometry[Math.floor(geometry.length / 2)]) <= radiusKm;
  }));
}

function normalizeRoadName(name) {
  return String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
}

function buildHistoricalTrafficPrior(roads, sourceData) {
  const roadNames = new Set(Object.values(roads).map((road) => normalizeRoadName(road?.name)).filter(Boolean));
  const matchedDatasets = sourceData.datasets.map((dataset) => ({
    id: dataset.id,
    study_year: dataset.study_year,
    source: dataset.source,
    observations: dataset.observations.filter((observation) => roadNames.has(normalizeRoadName(observation.road))),
  })).filter((dataset) => dataset.observations.length);
  const speedReference = {
    ...sourceData.speed_reference,
    observations: (sourceData.speed_reference?.observations || []).filter((observation) =>
      roadNames.has(normalizeRoadName(observation.road))),
  };
  const matchedCorridors = [...new Set([
    ...matchedDatasets.flatMap((dataset) => dataset.observations.map((observation) => observation.road)),
    ...speedReference.observations.map((observation) => observation.road),
  ])].sort();
  const matchedRoadNames = new Set(matchedCorridors.map(normalizeRoadName));
  const matchedRoadFeatureCount = Object.values(roads).filter((road) => matchedRoadNames.has(normalizeRoadName(road?.name))).length;
  const observationCount = matchedDatasets.reduce((total, dataset) => total + dataset.observations.length, 0);
  return {
    status: observationCount ? "historical-observations-matched" : "no-exact-corridor-match",
    matched_corridors: matchedCorridors,
    matched_road_feature_count: matchedRoadFeatureCount,
    observation_count: observationCount,
    current_measurements: false,
    datasets: matchedDatasets,
    speed_reference: speedReference,
    air_quality_reference: sourceData.air_quality_reference,
  };
}

function buildHistoricalTrafficReference(sourceData) {
  const datasets = sourceData.datasets || [];
  const observationCount = datasets.reduce((total, dataset) => total + dataset.observations.length, 0);
  return {
    status: "historical-reference-summary",
    matched_corridors: [],
    matched_road_feature_count: 0,
    observation_count: observationCount,
    current_measurements: false,
    datasets,
    speed_reference: sourceData.speed_reference,
    air_quality_reference: sourceData.air_quality_reference,
  };
}

function meanOf(rows, key) {
  const values = rows.map((row) => Number(row[key])).filter(Number.isFinite);
  return values.length ? values.reduce((total, value) => total + value, 0) / values.length : null;
}

function renderHistoricalTrafficPrior(prior, elements = matchedPriorElements) {
  if (!elements.panel || !prior) return;
  elements.panel.hidden = false;
  const observations = prior.datasets.flatMap((dataset) => dataset.observations);
  const rows2011 = prior.datasets.find((dataset) => dataset.study_year === 2011)?.observations || [];
  const rows2018 = prior.datasets.find((dataset) => dataset.study_year === 2018)?.observations || [];
  const speedRows = prior.speed_reference?.observations || [];
  const airQualityRows = prior.air_quality_reference?.observations || [];
  const isDatasetReference = prior.status === "historical-reference-summary";
  const cards = [
    [isDatasetReference ? "2011/2018 traffic-count observations" : "Matched corridors", isDatasetReference ? prior.observation_count : prior.matched_corridors.length],
    [isDatasetReference ? "Study years" : "Matched OSM road features", isDatasetReference ? prior.datasets.map((dataset) => dataset.study_year).join(", ") : prior.matched_road_feature_count],
    ["2011 observations", rows2011.length],
    ["2011 mean morning peak (PCU/h)", meanOf(rows2011, "morning_peak_pcu_h")?.toFixed(0) ?? "—"],
    ["2011 mean evening peak (PCU/h)", meanOf(rows2011, "evening_peak_pcu_h")?.toFixed(0) ?? "—"],
    ["2018 directional records", rows2018.length],
    ["2018 mean volume (PCU/h)", meanOf(rows2018, "pcu_per_hour")?.toFixed(0) ?? "—"],
    ["2018 mean V/C ratio", meanOf(rows2018, "vc_ratio")?.toFixed(2) ?? "—"],
    ["2018 mean 85th-percentile speed (km/h)", meanOf(speedRows, "average_85th_percentile_speed_kmh")?.toFixed(1) ?? "—"],
    ["2017 mean annual NO₂ (µg/m³)", meanOf(airQualityRows, "no2_annual_avg_ug_m3")?.toFixed(1) ?? "—"],
  ];
  elements.cards.replaceChildren(...cards.map(([label, value]) => {
    const card = document.createElement("article");
    card.className = "kpi-card";
    const labelNode = document.createElement("span");
    labelNode.textContent = label;
    const valueNode = document.createElement("strong");
    valueNode.textContent = String(value);
    card.append(labelNode, valueNode);
    return card;
  }));
  elements.status.textContent = isDatasetReference
    ? `Dataset-wide historical outputs: ${observations.length} traffic-count observations, ${speedRows.length} corridor-speed references, and ${airQualityRows.length} CPCB air-quality stations. They load without road matching and are not current measurements.`
    : observations.length
      ? `Using ${observations.length} historical traffic-count observations${speedRows.length ? ` and ${speedRows.length} matched speed reference${speedRows.length === 1 ? "" : "s"}` : ""} from ${prior.matched_corridors.join(", ")}. These are historical priors, not current readings.`
      : speedRows.length
        ? `No traffic-count records matched, but ${speedRows.length} historical speed references matched ${prior.matched_corridors.join(", ")}. These are not current readings.`
        : "No exact OSM corridor names matched the historical datasets; no historical traffic values were applied.";
  const table = document.createElement("table");
  table.className = "prior-observations-table";
  const headings = ["Year", "Dataset", "Corridor / station", "Site / direction / period", "Measurement", "V/C", "LOS / notes"];
  const header = document.createElement("tr");
  for (const heading of headings) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = heading;
    header.append(cell);
  }
  const tableHead = document.createElement("thead");
  tableHead.append(header);
  const tableBody = document.createElement("tbody");
  for (const dataset of prior.datasets) {
    for (const observation of dataset.observations) {
      const values = dataset.study_year === 2011
        ? [
            dataset.study_year,
            "Traffic count",
            observation.road,
            observation.location,
            `${observation.morning_peak_pcu_h} / ${observation.evening_peak_pcu_h} PCU/h`,
            "—",
            `16h total: ${observation.pcu_16h} PCU; ${observation.peak_direction_pct}% peak-direction share`,
          ]
        : [
            dataset.study_year,
            "Directional traffic count",
            observation.road,
            `${observation.direction}; ${observation.period}`,
            `${observation.pcu_per_hour} PCU/h`,
            observation.vc_ratio,
            `${observation.los}; capacity ${observation.design_capacity_pcu_per_hour} PCU/h`,
          ];
      const row = document.createElement("tr");
      for (const value of values) {
        const cell = document.createElement("td");
        cell.textContent = String(value ?? "—");
        row.append(cell);
      }
      tableBody.append(row);
    }
  }
  for (const observation of speedRows) {
    const row = document.createElement("tr");
    const values = [
      prior.speed_reference.study_year,
      "Speed reference",
      observation.road,
      prior.speed_reference.metric || "Average 85th-percentile speed",
      `${observation.average_85th_percentile_speed_kmh} km/h`,
      "—",
      "—",
    ];
    for (const value of values) {
      const cell = document.createElement("td");
      cell.textContent = String(value ?? "—");
      row.append(cell);
    }
    tableBody.append(row);
  }
  for (const observation of airQualityRows) {
    const row = document.createElement("tr");
    const values = [
      prior.air_quality_reference.study_year,
      "CPCB air quality",
      "CPCB monitoring station",
      observation.station,
      `${observation.no2_annual_avg_ug_m3} µg/m³ annual NO₂ average`,
      "—",
      `${observation.monitoring_days} days; range ${observation.no2_min_ug_m3}–${observation.no2_max_ug_m3} µg/m³`,
    ];
    for (const value of values) {
      const cell = document.createElement("td");
      cell.textContent = String(value ?? "—");
      row.append(cell);
    }
    tableBody.append(row);
  }
  table.append(tableHead, tableBody);
  elements.observations.replaceChildren(table);
}

function hasUsableRoadGeometry(roads) {
  return Boolean(roads && typeof roads === "object" && !Array.isArray(roads)
    && Object.values(roads).some((road) => Array.isArray(road?.geometry) && road.geometry.length > 1));
}

function readCachedRoads(point) {
  if (distanceKm(point, DEFAULT_TRAFFIC_CENTER) > 0.1) return null;
  try {
    const cached = JSON.parse(window.localStorage.getItem(ROAD_CACHE_KEY) || "null");
    if (!cached || !Number.isFinite(cached.saved_at) || cached.saved_at > Date.now()
      || Date.now() - cached.saved_at > ROAD_CACHE_MAX_AGE_MS || !hasUsableRoadGeometry(cached.roads)) {
      return null;
    }
    return cached;
  } catch (error) {
    console.warn("Saved OSM road snapshot could not be read.", error);
    return null;
  }
}

function saveCachedRoads(point, roads) {
  if (distanceKm(point, DEFAULT_TRAFFIC_CENTER) > 0.1) return;
  try {
    window.localStorage.setItem(ROAD_CACHE_KEY, JSON.stringify({ saved_at: Date.now(), roads }));
  } catch (error) {
    console.warn("OSM road snapshot could not be saved for offline use.", error);
  }
}

function displayRoadNetwork(roads, point, message) {
  allRoads = roads;
  const roadInput = document.getElementById("road-network");
  if (roadInput) roadInput.value = JSON.stringify(roads);
  drawRoadNetwork(roads, point);
  if (mapLiveStatus) mapLiveStatus.textContent = message;
}

function parseOverpassRoads(data) {
  return Object.fromEntries((data.elements || [])
    .filter((way) => Array.isArray(way.geometry) && way.geometry.length > 1)
    .map((way) => [
      `osm_way_${way.id}`,
      {
        osm_id: way.id,
        name: way.tags?.name || null,
        highway: way.tags?.highway || null,
        maxspeed: way.tags?.maxspeed || null,
        traffic_signal: way.tags?.highway === "traffic_signals",
        geometry: way.geometry.map((node) => [node.lat, node.lon]),
      },
    ]));
}

async function loadNearbyOsmRoads(point, forceRefresh = false) {
  if (!forceRefresh && lastRoadQuery && distanceKm(lastRoadQuery, point) < 0.5 && hasUsableRoadGeometry(allRoads)) return allRoads;
  if (roadLoadPromise) {
    const pendingPoint = lastRoadQuery;
    await roadLoadPromise;
    if (!forceRefresh && pendingPoint && distanceKm(pendingPoint, point) < 0.5 && hasUsableRoadGeometry(allRoads)) return allRoads;
    return loadNearbyOsmRoads(point, forceRefresh);
  }
  if (!forceRefresh) {
    const cached = readCachedRoads(point);
    if (cached) {
      const savedDate = new Date(cached.saved_at).toLocaleDateString();
      displayRoadNetwork(
        cached.roads,
        point,
        `Using a saved OSM road snapshot from ${savedDate}. This is road geography, not live traffic; retry to refresh it.`,
      );
      lastRoadQuery = point;
      return cached.roads;
    }
  }
  lastRoadQuery = point;
  const dLat = 5 / 111;
  const dLon = 5 / (111 * Math.cos(point[0] * Math.PI / 180));
  const bbox = `${point[0] - dLat},${point[1] - dLon},${point[0] + dLat},${point[1] + dLon}`;
  const query = `[out:json][timeout:15];way["highway"](${bbox});out geom;`;
  roadLoadPromise = (async () => {
    const errors = [];
    const controllers = [];
    try {
      const attempts = OVERPASS_ENDPOINTS.map(async (endpoint) => {
        const controller = new AbortController();
        controllers.push(controller);
        const timeout = setTimeout(() => controller.abort(), 7000);
        try {
          const response = await fetch(`${endpoint}?data=${encodeURIComponent(query)}`, {
            headers: { Accept: "application/json" },
            signal: controller.signal,
          });
          if (!response.ok) throw new Error(`service returned HTTP ${response.status}`);
          const roads = parseOverpassRoads(await response.json());
          if (!hasUsableRoadGeometry(roads)) throw new Error("no usable road features were returned");
          return roads;
        } catch (error) {
          throw new Error(`${new URL(endpoint).hostname}: ${String(error)}`);
        } finally {
          clearTimeout(timeout);
        }
      });
      let roads;
      try {
        roads = await Promise.any(attempts);
      } catch (error) {
        errors.push(...(error.errors || [error]).map((failure) => failure.message || String(failure)));
      }
      if (roads) {
        for (const controller of controllers) controller.abort();
        displayRoadNetwork(
          roads,
          point,
          `Mapped ${Object.keys(roads).length} OSM road features around ${currentLocation ? "your location" : "central Chandigarh"}. This is road geography, not live traffic.`,
        );
        saveCachedRoads(point, roads);
        return roads;
      }
      const cached = readCachedRoads(point);
      if (cached) {
        const savedDate = new Date(cached.saved_at).toLocaleDateString();
        displayRoadNetwork(
          cached.roads,
          point,
          `OSM services unavailable. Using the saved road snapshot from ${savedDate}; this is not live traffic.`,
        );
        return cached.roads;
      }
      lastRoadQuery = null;
      const detail = errors.join("; ");
      displayRoadNetwork(
        {},
        point,
        `OSM could not provide road geometry (${detail}). Historical traffic, speed, and air-quality outputs are already available below. Retry the automatic road download to enable simulation.`,
      );
      return {};
    } finally {
      roadLoadPromise = null;
    }
  })();
  return roadLoadPromise;
}

const retryRoadButton = document.getElementById("retry-road-acquisition");
if (retryRoadButton) {
  retryRoadButton.addEventListener("click", async () => {
    retryRoadButton.disabled = true;
    const point = currentLocation ? [currentLocation.latitude, currentLocation.longitude] : DEFAULT_TRAFFIC_CENTER;
    try {
      await loadNearbyOsmRoads(point, true);
    } finally {
      retryRoadButton.disabled = false;
    }
  });
}

async function loadWeather(point) {
  const url = `https://api.open-meteo.com/v1/forecast?latitude=${encodeURIComponent(point[0])}&longitude=${encodeURIComponent(point[1])}&current=temperature_2m,precipitation,weather_code&timezone=auto`;
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) throw new Error(`Weather service returned ${response.status}`);
  const data = await response.json();
  currentWeather = {
    source: "Open-Meteo",
    temperature_c: data.current?.temperature_2m ?? null,
    precipitation_mm: data.current?.precipitation ?? null,
    weather_code: data.current?.weather_code ?? null,
    observed_at: data.current?.time ?? null,
  };
  return currentWeather;
}

function renderResultDashboard(job) {
  if (!resultsDashboard || !job?.result) return;
  const result = job.result;
  resultsDashboard.hidden = false;
  renderHistoricalTrafficPrior(activeHistoricalTrafficPrior || result.context?.historical_traffic_prior);
  const isPrototype = result.model === "citynexus-chandigarh-transparent-prototype"
    || Object.hasOwn(result, "road_count");
  resultStatus.textContent = `Job ${job.status} · ${result.model || "model output"}`;
  let cards;
  if (isPrototype) {
    cards = [
      ["Roads", result.road_count ?? "—"],
      ["Geometry segments", result.geometry_segment_count ?? "—"],
      ["Closed roads", result.closed_road_count ?? "—"],
      ["Mean tagged speed", result.tagged_speed_mean == null ? "—" : `${Number(result.tagged_speed_mean).toFixed(1)}`],
      ["Closure fraction", result.metrics?.closure_fraction == null ? "—" : `${(Number(result.metrics.closure_fraction) * 100).toFixed(1)}%`],
      ["Weather", result.context?.weather?.temperature_c == null ? "Unavailable" : `${result.context.weather.temperature_c} °C`],
      ["Mapped signals", result.signal_features?.mapped_signal_count ?? "—"],
    ];
    if (resultNote) resultNote.textContent = "Prototype summary only; not calibrated or validated traffic output.";
  } else {
    cards = [
      ["Result rows", result.rows],
      ["Mean occupancy", result.occupancy == null ? null : `${(Number(result.occupancy) * 100).toFixed(1)}%`],
      ["Mean speed", result.speed == null ? null : `${Number(result.speed).toFixed(1)} km/h`],
      ["NO2 aggregate", result.no2],
      ["CO2 aggregate", result.co2],
    ].filter(([, value]) => value != null)
      .map(([label, value]) => [label, typeof value === "number" ? new Intl.NumberFormat().format(value) : value]);
    if (!cards.length) cards = [["Result data", "Available"]];
    if (resultNote) resultNote.textContent = "Model result-file summaries. NO2 and CO2 values are aggregated by the API; units follow the source result schema.";
  }
  kpiCards.replaceChildren(...cards.map(([label, value]) => {
    const card = document.createElement("article");
    card.className = "kpi-card";
    const labelNode = document.createElement("span");
    labelNode.textContent = label;
    const valueNode = document.createElement("strong");
    valueNode.textContent = String(value ?? "—");
    card.append(labelNode, valueNode);
    return card;
  }));
  if (resultNote) resultNote.hidden = false;
}

if (window.L && document.getElementById("chandigarh-map")) {
  const map = L.map("chandigarh-map").setView(DEFAULT_TRAFFIC_CENTER, 12);
  mapInstance = map;
  let userMarker;
  let userRadius;
  let locationWatch;
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  L.marker(DEFAULT_TRAFFIC_CENTER).addTo(map).bindPopup("Chandigarh").openPopup();
  try { drawRoadNetwork(JSON.parse(document.getElementById("road-network")?.value || "{}")); } catch {}
  if (locateButton) {
    locateButton.addEventListener("click", () => {
      if (!navigator.geolocation) {
        locationNode.textContent = "Device location is not supported by this browser.";
        return;
      }
      locateButton.disabled = true;
      locationNode.textContent = "Requesting permission…";
      const updateLocation = (position) => {
          const { latitude, longitude, accuracy } = position.coords;
          const point = [latitude, longitude];
          currentLocation = { latitude, longitude, accuracy };
          map.setView(point, 13);
          if (userMarker) userMarker.setLatLng(point);
          else userMarker = L.marker(point).addTo(map).bindPopup("You are here");
          if (userRadius) userRadius.setLatLng(point);
          else userRadius = L.circle(point, { radius: 5000, color: "#2563eb", fillOpacity: 0.08 }).addTo(map);
          drawRoadNetwork(allRoads, point);
          loadNearbyOsmRoads(point);
          loadWeather(point).catch((error) => {
            currentWeather = { status: "unavailable", reason: String(error) };
            if (weatherStatus) weatherStatus.textContent = "Weather: unavailable for this location.";
          });
          const nearby = nearbyRoadCount(allRoads, point);
          if (mapLiveStatus) mapLiveStatus.textContent = `Live map tracking: ${nearby} mapped roads within 5 km of your device. This is static OSM geography, not live congestion.`;
          locationNode.textContent = `5 km map area centred on you (accuracy: ${Math.round(accuracy)} m).`;
          locateButton.disabled = false;
      };
      const locationError = (error) => {
          locationNode.textContent = `Location unavailable: ${error.message}`;
          locateButton.disabled = false;
      };
      if (locationWatch) navigator.geolocation.clearWatch(locationWatch);
      locationWatch = navigator.geolocation.watchPosition(updateLocation, locationError, { enableHighAccuracy: true, timeout: 10000, maximumAge: 30000 });
    });
  }
}

if (mapLiveStatus) mapLiveStatus.textContent = "Loading OSM roads within 5 km of central Chandigarh…";
loadNearbyOsmRoads(DEFAULT_TRAFFIC_CENTER);

apiBaseLabel.textContent = configuredBaseUrl
  ? `Backend API base URL: ${configuredBaseUrl}`
  : "Backend API base URL is not configured. Set web/config.js before production use.";

healthButton.addEventListener("click", async () => {
  if (!configuredBaseUrl) {
    resultNode.textContent = "No API base URL configured.";
    return;
  }

  const apiUrl = `${configuredBaseUrl.replace(/\/$/, "")}/health`;

  resultNode.textContent =
    `Checking backend health...\n${apiUrl}`;

  healthButton.disabled = true;

  try {
    const response = await fetch(apiUrl, {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
      cache: "no-store",
    });

    const body = await response.text();
    let data = null;
    try { data = JSON.parse(body); } catch {}

    if (!response.ok) {
      const detail = typeof data?.detail === "string" ? `: ${data.detail}` : "";
      resultNode.textContent = `Backend check failed (HTTP ${response.status})${detail}`;
      return;
    }

    if (data && typeof data === "object") {
      const details = [];
      if (data.status) details.push(`Status: ${data.status}`);
      if (typeof data.model_binary_available === "boolean") {
        details.push(`Model runtime: ${data.model_binary_available ? "available" : "unavailable"}`);
      }
      if (data.prototype_model_enabled) details.push("Prototype model enabled");
      resultNode.textContent = details.join(" · ") || "Backend responded successfully.";
    } else {
      resultNode.textContent = "Backend responded successfully.";
    }
  } catch (error) {
    resultNode.textContent =
      "Health check failed. The browser could not complete the request.\n" +
      "This can indicate CORS, network/DNS failure, or an unavailable backend.\n\n" +
      String(error);
  } finally {
    healthButton.disabled = false;
  }
});

simulationButton.addEventListener("click", async () => {
  const apiKey = document.getElementById("api-key").value.trim();
  if (!configuredBaseUrl || !apiKey) {
    simulationNode.textContent = !configuredBaseUrl ? "No API base URL configured." : "Enter the API key to continue.";
    return;
  }
  simulationNode.textContent = "Preparing simulation inputs…";
  if (resultsDashboard) resultsDashboard.hidden = false;
  if (resultStatus) resultStatus.textContent = "Preparing road network…";
  const userId = `device-${crypto.randomUUID().slice(0, 8)}`;
  const predictionId = `auto-${Date.now()}`;
  let roadNetwork;
  let gridData;
  if (currentLocation) {
    await loadNearbyOsmRoads([currentLocation.latitude, currentLocation.longitude]);
  }
  try {
    const roadInput = document.getElementById("road-network");
    let loadedRoads = Object.keys(allRoads).length ? allRoads : JSON.parse(roadInput.value || "{}");
    if (!Object.keys(loadedRoads).length) {
      await loadNearbyOsmRoads(currentLocation ? [currentLocation.latitude, currentLocation.longitude] : DEFAULT_TRAFFIC_CENTER);
      loadedRoads = Object.keys(allRoads).length ? allRoads : JSON.parse(roadInput.value || "{}");
    }
    roadNetwork = roadsWithinRadius(loadedRoads, currentLocation ? [currentLocation.latitude, currentLocation.longitude] : null);
    if (!Object.keys(roadNetwork).length) {
      throw new Error("The automatic OSM road download returned no usable geometry. Historical traffic, speed, and air-quality outputs are available below; retry the road download to enable simulation.");
    }
    gridData = currentLocation
      ? { source: "device-location", centre: [currentLocation.latitude, currentLocation.longitude], radius_km: 5 }
      : {};
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error);
    simulationNode.textContent = `Unable to prepare simulation inputs: ${detail}`;
    if (resultStatus) resultStatus.textContent = "No simulation was submitted. Historical reference outputs remain available above.";
    return;
  }
  const historicalTrafficData = await historicalTrafficDataPromise;
  if (!historicalTrafficData?.datasets) {
    simulationNode.textContent = "Historical traffic priors could not be loaded; simulation was not submitted.";
    if (resultStatus) resultStatus.textContent = "No simulation was submitted because the historical data file is unavailable.";
    return;
  }
  activeHistoricalTrafficPrior = buildHistoricalTrafficPrior(roadNetwork, historicalTrafficData);
  renderHistoricalTrafficPrior(activeHistoricalTrafficPrior);
  simulationButton.disabled = true;
  try {
    const now = new Date();
    const dayType = [0, 6].includes(now.getDay()) ? "weekend" : "weekday";
    const hour = now.getHours();
    const response = await fetch(`${configuredBaseUrl.replace(/\/$/, "")}/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-API-Key": apiKey },
      body: JSON.stringify({
        simulation_id: { user_id: userId, prediction_id: predictionId },
        mobility_model_input: {
          road_network: roadNetwork,
          grid: gridData,
          scenario: { "day type": [dayType], "time slots": [hour] },
          context: {
            local_time: now.toISOString(),
            hour,
            weekday: now.getDay(),
            weather: currentWeather || { status: "not_loaded" },
            signal_timing: { status: "not_available" },
            historical_traffic_prior: activeHistoricalTrafficPrior,
            historical_traffic_reference: buildHistoricalTrafficReference(historicalTrafficData),
            historical_speed_reference: historicalTrafficData.speed_reference,
            matched_historical_speed_reference: activeHistoricalTrafficPrior.speed_reference,
            historical_air_quality_reference: activeHistoricalTrafficPrior.air_quality_reference,
          },
          device_location: currentLocation,
        },
      }),
    });
    const body = await response.text();
    let submitted = null;
    try { submitted = JSON.parse(body); } catch {}
    if (!response.ok) {
      const detail = typeof submitted?.detail === "string" ? `: ${submitted.detail}` : "";
      simulationNode.textContent = `Simulation request failed (HTTP ${response.status})${detail}`;
      if (resultStatus) resultStatus.textContent = "The API rejected the simulation request; no result was produced.";
      return;
    }
    if (!submitted?.job_id) {
      simulationNode.textContent = "Simulation request was accepted without a job ID; no status can be polled.";
      if (resultStatus) resultStatus.textContent = "The API did not return a job identifier; no result can be displayed.";
      return;
    }
    simulationNode.textContent = "Simulation queued.";
    if (resultStatus) resultStatus.textContent = `Job queued · ${submitted.job_id}`;
    for (let attempt = 0; attempt < 30; attempt += 1) {
      const statusResponse = await fetch(`${configuredBaseUrl.replace(/\/$/, "")}${submitted.status_url}`, {
        headers: { Accept: "application/json", "X-API-Key": apiKey },
        cache: "no-store",
      });
      if (!statusResponse.ok) {
        simulationNode.textContent = `Could not retrieve job status (HTTP ${statusResponse.status}).`;
        if (resultStatus) resultStatus.textContent = "The job status could not be retrieved.";
        break;
      }
      const status = await statusResponse.json();
      simulationNode.textContent = `Simulation ${status.status}${status.error ? `: ${status.error}` : "."}`;
      if (status.status === "failed" && resultStatus) {
        resultStatus.textContent = `Simulation failed: ${status.error || "no error details provided"}`;
      } else if (status.status === "completed" && !status.result && resultStatus) {
        resultStatus.textContent = "Simulation completed, but the backend returned no result summary.";
      }
      if (resultStatus && ["queued", "running"].includes(status.status)) {
        resultStatus.textContent = `Job ${status.status} · waiting for prototype output…`;
      }
      renderResultDashboard(status);
      if (["completed", "failed"].includes(status.status)) break;
      if (attempt === 29) {
        simulationNode.textContent = `Simulation is still running. Job ${submitted.job_id} has not finished yet.`;
        if (resultStatus) resultStatus.textContent = `Job ${submitted.job_id} is still running; check again later.`;
        break;
      }
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error);
    simulationNode.textContent = `Simulation request failed: ${detail}`;
    if (resultStatus) resultStatus.textContent = `Simulation request failed: ${detail}`;
  } finally {
    simulationButton.disabled = false;
  }
});

