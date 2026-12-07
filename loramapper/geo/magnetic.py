"""Magnetic declination via the World Magnetic Model (WMM2025), computed offline.

The coefficient file is pinned explicitly so results never silently change
when the pygeomag package ships a newer model.
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache

from pygeomag import GeoMag

from .geodesy import norm_az

WMM_FILE = "wmm/WMM_2025.COF"


@lru_cache(maxsize=1)
def _model() -> GeoMag:
    return GeoMag(coefficients_file=WMM_FILE)


def model_name() -> str:
    return _model().model


def decimal_year(date: dt.date) -> float:
    """Decimal year as defined for WMM: year + (day_of_year - 1) / days_in_year."""
    start = dt.date(date.year, 1, 1)
    days = (dt.date(date.year + 1, 1, 1) - start).days
    return date.year + (date - start).days / days


def declination(lat: float, lon: float, date: dt.date, alt_m: float = 0.0) -> float:
    """Declination in degrees, east positive (magnetic north is east of true north)."""
    res = _model().calculate(glat=lat, glon=lon, alt=alt_m / 1000.0,
                             time=decimal_year(date), allow_date_outside_lifespan=True)
    return float(res.d)


def true_to_magnetic(true_bearing: float, decl: float) -> float:
    """Magnetic bearing = true bearing - declination (east declination positive)."""
    return norm_az(true_bearing - decl)
