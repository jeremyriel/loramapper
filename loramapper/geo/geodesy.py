"""Geodesic math on the WGS84 ellipsoid.

Single source of truth for every distance, bearing, circle and line the app
draws. Uses pyproj.Geod (Karney's algorithms, accurate to ~15 nm) - no
spherical/haversine approximations anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass

from pyproj import Geod

GEOD = Geod(ellps="WGS84")

METERS_PER_MILE = 1609.344
METERS_PER_KM = 1000.0
METERS_PER_FOOT = 0.3048

CIRCLE_VERTICES = 360  # 1 degree azimuth steps
LINE_SEGMENTS = 128     # densification of drawn link lines


def norm_az(az: float) -> float:
    """Normalize an azimuth to [0, 360)."""
    a = az % 360.0
    # -0.0 % 360 -> 0.0 but 359.9999999999 rounding can yield 360.0
    return 0.0 if a >= 360.0 else a


@dataclass(frozen=True)
class Inverse:
    distance_m: float
    az_fwd: float   # true bearing at A toward B, [0,360)
    az_back: float  # true bearing at B toward A, [0,360)

    @property
    def distance_mi(self) -> float:
        return self.distance_m / METERS_PER_MILE

    @property
    def distance_km(self) -> float:
        return self.distance_m / METERS_PER_KM


def inverse(lat1: float, lon1: float, lat2: float, lon2: float) -> Inverse:
    """Distance and true bearings between two points (geodesic inverse problem)."""
    az12, az21, dist = GEOD.inv(lon1, lat1, lon2, lat2)
    # pyproj's az21 is the azimuth at point 2 pointing back toward point 1.
    return Inverse(distance_m=float(dist), az_fwd=norm_az(az12), az_back=norm_az(az21))


def direct(lat: float, lon: float, az: float, dist_m: float) -> tuple[float, float]:
    """Point reached from (lat, lon) travelling dist_m along azimuth az."""
    lon2, lat2, _ = GEOD.fwd(lon, lat, az, dist_m)
    return float(lat2), float(lon2)


def line_points(lat1: float, lon1: float, lat2: float, lon2: float,
                segments: int = LINE_SEGMENTS) -> list[tuple[float, float]]:
    """Geodesic between A and B as segments+1 (lat, lon) points incl. endpoints."""
    if segments < 1:
        raise ValueError("segments must be >= 1")
    mid = GEOD.npts(lon1, lat1, lon2, lat2, segments - 1) if segments > 1 else []
    pts = [(lat1, lon1)] + [(float(la), float(lo)) for lo, la in mid] + [(lat2, lon2)]
    return pts


def midpoint(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    inv = inverse(lat1, lon1, lat2, lon2)
    return direct(lat1, lon1, inv.az_fwd, inv.distance_m / 2.0)


def circle(lat: float, lon: float, radius_m: float,
           vertices: int = CIRCLE_VERTICES) -> list[tuple[float, float]]:
    """Geodesic circle (all vertices exactly radius_m from center), closed ring."""
    if radius_m <= 0:
        raise ValueError("radius must be positive")
    n = vertices
    lons = [lon] * n
    lats = [lat] * n
    azs = [360.0 * i / n for i in range(n)]
    dists = [radius_m] * n
    out_lon, out_lat, _ = GEOD.fwd(lons, lats, azs, dists)
    ring = [(float(a), float(o)) for a, o in zip(out_lat, out_lon)]
    ring.append(ring[0])
    return ring
