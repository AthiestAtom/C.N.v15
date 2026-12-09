const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const appSource = fs.readFileSync(path.join(__dirname, "..", "web", "app.js"), "utf8");
const pageSource = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf8");
const historicalData = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "web", "data", "historical_traffic_priors.json"), "utf8"),
);

function createElement(id) {
  return {
    id,
    value: id === "api-key" ? "test-key" : "",
    files: [],
    listeners: {},
    children: [],
    hidden: id === "results-dashboard" || id === "historical-prior-panel",
    addEventListener(type, handler) {
      this.listeners[type] = handler;
    },
    replaceChildren(...children) {
      this.children = children;
    },
    append(...children) {
      this.children.push(...children);
    },
  };
}

async function loadApp({ cachedRoads = null, jobResult = null, osmRoads = null } = {}) {
  const elements = new Map();
  const requests = [];
  const locationCallbacks = [];
  const localStorage = new Map();
  if (cachedRoads) {
    localStorage.set("citynexus-central-chandigarh-roads-v1", JSON.stringify({
      saved_at: Date.now(),
      roads: cachedRoads,
    }));
  }
  const document = {
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, createElement(id));
      return elements.get(id);
    },
    createElement(tag) {
      return { tag, children: [], append(...children) { this.children.push(...children); } };
    },
  };
  const window = {
    CITYNEXUS_CONFIG: { apiBaseUrl: "https://api.example.test" },
    localStorage: {
      getItem(key) { return localStorage.get(key) || null; },
      setItem(key, value) { localStorage.set(key, value); },
    },
  };
  const navigator = {
    geolocation: {
      watchPosition(success) {
        locationCallbacks.push(success);
        return locationCallbacks.length;
      },
      clearWatch() {},
    },
  };
  const leaflet = {
    map() { return { setView() { return this; } }; },
    tileLayer() { return { addTo() {} }; },
    marker() {
      return {
        addTo() { return this; },
        bindPopup() { return this; },
        openPopup() { return this; },
        setLatLng() {},
      };
    },
    circle() { return { addTo() { return this; }, setLatLng() {} }; },
    layerGroup() { return { addTo() { return this; }, clearLayers() {} }; },
    polyline() { return { bindTooltip() { return this; }, addTo() {} }; },
  };
  window.L = leaflet;
  const fetch = async (url, options = {}) => {
    requests.push({ url: String(url), options });
    if (url === "./data/historical_traffic_priors.json") {
      return { ok: true, json: async () => historicalData };
    }
    if (String(url).startsWith("https://overpass.") && osmRoads) {
      return {
        ok: true,
        json: async () => ({
          elements: Object.entries(osmRoads).map(([id, road]) => ({
            id: road.osm_id || id,
            tags: { name: road.name, highway: road.highway || "primary" },
            geometry: road.geometry.map(([lat, lon]) => ({ lat, lon })),
          })),
        }),
      };
    }
    if (String(url).startsWith("https://overpass.")) {
      throw new TypeError("Failed to fetch");
    }
    if (String(url).endsWith("/simulate")) {
      return {
        ok: true,
        status: 202,
        text: async () => JSON.stringify({ job_id: "job-1", status_url: "/simulate/job-1" }),
      };
    }
    if (String(url).endsWith("/simulate/job-1")) {
      return {
        ok: true,
        status: 200,
        json: async () => ({
          status: "completed",
          result: jobResult || {
            model: "citynexus-chandigarh-transparent-prototype",
            road_count: 1,
            geometry_segment_count: 1,
            closed_road_count: 0,
            tagged_speed_mean: null,
            signal_features: { mapped_signal_count: 0 },
            metrics: { closure_fraction: 0 },
            context: {},
          },
        }),
      };
    }
    throw new Error(`Unexpected request: ${url}`);
  };
  const context = {
    window,
    document,
    navigator,
    L: leaflet,
    fetch,
    console,
    crypto: { randomUUID: () => "12345678-1234-1234-1234-123456789012" },
    AbortController,
    URL,
    setTimeout,
    clearTimeout,
  };
  vm.runInNewContext(appSource, context, { filename: "web/app.js" });
  await new Promise((resolve) => setTimeout(resolve, 0));
  return { elements, requests, locationCallbacks };
}

test("historical outputs render even when both road services fail", async () => {
  const { elements, requests } = await loadApp();
  const status = elements.get("historical-reference-status");
  const table = elements.get("historical-reference-observations").children[0];

  assert.match(
    status.textContent,
    /28 traffic-count observations, 6 corridor-speed references, and 5 CPCB air-quality stations/,
  );
  assert.equal(table.tag, "table");
  assert.equal(table.children[1].children.length, 39);
  assert.equal(elements.get("historical-reference-cards").children.length, 10);
  const labels = elements.get("historical-reference-cards").children.map((card) => card.children[0].textContent);
  assert(labels.includes("2018 mean 85th-percentile speed (km/h)"));
  assert(labels.includes("2017 mean annual NO₂ (µg/m³)"));
  assert.doesNotMatch(pageSource, /road-file|import OSM road JSON/i);

  elements.set("api-key", createElement("api-key"));
  elements.get("api-key").value = "";
  await elements.get("simulate").listeners.click();

  assert.match(elements.get("request-status").textContent, /Enter the API key/);
  assert.match(status.textContent, /not current measurements/);
  assert.equal(requests.filter((request) => request.url.endsWith("/simulate")).length, 0);
});

