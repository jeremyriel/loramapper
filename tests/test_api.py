import pytest
from fastapi.testclient import TestClient
from PIL import Image


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LORAMAPPER_DATA", str(tmp_path))
    # never hit the network for map tiles in tests
    from loramapper.export import tilestitch
    monkeypatch.setattr(tilestitch, "fetch_tile",
                        lambda client, layer, z, x, y: Image.new("RGB", (256, 256), (240, 238, 225)))
    from loramapper.app import app
    with TestClient(app) as c:
        yield c


def _pid(client):
    """A fresh, empty project (the first-run database also holds the demo maps)."""
    return client.post("/api/projects", json={"name": "Test"}).json()["id"]


def test_full_flow(client):
    pid = _pid(client)
    v = client.post(f"/api/projects/{pid}/sites", json={"name": "Alpha", "coord": "39.7392, -104.9903"}).json()
    v = client.post(f"/api/projects/{pid}/sites",
                    json={"name": "Bravo", "coord": "39°48'00\"N 104°54'00\"W", "radii_m": [3218.688]}).json()
    assert len(v["sites"]) == 2
    a, b = v["sites"]
    assert [c["radius_mi"] for c in a["circles"]] == pytest.approx([2, 4])
    v = client.post(f"/api/projects/{pid}/links", json={"site_a": a["id"], "site_b": b["id"]}).json()
    link = v["links"][0]
    assert link["name_a"] == "Alpha"
    assert 0 <= link["true_ab"] < 360
    assert link["true_ab"] == pytest.approx(48.87, abs=0.05)  # hand check: atan(7.73 km E / 6.75 km N)
    assert abs(((link["true_ba"] - link["true_ab"]) % 360) - 180) < 1

    # duplicate (reverse direction) rejected
    r = client.post(f"/api/projects/{pid}/links", json={"site_a": b["id"], "site_b": a["id"]})
    assert r.status_code == 409

    # obstacle across the link
    m = link["midpoint"]
    box = [[m[0] - 0.002, m[1] - 0.002], [m[0] - 0.002, m[1] + 0.002], [m[0] + 0.002, m[1] + 0.002]]
    v = client.post(f"/api/projects/{pid}/obstacles",
                    json={"name": "Silo", "kind": "building", "geom_type": "polygon", "coords": box, "height_m": 20}).json()
    assert v["links"][0]["obstacle_hits"][0]["name"] == "Silo"

    # AOI + coverage
    aoi = [[39.70, -105.05], [39.70, -104.85], [39.85, -104.85], [39.85, -105.05]]
    client.post(f"/api/projects/{pid}/aois", json={"coords": aoi})
    cov = client.get(f"/api/projects/{pid}/coverage").json()
    assert 0 < cov[0]["covered_pct"] < 100

    # exports
    g = client.get(f"/api/projects/{pid}/export.geojson").json()
    kinds = sorted({f["properties"]["loramapper"] for f in g["features"]})
    assert kinds == ["aoi", "link", "obstacle", "range", "site"]
    assert client.get(f"/api/projects/{pid}/export.kml").text.startswith("<?xml")

    pdf = client.post(f"/api/projects/{pid}/export.pdf",
                      json={"bounds": {"n": 39.86, "s": 39.69, "e": -104.84, "w": -105.06}, "sat": True})
    assert pdf.status_code == 200, pdf.text
    assert pdf.content.startswith(b"%PDF")
    assert pdf.content.count(b"/Type /Page\n") + pdf.content.count(b"/Type /Page ") >= 1
    assert len(pdf.content) > 20_000

    # import round trip into a new project
    p2 = client.post("/api/projects", json={"name": "Copy"}).json()["id"]
    v2 = client.post(f"/api/projects/{p2}/import", json=g).json()
    assert len(v2["sites"]) == 2 and len(v2["links"]) == 1
    assert len(v2["obstacles"]) == 1 and len(v2["aois"]) == 1
    assert v2["links"][0]["true_ab"] == pytest.approx(link["true_ab"], abs=1e-9)


def test_bad_coord(client):
    pid = _pid(client)
    r = client.post(f"/api/projects/{pid}/sites", json={"name": "X", "coord": "nowhere"})
    assert r.status_code == 422


