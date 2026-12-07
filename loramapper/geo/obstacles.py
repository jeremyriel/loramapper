"""Intersection of link geodesics with user-drawn obstacles."""

from __future__ import annotations

from .geodesy import line_points, midpoint
from .local import LocalPlane


def link_hits(a: tuple[float, float], b: tuple[float, float], obstacles: list[dict]) -> list[dict]:
    """Return obstacles whose geometry intersects the geodesic A-B.

    obstacles: dicts with keys id, name, kind, geom_type ("polygon"|"line"),
    coords [[lat, lon], ...].
    """
    if not obstacles:
        return []
    mlat, mlon = midpoint(a[0], a[1], b[0], b[1])
    plane = LocalPlane(mlat, mlon)
    link = plane.line(line_points(a[0], a[1], b[0], b[1]))
    hits = []
    for ob in obstacles:
        coords = ob["coords"]
        if ob["geom_type"] == "polygon":
            if len(coords) < 3:
                continue
            g = plane.polygon(coords).buffer(0)
        else:
            if len(coords) < 2:
                continue
            g = plane.line(coords)
        if link.intersects(g):
            inter = link.intersection(g)
            hits.append({
                "id": ob["id"],
                "name": ob.get("name") or "",
                "kind": ob.get("kind") or "other",
                "length_in_m": float(inter.length),
            })
    return hits
