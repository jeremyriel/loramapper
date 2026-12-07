# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-06

First public release, renamed from **LoRaMap** to **LoRaMapper**.

### Added
- Brand identity: waypoint-diamond logo, Exo 2 type, "Signal orange" palette; favicons, logo pack,
  social cards and brand kit (`docs/brand/`).
- Meshtastic-style **short names** (1–4 letters or digits) for sites, shown on map labels (short code
  only when zoomed out), lists, link tables, PDF, GeoJSON and KML.
- Synthetic **Chicago / TRAILblazer demo maps** around UIC: seeded on first run, and available from
  **Load Chicago demo maps**, `POST /api/demo` or `python -m loramapper.demo`.
- PDF brand strip and Exo 2 title.
- `/api/health` reports the version.
- Documentation: features, tutorials, math, FAQ, install, why-plan; MIT license, disclaimer, third-party
  notices, contributing guide, code of conduct, security policy; GitHub issue and PR templates and a
  test workflow.
- `scripts/capture.py` (screenshots and social cards) and `scripts/brand.py` (logo generation).

### Changed
- Python package `loramap` → `loramapper`; launchers `LoRaMapper.command` / `LoRaMapper.bat`; console
  script `loramapper`.
- Environment variables are now `LORAMAPPER_PORT`, `LORAMAPPER_HOST` and `LORAMAPPER_DATA`. The old
  `LORAMAP_*` names still work.
- Database file `data/loramap.sqlite` → `data/loramapper.sqlite`, renamed automatically.
- GeoJSON feature property `loramap` → `loramapper`. The old files still import.

## [0.1.0] — 2026-11-16

Initial private version (LoRaMap):
- sites and links with true and magnetic bearings;
- geodesic range rings, obstacles, terrain line of sight and Fresnel analysis, and coverage holes;
- USGS / OpenTopoMap / satellite layers;
- server PDF and browser print, GeoJSON and KML;
- one-click launchers.
