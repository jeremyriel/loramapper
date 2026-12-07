"""Strict, deterministic coordinate parsing and formatting.

Supported inputs (case-insensitive, whitespace tolerant):

  Decimal degrees   "39.7392, -104.9903"   "39.7392N 104.9903W"
  Deg-dec-minutes   "39 44.352N 104 59.418W"   "N39°44.352' W104°59.418'"
  Deg-min-sec       "39°44'21.1\"N 104°59'25.1\"W"   "39 44 21.1 N 104 59 25.1 W"
  MGRS              "13S DE 01234 56789"   "13SDE0123456789"
  UTM               "13S 501234 4398765"   (letter = latitude band C-X)
                    "13 north 501234 4398765" / "13 south ..." (explicit hemisphere)

Anything that does not match exactly one grammar is rejected with an error
message. Nothing is guessed.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass
from functools import lru_cache

import mgrs as _mgrs
from pyproj import Transformer

_MGRS = _mgrs.MGRS()


class CoordError(ValueError):
    pass


@dataclass(frozen=True)
class Parsed:
    lat: float
    lon: float
    fmt: str  # "dd" | "ddm" | "dms" | "mgrs" | "utm"


# ---------------------------------------------------------------- helpers

def _check_range(lat: float, lon: float) -> None:
    if not (-90.0 <= lat <= 90.0):
        raise CoordError(f"Latitude {lat} out of range [-90, 90]")
    if not (-180.0 <= lon <= 180.0):
        raise CoordError(f"Longitude {lon} out of range [-180, 180]")


def _normalize(text: str) -> str:
    s = text.strip()
    # unify unicode symbols
    s = (s.replace("′", "'").replace("’", "'").replace("‘", "'")
           .replace("″", '"').replace("”", '"').replace("“", '"')
           .replace("''", '"').replace("º", "°").replace("˚", "°"))
    return s


# ---------------------------------------------------------------- angular (DD / DDM / DMS)

_NUM = r"\d+(?:\.\d+)?"
# One angle: optional leading hemisphere, optional sign, deg [min [sec]], optional trailing hemisphere
_ANGLE = (
    rf"(?P<{{p}}h1>[NSEW])?\s*(?P<{{p}}sign>[-+])?\s*"
    rf"(?P<{{p}}d>{_NUM})\s*°?\s*"
    rf"(?:(?P<{{p}}m>{_NUM})\s*'?\s*"
    rf"(?:(?P<{{p}}s>{_NUM})\s*\"?\s*)?)?"
    rf"(?P<{{p}}h2>[NSEW])?"
)
_PAIR_RE = re.compile(
    r"^\s*" + _ANGLE.format(p="a") + r"\s*[,;/ ]\s*" + _ANGLE.format(p="b") + r"\s*$",
    re.IGNORECASE,
)


def _angle_value(m: re.Match, p: str) -> tuple[float, str | None, str]:
    h1, h2 = m.group(p + "h1"), m.group(p + "h2")
    if h1 and h2:
        raise CoordError("Hemisphere letter given twice for one coordinate")
    hemi = (h1 or h2 or "").upper() or None
    sign = m.group(p + "sign")
    if hemi and sign == "-":
        raise CoordError("Use either a minus sign or a hemisphere letter, not both")
    d_s, m_s, s_s = m.group(p + "d"), m.group(p + "m"), m.group(p + "s")
    d = float(d_s)
    kind = "dd"
    if m_s is not None:
        if "." in d_s:
            raise CoordError("Degrees must be whole when minutes are given")
        mi = float(m_s)
        if mi >= 60:
            raise CoordError(f"Minutes {mi} must be < 60")
        d += mi / 60.0
        kind = "ddm"
        if s_s is not None:
            if "." in m_s:
                raise CoordError("Minutes must be whole when seconds are given")
            se = float(s_s)
            if se >= 60:
                raise CoordError(f"Seconds {se} must be < 60")
            d += se / 3600.0
            kind = "dms"
    if sign == "-" or hemi in ("S", "W"):
        d = -d
    return d, hemi, kind


def _parse_angular(s: str) -> Parsed | None:
    m = _PAIR_RE.match(s)
    if not m:
        return None
    a, ha, ka = _angle_value(m, "a")
    b, hb, kb = _angle_value(m, "b")
    if ka != kb:
        raise CoordError("Latitude and longitude must use the same format")
    if ha in ("E", "W") or hb in ("N", "S"):
        # Allow "104W 39N" ordering only when both letters are present.
        if ha in ("E", "W") and hb in ("N", "S"):
            a, b = b, a
        else:
            raise CoordError("Hemisphere letters do not match latitude, longitude order")
    _check_range(a, b)
    return Parsed(a, b, ka)


# ---------------------------------------------------------------- MGRS

_MGRS_RE = re.compile(r"^\s*(\d{1,2})\s*([C-HJ-NP-X])\s*([A-HJ-NP-Z]{2})\s*(\d*)\s*(\d*)\s*$", re.I)


def _parse_mgrs(s: str) -> Parsed | None:
    m = _MGRS_RE.match(s)
    if not m:
        return None
    zone, band, sq, e, n = m.groups()
    digits = e + n
    if len(digits) % 2 or len(digits) > 10:
        raise CoordError("MGRS easting/northing must have equal digit counts (0-5 each)")
    if e and n and len(e) != len(n):
        raise CoordError("MGRS easting and northing must have the same number of digits")
    z = int(zone)
    if not 1 <= z <= 60:
        raise CoordError("MGRS zone must be 1-60")
    half = len(digits) // 2
    # pad to 1 m precision (south-west corner of the stated precision square, per MGRS convention)
    e_full = digits[:half].ljust(5, "0")
    n_full = digits[half:].ljust(5, "0")
    ref = f"{z:02d}{band.upper()}{sq.upper()}{e_full}{n_full}"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # mgrs warns (not raises) on out-of-band squares
            lat, lon = _MGRS.toLatLon(ref)
    except Exception as exc:  # mgrs raises generic errors / promoted warnings
        raise CoordError(f"Invalid MGRS reference: {exc}") from exc
    _check_range(lat, lon)
    return Parsed(float(lat), float(lon), "mgrs")


# ---------------------------------------------------------------- UTM

_UTM_BAND_RE = re.compile(r"^\s*(\d{1,2})\s*([C-HJ-NP-X])\s+(\d{1,7}(?:\.\d+)?)\s*m?E?\s*[, ]\s*(\d{1,8}(?:\.\d+)?)\s*m?N?\s*$", re.I)
_UTM_HEMI_RE = re.compile(r"^\s*(\d{1,2})\s*(north|south)\s+(\d{1,7}(?:\.\d+)?)\s*m?E?\s*[, ]\s*(\d{1,8}(?:\.\d+)?)\s*m?N?\s*$", re.I)

_BANDS = "CDEFGHJKLMNPQRSTUVWX"


def band_for_lat(lat: float) -> str:
    if lat < -80 or lat > 84:
        raise CoordError("Latitude outside UTM coverage (-80 to 84)")
    i = int((lat + 80) // 8)
    return _BANDS[min(i, len(_BANDS) - 1)]


@lru_cache(maxsize=128)
def _utm_transformer(zone: int, south: bool, inverse: bool) -> Transformer:
    epsg = (32700 if south else 32600) + zone
    if inverse:
        return Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


def _parse_utm(s: str) -> Parsed | None:
    m = _UTM_BAND_RE.match(s)
    band = None
    if m:
        zone, band, e, n = m.groups()
        band = band.upper()
        south = band < "N"
    else:
        m = _UTM_HEMI_RE.match(s)
        if not m:
            return None
        zone, hemi, e, n = m.groups()
        south = hemi.lower() == "south"
    z = int(zone)
    if not 1 <= z <= 60:
        raise CoordError("UTM zone must be 1-60")
    lon, lat = _utm_transformer(z, south, True).transform(float(e), float(n))
    _check_range(lat, lon)
    if band is not None and band_for_lat(lat) != band:
        raise CoordError(
            f"UTM northing gives latitude {lat:.4f}, which is band {band_for_lat(lat)}, "
            f"not band {band}. Use 'zone north|south easting northing' for hemisphere form."
        )
    return Parsed(float(lat), float(lon), "utm")


# ---------------------------------------------------------------- public API

def parse(text: str) -> Parsed:
    if not text or not text.strip():
        raise CoordError("Empty coordinate")
    s = _normalize(text)
    # Grid formats first: they start with a zone number followed by a letter/word,
    # which cannot be confused with an angular pair.
    for fn in (_parse_mgrs, _parse_utm, _parse_angular):
        r = fn(s)
        if r is not None:
            return r
    raise CoordError(
        "Unrecognized coordinate. Examples: '39.7392, -104.9903', "
        "'39°44\\'21\"N 104°59\\'25\"W', '13S DE 01234 56789', '13S 501234 4398765'"
    )


def to_dms(value: float, is_lat: bool, sec_decimals: int = 1) -> str:
    hemi = ("N" if value >= 0 else "S") if is_lat else ("E" if value >= 0 else "W")
    scale = 10 ** sec_decimals
    # integer arithmetic on tenths of a second avoids 59.99" -> 60.0" artefacts
    total = round(abs(value) * 3600 * scale)
    d, rem = divmod(total, 3600 * scale)
    mnt, sec = divmod(rem, 60 * scale)
    sec_str = f"{sec / scale:0{3 + sec_decimals}.{sec_decimals}f}"
    width = 2 if is_lat else 3
    return f"{d:0{width}d}°{mnt:02d}'{sec_str}\"{hemi}"


def to_mgrs(lat: float, lon: float) -> str:
    raw = _MGRS.toMGRS(lat, lon, MGRSPrecision=5)
    if isinstance(raw, bytes):
        raw = raw.decode()
    m = re.match(r"^(\d{1,2}[A-Z])([A-Z]{2})(\d{5})(\d{5})$", raw)
    return f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}" if m else raw


def to_utm(lat: float, lon: float) -> str:
    zone = utm_zone(lat, lon)
    south = lat < 0
    e, n = _utm_transformer(zone, south, False).transform(lon, lat)
    return f"{zone}{band_for_lat(lat)} {e:.0f}mE {n:.0f}mN"


def utm_zone(lat: float, lon: float) -> int:
    z = int((lon + 180) // 6) + 1
    z = min(z, 60)
    # Norway / Svalbard exceptions
    if 56 <= lat < 64 and 3 <= lon < 12:
        z = 32
    if 72 <= lat < 84:
        if 0 <= lon < 9:
            z = 31
        elif 9 <= lon < 21:
            z = 33
        elif 21 <= lon < 33:
            z = 35
        elif 33 <= lon < 42:
            z = 37
    return z


def formats(lat: float, lon: float) -> dict[str, str]:
    out = {
        "dd": f"{lat:.6f}, {lon:.6f}",
        "dms": f"{to_dms(lat, True)} {to_dms(lon, False)}",
    }
    try:
        out["mgrs"] = to_mgrs(lat, lon)
        out["utm"] = to_utm(lat, lon)
    except Exception:
        out["mgrs"] = out["utm"] = "n/a"
    return out
