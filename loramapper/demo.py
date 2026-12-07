"""Synthetic Chicago demo data: four planned TRAILblazer mesh maps centred on UIC.

Every site, link, obstacle and area here is FICTIONAL sample data for learning the app
and for screenshots. Locations are public places in Chicago, IL, chosen to make the
examples realistic; no TRAILblazer equipment is implied to exist at any of them.
Obstacle footprints and heights are rough illustrations, not surveyed values.

Node naming follows Meshtastic: a long name ("TRAILblazer UIC Hub") and a
4-character short name with the TB prefix ("TBUC").

    python -m loramapper.demo            add the demo maps to the current database
    python -m loramapper.demo --reset    delete ALL projects first, then add the demo maps
"""

from __future__ import annotations

import json
import sqlite3
import time

from .geo.geodesy import METERS_PER_MILE

MI = METERS_PER_MILE
NOTE = "Synthetic demo site (not a real installation)."

# site tuple: (short, long name, lat, lon, antenna height m AGL, ring radii in miles)
HUB = ("TBUC", "TRAILblazer UIC Hub", 41.87395, -87.65105, 98.0, (2, 4))

DEMO: list[dict] = [
    {
        "name": "TRAILblazer: UIC Campus Core",
        "sites": [
            HUB,
            ("TBEC", "TRAILblazer East Campus", 41.87210, -87.64780, 20.0, (1, 2)),
            ("TBWC", "TRAILblazer West Campus", 41.86960, -87.67180, 35.0, (1, 2)),
            ("TBMD", "TRAILblazer Medical District", 41.86630, -87.68250, 25.0, (1, 2)),
            ("TBPN", "TRAILblazer Pilsen Edge", 41.85740, -87.65640, 15.0, (1, 2)),
        ],
        "links": [("TBUC", "TBEC"), ("TBUC", "TBWC"), ("TBWC", "TBMD"), ("TBUC", "TBPN")],
        "obstacles": [
            ("Medical campus towers", "building", "polygon",
             [(41.8694, -87.6790), (41.8694, -87.6745), (41.8674, -87.6745), (41.8674, -87.6790)], 75.0),
            ("Lecture hall cluster", "building", "polygon",
             [(41.8728, -87.6500), (41.8728, -87.6488), (41.8718, -87.6488), (41.8718, -87.6500)], 30.0),
            ("Rail embankment", "terrain", "line",
             [(41.8655, -87.6900), (41.8640, -87.6600), (41.8630, -87.6400)], None),
        ],
        "aois": [("UIC campus", [(41.8752, -87.6800), (41.8752, -87.6440),
                                  (41.8660, -87.6440), (41.8660, -87.6800)])],
    },
    {
        "name": "TRAILblazer: Near West & Loop",
        "sites": [
            HUB,
            ("TBWL", "TRAILblazer West Loop", 41.88400, -87.65200, 30.0, (2,)),
            ("TBLP", "TRAILblazer Loop Relay", 41.88180, -87.62980, 120.0, (2, 4)),
            ("TBSL", "TRAILblazer South Loop", 41.86730, -87.62540, 45.0, (2,)),
            ("TBRN", "TRAILblazer River North", 41.89260, -87.63420, 60.0, (2,)),
        ],
        "links": [("TBUC", "TBWL"), ("TBUC", "TBLP"), ("TBUC", "TBSL"), ("TBLP", "TBRN"), ("TBWL", "TBRN")],
        "obstacles": [
            ("Loop high-rise block", "building", "polygon",
             [(41.8810, -87.6400), (41.8810, -87.6335), (41.8775, -87.6335), (41.8775, -87.6400)], 180.0),
            ("West Loop warehouses", "building", "polygon",
             [(41.8860, -87.6480), (41.8860, -87.6430), (41.8835, -87.6430), (41.8835, -87.6480)], 25.0),
        ],
        "aois": [("Near West Side + Loop", [(41.8960, -87.6600), (41.8960, -87.6200),
                                             (41.8620, -87.6200), (41.8620, -87.6600)])],
    },
    {
        "name": "TRAILblazer: Lakefront Corridor",
        "sites": [
            ("TBMS", "TRAILblazer Montrose", 41.96370, -87.63830, 15.0, (2, 4)),
            ("TBLK", "TRAILblazer Lincoln Park", 41.92140, -87.63370, 30.0, (2, 4)),
            ("TBNP", "TRAILblazer Navy Pier", 41.89170, -87.60510, 20.0, (2, 4)),
            ("TBMC", "TRAILblazer Museum Campus", 41.86630, -87.61400, 25.0, (2, 4)),
            ("TBHP", "TRAILblazer Hyde Park", 41.79430, -87.59040, 30.0, (2, 4)),
        ],
        "links": [("TBMS", "TBLK"), ("TBLK", "TBNP"), ("TBNP", "TBMC"), ("TBMC", "TBHP")],
        "obstacles": [],
        "aois": [("Lakefront neighbourhoods", [(41.9800, -87.7000), (41.9800, -87.6150),
                                               (41.7800, -87.5700), (41.7800, -87.6600)])],
    },
    {
        "name": "TRAILblazer: Metro Backbone",
        "sites": [
            HUB,
            ("TBOP", "TRAILblazer Oak Park", 41.88500, -87.78450, 15.0, (2, 4)),
            ("TBEV", "TRAILblazer Evanston", 42.04510, -87.68770, 25.0, (2, 4)),
            ("TBCI", "TRAILblazer Cicero", 41.84560, -87.75390, 12.0, (2, 4)),
            ("TBMW", "TRAILblazer Midway", 41.78680, -87.75220, 12.0, (2, 4)),
        ],
        "links": [("TBUC", "TBOP"), ("TBUC", "TBEV"), ("TBUC", "TBCI"), ("TBCI", "TBMW"), ("TBUC", "TBMW")],
        "obstacles": [],
        "aois": [("Chicago service area", [(42.0200, -87.8400), (42.0200, -87.6000),
                                           (41.7500, -87.5600), (41.7500, -87.8000)])],
    },
]


