const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const appSource = fs.readFileSync(path.join(__dirname, "..", "web", "app.js"), "utf8");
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

async function loadApp({ cachedRoads = null, jobResult = null } = {}) {
  const elements = new Map();
  const requests = [];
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
  const fetch = async (url, options = {}) => {
    requests.push({ url: String(url), options });
    if (url === "./data/historical_traffic_priors.json") {
      return { ok: true, json: async () => historicalData };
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
  return { elements, requests };
}

test("historical outputs render even when both road services fail", async () => {
  const { elements, requests } = await loadApp();
  const status = elements.get("historical-reference-status");
  const table = elements.get("historical-reference-observations").children[0];

  assert.match(status.textContent, /28 historical source observations/);
  assert.equal(table.tag, "table");
  assert.equal(table.children[1].children.length, 28);

  await elements.get("simulate").listeners.click();

  assert.match(elements.get("request-status").textContent, /No usable road geometry/);
  assert.match(status.textContent, /not current measurements/);
  assert.equal(requests.filter((request) => request.url.endsWith("/simulate")).length, 0);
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

test("GeoJSON road imports are normalized into the simulation coordinate format", async () => {
  const { elements } = await loadApp();
  elements.get("road-file").files = [{
    name: "udyog-path.geojson",
    text: async () => JSON.stringify({
      type: "FeatureCollection",
      features: [{
        type: "Feature",
        id: 17,
        properties: { osm_id: 17, name: "Udyog Path", highway: "primary" },
        geometry: {
          type: "LineString",
          coordinates: [[76.779, 30.733], [76.780, 30.734]],
        },
      }],
    }),
  }];
  await elements.get("road-file").listeners.change();

  const imported = JSON.parse(elements.get("road-network").value).osm_way_17;
  assert.equal(imported.name, "Udyog Path");
  assert.deepEqual(imported.geometry, [[30.733, 76.779], [30.734, 76.78]]);
  assert.equal(elements.get("request-status").textContent, "Loaded 1 road features from udyog-path.geojson.");
});

test("imported roads match historical counts and submit them as simulation context", async () => {
  const { elements, requests } = await loadApp();
  const roads = {
    osm_way_1: {
      osm_id: 1,
      name: "Udyog Path",
      highway: "primary",
      geometry: [[30.733, 76.779], [30.734, 76.780]],
    },
  };
  elements.get("road-file").files = [{
    name: "udyog-path.json",
    text: async () => JSON.stringify(roads),
  }];
  await elements.get("road-file").listeners.change();
  await elements.get("simulate").listeners.click();

  const submit = requests.find((request) => request.url.endsWith("/simulate"));
  const submittedPayload = JSON.parse(submit.options.body);
  const prior = submittedPayload.mobility_model_input.context.historical_traffic_prior;
  assert.equal(prior.observation_count, 5);
  assert.deepEqual(prior.matched_corridors, ["Udyog Path"]);
  assert.equal(elements.get("historical-prior-panel").hidden, false);
  assert.match(elements.get("historical-prior-status").textContent, /5 historical observations from Udyog Path/);
  assert.equal(elements.get("request-status").textContent, "Simulation completed.");
});

test("model result-file KPIs remain visible without exposing the raw response", async () => {
  const { elements } = await loadApp({
    jobResult: { rows: 24, occupancy: 0.65, speed: 32.4, no2: 1280, co2: 4300 },
  });
  elements.get("road-file").files = [{
    name: "udyog-path.json",
    text: async () => JSON.stringify({
      osm_way_1: { name: "Udyog Path", geometry: [[30.733, 76.779], [30.734, 76.780]] },
    }),
  }];
  await elements.get("road-file").listeners.change();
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
