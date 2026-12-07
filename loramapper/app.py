"""LoRaMapper FastAPI application."""

from __future__ import annotations

import datetime as dt
import json
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import compute, db, demo
from . import __version__
from .env import env
from .export import geojson as gj, kml, pdf
from .geo import coords, geodesy
from .terrain import profile
from .terrain.tiles import TerrainSource

STATIC = Path(__file__).resolve().parent / "static"

_terrain = TerrainSource()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()
    with db.connect() as con:
        if not con.execute("SELECT 1 FROM projects LIMIT 1").fetchone():
            demo.seed(con)  # first run: Chicago demo maps + an empty "My Network"
    yield


app = FastAPI(title="LoRaMapper", version=__version__, lifespan=lifespan)

APP_ID = "loramapper"
DEFAULT_PORT = 47615  # unassigned by IANA, below the OS ephemeral range (49152+); override with LORAMAPPER_PORT


@app.get("/api/health")
def health():
    return {"app": APP_ID, "ok": True, "version": __version__}


# ------------------------------------------------------------------ models

LatLon = tuple[float, float]


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    freq_mhz: float = Field(default=915.0, gt=100, lt=6000)


class SiteIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    short_name: str | None = None     # Meshtastic-style short name, 1-4 letters/digits
    coord: str | None = None          # any supported format; takes precedence over lat/lon
    lat: float | None = None
    lon: float | None = None
    radii_m: list[float] = Field(default_factory=lambda: [2 * geodesy.METERS_PER_MILE, 4 * geodesy.METERS_PER_MILE])
    antenna_m: float = Field(default=3.0, ge=0, le=1000)
    notes: str = ""

    @field_validator("radii_m")
    @classmethod
    def _radii(cls, v):
        if any(r <= 0 or r > 200_000 for r in v):
            raise ValueError("radii must be between 0 and 200 km")
        return sorted(set(round(r, 3) for r in v))

    @field_validator("short_name")
    @classmethod
    def _short(cls, v):
        return db.normalize_short_name(v)


class LinkIn(BaseModel):
    site_a: int
    site_b: int


class ObstacleIn(BaseModel):
    name: str = ""
    kind: Literal["building", "ridge", "trees", "terrain", "other"] = "other"
    geom_type: Literal["polygon", "line"]
    coords: list[LatLon]
    height_m: float | None = Field(default=None, ge=0, le=2000)


class AoiIn(BaseModel):
    name: str = "Area of interest"
    coords: list[LatLon]


class PdfIn(BaseModel):
    bounds: dict[str, float]
    base: Literal["usgs_topo", "opentopomap"] = "usgs_topo"
    sat: bool = False
    sat_source: Literal["esri_imagery", "usgs_imagery"] = "esri_imagery"
    sat_opacity: float = Field(default=0.6, ge=0, le=1)
    paper: Literal["letter", "tabloid"] = "letter"
    orientation: Literal["landscape", "portrait"] = "landscape"
    title: str | None = None
    show_coverage: bool = True
    coverage_ring: Literal["outer", "inner"] = "outer"


# ------------------------------------------------------------------ helpers

def _resolve_latlon(s: SiteIn) -> tuple[float, float]:
    if s.coord:
        try:
            p = coords.parse(s.coord)
        except coords.CoordError as e:
            raise HTTPException(422, str(e))
        return p.lat, p.lon
    if s.lat is None or s.lon is None:
        raise HTTPException(422, "Provide either 'coord' or both 'lat' and 'lon'")
    if not (-90 <= s.lat <= 90 and -180 <= s.lon <= 180):
        raise HTTPException(422, "lat/lon out of range")
    return s.lat, s.lon


def _project(con, pid: int) -> dict:
    p = db.load_project(con, pid)
    if not p:
        raise HTTPException(404, "Project not found")
    return p


def _date(date: str | None) -> dt.date:
    if not date:
        return dt.date.today()
    try:
        return dt.date.fromisoformat(date)
    except ValueError:
        raise HTTPException(422, "date must be YYYY-MM-DD")


def _view(pid: int, date: str | None = None) -> dict:
    with db.connect() as con:
        return compute.project_view(_project(con, pid), _date(date))


# ------------------------------------------------------------------ pages

@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")


# ------------------------------------------------------------------ projects

@app.get("/api/projects")
def list_projects():
    with db.connect() as con:
        return [db.project_row(r) for r in con.execute("SELECT * FROM projects ORDER BY updated DESC")]


@app.post("/api/projects")
def create_project(body: ProjectIn):
    now = time.time()
    with db.connect() as con:
        cur = con.execute("INSERT INTO projects(name, freq_mhz, created, updated) VALUES (?,?,?,?)",
                          (body.name, body.freq_mhz, now, now))
        pid = cur.lastrowid
    return _view(pid)