def _add_project(con: sqlite3.Connection, spec: dict, stamp: float) -> int:
    pid = con.execute("INSERT INTO projects(name, freq_mhz, created, updated) VALUES (?,?,?,?)",
                      (spec["name"], 915.0, stamp, stamp)).lastrowid
    ids = {}
    for short, name, lat, lon, ant, rings in spec["sites"]:
        ids[short] = con.execute(
            "INSERT INTO sites(project_id, name, short_name, lat, lon, radii_m, antenna_m, notes) VALUES (?,?,?,?,?,?,?,?)",
            (pid, name, short, lat, lon, json.dumps([round(r * MI, 3) for r in rings]), ant, NOTE)).lastrowid
    for a, b in spec["links"]:
        con.execute("INSERT INTO links(project_id, site_a, site_b) VALUES (?,?,?)", (pid, ids[a], ids[b]))
    for name, kind, gt, pts, h in spec["obstacles"]:
        con.execute("INSERT INTO obstacles(project_id, name, kind, geom_type, coords, height_m) VALUES (?,?,?,?,?,?)",
                    (pid, name, kind, gt, json.dumps([list(p) for p in pts]), h))
    for name, pts in spec["aois"]:
        con.execute("INSERT INTO aois(project_id, name, coords) VALUES (?,?,?)",
                    (pid, name, json.dumps([list(p) for p in pts])))
    return pid


def add_demo(con: sqlite3.Connection, now: float | None = None) -> list[int]:
    """Insert the four demo maps; returns their ids with the UIC Campus Core map first.

    Projects list newest-updated first, so the first map gets the latest timestamp.
    """
    now = time.time() if now is None else now
    n = len(DEMO)
    return [_add_project(con, spec, now + (n - i) * 1e-3) for i, spec in enumerate(DEMO)]


def seed(con: sqlite3.Connection) -> None:
    """First-run content: an empty "My Network" plus the demo maps (listed above it)."""
    now = time.time()
    con.execute("INSERT INTO projects(name, created, updated) VALUES (?,?,?)", ("My Network", now, now))
    add_demo(con, now)


def main() -> None:
    import argparse

    from . import db

    ap = argparse.ArgumentParser(prog="python -m loramapper.demo", description=__doc__.split("\n\n")[0])
    ap.add_argument("--reset", action="store_true", help="delete ALL existing projects first")
    args = ap.parse_args()
    db.init()
    with db.connect() as con:
        if args.reset:
            con.execute("DELETE FROM projects")
        ids = add_demo(con)
    print(f"[LoRaMapper] added {len(ids)} demo maps to {db.db_path()}")


if __name__ == "__main__":
    main()
