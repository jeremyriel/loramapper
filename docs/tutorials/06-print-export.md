# Tutorial 6: Printing, PDF and GeoJSON / KML exchange

**Goal:** get your plan out of LoRaMapper: on paper for the field, and as files for other tools.

## 1. Frame the map

Pan and zoom until the map shows what you want printed. Choose the base layer, and optionally the
satellite overlay and its opacity. The PDF uses the same view and layers.

## 2. PDF (recommended)

In **Print & export**, choose **Letter** or **Tabloid 11×17**, **Landscape** or **Portrait**, and
press **PDF**. The server stitches map tiles at about 200 dpi, draws every overlay, and adds:

- a title block with the project, date, frequency and magnetic model;
- a scale bar valid at the map's centre latitude;
- a **true and magnetic north arrow** with the declination;
- a legend and a link table with distance, true, back and magnetic bearings, and obstacles crossed.

The same inputs always give a byte-identical PDF, so you can version-control it or compare it with
another copy. See the [example PDF](../examples/trailblazer-near-west-loop.pdf).

## 3. Browser print

**Print** uses your browser's print dialog with a print layout: map, title, legend, north arrow and
link table. It's quick, but browsers sometimes print before every tile has loaded, so use the PDF for
anything important.

## 4. GeoJSON and KML

| Button | Use it to |
|---|---|
| **GeoJSON** | back up a project or share it with a teammate (re-import with **Import GeoJSON**), or open it in QGIS |
| **KML** | fly through the plan in Google Earth |
| **Import GeoJSON** | load a plan into the current project. Plain Points become sites; Polygons and LineStrings become obstacles |

Short names travel with GeoJSON. Range rings are re-computed on import rather than trusted from the file.