@app.get("/api/projects/{pid}")
def get_project(pid: int, date: str | None = None):
    return _view(pid, date)


@app.put("/api/projects/{pid}")
def update_project(pid: int, body: ProjectIn):
    with db.connect() as con:
        _project(con, pid)
        con.execute("UPDATE projects SET name=?, freq_mhz=? WHERE id=?", (body.name, body.freq_mhz, pid))
        db.touch(con, pid)
    return _view(pid)


@app.delete("/api/projects/{pid}")
def delete_project(pid: int):
    with db.connect() as con:
        con.execute("DELETE FROM projects WHERE id=?", (pid,))
    return {"ok": True}


@app.post("/api/demo")
def load_demo():
    """Add the synthetic Chicago / TRAILblazer demo maps. Returns their ids (UIC Campus Core first)."""
    with db.connect() as con:
        ids = demo.add_demo(con)
    return {"ids": ids}


# ------------------------------------------------------------------ coordinates

@app.post("/api/parse-coord")
def parse_coord(text: str = Body(..., embed=True)):
    try:
        p = coords.parse(text)
    except coords.CoordError as e:
        raise HTTPException(422, str(e))
    return {"lat": p.lat, "lon": p.lon, "format": p.fmt, "formats": coords.formats(p.lat, p.lon)}


@app.get("/api/formats")
def formats(lat: float, lon: float):
    return coords.formats(lat, lon)


@app.get("/api/inverse")
def inverse(lat1: float, lon1: float, lat2: float, lon2: float, date: str | None = None):
    """Ad-hoc measure tool: distance + true/magnetic bearings between any two points."""
    from .geo import magnetic
    inv = geodesy.inverse(lat1, lon1, lat2, lon2)
    mlat, mlon = geodesy.midpoint(lat1, lon1, lat2, lon2)
    decl = magnetic.declination(mlat, mlon, _date(date))
    return {"distance_m": inv.distance_m, "distance_mi": inv.distance_mi, "true_ab": inv.az_fwd,
            "true_ba": inv.az_back, "declination": decl,
            "mag_ab": magnetic.true_to_magnetic(inv.az_fwd, decl),
            "line": geodesy.line_points(lat1, lon1, lat2, lon2)}


# ------------------------------------------------------------------ sites

