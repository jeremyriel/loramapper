"""Circle-based coverage and gap ("hole") detection inside an area of interest."""

from __future__ import annotations

from dataclasses import dataclass

from shapely.ops import unary_union

from .geodesy import circle
from .local import LocalPlane, polygons_latlon


@dataclass(frozen=True)
class RangeCircle:
    lat: float
    lon: float
    radius_m: float


def coverage(aoi_ring: list[tuple[float, float]], circles: list[RangeCircle]) -> dict:
    """Compute AOI area, covered area and uncovered gap polygons.

    aoi_ring: closed or open ring of (lat, lon).
    """
    if len(aoi_ring) < 3:
        raise ValueError("AOI needs at least 3 vertices")
    # Deterministic origin: arithmetic mean of distinct vertices.
    ring = list(aoi_ring)
    if ring[0] == ring[-1]:
        ring = ring[:-1]
    lat0 = sum(p[0] for p in ring) / len(ring)
    lon0 = sum(p[1] for p in ring) / len(ring)
    plane = LocalPlane(lat0, lon0)

    aoi = plane.polygon(ring).buffer(0)  # buffer(0) repairs self-touching rings
    discs = [plane.polygon(circle(c.lat, c.lon, c.radius_m)) for c in circles]
    covered_all = unary_union(discs) if discs else None
    if covered_all is None or covered_all.is_empty:
        gaps = aoi
        covered_area = 0.0
    else:
        gaps = aoi.difference(covered_all)
        covered_area = aoi.intersection(covered_all).area

    aoi_area = aoi.area
    return {
        "aoi_area_m2": aoi_area,
        "covered_area_m2": covered_area,
        "gap_area_m2": gaps.area,
        "covered_pct": (100.0 * covered_area / aoi_area) if aoi_area > 0 else 0.0,
        "gaps": polygons_latlon(gaps, plane),
    }
