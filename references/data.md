# Real building geometry

## The scene frame

Everything is in metres, y up, in a frame fixed to the street:

- origin at a named junction on the street (keep its lat/lon in a comment),
- the camera looks down **-z**, x is to its right,
- `BEARING` is the compass heading the camera looks along.

Choosing the bearing chooses the film: the same street facing the other way has a different ending. Decide it with the user before converting anything, and keep the old conversion when it changes (`buildings_north.bin`).

Subtract the ground height (the 1st percentile of y is a good estimate) so the street sits at y = 0.

## Sources

| Place | Source | Notes |
|---|---|---|
| Hong Kong | LandsD 3D Spatial Data, 3D Tiles (`data.map.gov.hk`) | Real building shapes with roofs and podiums. Needs an API key: keep it in the `HK_MAP_KEY` environment variable, never in a script. Credit "Lands Department, HKSAR Government · CSDI Portal" on screen. |
| Japan | PLATEAU (CityGML / 3D Tiles) | LOD2 in major cities. |
| Anywhere | OpenStreetMap via Overpass | Footprints with `height` / `building:levels`; extrude them. Overpass often answers 502 when busy: retry with backoff. |

Prefer a source with real 3D shapes for the street itself and for any skyline the film ends on. A skyline of extruded footprints has no recognisable towers.

## Hong Kong tiles

```
export HK_MAP_KEY=...            # ask the user where it is kept; do not print it
mkdir -p data tools && cp <skill>/scripts/hk_*.py tools/
cd data                          # building_tileset.json (the root tileset) goes here
ORIGIN="22.31931,114.16943" BEARING=169.2 BOX="-230,230,-520,140" OUT=leaves.json COUNT=1 python3 ../tools/hk_fetch_tiles.py   # count first
ORIGIN=... BEARING=... BOX=... OUT=leaves.json python3 ../tools/hk_fetch_tiles.py                                               # then download
cd .. && ORIGIN=... BEARING=... CROP="235,-520,140" NAME=buildings LEAVES=leaves.json python3 tools/hk_convert_tiles.py
```

- `hk_fetch_tiles.py` walks the tileset and downloads only the finest leaf tiles whose boxes touch `BOX` (x0,x1,z0,z1 in the scene frame).
- `hk_convert_tiles.py` writes `<NAME>.bin`: float32 xyz for every triangle vertex, then one uint32 part id per vertex, plus `<NAME>.json` with counts and the bounding box. The part id is what lets a shader give each building its own window pattern, tint and crown.
- Some landmark tiles keep their geometry in an external `.bin` beside the `.b3dm`; the converter handles both. A tile with no geometry is skipped.
- For a second area (the skyline across the water) run both again with another `ORIGIN`, `BOX`, `CROP` and `NAME`, and place the result in the scene by a fixed offset.

Load it in the page as one `BufferGeometry` with a `aPart` attribute, `computeVertexNormals()`, and `frustumCulled = false`.

## After loading

- Measure the street from the data instead of guessing: scan wall triangles between 4 m and 14 m up to find the nearest facade line on each side for every metre of z. Street walls, sign brackets and the road width all hang off that table.
- Real blocks rarely make a clean street wall. It is fine to stand flat designed planes just in front of the real facades (see scene-detail.md) and let the real geometry carry the skyline, rooftops and depth.
- Roads, lanes and crossings can come from OSM ways for the same box.
