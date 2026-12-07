"""Generate LoRaMapper brand assets (logos, favicons) from code.

Brand (chosen from docs/brand/kit.html, selection L21-F08-C02):
  mark    L21 "Waypoint": a map waypoint diamond with a centre node
  type    Exo 2 (ExtraBold 800 display, Regular/SemiBold text), SIL OFL 1.1
  colour  C02 "Signal orange"

Outputs (committed, so the app needs nothing at runtime):
  loramapper/static/brand/*.svg|png|ico   app favicon + header logos
  docs/brand/logo/*.svg|png               logo pack for docs, press, social

Run:  uv run python scripts/brand.py      (needs dev deps: fonttools, playwright)
"""

from __future__ import annotations

import io
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "loramapper" / "static" / "vendor" / "fonts"
APP_BRAND = ROOT / "loramapper" / "static" / "brand"
DOC_LOGO = ROOT / "docs" / "brand" / "logo"

# ---- palette C02 "Signal orange" (single source of truth; mirrored in styles.css and pdf.py)
ORANGE = "#ff5a1f"       # primary
ORANGE_TEXT = "#e2470e"  # primary for text on white (higher contrast)
NAVY = "#1b2a41"         # accent / header
INK = "#121a26"
PAPER = "#ffffff"


DIAMOND = "M32 6L56 32L32 58L8 32Z"          # outer waypoint diamond
DIAMOND_HOLE = "M32 18L19 32L32 46L45 32Z"   # inner diamond, cut out (even-odd)


def mark(p: str, a: str) -> str:
    """Waypoint mark (kit L21), viewBox 0 0 64 64. p = diamond colour, a = centre-node colour.

    The inner diamond is a true hole, so the mark sits on any background and works in mono.
    """
    return (f'<path d="{DIAMOND} {DIAMOND_HOLE}" fill="{p}" fill-rule="evenodd"/>'
            f'<circle cx="32" cy="32" r="5" fill="{a}"/>')


def svg(inner: str, w: float, h: float) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}">'
            f'{inner}</svg>\n')


def tile(bg: str = NAVY, fg: str = PAPER, acc: str = ORANGE, rx: float = 14) -> str:
    """App-icon / favicon: white diamond with orange centre on a rounded navy tile."""
    return (f'<rect width="64" height="64" rx="{rx:g}" fill="{bg}"/>'
            f'<g transform="translate(32 32) scale(.86) translate(-32 -32)">{mark(fg, acc)}</g>')


class Wordmark:
    """Outline "LoRaMapper" in Exo 2 ExtraBold to SVG paths (no font needed to display)."""

    def __init__(self, ttf: Path):
        self.font = TTFont(ttf)
        self.gs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.cap = self.font["OS/2"].sCapHeight

    def paths(self, text: str, x: float, baseline: float, size: float) -> tuple[str, float]:
        s = size / self.upm
        out = []
        for ch in text:
            g = self.cmap[ord(ch)]
            pen = SVGPathPen(self.gs)
            self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
            out.append(pen.getCommands())
            x += self.gs[g].width * s
        return " ".join(out), x

    def cap_height(self, size: float) -> float:
        return self.cap * size / self.upm


def lockup(wm: Wordmark, c1: str, c2: str, p: str, a: str, size: float = 46) -> tuple[str, float, float]:
    """Horizontal lockup: diamond mark + LoRa(c1) Mapper(c2)."""
    h = 64
    base = h / 2 + wm.cap_height(size) / 2
    x0 = 48 + 13  # diamond spans x 8..56; it is shifted left by 8 so the lockup has no blank margin
    d1, x1 = wm.paths("LoRa", x0, base, size)
    d2, x2 = wm.paths("Mapper", x1, base, size)
    inner = (f'<g transform="translate(-8 0)">{mark(p, a)}</g>'
             f'<path d="{d1}" fill="{c1}"/><path d="{d2}" fill="{c2}"/>')
    return inner, x2 + 2, h


def raster(svgs: dict[Path, tuple[str, int, int]]) -> None:
    """Render SVG strings to PNG with headless Chromium (system Chrome if present)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="chrome")
        except Exception:
            browser = pw.chromium.launch()
        for out, (markup, w, h) in svgs.items():
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.set_content(f'<html><body style="margin:0;background:transparent">'
                             f'{markup.replace("<svg ", f"<svg style=display:block width={w} height={h} ", 1)}'
                             f'</body></html>')
            page.screenshot(path=str(out), omit_background=True, clip={"x": 0, "y": 0, "width": w, "height": h})
            page.close()
        browser.close()


def main() -> None:
    APP_BRAND.mkdir(parents=True, exist_ok=True)
    DOC_LOGO.mkdir(parents=True, exist_ok=True)
    wm = Wordmark(FONTS / "Exo2-ExtraBold.ttf")

    files: dict[Path, str] = {}
    files[DOC_LOGO / "mark.svg"] = svg(mark(ORANGE, NAVY), 64, 64)
    files[DOC_LOGO / "mark-on-dark.svg"] = svg(mark(PAPER, ORANGE), 64, 64)
    files[DOC_LOGO / "mark-mono-black.svg"] = svg(mark(INK, INK), 64, 64)
    files[DOC_LOGO / "mark-mono-white.svg"] = svg(mark(PAPER, PAPER), 64, 64)
    files[DOC_LOGO / "app-icon.svg"] = svg(tile(), 64, 64)
    inner, w, h = lockup(wm, INK, ORANGE_TEXT, ORANGE, NAVY)
    files[DOC_LOGO / "logo.svg"] = svg(inner, w, h)
    inner_d, wd, hd = lockup(wm, PAPER, ORANGE, PAPER, ORANGE)
    files[DOC_LOGO / "logo-on-dark.svg"] = svg(inner_d, wd, hd)
    inner_m, wm_, hm = lockup(wm, INK, INK, INK, INK)
    files[DOC_LOGO / "logo-mono-black.svg"] = svg(inner_m, wm_, hm)

    # app copies
    files[APP_BRAND / "favicon.svg"] = files[DOC_LOGO / "app-icon.svg"]
    files[APP_BRAND / "logo-on-dark.svg"] = files[DOC_LOGO / "logo-on-dark.svg"]
    files[APP_BRAND / "mark-on-dark.svg"] = files[DOC_LOGO / "mark-on-dark.svg"]
    files[APP_BRAND / "logo.svg"] = files[DOC_LOGO / "logo.svg"]
    for path, text in files.items():
        path.write_text(text)
        print("wrote", path.relative_to(ROOT))

    icon = files[DOC_LOGO / "app-icon.svg"]
    pngs = {
        APP_BRAND / "favicon-32.png": (icon, 32, 32),
        APP_BRAND / "apple-touch-icon.png": (svg(tile(rx=0), 64, 64), 180, 180),
        APP_BRAND / "icon-512.png": (icon, 512, 512),
        DOC_LOGO / "app-icon-512.png": (icon, 512, 512),
        DOC_LOGO / "logo-1200.png": (files[DOC_LOGO / "logo.svg"], 1200, round(1200 * h / w)),
        DOC_LOGO / "logo-on-dark-1200.png": (files[DOC_LOGO / "logo-on-dark.svg"], 1200, round(1200 * hd / wd)),
    }
    raster(pngs)
    for p in pngs:
        print("wrote", p.relative_to(ROOT))

    # multi-size .ico from the 512 render
    from PIL import Image
    big = Image.open(APP_BRAND / "icon-512.png").convert("RGBA")
    big.save(APP_BRAND / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print("wrote", (APP_BRAND / "favicon.ico").relative_to(ROOT))


if __name__ == "__main__":
    main()