test("simulation reports unavailable roads without asking for a manual file", async () => {
  const { elements, requests } = await loadApp();
  await elements.get("simulate").listeners.click();

  assert.match(elements.get("request-status").textContent, /automatic OSM road download/);
  assert.match(elements.get("historical-reference-status").textContent, /28 traffic-count observations/);
  assert.equal(requests.filter((request) => request.url.endsWith("/simulate")).length, 0);
  assert.doesNotMatch(pageSource, /road-file|import OSM road JSON/i);
});

test("saved central-Chandigarh roads are reused when Overpass is unavailable", async () => {
  const roads = {
    osm_way_1: {
      osm_id: 1,
      name: "Udyog Path",
      geometry: [[30.733, 76.779], [30.734, 76.780]],
    },
  };
  const { elements, requests } = await loadApp({ cachedRoads: roads });

  assert.equal(JSON.parse(elements.get("road-network").value).osm_way_1.name, "Udyog Path");
  assert.match(elements.get("map-live-status").textContent, /saved OSM road snapshot/);
  assert.equal(requests.filter((request) => request.url.startsWith("https://overpass.")).length, 0);
});

test("location-acquired OSM roads match and submit all relevant historical data", async () => {
  const roads = {
    osm_way_1: {
      osm_id: 1,
      name: "Udyog Path",
      highway: "primary",
      geometry: [[30.733, 76.779], [30.734, 76.780]],
    },
  };
  const { elements, requests } = await loadApp({ osmRoads: roads });
  await elements.get("simulate").listeners.click();

  const submit = requests.find((request) => request.url.endsWith("/simulate"));
  const submittedPayload = JSON.parse(submit.options.body);
  const context = submittedPayload.mobility_model_input.context;
  const prior = context.historical_traffic_prior;
  assert.equal(context.historical_traffic_reference.observation_count, 28);
  assert.equal(context.historical_traffic_reference.datasets.length, 2);
  assert.equal(prior.observation_count, 5);
  assert.deepEqual(prior.matched_corridors, ["Udyog Path"]);
  assert.equal(prior.speed_reference.observations.length, 1);
  assert.equal(prior.speed_reference.observations[0].average_85th_percentile_speed_kmh, 53.5);
  assert.equal(context.historical_speed_reference.observations.length, 6);
  assert.equal(context.matched_historical_speed_reference.observations.length, 1);
  assert.equal(context.historical_air_quality_reference.observations.length, 5);
  assert.equal(context.historical_air_quality_reference.observations[0].no2_annual_avg_ug_m3, 21);
  assert.equal(elements.get("historical-prior-panel").hidden, false);
  assert.match(
    elements.get("historical-prior-status").textContent,
    /5 historical traffic-count observations and 1 matched speed reference from Udyog Path/,
  );
  assert.equal(elements.get("request-status").textContent, "Simulation completed.");
  assert(!elements.has("road-file"), "the page should not require a manual road-file control");
});

test("simulation reacquires roads around the permitted device location", async () => {
  const roads = {
    osm_way_1: {
      osm_id: 1,
      name: "Udyog Path",
      geometry: [[30.755, 76.800], [30.756, 76.801]],
    },
  };
  const { elements, requests, locationCallbacks } = await loadApp({ osmRoads: roads });
  await elements.get("locate-device").listeners.click();
  locationCallbacks[0]({
    coords: { latitude: 30.755, longitude: 76.800, accuracy: 10 },
  });
  await elements.get("simulate").listeners.click();

  const post = requests.find((request) => request.url.endsWith("/simulate"));
  assert(post, "simulation should use the device-centered road network");
  assert(requests.filter((request) => request.url.startsWith("https://overpass.")).length >= 2);
  const payload = JSON.parse(post.options.body);
  assert.equal(payload.mobility_model_input.road_network.osm_way_1.name, "Udyog Path");
  assert.deepEqual(payload.mobility_model_input.device_location, {
    latitude: 30.755,
    longitude: 76.8,
    accuracy: 10,
  });
});

test("model result-file KPIs remain visible without exposing the raw response", async () => {
  const roads = {
    osm_way_1: {
      osm_id: 1,
      name: "Udyog Path",
      geometry: [[30.733, 76.779], [30.734, 76.780]],
    },
  };
  const { elements } = await loadApp({
    jobResult: { rows: 24, occupancy: 0.65, speed: 32.4, no2: 1280, co2: 4300 },
    osmRoads: roads,
  });
  await elements.get("simulate").listeners.click();

  const labels = Object.fromEntries(elements.get("kpi-cards").children.map((card) => [
    card.children[0].textContent,
    card.children[1].textContent,
  ]));
  assert.equal(labels["Result rows"], "24");
  assert.equal(labels["Mean occupancy"], "65.0%");
  assert.equal(labels["Mean speed"], "32.4 km/h");
  assert.equal(labels["NO2 aggregate"], "1,280");
  assert.equal(labels["CO2 aggregate"], "4,300");
  assert.match(elements.get("result-note").textContent, /aggregated by the API/);
  assert.equal(elements.get("request-status").textContent, "Simulation completed.");
  assert.doesNotMatch(elements.get("request-status").textContent, /[{}]/);
});
