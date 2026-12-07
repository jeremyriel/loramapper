"""Local azimuthal-equidistant projection for planar set operations.

Shapely works in a plane. Projecting lat/lon into an AEQD plane centred on the
area of interest keeps distances from the centre exact and distortion tiny at
LoRa scales (tens of km), so unions/differences/intersections are reliable.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from functools import lru_cache

from pyproj import Transformer
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
import numpy as np
import shapely


@lru_cache(maxsize=64)
def _transformers(lat0: float, lon0: float) -> tuple[Transformer, Transformer]:
    crs = f"+proj=aeqd +lat_0={lat0!r} +lon_0={lon0!r} +datum=WGS84 +units=m +no_defs"
    fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    return fwd, inv


class LocalPlane:
    def __init__(self, lat0: float, lon0: float):
        # round the origin so equal inputs always hit the same cached transformer
        self.lat0 = round(lat0, 9)
        self.lon0 = round(lon0, 9)
        self._fwd, self._inv = _transformers(self.lat0, self.lon0)

    def xy(self, latlons: Iterable[Sequence[float]]) -> list[tuple[float, float]]:
        pts = list(latlons)
        lons = [p[1] for p in pts]
        lats = [p[0] for p in pts]
        xs, ys = self._fwd.transform(lons, lats)
        return list(zip(xs, ys))

    def polygon(self, ring: Iterable[Sequence[float]]) -> Polygon:
        return Polygon(self.xy(ring))

    def line(self, pts: Iterable[Sequence[float]]) -> LineString:
        return LineString(self.xy(pts))

    def to_latlon(self, geom: BaseGeometry) -> BaseGeometry:
        """Return geometry with coordinates as (lon, lat) - GeoJSON order."""
        def _inv(xy: np.ndarray) -> np.ndarray:
            lon, lat = self._inv.transform(xy[:, 0], xy[:, 1])
            return np.column_stack([lon, lat])
        return shapely.transform(geom, _inv)


def polygons_latlon(geom: BaseGeometry, plane: LocalPlane) -> list[list[list[list[float]]]]:
    """Polygon/MultiPolygon in plane -> list of polygons, each a list of rings of [lat, lon]."""
    if geom.is_empty:
        return []
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else (
        [geom] if isinstance(geom, Polygon) else [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
    )
    out = []
    for p in polys:
        ll = plane.to_latlon(p)
        rings = [ll.exterior] + list(ll.interiors)
        out.append([[[round(lat, 7), round(lon, 7)] for lon, lat in r.coords] for r in rings])
    return out