def test_parse_coord_endpoint(client):
    r = client.post("/api/parse-coord", json={"text": "13S ED 00831 98811"}).json()
    assert r["format"] == "mgrs"
    assert set(r["formats"]) == {"dd", "dms", "mgrs", "utm"}


def test_first_run_seeds_demo(client):
    names = [p["name"] for p in client.get("/api/projects").json()]
    assert names[0] == "TRAILblazer: UIC Campus Core"  # newest first
    assert "My Network" in names and len(names) == 5
    v = client.get(f"/api/projects/{client.get('/api/projects').json()[0]['id']}").json()
    assert {s["short_name"] for s in v["sites"]} == {"TBUC", "TBEC", "TBWC", "TBMD", "TBPN"}
    assert all(s["short_name"].startswith("TB") for s in v["sites"])
    assert v["links"][0]["short_a"] == "TBUC"


def test_demo_endpoint_is_deterministic(client):
    before = len(client.get("/api/projects").json())
    ids = client.post("/api/demo").json()["ids"]
    assert len(ids) == 4 and len(client.get("/api/projects").json()) == before + 4
    first = client.get("/api/projects").json()[0]
    assert first["id"] == ids[0]
    # same geometry as the first-run copy: identical inputs -> identical math
    seeded = [p for p in client.get("/api/projects").json() if p["name"] == first["name"] and p["id"] != ids[0]][0]
    va = client.get(f"/api/projects/{ids[0]}?date=2026-06-01").json()
    vb = client.get(f"/api/projects/{seeded['id']}?date=2026-06-01").json()
    strip = lambda v: [(l["short_a"], l["short_b"], l["distance_m"], l["true_ab"], l["mag_ab"]) for l in v["links"]]
    assert strip(va) == strip(vb)


def test_short_name(client):
    pid = _pid(client)
    v = client.post(f"/api/projects/{pid}/sites",
                    json={"name": "TRAILblazer Test", "short_name": " tbt1 ", "coord": "41.87, -87.65"}).json()
    s = v["sites"][0]
    assert s["short_name"] == "TBT1"
    for bad in ("TOOLONG", "TB-1", "TBé"):
        r = client.post(f"/api/projects/{pid}/sites", json={"name": "X", "short_name": bad, "coord": "41.87, -87.65"})
        assert r.status_code == 422, bad
    v = client.put(f"/api/projects/{pid}/sites/{s['id']}",
                   json={"name": "TRAILblazer Test", "short_name": "", "coord": "41.87, -87.65"}).json()
    assert v["sites"][0]["short_name"] is None
    # GeoJSON + KML carry it
    client.put(f"/api/projects/{pid}/sites/{s['id']}", json={"name": "N", "short_name": "TBX", "coord": "41.87, -87.65"})
    g = client.get(f"/api/projects/{pid}/export.geojson").json()
    assert g["features"][0]["properties"]["short_name"] == "TBX"
    assert "TBX · N" in client.get(f"/api/projects/{pid}/export.kml").text
    p2 = _pid(client)
    assert client.post(f"/api/projects/{p2}/import", json=g).json()["sites"][0]["short_name"] == "TBX"


def test_legacy_geojson_and_db_migration(tmp_path):
    import sqlite3

    from loramapper import db
    from loramapper.export import geojson as gj

    fc = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-87.65, 41.87]},
         "properties": {"loramap": "site", "name": "Old", "site_id": 1}}]}
    assert gj.parse_import(fc)["sites"][0]["short_name"] is None

    # a pre-1.0 database without sites.short_name gains the column on init
    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as con:
        con.executescript(db.SCHEMA.replace("    short_name TEXT,\n", ""))
        assert "short_name" not in {r[1] for r in con.execute("PRAGMA table_info(sites)")}
    db.init(path)
    db.init(path)  # idempotent
    with sqlite3.connect(path) as con:
        assert "short_name" in {r[1] for r in con.execute("PRAGMA table_info(sites)")}


def test_legacy_env_names(monkeypatch):
    from loramapper.env import env
    monkeypatch.delenv("LORAMAPPER_PORT", raising=False)
    monkeypatch.setenv("LORAMAP_PORT", "47999")
    assert env("PORT") == "47999"
    monkeypatch.setenv("LORAMAPPER_PORT", "48000")
    assert env("PORT") == "48000"
