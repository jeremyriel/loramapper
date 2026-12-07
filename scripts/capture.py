"""Capture documentation screenshots and social cards from the real app.

    uv run python scripts/capture.py              # screenshots + cards
    uv run python scripts/capture.py --cards      # re-render cards only (uses existing screenshots)

What it does
  1. Starts LoRaMapper on a throwaway data directory (your own database is never touched),
     so the first-run seed gives the synthetic Chicago / TRAILblazer demo maps.
  2. Drives Chromium (system Chrome if installed, else Playwright's) through every feature
     and writes PNGs to docs/screenshots/.
  3. Exports a real server-side PDF and rasterises page 1 (docs/examples/).
  4. Renders social cards from docs/brand/social/templates/card.html to docs/brand/social/.

Needs network access for map tiles and terrain. Dev deps: playwright, pypdfium2.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
EXAMPLES = ROOT / "docs" / "examples"
SOCIAL = ROOT / "docs" / "brand" / "social"
ASSETS = SOCIAL / "assets"
TEMPLATE = SOCIAL / "templates" / "card.html"
VIEWPORT = {"width": 1600, "height": 1000}

CARDS = {  # name: (width, height, layout)
    "github-social-preview": (1280, 640, "wide"),
    "og-image": (1200, 630, "wide"),
    "x-twitter": (1600, 900, "wide"),
    "linkedin": (1200, 627, "wide"),
    "instagram-square": (1080, 1080, "square"),
    "story-vertical": (1080, 1920, "story"),
    "readme-banner": (1280, 420, "banner"),
}


# ------------------------------------------------------------------ server

def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(data: Path, port: int) -> subprocess.Popen:
    env = {**os.environ, "LORAMAPPER_DATA": str(data), "LORAMAPPER_PORT": str(port)}
    proc = subprocess.Popen([sys.executable, "-m", "loramapper"], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    for _ in range(100):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1) as r:
                if json.loads(r.read()).get("app") == "loramapper":
                    return proc
        except Exception:
            time.sleep(0.2)
    proc.kill()
    raise SystemExit("server did not start")


# ------------------------------------------------------------------ page helpers

def settle(page: Page, extra_ms: int = 900) -> None:
    """Wait until Leaflet has no tiles loading, then a short pause for labels/fades."""
    page.wait_for_load_state("networkidle")
    page.wait_for_function(
        "() => [...document.querySelectorAll('#map .leaflet-tile')].every(t => t.complete)", timeout=30_000)
    page.wait_for_timeout(extra_ms)


def open_project(page: Page, name: str) -> None:
    pid = page.evaluate("""(name) => {
        const o = [...document.querySelectorAll('#project-select option')].find(o => o.textContent === name);
        document.querySelector('#project-select').value = o.value; return Number(o.value);
    }""", name)
    page.evaluate("(pid) => openProject(pid)", pid)
    page.wait_for_timeout(400)
    settle(page)


def view(page: Page, lat: float, lon: float, z: float) -> None:
    page.evaluate("([la, lo, z]) => map.setView([la, lo], z, {animate: false})", [lat, lon, z])
    settle(page)


def sidebar_to(page: Page, selector: str) -> None:
    page.evaluate("""(sel) => {
        const sb = document.querySelector('#sidebar'), el = document.querySelector(sel);
        sb.scrollTop = el.offsetTop - 70;
    }""", selector)
    page.wait_for_timeout(150)


def shrink(path: Path) -> None:
    """256-colour palette PNG (about 60 % smaller; map tiles and UI survive it well)."""
    from PIL import Image
    with Image.open(path) as im:
        q = im.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                                       dither=Image.Dither.FLOYDSTEINBERG)
    q.save(path, optimize=True)


def shot(page: Page, name: str, **kw) -> Path:
    out = SHOTS / f"{name}.png"
    page.evaluate("() => { document.querySelector('#cursor-readout').textContent = ''; }")
    page.screenshot(path=str(out), **kw)
    shrink(out)
    print("  ", out.relative_to(ROOT))
    return out


def run_los(page: Page, label: str) -> None:
    page.locator("#link-table tr", has_text=label).locator("button[data-act=los]").click()
    page.wait_for_selector("#profile-panel:not([hidden])", timeout=60_000)
    page.wait_for_timeout(600)
    settle(page, 400)


def close_profile(page: Page) -> None:
    page.evaluate("() => { document.querySelector('#profile-panel').hidden = true; }")


def reset_layers(page: Page) -> None:
    page.evaluate("""() => {
        document.querySelector('input[name=base][value=usgs_topo]').click();
        const sat = document.querySelector('#sat-toggle'); if (sat.checked) sat.click();
        const ed = document.querySelector('#edit-shapes'); if (ed.checked) ed.click();
        document.querySelector('#dialog').hidden = true;
        document.querySelector('#toast').hidden = true;
        setMode(null); S.measurePts = []; G.measure.clearLayers();
    }""")


# ------------------------------------------------------------------ screenshots

def capture_screens(page: Page, base_url: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    page.goto(base_url)
    settle(page)

    # 01 overview: UIC campus core, short codes + long names
    open_project(page, "TRAILblazer: UIC Campus Core")
    view(page, 41.8702, -87.6625, 15)
    shot(page, "01-overview-uic-campus")
    page.locator("#map-wrap").screenshot(path=str(ASSETS / "hero-map.png"))

    # 02 add a site: long + short name, DMS input, live preview in every format
    page.fill("#site-name", "TRAILblazer Little Italy")
    page.fill("#site-short", "TBLI")
    page.fill("#site-coord", "41°52'08\"N 87°39'28\"W")
    page.wait_for_timeout(900)
    shot(page, "02-add-site-coordinate-formats")
    page.evaluate("() => resetSiteForm()")

    # 03 site list with TB short codes
    sidebar_to(page, "#site-list")
    shot(page, "03-site-list-short-codes")

    # 04 range circles across the lakefront
    open_project(page, "TRAILblazer: Lakefront Corridor")
    shot(page, "04-range-circles-lakefront")

    # 05 links with true + magnetic bearings and the link table
    open_project(page, "TRAILblazer: Near West & Loop")
    view(page, 41.8790, -87.6420, 14)
    sidebar_to(page, "#link-table")
    shot(page, "05-links-bearings-table")

    # 06-08 terrain line of sight: clear, blocked, Fresnel-limited
    run_los(page, "TBUC → TBWL")
    shot(page, "06-los-clear")
    close_profile(page)
    run_los(page, "TBUC → TBLP")
    shot(page, "07-los-blocked-by-highrises")
    page.locator("#profile-panel").screenshot(path=str(ASSETS / "los-panel.png"))
    close_profile(page)

    # 09 obstacles: link crossing the Loop high-rise block gets an amber halo + warning
    view(page, 41.8792, -87.6395, 16)
    sidebar_to(page, "#obstacle-list")
    shot(page, "09-obstacles-link-warning")

    # 10 drawing an obstacle: the details dialog
    page.evaluate("""() => {
        S.pendingCoords = [[41.8812,-87.6452],[41.8812,-87.6440],[41.8804,-87.6440],[41.8804,-87.6452]];
        S.pendingType = 'polygon'; S.drawKind = 'obstacle'; openDialog('obstacle');
        document.querySelector('#dlg-name').value = 'Parking structure';
        document.querySelector('#dlg-height').value = '45';
    }""")
    page.wait_for_timeout(200)
    shot(page, "10-draw-obstacle-dialog")
    page.evaluate("() => { document.querySelector('#dialog').hidden = true; S.pendingCoords = null; }")

    # 11 edit shapes on the map
    page.check("#edit-shapes")
    page.wait_for_timeout(400)
    shot(page, "11-edit-shapes")
    reset_layers(page)

    # 08 Fresnel-limited long link (metro backbone)
    open_project(page, "TRAILblazer: Metro Backbone")
    run_los(page, "TBCI → TBMW")
    shot(page, "08-los-fresnel-limited")
    close_profile(page)

    # 12 coverage holes over the city
    sidebar_to(page, "#aoi-list")
    shot(page, "12-coverage-holes-metro")

    # 13 measure tool (rangefinding between any two points)
    reset_layers(page)
    pts = page.evaluate("""() => {
        const r = document.querySelector('#map').getBoundingClientRect();
        return [[41.8930, -87.7460], [41.9790, -87.6880]].map(([a, b]) => {
            const p = map.latLngToContainerPoint([a, b]); return [r.left + p.x, r.top + p.y];
        });
    }""")
    page.click("#measure-mode")
    for x, y in pts:
        page.mouse.click(x, y)
        page.wait_for_timeout(500)
    page.wait_for_timeout(600)
    shot(page, "13-measure-tool")
    reset_layers(page)

    # 14 satellite overlay at 60 %
    open_project(page, "TRAILblazer: UIC Campus Core")
    view(page, 41.8702, -87.6625, 15)
    page.check("#sat-toggle")
    sidebar_to(page, "#sat-toggle")
    settle(page, 1500)
    shot(page, "14-satellite-overlay")
    reset_layers(page)

    # 15 OpenTopoMap base layer
    open_project(page, "TRAILblazer: Lakefront Corridor")
    page.click("input[name=base][value=opentopomap]")
    sidebar_to(page, "#sat-toggle")
    settle(page, 1500)
    shot(page, "15-opentopomap-base")
    reset_layers(page)

    # 16 server-side PDF (real export, page 1 rasterised)
    open_project(page, "TRAILblazer: Near West & Loop")
    view(page, 41.8800, -87.6420, 14)
    sidebar_to(page, "#export-pdf")
    shot(page, "17-print-export-panel")
    pid = page.evaluate("() => S.pid")
    body = {"bounds": page.evaluate("() => currentBounds()"), "base": "usgs_topo",
            "paper": "letter", "orientation": "landscape"}
    req = urllib.request.Request(f"{base_url}api/projects/{pid}/export.pdf", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        pdf = r.read()
    pdf_path = EXAMPLES / "trailblazer-near-west-loop.pdf"
    pdf_path.write_bytes(pdf)
    print("  ", pdf_path.relative_to(ROOT))
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf_path))
    doc[0].render(scale=1.6).to_pil().save(SHOTS / "16-pdf-export.png", optimize=True)
    shrink(SHOTS / "16-pdf-export.png")
    doc.close()
    print("  ", (SHOTS / "16-pdf-export.png").relative_to(ROOT))

    # 18 browser print layout
    page.evaluate("() => fillPrintBlock()")
    page.emulate_media(media="print")
    page.set_viewport_size({"width": 1056, "height": 816})
    page.evaluate("() => map.invalidateSize({pan: false})")
    settle(page, 1200)
    shot(page, "18-browser-print-layout", full_page=True)
    page.emulate_media(media="screen")
    page.set_viewport_size(VIEWPORT)
    page.evaluate("() => map.invalidateSize({pan: false})")

    # 19 demo loader
    page.click("#demo-load")
    page.wait_for_selector("#toast:not([hidden])")
    settle(page, 300)
    shot(page, "19-load-demo-maps")


# ------------------------------------------------------------------ social cards

def capture_cards(browser) -> None:
    SOCIAL.mkdir(parents=True, exist_ok=True)
    for name, (w, h, layout) in CARDS.items():
        page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        page.goto(f"{TEMPLATE.as_uri()}?layout={layout}")
        page.wait_for_load_state("networkidle")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_timeout(300)
        out = SOCIAL / f"{name}.png"
        page.screenshot(path=str(out))
        page.close()
        print("  ", out.relative_to(ROOT), f"{w}x{h}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cards", action="store_true", help="only re-render social cards")
    args = ap.parse_args()
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="chrome")
        except Exception:
            browser = pw.chromium.launch()
        if not args.cards:
            data = Path(tempfile.mkdtemp(prefix="loramapper-capture-"))
            port = free_port()
            proc = start_server(data, port)
            try:
                ctx = browser.new_context(viewport=VIEWPORT, device_scale_factor=1)
                print("screenshots:")
                capture_screens(ctx.new_page(), f"http://127.0.0.1:{port}/")
                ctx.close()
            finally:
                proc.terminate()
                proc.wait(10)
                shutil.rmtree(data, ignore_errors=True)
        print("social cards:")
        capture_cards(browser)
        browser.close()


if __name__ == "__main__":
    main()
