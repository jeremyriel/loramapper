# Third-party notices

LoRaMapper is MIT licensed (see [LICENSE](LICENSE)). It bundles or uses the following third-party
components, each under its own license.

## Bundled in this repository

| Component | Location | License |
|---|---|---|
| [Leaflet](https://leafletjs.com) 1.9.4 | `loramapper/static/vendor/leaflet/` | BSD 2-Clause |
| [Leaflet-Geoman Free](https://github.com/geoman-io/leaflet-geoman) 2.17.0 | `loramapper/static/vendor/geoman/` | MIT |
| [Exo 2](https://github.com/googlefonts/Exo-2.0) (static instances of the variable font) | `loramapper/static/vendor/fonts/Exo2-*.ttf` | SIL Open Font License 1.1 ([OFL-Exo2.txt](loramapper/static/vendor/fonts/OFL-Exo2.txt)) |
| [PT Sans Narrow, PT Serif](https://www.paratype.com/collections/pt/44157) | `loramapper/static/vendor/fonts/PT*.ttf` | SIL Open Font License 1.1 ([OFL-PTSans.txt](loramapper/static/vendor/fonts/OFL-PTSans.txt)) |
| World Magnetic Model 2025 coefficients | via `pygeomag` | Public domain (NOAA NCEI / BGS) |

## Python dependencies (installed from PyPI, not bundled)

FastAPI (MIT), Uvicorn (BSD-3-Clause), Pydantic (MIT), pyproj (MIT; PROJ is MIT), mgrs (MIT),
pygeomag (MIT), Shapely (BSD-3-Clause; GEOS is LGPL-2.1), NumPy (BSD-3-Clause), Pillow (MIT-CMU),
ReportLab (BSD-3-Clause), HTTPX (BSD-3-Clause), python-multipart (Apache-2.0). Exact versions are
pinned in [`requirements.txt`](requirements.txt). Each package's own license file is authoritative.

Development only: pytest (MIT), Playwright (Apache-2.0), pypdfium2 (Apache-2.0 / BSD-3-Clause),
fontTools (MIT).

## Map, imagery and terrain services (used at runtime, not bundled)

Tiles are downloaded from these providers when you view, analyse or export. You are responsible for
following each provider's terms and usage policy, and for keeping the attributions that LoRaMapper
displays.

| Service | Attribution / terms |
|---|---|
| USGS The National Map (Topo, Imagery) | US public domain; credit "USGS The National Map" |
| OpenTopoMap | © OpenStreetMap contributors, SRTM; map style © OpenTopoMap (CC-BY-SA) |
| Esri World Imagery | © Esri, Maxar, Earthstar Geographics and the GIS User Community; subject to Esri's terms of use |
| AWS Terrain Tiles (Mapzen Terrarium) | Terrain data from various public sources; see the [Terrain Tiles attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) |

## Trademarks

LoRa® is a trademark of Semtech Corporation. Meshtastic® is a trademark of Meshtastic LLC. They are
used here only to describe compatibility.
