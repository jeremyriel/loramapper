"""Build render-ready geometry for a project. All map math happens here (server side)."""

from __future__ import annotations

import datetime as dt

from .geo import coords, geodesy, magnetic, obstacles as obst
from .geo.coverage import RangeCircle, coverage


def site_geometry(site: dict) -> dict:
    circles = []
    for r in sorted(site["radii_m"]):
        circles.append({
            "radius_m": r,
            "radius_mi": r / geodesy.METERS_PER_MILE,
            "ring": [[round(a, 7), round(o, 7)] for a, o in geodesy.circle(site["lat"], site["lon"], r)],
        })
    return {**site, "circles": circles, "formats": coords.formats(site["lat"], site["lon"])}


def link_geometry(link: dict, sites_by_id: dict[int, dict], obstacles: list[dict],
                  date: dt.date) -> dict | None:
    a = sites_by_id.get(link["site_a"])
    b = sites_by_id.get(link["site_b"])
    if not a or not b:
        return None
    inv = geodesy.inverse(a["lat"], a["lon"], b["lat"], b["lon"])
    mlat, mlon = geodesy.midpoint(a["lat"], a["lon"], b["lat"], b["lon"])
    decl = magnetic.declination(mlat, mlon, date)
    hits = obst.link_hits((a["lat"], a["lon"]), (b["lat"], b["lon"]), obstacles)
    return {
        **link,
        "name_a": a["name"],
        "name_b": b["name"],
        "short_a": a.get("short_name"),
        "short_b": b.get("short_name"),
        "distance_m": inv.distance_m,
        "distance_mi": inv.distance_mi,
        "distance_km": inv.distance_km,
        "true_ab": inv.az_fwd,
        "true_ba": inv.az_back,
        "declination": decl,
        "mag_ab": magnetic.true_to_magnetic(inv.az_fwd, decl),
        "mag_ba": magnetic.true_to_magnetic(inv.az_back, decl),
        "midpoint": [mlat, mlon],
        "line": [[round(la, 7), round(lo, 7)]
                 for la, lo in geodesy.line_points(a["lat"], a["lon"], b["lat"], b["lon"])],
        "obstacle_hits": hits,
    }


def project_view(project: dict, date: dt.date | None = None) -> dict:
    date = date or dt.date.today()
    sites = [site_geometry(s) for s in project["sites"]]
    by_id = {s["id"]: s for s in project["sites"]}
    links = [g for g in (link_geometry(l, by_id, project["obstacles"], date)
                         for l in project["links"]) if g]
    # declination at the centroid of all sites for the north arrow
    decl = None
    if project["sites"]:
        clat = sum(s["lat"] for s in project["sites"]) / len(project["sites"])
        clon = sum(s["lon"] for s in project["sites"]) / len(project["sites"])
        decl = magnetic.declination(clat, clon, date)
    return {
        **{k: v for k, v in project.items() if k not in ("sites", "links")},
        "sites": sites,
        "links": links,
        "declination": decl,
        "magnetic_model": magnetic.model_name(),
        "date": date.isoformat(),
    }


def project_coverage(project: dict, ring: str = "outer") -> list[dict]:
    """Coverage of each AOI using each site's outer (largest) or inner (smallest) range ring."""
    pick = max if ring == "outer" else min
    circles = [RangeCircle(s["lat"], s["lon"], pick(s["radii_m"]))
               for s in project["sites"] if s["radii_m"]]
    out = []
    for aoi in project["aois"]:
        res = coverage([tuple(p) for p in aoi["coords"]], circles)
        out.append({"aoi_id": aoi["id"], "name": aoi["name"], **res})
    return out
