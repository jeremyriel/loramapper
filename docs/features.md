# Features

Every screenshot below comes from the app itself, captured by `scripts/capture.py` with the synthetic
Chicago / TRAILblazer demo data.

- [Sites and short codes](#sites-and-short-codes)
- [Coordinate input](#coordinate-input)
- [Range rings](#range-rings)
- [Links and bearings](#links-and-bearings)
- [Terrain line of sight and Fresnel zone](#terrain-line-of-sight-and-fresnel-zone)
- [Obstacles](#obstacles)
- [Coverage holes](#coverage-holes)
- [Measure tool](#measure-tool)
- [Map layers](#map-layers)
- [PDF export and printing](#pdf-export-and-printing)
- [GeoJSON and KML](#geojson-and-kml)
- [Projects and demo maps](#projects-and-demo-maps)

## Sites and short codes

![Overview of the UIC campus demo map](screenshots/01-overview-uic-campus.png)

A site is a candidate or installed node. Each one has:

- a **long name** (e.g. "TRAILblazer UIC Hub");
- an optional **short name** of up to 4 letters or digits, as on Meshtastic devices (e.g. `TBUC`);
- one or more range rings;
- an antenna height above ground, used by the terrain profile.

Map labels show the short code and long name. When you zoom out they shrink to just the short code, so
dense maps stay readable. Drag a site's ✕ to move it.

![Site list with TB short codes](screenshots/03-site-list-short-codes.png)

## Coordinate input

![Adding a site with a DMS coordinate](screenshots/02-add-site-coordinate-formats.png)

Type a location in any common format and LoRaMapper shows it back in all of them as you type:

| Format | Example (TRAILblazer UIC Hub) |
|---|---|
| Decimal degrees | `41.87395, -87.65105` |
| Degrees, minutes, seconds | `41°52'26.2"N 87°39'03.8"W` |
| Degrees, decimal minutes | `41°52.437'N 87°39.063'W` |
| MGRS | `16T DM 45975 35986` |
| UTM | `16T 445975 4635986` or `16 north 445975 4635986` |

Or press **Pick on map** and click. The parser is strict: ambiguous input is rejected, never guessed.

## Range rings

![Range rings along the lakefront](screenshots/04-range-circles-lakefront.png)

Choose 2 mi, 4 mi and/or a custom radius per site. The rings are geodesic circles: every vertex is the
exact radius from the site on the WGS84 ellipsoid. They are not Web-Mercator circles, which stretch
with latitude.

## Links and bearings

![Links with bearing labels and the link table](screenshots/05-links-bearings-table.png)

Pick A → B and press **Link**, or use **Link by clicking sites**. Each link shows:

- distance in miles and kilometres;
- **true bearing** A → B and back bearing B → A;
- **magnetic bearing**, using WMM2025 at the link midpoint for today's date;
- a warning if the link crosses an obstacle.

The table uses short codes. ⇄ reverses the direction.

## Terrain line of sight and Fresnel zone

Press **LOS** on any link to see its terrain profile. The profile includes:

- earth curvature (k = 4/3);
- the first Fresnel zone at the project frequency (915, 868 or 433 MHz);
- each end's antenna height;
- the heights of any obstacles the link crosses.

The worst point is marked on the map.

| Clear | Blocked | Fresnel obstructed |
|---|---|---|
| ![Clear link](screenshots/06-los-clear.png) | ![Blocked link](screenshots/07-los-blocked-by-highrises.png) | ![Fresnel-limited link](screenshots/08-los-fresnel-limited.png) |
| UIC Hub → West Loop, 0.70 mi | UIC Hub → Loop Relay, through a 591 ft high-rise block | Cicero → Midway, 4.06 mi, 59 % of F1 clear |

## Obstacles

![A link crossing an obstacle gets an amber halo](screenshots/09-obstacles-link-warning.png)

Draw polygons, rectangles or ridge lines, and give each a type and an optional height above ground. Any
link that crosses an obstacle gets an amber halo and a warning in the table. The obstacle's height
feeds into the terrain profile.

| Naming a new obstacle | Editing shapes on the map |
|---|---|
| ![Obstacle dialog](screenshots/10-draw-obstacle-dialog.png) | ![Edit shapes](screenshots/11-edit-shapes.png) |

## Coverage holes

![Coverage holes over the Chicago service area](screenshots/12-coverage-holes-metro.png)

Draw an area of interest. LoRaMapper hatches every part of it that is outside all sites' outer (or
inner) range rings and shows the % covered and the gap area. The calculation uses shapely in a local
equal-distance projection, not screen pixels.

## Measure tool

![Measuring distance and bearing](screenshots/13-measure-tool.png)

Click **Measure**, then any two points, to get the geodesic distance and the true and magnetic bearing.
This is handy for rangefinding to a landmark you can see from a site.

## Map layers

| Satellite overlay at 60 % | OpenTopoMap base |
|---|---|
| ![Satellite overlay](screenshots/14-satellite-overlay.png) | ![OpenTopoMap](screenshots/15-opentopomap-base.png) |

The default base map is **USGS Topo** (US only), with **OpenTopoMap** for anywhere in the world. You
can add a satellite overlay, either Esri World Imagery or USGS Imagery, with its own opacity slider.
Range rings and bearing labels can be toggled.

## PDF export and printing

![PDF export](screenshots/16-pdf-export.png)

**PDF** renders the current view on the server at about 200 dpi. The page has:

- a title block;
- a scale bar;
- a true and magnetic north arrow with the declination;
- a legend;
- a link table.

The output is reproducible: identical inputs produce a byte-identical file.
[Example PDF](examples/trailblazer-near-west-loop.pdf).

**Print** uses the browser's print layout instead:

| Export panel | Browser print layout |
|---|---|
| ![Export panel](screenshots/17-print-export-panel.png) | ![Browser print layout](screenshots/18-browser-print-layout.png) |

## GeoJSON and KML

- **GeoJSON export** includes sites (with short names and all coordinate formats), range rings, links
  with bearings, obstacles and areas of interest.
- **GeoJSON import** restores a full plan. A plain GeoJSON file also works: Points become sites, and
  Polygons and LineStrings become obstacles.
- **KML export** opens in Google Earth.

## Projects and demo maps

![Loading the demo maps](screenshots/19-load-demo-maps.png)

Keep any number of projects, each with its own frequency. **Load Chicago demo maps** adds the four
synthetic TRAILblazer maps at any time. They are fictional sample data for learning the tool.
