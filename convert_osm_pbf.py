#!/usr/bin/env python3
"""Convert an OSM PBF extract into transparent road-network JSON."""
from __future__ import annotations
import json
from pathlib import Path
import osmium

SOURCE = Path("data/chandigarh_osm/landran_sector93.osm.pbf")
TARGET = Path("data/chandigarh_osm/landran_sector93_road_network.json")

class Roads(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.roads = {}

    def way(self, way):
        highway = way.tags.get("highway")
        if not highway:
            return
        geometry = [[node.lat, node.lon] for node in way.nodes if node.location.valid()]
        if len(geometry) < 2:
            return
        self.roads[f"osm_way_{way.id}"] = {
            "osm_id": way.id,
            "name": way.tags.get("name"),
            "highway": highway,
            "geometry": geometry,
            "oneway": way.tags.get("oneway"),
            "maxspeed": way.tags.get("maxspeed"),
            "surface": way.tags.get("surface"),
        }

def main() -> None:
    handler = Roads()
    handler.apply_file(str(SOURCE), locations=True)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps({"source": str(SOURCE), "roads": handler.roads}, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(TARGET), "road_count": len(handler.roads)}, indent=2))

if __name__ == "__main__":
    main()

