# Promotional copy

Ready to paste. The tone is plain and factual, with no hype. Pair posts with the cards in
[`brand/social/`](brand/social/).

## One-liner

> LoRaMapper: map LoRa nodes for deployment planning.

## Short description (≈ 160 characters)

> Free, open-source LoRa / Meshtastic planner: plot sites, check terrain line of sight and Fresnel
> clearance, find coverage holes, print PDF maps.

## GitHub "About"

- **Description:** Map LoRa nodes for deployment planning: range rings, true/magnetic bearings,
  terrain line of sight, Fresnel zone, coverage holes and PDF maps. Runs locally.
- **Website:** https://jeremyriel.com
- **Topics:** `lora` `meshtastic` `mesh-network` `lorawan` `radio` `rf-planning` `line-of-sight`
  `fresnel-zone` `gis` `mapping` `leaflet` `fastapi` `python` `ham-radio` `offline-first`

## Long description

> LoRaMapper is a free, open-source tool for planning LoRa and Meshtastic mesh networks. It runs on
> your own computer. Plot candidate sites on USGS or OpenTopoMap topographic maps with Meshtastic-style
> short names, draw links, and get geodesic distance with true, magnetic and back bearings. Run a
> terrain profile for any link to check line of sight, earth curvature and first-Fresnel-zone
> clearance, including buildings and ridges you draw. Draw the area you need to serve and see the
> coverage holes and % covered. Export a print-ready PDF with scale bar and north arrow, or GeoJSON /
> KML. All map math runs server-side on the WGS84 ellipsoid, so results are reproducible. MIT
> licensed.

## Launch posts

**Reddit (r/meshtastic, r/Lora, r/amateurradio)**

> **LoRaMapper: an open-source planner for LoRa / Meshtastic node placement**
>
> I built a local web app to plan mesh deployments before climbing roofs. You place sites (with
> Meshtastic short names) on topo maps, link them, and for each link you get distance, true and
> magnetic bearing, and a terrain profile with Fresnel-zone clearance. Buildings and ridges can be
> added as obstacles with heights. It also shades coverage holes in an area you draw, and prints PDF
> maps for site surveys.
>
> It runs locally (Python, no account, no telemetry) and ships with synthetic demo maps around UIC in
> Chicago. MIT licensed: https://github.com/jeremyriel/loramapper
>
> It checks geometry, not a full link budget yet. Feedback welcome.

**Mastodon / X**

> LoRaMapper: map LoRa nodes for deployment planning. Range rings, true + magnetic bearings, terrain
> line of sight with Fresnel zone, coverage holes, PDF maps. Free, open source, runs locally.
> https://github.com/jeremyriel/loramapper #LoRa #Meshtastic #MeshNetworking

**LinkedIn**

> I've released LoRaMapper, an open-source tool for planning LoRa and Meshtastic mesh networks. It
> answers the questions that usually need a site visit: how far apart are these sites, which way do
> the antennas point, is there line of sight with enough Fresnel clearance, and where are the coverage
> gaps? It runs locally, uses survey-grade geodesy, and exports print-ready PDF maps for field crews.
> MIT licensed: https://github.com/jeremyriel/loramapper

## Feature bullets

- Plot sites with long names and Meshtastic short names
- Enter coordinates as DD, DMS, DDM, MGRS or UTM, or click the map
- Geodesic range rings (2 mi, 4 mi, custom)
- Links with distance and true / magnetic / back bearings
- Terrain line of sight with earth curvature and first Fresnel zone
- Obstacles (buildings, ridges, trees) with heights
- Coverage holes and % covered in any area
- USGS Topo, OpenTopoMap and satellite overlay
- Print-ready, reproducible PDF; GeoJSON and KML
- Runs locally; no account, no telemetry
