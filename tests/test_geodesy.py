import datetime as dt
import math

import pytest

from loramapper.geo import geodesy, magnetic


def test_inverse_jfk_lhr_geographiclib_reference():
    # GeodSolve man page example: echo 40.6 -73.8 51.6 -0.5 | GeodSolve -i
    # -> azi1 51.198882845, azi2 107.821776735, s12 5551759.400319 m
    r = geodesy.inverse(40.6, -73.8, 51.6, -0.5)
    assert r.distance_m == pytest.approx(5551759.400319, abs=1e-3)
    assert r.az_fwd == pytest.approx(51.198882845, abs=1e-6)
    # back bearing = azimuth at B toward A = azi2 + 180
    assert r.az_back == pytest.approx(107.821776735 + 180.0, abs=1e-6)


def test_inverse_jfk_sin_geographiclib_reference():
    # GeodSolve man page: 40:38:23N 073:46:44W -> 01:21:33N 103:59:22E
    # azi1 003:18:29.9, s12 15347628 m
    lat1 = 40 + 38 / 60 + 23 / 3600
    lon1 = -(73 + 46 / 60 + 44 / 3600)
    lat2 = 1 + 21 / 60 + 33 / 3600
    lon2 = 103 + 59 / 60 + 22 / 3600
    r = geodesy.inverse(lat1, lon1, lat2, lon2)
    assert r.distance_m == pytest.approx(15347628, abs=0.5)
    assert r.az_fwd == pytest.approx(3 + 18 / 60 + 29.9 / 3600, abs=0.05 / 3600)


@pytest.mark.parametrize("lat2,lon2,expected", [
    (40.1, -105.0, 0.0),     # due north
    (39.9, -105.0, 180.0),   # due south
])
def test_cardinal_bearings(lat2, lon2, expected):
    r = geodesy.inverse(40.0, -105.0, lat2, lon2)
    assert r.az_fwd == pytest.approx(expected, abs=1e-9)


def test_bearing_east_is_near_90_and_normalized():
    r = geodesy.inverse(40.0, -105.0, 40.0, -104.9)
    assert 89.9 < r.az_fwd < 90.0  # geodesic heads slightly north of east
    assert 0 <= r.az_back < 360


def test_norm_az():
    assert geodesy.norm_az(-10) == 350
    assert geodesy.norm_az(360) == 0
    assert geodesy.norm_az(720.5) == pytest.approx(0.5)


@pytest.mark.parametrize("radius_mi", [2, 4])
def test_circle_vertices_exact_radius(radius_mi):
    r = radius_mi * geodesy.METERS_PER_MILE
    ring = geodesy.circle(39.7392, -104.9903, r)
    assert len(ring) == geodesy.CIRCLE_VERTICES + 1
    assert ring[0] == ring[-1]
    for lat, lon in ring[:-1]:
        assert geodesy.inverse(39.7392, -104.9903, lat, lon).distance_m == pytest.approx(r, abs=1e-3)


def test_line_points_endpoints_and_spacing():
    pts = geodesy.line_points(39.0, -105.0, 39.5, -104.0, segments=10)
    assert len(pts) == 11
    assert pts[0] == (39.0, -105.0) and pts[-1] == (39.5, -104.0)
    total = geodesy.inverse(39.0, -105.0, 39.5, -104.0).distance_m
    for i in range(10):
        seg = geodesy.inverse(*pts[i], *pts[i + 1]).distance_m
        assert seg == pytest.approx(total / 10, rel=1e-9)


def test_midpoint_equidistant():
    m = geodesy.midpoint(39.0, -105.0, 39.5, -104.0)
    d1 = geodesy.inverse(39.0, -105.0, *m).distance_m
    d2 = geodesy.inverse(*m, 39.5, -104.0).distance_m
    assert d1 == pytest.approx(d2, abs=1e-6)


def test_determinism():
    a = geodesy.circle(45.0, 10.0, 5000.0)
    b = geodesy.circle(45.0, 10.0, 5000.0)
    assert a == b


# ---------------------------------------------------------------- magnetic

def test_magnetic_model_pinned():
    assert magnetic.model_name() == "WMM-2025"


def test_decimal_year():
    assert magnetic.decimal_year(dt.date(2025, 1, 1)) == 2025.0
    assert magnetic.decimal_year(dt.date(2025, 7, 2)) == pytest.approx(2025 + 182 / 365)


def test_declination_denver_plausible():
    # NOAA calculator gives roughly 7.5 deg E for Denver in 2025-2026.
    d = magnetic.declination(39.7392, -104.9903, dt.date(2026, 1, 1))
    assert 6.5 < d < 8.5


def test_declination_east_coast_is_west():
    d = magnetic.declination(42.36, -71.06, dt.date(2026, 1, 1))  # Boston ~14 W
    assert -15.5 < d < -12.5


def test_true_to_magnetic():
    assert magnetic.true_to_magnetic(10.0, 15.0) == pytest.approx(355.0)
    assert magnetic.true_to_magnetic(350.0, -15.0) == pytest.approx(5.0)
