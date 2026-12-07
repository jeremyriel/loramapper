"""Terrain line-of-sight and first Fresnel zone analysis for a link.

Model (standard RF path-profile practice):
  * Path sampled at PROFILE_SAMPLES equal geodesic intervals.
  * Earth curvature applied as a bulge added to terrain:
        bulge = d1 * d2 / (2 * k * R)      k = 4/3 (standard refraction)
  * Straight LOS between antenna tips (ground + AGL height).
  * First Fresnel radius: r1 = sqrt(lambda * d1 * d2 / D)
  * Status: "blocked"  - LOS below terrain at any interior sample
            "fresnel"  - clearance < 60 % of r1 somewhere
            "clear"    - otherwise
"""

from __future__ import annotations

import math

from shapely.geometry import Point

from ..geo.geodesy import inverse, line_points, midpoint
from ..geo.local import LocalPlane

C = 299_792_458.0          # speed of light, m/s
EARTH_R = 6_371_008.8      # IUGG mean Earth radius, m
K_FACTOR = 4.0 / 3.0
PROFILE_SAMPLES = 256       # intervals; PROFILE_SAMPLES + 1 points
FRESNEL_CLEAR_FRACTION = 0.6


def earth_bulge(d1: float, d2: float, k: float = K_FACTOR) -> float:
    return d1 * d2 / (2.0 * k * EARTH_R)


def fresnel_radius(d1: float, d2: float, freq_hz: float) -> float:
    total = d1 + d2
    if total <= 0:
        return 0.0
    lam = C / freq_hz
    return math.sqrt(lam * d1 * d2 / total)


def analyze(a: tuple[float, float], b: tuple[float, float],
            ha_m: float, hb_m: float, freq_mhz: float, terrain,
            obstacles: list[dict] | None = None,
            samples: int = PROFILE_SAMPLES, k: float = K_FACTOR) -> dict:
    """a, b: (lat, lon). terrain: object with .elevations(list[(lat, lon)]).

    obstacles: polygon obstacles with optional height_m; their height is added to
    ground elevation at samples falling inside them.
    """
    inv = inverse(a[0], a[1], b[0], b[1])
    D = inv.distance_m
    pts = line_points(a[0], a[1], b[0], b[1], segments=samples)
    ground = terrain.elevations(pts)

    # obstacle heights (polygons with height only)
    extra = [0.0] * len(pts)
    obs_with_h = [o for o in (obstacles or [])
                  if o.get("geom_type") == "polygon" and (o.get("height_m") or 0) > 0
                  and len(o.get("coords", [])) >= 3]
    if obs_with_h:
        mlat, mlon = midpoint(a[0], a[1], b[0], b[1])
        plane = LocalPlane(mlat, mlon)
        polys = [(plane.polygon(o["coords"]).buffer(0), float(o["height_m"])) for o in obs_with_h]
        xy = plane.xy(pts)
        for i, (x, y) in enumerate(xy):
            p = Point(x, y)
            for poly, h in polys:
                if poly.covers(p):
                    extra[i] = max(extra[i], h)

    freq_hz = freq_mhz * 1e6
    tip_a = ground[0] + ha_m
    tip_b = ground[-1] + hb_m
    dist, terr, los, f_lo, f60 = [], [], [], [], []
    worst_ratio = math.inf
    worst_i = None
    min_clear = math.inf
    for i in range(len(pts)):
        d1 = D * i / samples
        d2 = D - d1
        t = ground[i] + extra[i] + earth_bulge(d1, d2, k)
        l = tip_a + (tip_b - tip_a) * (d1 / D if D > 0 else 0.0)
        r1 = fresnel_radius(d1, d2, freq_hz)
        dist.append(d1)
        terr.append(t)
        los.append(l)
        f_lo.append(l - r1)
        f60.append(l - FRESNEL_CLEAR_FRACTION * r1)
        if 0 < i < samples:
            c = l - t
            if c < min_clear:
                min_clear = c
            ratio = c / r1 if r1 > 0 else math.inf
            if ratio < worst_ratio:
                worst_ratio, worst_i = ratio, i

    if min_clear < 0:
        status = "blocked"
    elif worst_ratio < FRESNEL_CLEAR_FRACTION:
        status = "fresnel"
    else:
        status = "clear"

    worst = None
    if worst_i is not None:
        worst = {
            "index": worst_i,
            "distance_m": dist[worst_i],
            "lat": pts[worst_i][0],
            "lon": pts[worst_i][1],
            "clearance_m": los[worst_i] - terr[worst_i],
            "fresnel_ratio": worst_ratio,
        }
    return {
        "status": status,
        "distance_m": D,
        "freq_mhz": freq_mhz,
        "k_factor": k,
        "samples": samples,
        "ground_a_m": ground[0],
        "ground_b_m": ground[-1],
        "min_clearance_m": min_clear if min_clear != math.inf else None,
        "worst": worst,
        "profile": {
            "distance_m": dist,
            "ground_m": ground,
            "terrain_m": terr,      # ground + obstacles + earth bulge
            "los_m": los,
            "fresnel_lower_m": f_lo,
            "fresnel60_m": f60,
        },
    }
