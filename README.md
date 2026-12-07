<p align="center">
  <img src="docs/brand/social/readme-banner.png" alt="LoRaMapper: map LoRa nodes for deployment planning" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-ff5a1f"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-1b2a41">
  <img alt="Runs locally" src="https://img.shields.io/badge/runs-locally-1b2a41">
  <a href="https://github.com/jeremyriel/loramapper/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/jeremyriel/loramapper/actions/workflows/tests.yml/badge.svg"></a>
</p>

# LoRaMapper

**Map LoRa nodes for deployment planning.**

LoRaMapper is a free, open-source planning tool for LoRa and Meshtastic mesh networks. It runs on your
own computer: you plot candidate node sites on a topographic map, draw the links between them, and see
the distance, true and magnetic bearing, range rings, terrain line of sight, Fresnel-zone clearance and
coverage holes. When the plan looks right, print it as a PDF map for the site survey.

<p align="center">
  <img src="docs/screenshots/01-overview-uic-campus.png" alt="LoRaMapper showing the TRAILblazer UIC Campus Core demo map" width="100%">
</p>
<p align="center"><sub>The synthetic "TRAILblazer: UIC Campus Core" demo map that ships with the app. All demo sites are fictional.</sub></p>

## Why plan before you deploy?

A LoRa link that looks fine on a street map can fail in the field. The usual reasons are a building
between the nodes, an antenna mounted too low, or a gap between two "overlapping" range rings. Each
of these costs a site visit to discover. LoRaMapper finds them at your desk:

- **Will the link work?** A terrain profile for every link shows line of sight, earth curvature and how
  much of the first Fresnel zone is clear. Obstacles you draw, such as buildings, ridges and tree lines,
  are checked too.
- **Which way do I point the antenna?** Every link shows its true bearing, magnetic bearing and back
  bearing, so a directional antenna can be aimed with a compass on the roof.
- **How far is it?** Distances are geodesic, on the WGS84 ellipsoid. The measure tool works between
  any two points for quick rangefinding.
- **Where are the holes?** Draw the area you need to serve. LoRaMapper shades whatever is outside every
  node's range ring and reports the percentage covered.
- **What do I take into the field?** A print-ready PDF with scale bar, true and magnetic north arrow,
  legend and link table.

More background: [Why plan a LoRa mesh?](docs/why-plan.md)

## Features

| | |
|---|---|
| **Sites** with long names and Meshtastic-style 4-character short names (e.g. `TBUC`) | **Coordinates** in decimal degrees, DMS, DDM, MGRS or UTM, or click the map |
| **Range rings** of 2 mi, 4 mi or a custom radius, as true geodesic circles | **Links** with distance, true / magnetic / back bearings (WMM2025, offline) |
| **Terrain line of sight** with earth curvature (k = 4/3) and first Fresnel zone | **Obstacles**: buildings, ridges and trees, with heights; crossing links are flagged |
| **Coverage holes** inside any area of interest, with % covered | **Layers**: USGS Topo, OpenTopoMap, satellite overlay with opacity |
| **Server-side PDF** export (byte-for-byte reproducible) and browser print | **GeoJSON** import/export and **KML** export for Google Earth |
| **Measure tool** for distance and bearing between any two points | **Local and private**: runs on `127.0.0.1`, data in a local SQLite file, no telemetry |

See every feature with screenshots in **[docs/features.md](docs/features.md)**.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/07-los-blocked-by-highrises.png" alt="Terrain profile showing a link blocked by high-rises"><br><sub>Terrain line of sight: a Loop link blocked by a high-rise block</sub></td>
    <td width="50%"><img src="docs/screenshots/12-coverage-holes-metro.png" alt="Coverage holes over the Chicago service area"><br><sub>Coverage holes: 58.4 % of the service area is covered</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/05-links-bearings-table.png" alt="Links with true and magnetic bearings"><br><sub>Links with true, magnetic and back bearings</sub></td>
    <td width="50%"><img src="docs/screenshots/16-pdf-export.png" alt="Printable PDF map"><br><sub>Print-ready PDF (<a href="docs/examples/trailblazer-near-west-loop.pdf">example</a>)</sub></td>
  </tr>
</table>

## Quick start

