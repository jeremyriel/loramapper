# How LoRaMapper computes things

LoRaMapper follows one rule: **all map math happens on the server, in Python, with tested libraries**.
The browser only displays results; it formats and converts units but never computes geometry. The same
inputs always give the same outputs, and every formula below has tests in `tests/`.

## Geodesy

| Quantity | Method |
|---|---|
| Distance, forward and back azimuth | `pyproj.Geod(ellps="WGS84").inv`, which is Karney's GeographicLib, accurate to nanometres |
| Range rings | 360 vertices at 1° steps from `Geod.fwd`; every vertex is exactly *r* from the site (tested to ±1 mm) |
| Link lines | `Geod.npts`, 128 segments, so the line drawn is the true geodesic |
| Midpoint | half-way along the geodesic |

There are no haversine shortcuts, no spherical earth, and no Leaflet `L.circle`, which is distorted by
Web Mercator.

## Magnetic bearings

- Model: **World Magnetic Model 2025** (`pygeomag`, model file pinned), offline, valid 2025–2030.
- Evaluated at the **link midpoint**, at sea level, on the plan date (today by default) as a decimal
  year.
- Magnetic bearing = true bearing − declination (east positive). Chicago in 2026 is about −4.2°
  (4.2° W).

## Coordinates

Strict regular-expression grammars are tried in this order: MGRS, then UTM, then angular (DD / DDM /
DMS). MGRS uses the `mgrs` package, with its warnings promoted to errors. UTM uses pyproj, and the
latitude band letter is checked against the computed latitude. Ambiguous input is an error, never a
guess.

## Terrain line of sight

1. The link is split into 256 equal geodesic intervals (257 samples).
2. Elevation comes from **AWS Terrain Tiles** (Terrarium encoding, zoom 12), decoded as
   `elev = R·256 + G + B/256 − 32768` and bilinearly interpolated using pixel centres. Tiles are cached
   in `data/tiles/terrarium/`, so repeat analyses are identical and work offline.
3. Earth bulge at distance *d₁* from A and *d₂* from B: `d₁·d₂ / (2·k·R)` with *k* = 4/3 and
   *R* = 6 371 008.8 m.
4. Obstacle polygons with a height add that height to samples inside them.
5. First Fresnel radius: `F₁ = √(λ·d₁·d₂ / D)`, with λ = c / f at the project frequency.
6. Result: **blocked** if the line of sight is below the terrain at any sample; **fresnel** if the
   worst clearance is under 60 % of F₁; otherwise **clear**.

## Obstacle crossing

The link is densified and projected into an azimuthal-equidistant (AEQD) plane centred on the link
midpoint. Then `shapely.intersects` tests it against each obstacle polygon or line.

## Coverage holes

The area of interest and each site's chosen ring (outer = largest, inner = smallest) are projected into
an AEQD plane centred on the area. The gaps are `area − ∪ rings`, computed with shapely. % covered and
gap area come from that projected geometry. Coverage is ring-based and does not model terrain inside
the rings.

## PDF

- The tile zoom is chosen so the map is at least the target pixel width (about 200 dpi).
- Tiles are stitched and cached, and the satellite layer is blended at the chosen opacity.
- Overlays are drawn in Web-Mercator pixel space, then the map is saved as JPEG at quality 88.
- ReportLab runs with `invariant=1`, so identical inputs give a **byte-identical PDF**.
- The page furniture (scale bar, north arrow, legend and brand strip) is vector.