@app.post("/api/projects/{pid}/sites")
def add_site(pid: int, body: SiteIn):
    lat, lon = _resolve_latlon(body)
    with db.connect() as con:
        _project(con, pid)
        con.execute("INSERT INTO sites(project_id, name, short_name, lat, lon, radii_m, antenna_m, notes) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (pid, body.name, body.short_name, lat, lon, json.dumps(body.radii_m), body.antenna_m, body.notes))
        db.touch(con, pid)
    return _view(pid)


@app.put("/api/projects/{pid}/sites/{sid}")
def update_site(pid: int, sid: int, body: SiteIn):
    lat, lon = _resolve_latlon(body)
    with db.connect() as con:
        cur = con.execute("UPDATE sites SET name=?, short_name=?, lat=?, lon=?, radii_m=?, antenna_m=?, notes=? "
                          "WHERE id=? AND project_id=?",
                          (body.name, body.short_name, lat, lon, json.dumps(body.radii_m), body.antenna_m,
                           body.notes, sid, pid))
        if cur.rowcount == 0:
            raise HTTPException(404, "Site not found")
        db.touch(con, pid)
    return _view(pid)


@app.delete("/api/projects/{pid}/sites/{sid}")
def delete_site(pid: int, sid: int):
    with db.connect() as con:
        con.execute("DELETE FROM sites WHERE id=? AND project_id=?", (sid, pid))
        db.touch(con, pid)
    return _view(pid)


# ------------------------------------------------------------------ links

@app.post("/api/projects/{pid}/links")
def add_link(pid: int, body: LinkIn):
    if body.site_a == body.site_b:
        raise HTTPException(422, "A link needs two different sites")
    a, b = sorted((body.site_a, body.site_b))
    with db.connect() as con:
        n = con.execute("SELECT COUNT(*) FROM sites WHERE project_id=? AND id IN (?,?)", (pid, a, b)).fetchone()[0]
        if n != 2:
            raise HTTPException(404, "Both sites must belong to this project")
        # keep user's A->B direction: store as given, but reject duplicates in either direction
        dup = con.execute("SELECT 1 FROM links WHERE project_id=? AND ((site_a=? AND site_b=?) OR (site_a=? AND site_b=?))",
                          (pid, body.site_a, body.site_b, body.site_b, body.site_a)).fetchone()
        if dup:
            raise HTTPException(409, "Link already exists")
        con.execute("INSERT INTO links(project_id, site_a, site_b) VALUES (?,?,?)", (pid, body.site_a, body.site_b))
        db.touch(con, pid)
    return _view(pid)


@app.delete("/api/projects/{pid}/links/{lid}")
def delete_link(pid: int, lid: int):
    with db.connect() as con:
        con.execute("DELETE FROM links WHERE id=? AND project_id=?", (lid, pid))
        db.touch(con, pid)
    return _view(pid)


@app.post("/api/projects/{pid}/links/{lid}/reverse")
def reverse_link(pid: int, lid: int):
    with db.connect() as con:
        con.execute("UPDATE links SET site_a=site_b, site_b=site_a WHERE id=? AND project_id=?", (lid, pid))
        db.touch(con, pid)
    return _view(pid)


@app.get("/api/projects/{pid}/links/{lid}/analysis")
def link_analysis(pid: int, lid: int, freq_mhz: float | None = Query(default=None, gt=100, lt=6000)):
    with db.connect() as con:
        p = _project(con, pid)
    link = next((l for l in p["links"] if l["id"] == lid), None)
    if not link:
        raise HTTPException(404, "Link not found")
    sites = {s["id"]: s for s in p["sites"]}
    a, b = sites[link["site_a"]], sites[link["site_b"]]
    try:
        res = profile.analyze((a["lat"], a["lon"]), (b["lat"], b["lon"]), a["antenna_m"], b["antenna_m"],
                              freq_mhz or p["freq_mhz"], _terrain, p["obstacles"])
    except Exception as e:  # network failure fetching terrain tiles, etc.
        raise HTTPException(502, f"Terrain analysis failed: {e}")
    return {"link_id": lid, "name_a": a["name"], "name_b": b["name"],
            "antenna_a_m": a["antenna_m"], "antenna_b_m": b["antenna_m"], **res}


# ------------------------------------------------------------------ obstacles / AOIs

@app.post("/api/projects/{pid}/obstacles")
def add_obstacle(pid: int, body: ObstacleIn):
    _check_geom(body.geom_type, body.coords)
    with db.connect() as con:
        _project(con, pid)
        con.execute("INSERT INTO obstacles(project_id, name, kind, geom_type, coords, height_m) VALUES (?,?,?,?,?,?)",
                    (pid, body.name, body.kind, body.geom_type, json.dumps(body.coords), body.height_m))
        db.touch(con, pid)
    return _view(pid)


@app.put("/api/projects/{pid}/obstacles/{oid}")
def update_obstacle(pid: int, oid: int, body: ObstacleIn):
    _check_geom(body.geom_type, body.coords)
    with db.connect() as con:
        con.execute("UPDATE obstacles SET name=?, kind=?, geom_type=?, coords=?, height_m=? WHERE id=? AND project_id=?",
                    (body.name, body.kind, body.geom_type, json.dumps(body.coords), body.height_m, oid, pid))
        db.touch(con, pid)
    return _view(pid)


@app.delete("/api/projects/{pid}/obstacles/{oid}")
def delete_obstacle(pid: int, oid: int):
    with db.connect() as con:
        con.execute("DELETE FROM obstacles WHERE id=? AND project_id=?", (oid, pid))
        db.touch(con, pid)
    return _view(pid)


@app.post("/api/projects/{pid}/aois")
def add_aoi(pid: int, body: AoiIn):
    _check_geom("polygon", body.coords)
    with db.connect() as con:
        _project(con, pid)
        con.execute("INSERT INTO aois(project_id, name, coords) VALUES (?,?,?)",
                    (pid, body.name, json.dumps(body.coords)))
        db.touch(con, pid)
    return _view(pid)


@app.put("/api/projects/{pid}/aois/{aid}")
def update_aoi(pid: int, aid: int, body: AoiIn):
    _check_geom("polygon", body.coords)
    with db.connect() as con:
        con.execute("UPDATE aois SET name=?, coords=? WHERE id=? AND project_id=?",
                    (body.name, json.dumps(body.coords), aid, pid))
        db.touch(con, pid)
    return _view(pid)


@app.delete("/api/projects/{pid}/aois/{aid}")
def delete_aoi(pid: int, aid: int):
    with db.connect() as con:
        con.execute("DELETE FROM aois WHERE id=? AND project_id=?", (aid, pid))
        db.touch(con, pid)
    return _view(pid)


def _check_geom(geom_type: str, pts: list) -> None:
    need = 3 if geom_type == "polygon" else 2
    if len(pts) < need:
        raise HTTPException(422, f"{geom_type} needs at least {need} points")
    for lat, lon in pts:
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise HTTPException(422, "coordinate out of range")


@app.get("/api/projects/{pid}/coverage")
def project_coverage(pid: int, ring: Literal["outer", "inner"] = "outer"):
    with db.connect() as con:
        p = _project(con, pid)
    return compute.project_coverage(p, ring)


# ------------------------------------------------------------------ export / import

@app.get("/api/projects/{pid}/export.geojson")
def export_geojson(pid: int):
    with db.connect() as con:
        p = _project(con, pid)
    data = gj.export(compute.project_view(p), p)
    return JSONResponse(data, headers={"Content-Disposition": f'attachment; filename="{_fname(p)}.geojson"'})


@app.get("/api/projects/{pid}/export.kml")
def export_kml(pid: int):
    with db.connect() as con:
        p = _project(con, pid)
    return Response(kml.export(compute.project_view(p), p), media_type="application/vnd.google-earth.kml+xml",
                    headers={"Content-Disposition": f'attachment; filename="{_fname(p)}.kml"'})


@app.post("/api/projects/{pid}/export.pdf")
def export_pdf(pid: int, body: PdfIn):
    if not all(k in body.bounds for k in ("n", "s", "e", "w")):
        raise HTTPException(422, "bounds needs n, s, e, w")
    with db.connect() as con:
        p = _project(con, pid)
    view = compute.project_view(p)
    cov = compute.project_coverage(p, body.coverage_ring) if body.show_coverage else []
    try:
        data = pdf.build_pdf(view, p, cov, body.model_dump())
    except ValueError as e:
        raise HTTPException(422, str(e))
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{_fname(p)}.pdf"'})


@app.post("/api/projects/{pid}/import")
def import_geojson(pid: int, fc: dict = Body(...)):
    try:
        parsed = gj.parse_import(fc)
    except (ValueError, KeyError, TypeError, IndexError) as e:
        raise HTTPException(422, f"Import failed: {e}")
    with db.connect() as con:
        _project(con, pid)
        ref_map = {}
        for s in parsed["sites"]:
            cur = con.execute("INSERT INTO sites(project_id, name, short_name, lat, lon, radii_m, antenna_m, notes) "
                              "VALUES (?,?,?,?,?,?,?,?)",
                              (pid, s["name"], s["short_name"], s["lat"], s["lon"], json.dumps(s["radii_m"]),
                               s["antenna_m"], s["notes"]))
            if s["ref"] is not None:
                ref_map[s["ref"]] = cur.lastrowid
        for a, b in parsed["links"]:
            if a in ref_map and b in ref_map and ref_map[a] != ref_map[b]:
                con.execute("INSERT OR IGNORE INTO links(project_id, site_a, site_b) VALUES (?,?,?)",
                            (pid, ref_map[a], ref_map[b]))
        for o in parsed["obstacles"]:
            con.execute("INSERT INTO obstacles(project_id, name, kind, geom_type, coords, height_m) VALUES (?,?,?,?,?,?)",
                        (pid, o["name"], o["kind"], o["geom_type"], json.dumps(o["coords"]), o["height_m"]))
        for a in parsed["aois"]:
            con.execute("INSERT INTO aois(project_id, name, coords) VALUES (?,?,?)",
                        (pid, a["name"], json.dumps(a["coords"])))
        db.touch(con, pid)
    return _view(pid)


def _fname(p: dict) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in p["name"])[:60] or "loramapper"


