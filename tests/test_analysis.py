import math

import pytest

from loramapper.geo import geodesy
from loramapper.geo.coverage import RangeCircle, coverage
from loramapper.geo.obstacles import link_hits
from loramapper.terrain import profile


# ---------------------------------------------------------------- Fresnel / bulge

def test_fresnel_matches_rule_of_thumb():
    # r = 17.32 * sqrt(d1*d2 / (f*D))  with km, GHz -> metres
    d1 = d2 = 5000.0
    r = profile.fresnel_radius(d1, d2, 915e6)
    thumb = 17.32 * math.sqrt((5 * 5) / (0.915 * 10))
    assert r == pytest.approx(thumb, rel=1e-3)
    assert r == pytest.approx(28.62, abs=0.01)


def test_earth_bulge_midpoint_10km():
    b = profile.earth_bulge(5000.0, 5000.0)
    assert b == pytest.approx(25e6 / (2 * (4 / 3) * 6_371_008.8))
    assert b == pytest.approx(1.4715, abs=1e-3)


class FlatTerrain:
    def __init__(self, h=0.0, ridge=None):
        self.h = h
        self.ridge = ridge  # (lon_min, lon_max, height)

    def elevations(self, pts):
        out = []
        for lat, lon in pts:
            e = self.h
            if self.ridge and self.ridge[0] <= lon <= self.ridge[1]:
                e += self.ridge[2]
            out.append(e)
        return out


A = (40.0, -105.0)
B = geodesy.direct(40.0, -105.0, 90.0, 10_000.0)


def test_profile_fresnel_obstructed_on_flat_with_low_antennas():
    r = profile.analyze(A, B, 10, 10, 915, FlatTerrain())
    assert r["status"] == "fresnel"
    assert r["min_clearance_m"] == pytest.approx(10 - 1.4715, abs=0.01)
    assert len(r["profile"]["distance_m"]) == profile.PROFILE_SAMPLES + 1


def test_profile_clear_with_tall_masts():
    r = profile.analyze(A, B, 40, 40, 915, FlatTerrain())
    assert r["status"] == "clear"


def test_profile_blocked_by_ridge():
    mid_lon = geodesy.midpoint(*A, *B)[1]
    r = profile.analyze(A, B, 10, 10, 915, FlatTerrain(ridge=(mid_lon - 0.005, mid_lon + 0.005, 50)))
    assert r["status"] == "blocked"


def test_profile_obstacle_height_blocks():
    m = geodesy.midpoint(*A, *B)
    box = [(m[0] - 0.01, m[1] - 0.002), (m[0] - 0.01, m[1] + 0.002),
           (m[0] + 0.01, m[1] + 0.002), (m[0] + 0.01, m[1] - 0.002)]
    obs = [{"geom_type": "polygon", "coords": box, "height_m": 30}]
    r = profile.analyze(A, B, 15, 15, 915, FlatTerrain(), obs)
    assert r["status"] == "blocked"


def test_profile_deterministic():
    r1 = profile.analyze(A, B, 10, 12, 915, FlatTerrain())
    r2 = profile.analyze(A, B, 10, 12, 915, FlatTerrain())
    assert r1 == r2


# ---------------------------------------------------------------- obstacles

def test_link_hits_polygon_and_line():
    m = geodesy.midpoint(*A, *B)
    poly = {"id": 1, "name": "Barn", "kind": "building", "geom_type": "polygon",
            "coords": [(m[0] - 0.001, m[1] - 0.001), (m[0] - 0.001, m[1] + 0.001),
                       (m[0] + 0.001, m[1] + 0.001), (m[0] + 0.001, m[1] - 0.001)]}
    line = {"id": 2, "name": "Ridge", "kind": "ridge", "geom_type": "line",
            "coords": [(m[0] - 0.05, m[1]), (m[0] + 0.05, m[1])]}
    away = {"id": 3, "name": "Far", "kind": "trees", "geom_type": "polygon",
            "coords": [(41, -100), (41, -99.9), (41.1, -99.9)]}
    hits = link_hits(A, B, [poly, line, away])
    assert [h["id"] for h in hits] == [1, 2]
    assert hits[0]["length_in_m"] == pytest.approx(geodesy.inverse(m[0], m[1] - 0.001, m[0], m[1] + 0.001).distance_m, rel=0.02)


# ---------------------------------------------------------------- coverage

def _square(center, half_m):
    lat, lon = center
    n = geodesy.direct(lat, lon, 0, half_m)[0]
    s = geodesy.direct(lat, lon, 180, half_m)[0]
    e = geodesy.direct(lat, lon, 90, half_m)[1]
    w = geodesy.direct(lat, lon, 270, half_m)[1]
    return [(s, w), (s, e), (n, e), (n, w)]


def test_coverage_single_circle_in_square():
    c = (40.0, -105.0)
    res = coverage(_square(c, 5000), [RangeCircle(*c, 3000)])
    polygon_area = 0.5 * 360 * 3000 ** 2 * math.sin(math.radians(1))
    assert res["covered_area_m2"] == pytest.approx(polygon_area, rel=1e-3)
    assert res["aoi_area_m2"] == pytest.approx(10_000 ** 2, rel=5e-3)
    assert res["gaps"] and res["covered_pct"] == pytest.approx(100 * polygon_area / res["aoi_area_m2"], rel=1e-9)


def test_coverage_full():
    c = (40.0, -105.0)
    res = coverage(_square(c, 1000), [RangeCircle(*c, 3000)])
    assert res["gaps"] == []
    assert res["covered_pct"] == pytest.approx(100.0)


def test_coverage_none():
    res = coverage(_square((40.0, -105.0), 1000), [])
    assert res["covered_pct"] == 0.0
    assert len(res["gaps"]) == 1
