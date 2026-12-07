"""Deterministic XYZ tile stitching for a lat/lon bounding box (Web Mercator)."""

from __future__ import annotations

import io
import math
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from PIL import Image

from ..terrain.tiles import TILE_SIZE, USER_AGENT, data_dir, lonlat_to_global_px

LAYERS = {
    "usgs_topo": {
        "url": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
        "max_zoom": 16, "attribution": "USGS The National Map",
    },
    "opentopomap": {
        "url": "https://tile.opentopomap.org/{z}/{x}/{y}.png",
        "max_zoom": 17, "attribution": "© OpenStreetMap contributors, SRTM | © OpenTopoMap (CC-BY-SA)",
    },
    "esri_imagery": {
        "url": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "max_zoom": 19, "attribution": "Imagery © Esri, Maxar, Earthstar Geographics",
    },
    "usgs_imagery": {
        "url": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
        "max_zoom": 16, "attribution": "USGS The National Map: Orthoimagery",
    },
}

MAX_TILES = 600
_lock = threading.Lock()


def _tile_path(layer: str, z: int, x: int, y: int) -> Path:
    return data_dir() / "tiles" / layer / str(z) / str(x) / f"{y}.img"


def fetch_tile(client: httpx.Client, layer: str, z: int, x: int, y: int) -> Image.Image:
    path = _tile_path(layer, z, x, y)
    if path.exists():
        data = path.read_bytes()
    else:
        url = LAYERS[layer]["url"].format(z=z, x=x, y=y)
        try:
            r = client.get(url)
            r.raise_for_status()
            data = r.content
        except httpx.HTTPError:
            return Image.new("RGB", (TILE_SIZE, TILE_SIZE), (235, 235, 230))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)
    try:
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return Image.new("RGB", (TILE_SIZE, TILE_SIZE), (235, 235, 230))


def choose_zoom(bounds: dict, target_px_width: int, layer_max: int) -> int:
    """Smallest zoom whose bbox pixel width >= target width (capped by layer max)."""
    for z in range(1, 21):
        x0, _ = lonlat_to_global_px(bounds["n"], bounds["w"], z)
        x1, _ = lonlat_to_global_px(bounds["s"], bounds["e"], z)
        if x1 - x0 >= target_px_width or z >= layer_max:
            return min(z, layer_max)
    return layer_max


def stitch(layer: str, bounds: dict, z: int) -> tuple[Image.Image, tuple[float, float]]:
    """Return (image cropped exactly to bounds, global-pixel origin (x, y) of the image)."""
    x0, y0 = lonlat_to_global_px(bounds["n"], bounds["w"], z)
    x1, y1 = lonlat_to_global_px(bounds["s"], bounds["e"], z)
    tx0, ty0 = int(x0 // TILE_SIZE), int(y0 // TILE_SIZE)
    tx1, ty1 = int(x1 // TILE_SIZE), int(y1 // TILE_SIZE)
    count = (tx1 - tx0 + 1) * (ty1 - ty0 + 1)
    if count > MAX_TILES:
        raise ValueError(f"Print area needs {count} tiles (max {MAX_TILES}); zoom in or reduce area")
    canvas = Image.new("RGB", ((tx1 - tx0 + 1) * TILE_SIZE, (ty1 - ty0 + 1) * TILE_SIZE))
    n = 2 ** z
    jobs = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    with httpx.Client(timeout=30.0, headers={"User-Agent": USER_AGENT}) as client, \
            ThreadPoolExecutor(max_workers=6) as pool:
        tiles = list(pool.map(lambda t: fetch_tile(client, layer, z, t[0] % n, t[1]), jobs))
    for (tx, ty), img in zip(jobs, tiles):
        canvas.paste(img, ((tx - tx0) * TILE_SIZE, (ty - ty0) * TILE_SIZE))
    left = round(x0 - tx0 * TILE_SIZE)
    top = round(y0 - ty0 * TILE_SIZE)
    w = max(1, round(x1 - x0))
    h = max(1, round(y1 - y0))
    return canvas.crop((left, top, left + w, top + h)), (tx0 * TILE_SIZE + left, ty0 * TILE_SIZE + top)


def ground_resolution(lat: float, z: int) -> float:
    """Metres per pixel at latitude for Web Mercator zoom z."""
    return math.cos(math.radians(lat)) * 2 * math.pi * 6378137.0 / (TILE_SIZE * 2 ** z)
