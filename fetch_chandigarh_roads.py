```python
#!/usr/bin/env python3
"""
Fetch and convert Chandigarh OpenStreetMap roads into auditable GeoJSON.

Outputs:
    data/chandigarh_osm/
        overpass_roads_<timestamp>.json
        chandigarh_roads_<timestamp>.geojson
        latest_metadata.json

The output preserves observed OSM tags only.

Important:
- Missing maxspeed values remain null.
- No default speed limits are inferred.
- No traffic volumes, population, emissions, or simulation results
  are fabricated.
- The GeoJSON is a source-data product, not a validated CITYNEXUS
  model input.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

OUTPUT_DIR = Path("data/chandigarh_osm")

QUERY = r"""
[out:json][timeout:90];

area
  ["name"="Chandigarh"]
  ["boundary"="administrative"]
  ["admin_level"~"4|6|8"]
  ->.a;

(
  way(area.a)["highway"];
);

out body;
>;
out skel qt;
"""


# ---------------------------------------------------------------------
# OSM DATA CONVERSION
# ---------------------------------------------------------------------

def convert_to_geojson(
    elements: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Convert OSM nodes and ways into a GeoJSON FeatureCollection.

    Each road feature retains its original OSM way ID.

    Ways with incomplete node geometry are skipped rather than
    silently generating incorrect LineStrings.
    """

    nodes = {
        item["id"]: (item["lon"], item["lat"])
        for item in elements
        if item.get("type") == "node"
        and isinstance(item.get("lon"), (int, float))
        and isinstance(item.get("lat"), (int, float))
    }

    ways = [
        item for item in elements
        if item.get("type") == "way"
    ]

    features = []

    skipped_missing_geometry = 0
    highway_counts: Counter[str] = Counter()
    missing_maxspeed = 0

    for way in ways:

        node_refs = way.get("nodes", [])

        coordinates = [
            nodes[node_id]
            for node_id in node_refs
            if node_id in nodes
        ]

        # Reject incomplete geometry.
        if (
            len(coordinates) < 2
            or len(coordinates) != len(node_refs)
        ):
            skipped_missing_geometry += 1
            continue

        tags = way.get("tags") or {}

        highway = tags.get("highway")

        if not highway:
            continue

        highway_counts[highway] += 1

        if "maxspeed" not in tags:
            missing_maxspeed += 1

        properties = {
            "osm_way_id": way["id"],
            "osm_type": "way",
            "highway": highway,
            "name": tags.get("name"),
            "ref": tags.get("ref"),
            "maxspeed": tags.get("maxspeed"),
            "lanes": tags.get("lanes"),
            "oneway": tags.get("oneway"),
            "surface": tags.get("surface"),
            "bridge": tags.get("bridge"),
            "tunnel": tags.get("tunnel"),
            "source": "OpenStreetMap",
        }

        feature = {
            "type": "Feature",
            "id": f"osm-way-{way['id']}",
            "properties": properties,
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates,
            },
        }

        features.append(feature)

    geojson = {
        "type": "FeatureCollection",
        "name": "Chandigarh OSM road ways",
        "features": features,
    }

    validation = {
        "osm_node_count": len(nodes),
        "osm_way_count": len(ways),
        "geojson_feature_count": len(features),
        "ways_skipped_missing_node_geometry": skipped_missing_geometry,
        "features_without_maxspeed_tag": missing_maxspeed,
        "highway_tag_counts": dict(
            sorted(highway_counts.items())
        ),
        "maxspeed_note": (
            "Raw OSM maxspeed tag only. "
            "Null means no maxspeed tag was supplied."
        ),
    }

    return geojson, validation


# ---------------------------------------------------------------------
# OVERPASS API REQUEST
# ---------------------------------------------------------------------

def fetch_osm_data() -> tuple[bytes, str]:

    payload = urllib.parse.urlencode({
        "data": QUERY
    }).encode()

    last_error = None

    for endpoint in ENDPOINTS:

        request = urllib.request.Request(
            endpoint,
            data=payload,
            headers={
                "User-Agent": (
                    "CITYNEXUS-Chandigarh-research/1.1 "
                    "(open-data prototype)"
                )
            },
            method="POST",
        )

        try:

            with urllib.request.urlopen(
                request,
                timeout=120,
            ) as response:

                raw_data = response.read()

            parsed = json.loads(raw_data)

            if not isinstance(
                parsed.get("elements"),
                list,
            ):
                raise ValueError(
                    "Overpass response has no elements array."
                )

            return raw_data, endpoint

        except Exception as exc:

            last_error = (
                f"{endpoint}: "
                f"{type(exc).__name__}: {exc}"
            )

            print(
                last_error,
                file=sys.stderr,
            )

            time.sleep(2)

    raise RuntimeError(
        "All Overpass endpoints failed. "
        f"Last error: {last_error}"
    )


# ---------------------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------------------

def main() -> int:

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:

        # Fetch original OSM response.
        raw_data, source_url = fetch_osm_data()

        data = json.loads(raw_data)

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%dT%H%M%SZ")

        raw_path = (
            OUTPUT_DIR
            / f"overpass_roads_{timestamp}.json"
        )

        geojson_path = (
            OUTPUT_DIR
            / f"chandigarh_roads_{timestamp}.geojson"
        )

        metadata_path = (
            OUTPUT_DIR
            / "latest_metadata.json"
        )

        # Preserve original source response.
        raw_path.write_bytes(raw_data)

        # Convert OSM ways into GeoJSON.
        geojson, validation = convert_to_geojson(
            data["elements"]
        )

        geojson_path.write_text(
            json.dumps(
                geojson,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # Record provenance and validation.
        metadata = {
            "retrieved_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),

            "source": source_url,

            "query": QUERY.strip(),

            "raw_file": str(raw_path),

            "geojson_file": str(geojson_path),

            "element_count": len(
                data["elements"]
            ),

            "validation": validation,

            "limitations": [
                (
                    "Boundary selection uses the named "
                    "Chandigarh administrative area query. "
                    "Inspect the raw response before treating "
                    "coverage as authoritative."
                ),
                (
                    "OSM maxspeed is retained only when "
                    "explicitly tagged. No default speed "
                    "is inferred."
                ),
                (
                    "OSM road geometry is not a traffic "
                    "observation or a validated CITYNEXUS "
                    "model input."
                ),
                (
                    "No H3 population, land-use, POI, traffic, "
                    "pollution, or simulation values are generated."
                ),
            ],
        }

        metadata_path.write_text(
            json.dumps(
                metadata,
                indent=2,
            ),
            encoding="utf-8",
        )

        print(
            json.dumps(
                metadata,
                indent=2,
            )
        )

        print(
            "\nRoad acquisition and GeoJSON conversion completed."
        )

        return 0

    except Exception as exc:

        print(
            f"Road acquisition failed: "
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
```
