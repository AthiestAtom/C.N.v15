# Landran / Sector 93 OSM snapshot

- Source: [BBBike custom extract](https://download2.bbbike.org/osm/extract/planet_76.700,30.650_76.780,30.720.osm.pbf)
- Bounding box: `76.700,30.650` to `76.780,30.720`
- Retrieved: 2026-12-04
- Format: OpenStreetMap PBF
- MD5: `8a65d2d96f73c4a1bf9023b3b7915922`
- License: OpenStreetMap contributors, ODbL 1.0
- Converted road ways: 7,090

The generated `landran_sector93_road_network.json` contains OSM road geometry and tags only. It does not infer traffic demand, measured speeds, or CITYNEXUS outputs.

To regenerate the JSON:

```text
python convert_osm_pbf.py
```

