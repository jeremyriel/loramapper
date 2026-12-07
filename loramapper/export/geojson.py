"""GeoJSON export/import. Coordinates are [lon, lat] per RFC 7946."""

from __future__ import annotations

from ..db import normalize_short_name


def _ll(ring):
    return [[p[1], p[0]] for p in ring]


def _closed(ring):
    ring = list(ring)
    return ring if ring and ring[0] == ring[-1] else ring + ring[:1]


def export(view: dict, project: dict) -> dict:
    feats = []
    for s in view["sites"]:
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [s["lon"], s["lat"]]},
            "properties": {"loramapper": "site", "site_id": s["id"], "name": s["name"],
                           "short_name": s.get("short_name"),
                           "radii_m": s["radii_m"], "antenna_m": s["antenna_m"],
                           "notes": s["notes"], **{f"coord_{k}": v for k, v in s["formats"].items()}},
        })
        for c in s["circles"]:
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [_ll(c["ring"])]},
                "properties": {"loramapper": "range", "site_id": s["id"], "name": f"{s['name']} {c['radius_mi']:.2f} mi",
                               "radius_m": c["radius_m"]},
            })
    for l in view["links"]:
        feats.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": _ll(l["line"])},
            "properties": {"loramapper": "link", "site_a": l["site_a"], "site_b": l["site_b"],
                           "name": f"{l['name_a']} - {l['name_b']}",
                           "distance_m": round(l["distance_m"], 3),
                           "true_bearing_ab": round(l["true_ab"], 4),
                           "true_bearing_ba": round(l["true_ba"], 4),
                           "magnetic_bearing_ab": round(l["mag_ab"], 4),
                           "magnetic_bearing_ba": round(l["mag_ba"], 4),
                           "declination": round(l["declination"], 4),
                           "obstacles": [h["name"] for h in l["obstacle_hits"]]},
        })
    for o in project["obstacles"]:
        geom = ({"type": "Polygon", "coordinates": [_ll(_closed(o["coords"]))]}
                if o["geom_type"] == "polygon" else {"type": "LineString", "coordinates": _ll(o["coords"])})
        feats.append({"type": "Feature", "geometry": geom,
                      "properties": {"loramapper": "obstacle", "name": o["name"], "kind": o["kind"],
                                     "height_m": o["height_m"]}})
    for a in project["aois"]:
        feats.append({"type": "Feature",
                      "geometry": {"type": "Polygon", "coordinates": [_ll(_closed(a["coords"]))]},
                      "properties": {"loramapper": "aoi", "name": a["name"]}})
    return {"type": "FeatureCollection", "name": project["name"],
            "properties": {"freq_mhz": project["freq_mhz"], "date": view["date"],
                           "magnetic_model": view["magnetic_model"]},
            "features": feats}


def _short(v) -> str | None:
    try:
        return normalize_short_name(str(v)) if v is not None else None
    except ValueError:
        return None  # invalid short names are dropped, the site is still imported


def parse_import(fc: dict) -> dict:
    """Extract sites/links/obstacles/aois from a GeoJSON FeatureCollection.

    Plain Point features without LoRaMapper properties are imported as sites;
    plain Polygons/LineStrings as obstacles.
    """
    if fc.get("type") != "FeatureCollection":
        raise ValueError("Expected a GeoJSON FeatureCollection")
    sites, links, obstacles, aois = [], [], [], []
    for f in fc.get("features", []):
        g = f.get("geometry") or {}
        p = f.get("properties") or {}
        kind = p.get("loramapper", p.get("loramap"))  # pre-1.0 files used "loramap"
        gt = g.get("type")
        c = g.get("coordinates")
        if kind == "range":
            continue  # derived data, recomputed
        if gt == "Point" and kind in (None, "site"):
            sites.append({"ref": p.get("site_id"), "name": str(p.get("name") or f"Site {len(sites) + 1}"),
                          "short_name": _short(p.get("short_name")),
                          "lat": float(c[1]), "lon": float(c[0]),
                          "radii_m": [float(r) for r in p.get("radii_m", [3218.688, 6437.376])],
                          "antenna_m": float(p.get("antenna_m", 3.0)), "notes": str(p.get("notes", ""))})
        elif kind == "link":
            links.append((p.get("site_a"), p.get("site_b")))
        elif kind == "aoi" and gt == "Polygon":
            aois.append({"name": p.get("name") or "Area of interest",
                         "coords": [[pt[1], pt[0]] for pt in c[0]]})
        elif gt in ("Polygon", "LineString"):
            ring = c[0] if gt == "Polygon" else c
            obstacles.append({"name": str(p.get("name") or ""), "kind": str(p.get("kind") or "other"),
                              "geom_type": "polygon" if gt == "Polygon" else "line",
                              "coords": [[pt[1], pt[0]] for pt in ring],
                              "height_m": p.get("height_m")})
    return {"sites": sites, "links": links, "obstacles": obstacles, "aois": aois}