def main():
    import argparse
    import socket
    import threading
    import urllib.request
    import webbrowser

    import uvicorn

    ap = argparse.ArgumentParser(prog="loramapper", description="LoRaMapper local server")
    ap.add_argument("--host", default=env("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(env("PORT", str(DEFAULT_PORT))))
    ap.add_argument("--open", action="store_true", help="open the browser once the server is ready")
    args = ap.parse_args()
    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '::') else args.host}:{args.port}/"

    def is_loramap() -> bool:
        try:
            with urllib.request.urlopen(url + "api/health", timeout=1.5) as r:
                return json.loads(r.read()).get("app") == APP_ID
        except Exception:
            return False

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        busy = s.connect_ex(("127.0.0.1", args.port)) == 0
    if busy:
        if is_loramap():
            print(f"[LoRaMapper] already running at {url}")
            if args.open:
                webbrowser.open(url)
            return
        raise SystemExit(f"[LoRaMapper] port {args.port} is used by another program. "
                         f"Set LORAMAPPER_PORT to a free port, e.g. LORAMAPPER_PORT=47616")

    if args.open:
        def _open_when_ready():
            for _ in range(100):
                if is_loramap():
                    webbrowser.open(url)
                    return
                time.sleep(0.2)
        threading.Thread(target=_open_when_ready, daemon=True).start()

    print(f"[LoRaMapper] serving at {url}  (Ctrl+C to stop)", flush=True)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
