"""Elevation from AWS Open Data Terrain Tiles (Terrarium encoding), cached on disk.

Tile URL: https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png
Decoding: elevation_m = R*256 + G + B/256 - 32768

Tiles are fetched once and kept under data/tiles/terrarium, so repeat analyses
are identical and work offline.
"""

from __future__ import annotations

import io
import math
import threading
from collections import OrderedDict
from pathlib import Path

import httpx
import numpy as np
from PIL import Image

from ..env import env

TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
TILE_SIZE = 256
DEFAULT_ZOOM = 12
USER_AGENT = "LoRaMapper/1.0 (local planning tool)"


def data_dir() -> Path:
    return Path(env("DATA") or Path(__file__).resolve().parents[2] / "data")


def lonlat_to_global_px(lat: float, lon: float, z: int) -> tuple[float, float]:
    """Web-Mercator global pixel coordinates at zoom z (origin top-left)."""
    lat = max(min(lat, 85.05112878), -85.05112878)
    n = TILE_SIZE * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


class TerrainSource:
    def __init__(self, zoom: int = DEFAULT_ZOOM, cache_dir: Path | None = None,
                 fetch: bool = True, mem_tiles: int = 64):
        self.zoom = zoom
        self.cache_dir = cache_dir or (data_dir() / "tiles" / "terrarium")
        self.fetch = fetch
        self._mem: OrderedDict[tuple[int, int, int], np.ndarray] = OrderedDict()
        self._mem_max = mem_tiles
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- tiles
    def _tile_path(self, z: int, x: int, y: int) -> Path:
        return self.cache_dir / str(z) / str(x) / f"{y}.png"

    def _load_tile(self, z: int, x: int, y: int) -> np.ndarray:
        key = (z, x, y)
        with self._lock:
            if key in self._mem:
                self._mem.move_to_end(key)
                return self._mem[key]
        path = self._tile_path(z, x, y)
        if path.exists():
            data = path.read_bytes()
        else:
            if not self.fetch:
                raise RuntimeError(f"Terrain tile {z}/{x}/{y} not cached and fetching disabled")
            r = httpx.get(TILE_URL.format(z=z, x=x, y=y), timeout=30.0,
                          headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            data = r.content
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(path)
        arr = decode_terrarium(data)
        with self._lock:
            self._mem[key] = arr
            while len(self._mem) > self._mem_max:
                self._mem.popitem(last=False)
        return arr

    def _pixel(self, gx: int, gy: int) -> float:
        z = self.zoom
        n_tiles = 2 ** z
        tx, px = divmod(gx, TILE_SIZE)
        ty, py = divmod(gy, TILE_SIZE)
        tx %= n_tiles  # wrap longitude
        ty = min(max(ty, 0), n_tiles - 1)
        return float(self._load_tile(z, tx, ty)[py, px])

    # ---------------------------------------------------------------- sampling
    def elevation(self, lat: float, lon: float) -> float:
        """Bilinear-interpolated elevation (m) using pixel-centre convention."""
        x, y = lonlat_to_global_px(lat, lon, self.zoom)
        fx, fy = x - 0.5, y - 0.5
        x0, y0 = math.floor(fx), math.floor(fy)
        dx, dy = fx - x0, fy - y0
        v00 = self._pixel(x0, y0)
        v10 = self._pixel(x0 + 1, y0)
        v01 = self._pixel(x0, y0 + 1)
        v11 = self._pixel(x0 + 1, y0 + 1)
        return (v00 * (1 - dx) * (1 - dy) + v10 * dx * (1 - dy)
                + v01 * (1 - dx) * dy + v11 * dx * dy)

    def elevations(self, pts: list[tuple[float, float]]) -> list[float]:
        return [self.elevation(lat, lon) for lat, lon in pts]


def decode_terrarium(png_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    a = np.asarray(img, dtype=np.float64)
    return a[:, :, 0] * 256.0 + a[:, :, 1] + a[:, :, 2] / 256.0 - 32768.0
