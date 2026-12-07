import pytest

from loramapper.geo import coords
from loramapper.geo.coords import CoordError

DEN = (39.7392, -104.9903)


@pytest.mark.parametrize("text,fmt", [
    ("39.7392, -104.9903", "dd"),
    ("39.7392 -104.9903", "dd"),
    ("39.7392N 104.9903W", "dd"),
    ("N39.7392 W104.9903", "dd"),
    ("104.9903W 39.7392N", "dd"),
    ("39 44.352N 104 59.418W", "ddm"),
    ("N39°44.352' W104°59.418'", "ddm"),
])
def test_dd_and_ddm(text, fmt):
    p = coords.parse(text)
    assert p.fmt == fmt
    assert p.lat == pytest.approx(DEN[0], abs=1e-6)
    assert p.lon == pytest.approx(DEN[1], abs=1e-6)


@pytest.mark.parametrize("text", [
    "39°44'21.12\"N 104°59'25.08\"W",
    "39 44 21.12 N 104 59 25.08 W",
    "39°44′21.12″N, 104°59′25.08″W",
    "39°44'21.12\" -104°59'25.08\"",
])
def test_dms(text):
    p = coords.parse(text)
    assert p.fmt == "dms"
    assert p.lat == pytest.approx(39 + 44 / 60 + 21.12 / 3600, abs=1e-9)
    assert p.lon == pytest.approx(-(104 + 59 / 60 + 25.08 / 3600), abs=1e-9)


def test_mgrs_roundtrip():
    m = coords.to_mgrs(*DEN)
    p = coords.parse(m)
    assert p.fmt == "mgrs"
    # 1 m precision square, SW corner
    assert abs(p.lat - DEN[0]) < 2e-5 and abs(p.lon - DEN[1]) < 2e-5
    assert coords.parse(m.replace(" ", "")).lat == p.lat


def test_mgrs_reduced_precision():
    p = coords.parse("13S ED 0 9")
    assert p.fmt == "mgrs"


def test_utm_roundtrip():
    u = coords.to_utm(*DEN)
    assert u.startswith("13S ")
    p = coords.parse(u)
    assert p.fmt == "utm"
    assert p.lat == pytest.approx(DEN[0], abs=1e-5)
    assert p.lon == pytest.approx(DEN[1], abs=1e-5)


def test_utm_hemisphere_form():
    zone, e, n = 13, 500000, 4400000
    p1 = coords.parse(f"{zone} north {e} {n}")
    p2 = coords.parse(f"{zone}S {e} {n}")  # band S (northern hemisphere)
    assert p1.lat == pytest.approx(p2.lat) and p1.lon == pytest.approx(p2.lon)
    p3 = coords.parse(f"{zone} south {e} {n}")
    assert p3.lat < 0


def test_mgrs_outside_band_rejected():
    with pytest.raises(CoordError):
        coords.parse("13S DE 01234 56789")  # square DE does not exist in band S of zone 13


def test_utm_band_mismatch_rejected():
    with pytest.raises(CoordError, match="band"):
        coords.parse("13T 500000 4400000")  # 39.7N is band S, not T


@pytest.mark.parametrize("bad", [
    "", "hello", "91, 0", "0, 181", "39 61 0 N 104 0 0 W",
    "-39.5S 104W", "39.5N 104.5N", "39.5, -104 30",
])
def test_rejects(bad):
    with pytest.raises(CoordError):
        coords.parse(bad)


def test_to_dms_no_60_seconds():
    assert coords.to_dms(39.99999999, True) == "40°00'00.0\"N"
    assert coords.to_dms(-104.5, False) == "104°30'00.0\"W"


def test_formats_keys():
    f = coords.formats(*DEN)
    assert set(f) == {"dd", "dms", "mgrs", "utm"}
    assert f["dd"] == "39.739200, -104.990300"
