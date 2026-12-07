"""SQLite persistence (stdlib sqlite3, no ORM)."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .terrain.tiles import data_dir

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    freq_mhz REAL NOT NULL DEFAULT 915.0,
    created REAL NOT NULL,
    updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    short_name TEXT,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    radii_m TEXT NOT NULL DEFAULT '[]',
    antenna_m REAL NOT NULL DEFAULT 3.0,
    notes TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS links (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    site_a INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    site_b INTEGER NOT NULL REFERENCES sites(id) ON DELETE CASCADE,
    UNIQUE(site_a, site_b)
);
CREATE TABLE IF NOT EXISTS obstacles (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'other',
    geom_type TEXT NOT NULL CHECK (geom_type IN ('polygon', 'line')),
    coords TEXT NOT NULL,
    height_m REAL
);
CREATE TABLE IF NOT EXISTS aois (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL DEFAULT 'Area of interest',
    coords TEXT NOT NULL
);
"""


SHORT_NAME_MAX = 4  # Meshtastic short names are at most 4 characters


def normalize_short_name(v: str | None) -> str | None:
    """Upper-case ASCII letters/digits, 1-4 chars; blank -> None. Raises ValueError otherwise."""
    if v is None:
        return None
    v = v.strip().upper()
    if not v:
        return None
    if len(v) > SHORT_NAME_MAX or not (v.isascii() and v.isalnum()):
        raise ValueError(f"short name must be 1-{SHORT_NAME_MAX} letters or digits")
    return v


def db_path() -> Path:
    d = data_dir()
    new, legacy = d / "loramapper.sqlite", d / "loramap.sqlite"
    if not new.exists() and legacy.exists():
        legacy.rename(new)  # pre-1.0 database file name
    return new


def _migrate(con: sqlite3.Connection) -> None:
    cols = {r[1] for r in con.execute("PRAGMA table_info(sites)")}
    if "short_name" not in cols:
        con.execute("ALTER TABLE sites ADD COLUMN short_name TEXT")


def init(path: Path | None = None) -> None:
    p = path or db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(p) as con:
        con.executescript(SCHEMA)
        _migrate(con)


@contextmanager
def connect(path: Path | None = None):
    con = sqlite3.connect(path or db_path())
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def touch(con: sqlite3.Connection, project_id: int) -> None:
    con.execute("UPDATE projects SET updated=? WHERE id=?", (time.time(), project_id))


# ---------------------------------------------------------------- row mappers

def site_row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "project_id": r["project_id"], "name": r["name"],
            "short_name": r["short_name"], "lat": r["lat"], "lon": r["lon"], "radii_m": json.loads(r["radii_m"]),
            "antenna_m": r["antenna_m"], "notes": r["notes"]}


def obstacle_row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "project_id": r["project_id"], "name": r["name"], "kind": r["kind"],
            "geom_type": r["geom_type"], "coords": json.loads(r["coords"]), "height_m": r["height_m"]}


def aoi_row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "project_id": r["project_id"], "name": r["name"],
            "coords": json.loads(r["coords"])}


def project_row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "name": r["name"], "freq_mhz": r["freq_mhz"],
            "created": r["created"], "updated": r["updated"]}


# ---------------------------------------------------------------- loaders

def load_project(con: sqlite3.Connection, pid: int) -> dict | None:
    r = con.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    p = project_row(r)
    p["sites"] = [site_row(x) for x in con.execute(
        "SELECT * FROM sites WHERE project_id=? ORDER BY id", (pid,))]
    p["links"] = [dict(x) for x in con.execute(
        "SELECT id, project_id, site_a, site_b FROM links WHERE project_id=? ORDER BY id", (pid,))]
    p["obstacles"] = [obstacle_row(x) for x in con.execute(
        "SELECT * FROM obstacles WHERE project_id=? ORDER BY id", (pid,))]
    p["aois"] = [aoi_row(x) for x in con.execute(
        "SELECT * FROM aois WHERE project_id=? ORDER BY id", (pid,))]
    return p