You need **Python 3.12 or newer** (or [`uv`](https://docs.astral.sh/uv/), which fetches Python for you).

```sh
git clone https://github.com/jeremyriel/loramapper.git
cd loramapper
```

Then start it with the launcher for your system. The launcher creates a virtual environment, installs
the pinned dependencies and opens your browser:

| System | Launcher |
|---|---|
| macOS | double-click `LoRaMapper.command` |
| Linux / macOS terminal | `./start.sh` |
| Windows | double-click `LoRaMapper.bat` |

LoRaMapper serves at **http://127.0.0.1:47615**. To use a different port, set `LORAMAPPER_PORT`.
Running the launcher again while the app is open just reopens the browser.

On first run you get four **synthetic demo maps** centred on the University of Illinois Chicago (UIC),
plus an empty "My Network" project. You can re-add the demo maps at any time with
**Load Chicago demo maps**. Full install notes: [docs/install.md](docs/install.md).

## Tutorials

1. [Your first network: a UIC hub and two relays](docs/tutorials/01-first-network.md)
2. [Links, bearings and terrain line of sight](docs/tutorials/02-links-bearings-los.md)
3. [Obstacles and Fresnel trouble-shooting](docs/tutorials/03-obstacles-fresnel.md)
4. [Finding coverage holes](docs/tutorials/04-coverage-holes.md)
5. [Coordinate formats: DD, DMS, MGRS, UTM](docs/tutorials/05-coordinate-formats.md)
6. [Printing, PDF and GeoJSON / KML exchange](docs/tutorials/06-print-export.md)

## The demo data

The demo maps use the fictional **TRAILblazer** mesh. Every node has a long name such as
"TRAILblazer UIC Hub" and a `TB` short code such as `TBUC`:

| Map | What it shows |
|---|---|
| **TRAILblazer: UIC Campus Core** | A rooftop hub at UIC with campus relays (`TBUC`, `TBEC`, `TBWC`, `TBMD`, `TBPN`); one link blocked by a building |
| **TRAILblazer: Near West & Loop** | UIC to the West Loop, Loop and River North; the hub-to-Loop link is blocked by high-rises |
| **TRAILblazer: Lakefront Corridor** | Montrose to Hyde Park along the lake, with 4 mi rings and a coverage check |
| **TRAILblazer: Metro Backbone** | Long links to Oak Park, Evanston, Cicero and Midway; one Fresnel-limited link and real coverage holes |

The locations are public places in Chicago, chosen to make the examples realistic. The sites, heights
and obstacles are invented. No TRAILblazer equipment is claimed to exist at any of them.

## How the math works

All geometry is computed on the server in Python with tested libraries, so the same inputs always give
the same answer. The browser only draws results.

| What | How |
|---|---|
| Distance, bearings, circles, link lines | `pyproj.Geod` on WGS84 (Karney / GeographicLib) |
| Magnetic declination | World Magnetic Model 2025, offline, model file pinned |
| Coverage and obstacle intersection | `shapely` in a local azimuthal-equidistant projection |
| Terrain | AWS Terrain Tiles (Terrarium, z12), bilinear sampling, cached on disk |
| PDF | Pillow + ReportLab; identical inputs give byte-identical files |

Details and formulas: [docs/math.md](docs/math.md).

## Documentation

- [Features](docs/features.md) · [Why plan?](docs/why-plan.md) · [Install](docs/install.md) · [FAQ](docs/faq.md) · [Math](docs/math.md)
- [Brand kit and assets](docs/brand/README.md) · [Promotional copy](docs/promo.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Development

```sh
uv sync                         # runtime + dev dependencies
uv run loramapper --open        # or: python -m loramapper --open
uv run pytest                   # geodesy, coordinates, LOS, coverage and API tests
python -m loramapper.checkdeps  # verify pinned deps and vendored assets
python -m loramapper.demo       # add the demo maps to your database (--reset wipes it first)
uv run python scripts/capture.py  # regenerate screenshots + social cards (needs network)
uv run python scripts/brand.py    # regenerate logos and favicons
```

Project data (the SQLite database and tile caches) lives in `./data`. Set `LORAMAPPER_DATA` to keep
it elsewhere.

## About

LoRaMapper is built by **Jeremy Riel** ([jeremyriel.com](https://jeremyriel.com)). See [ABOUT.md](ABOUT.md).

## License and disclaimer

LoRaMapper is released under the [MIT License](LICENSE). It is a planning aid, provided **as is, with
no warranty of any kind**. Real-world radio performance depends on equipment, local conditions and
regulations that no model captures completely. Read the full [disclaimer](DISCLAIMER.md) before
relying on it.

Map data: USGS The National Map; © OpenStreetMap contributors and OpenTopoMap (CC-BY-SA); Esri World
Imagery; terrain from AWS Terrain Tiles. Fonts: Exo 2, PT Sans Narrow and PT Serif (SIL OFL 1.1).
LoRa® is a trademark of Semtech Corporation. Meshtastic® is a trademark of Meshtastic LLC. LoRaMapper
is an independent project, not affiliated with either.
