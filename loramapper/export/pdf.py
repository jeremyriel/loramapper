"""Server-side printable PDF: stitched topo (+satellite) with vector overlays and map furniture."""

from __future__ import annotations

import io
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import landscape, letter, portrait, TABLOID
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.pdfgen.canvas import FILL_EVEN_ODD

from ..terrain.tiles import lonlat_to_global_px
from .tilestitch import LAYERS, choose_zoom, ground_resolution, stitch

FONT_DIR = Path(__file__).resolve().parents[1] / "static" / "vendor" / "fonts"
SANS_B = FONT_DIR / "PTSansNarrow-Bold.ttf"
SANS = FONT_DIR / "PTSansNarrow-Regular.ttf"
SERIF_I = FONT_DIR / "PTSerif-Italic.ttf"
BRAND_XB = FONT_DIR / "Exo2-ExtraBold.ttf"
BRAND_R = FONT_DIR / "Exo2-Regular.ttf"

# brand colours (docs/brand/README.md)
BRAND_ORANGE = (0xFF / 255, 0x5A / 255, 0x1F / 255)
BRAND_ORANGE_TEXT = (0xE2 / 255, 0x47 / 255, 0x0E / 255)
BRAND_NAVY = (0x1B / 255, 0x2A / 255, 0x41 / 255)
BRAND_INK = (0x12 / 255, 0x1A / 255, 0x26 / 255)
REPO_URL = "github.com/jeremyriel/loramapper"

RED = (208, 0, 0)
RANGE_FILL = (207, 230, 255, 46)     # #cfe6ff @ 0.18
RANGE_STROKE = (127, 179, 230, 255)  # #7fb3e6
OBST = (122, 74, 42)
GAP = (200, 30, 30)

_fonts_registered = False


def _register_fonts():
    global _fonts_registered
    if not _fonts_registered:
        pdfmetrics.registerFont(TTFont("PTSansNarrow-Bold", str(SANS_B)))
        pdfmetrics.registerFont(TTFont("PTSansNarrow", str(SANS)))
        pdfmetrics.registerFont(TTFont("PTSerif-Italic", str(SERIF_I)))
        pdfmetrics.registerFont(TTFont("Exo2-ExtraBold", str(BRAND_XB)))
        pdfmetrics.registerFont(TTFont("Exo2", str(BRAND_R)))
        _fonts_registered = True


def _hatch_layer(size, spacing, color, width):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = size
    for off in range(-h, w, spacing):
        d.line([(off, h), (off + h, 0)], fill=color, width=width)
    return layer


def render_map(view: dict, project: dict, coverage: list[dict], opts: dict) -> tuple[Image.Image, int, dict]:
    bounds = opts["bounds"]
    base = opts.get("base", "usgs_topo")
    target_w = int(opts.get("target_px", 2400))
    z = choose_zoom(bounds, target_w, LAYERS[base]["max_zoom"])
    img, (ox, oy) = stitch(base, bounds, z)
    img = img.convert("RGBA")
    if opts.get("sat"):
        sat_layer = opts.get("sat_source", "esri_imagery")
        sat, _ = stitch(sat_layer, bounds, z)
        sat = sat.convert("RGBA").resize(img.size)
        alpha = max(0.0, min(1.0, float(opts.get("sat_opacity", 0.6))))
        img = Image.blend(img, sat, alpha)

    scale = max(1.0, img.width / 900.0)  # line widths / fonts relative to output size

    def px(lat, lon):
        x, y = lonlat_to_global_px(lat, lon, z)
        return (x - ox, y - oy)

    # ---- range circles (translucent)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for s in view["sites"]:
        for c in s["circles"]:
            d.polygon([px(a, o) for a, o in c["ring"]], fill=RANGE_FILL)
    img = Image.alpha_composite(img, ov)
    d = ImageDraw.Draw(img)
    for s in view["sites"]:
        for c in s["circles"]:
            d.line([px(a, o) for a, o in c["ring"]], fill=RANGE_STROKE, width=max(1, round(1.5 * scale)))

    # ---- coverage gaps (red hatch)
    for cov in coverage:
        for poly in cov["gaps"]:
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).polygon([px(a, o) for a, o in poly[0]], fill=255)
            for hole in poly[1:]:
                ImageDraw.Draw(mask).polygon([px(a, o) for a, o in hole], fill=0)
            hatch = _hatch_layer(img.size, round(10 * scale), GAP + (150,), max(1, round(scale)))
            img.paste(hatch, (0, 0), Image.composite(hatch, Image.new("RGBA", img.size), mask).split()[3])
    d = ImageDraw.Draw(img)
    for a in project["aois"]:
        ring = [px(p[0], p[1]) for p in a["coords"]]
        d.line(ring + ring[:1], fill=(40, 40, 40), width=max(1, round(2 * scale)))

    # ---- obstacles (brown, hatched)
    f_serif = ImageFont.truetype(str(SERIF_I), round(15 * scale))
    for o in project["obstacles"]:
        pts = [px(p[0], p[1]) for p in o["coords"]]
        if o["geom_type"] == "polygon" and len(pts) >= 3:
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).polygon(pts, fill=255)
            hatch = _hatch_layer(img.size, round(8 * scale), OBST + (170,), max(1, round(scale)))
            img.paste(hatch, (0, 0), Image.composite(hatch, Image.new("RGBA", img.size), mask).split()[3])
            d = ImageDraw.Draw(img)
            d.line(pts + pts[:1], fill=OBST, width=max(1, round(2 * scale)))
        elif len(pts) >= 2:
            d = ImageDraw.Draw(img)
            d.line(pts, fill=OBST, width=max(2, round(3 * scale)))
        if o["name"]:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            d.text((cx, cy), o["name"], font=f_serif, fill=OBST, anchor="mm",
                   stroke_width=max(1, round(2 * scale)), stroke_fill=(255, 255, 255))

    # ---- links
    d = ImageDraw.Draw(img)
    f_small = ImageFont.truetype(str(SANS_B), round(13 * scale))
    for l in view["links"]:
        d.line([px(a, o) for a, o in l["line"]], fill=RED, width=max(2, round(3 * scale)))
    for l in view["links"]:
        mx, my = px(*l["midpoint"])
        txt = f"{l['true_ab']:.1f}°T  {l['mag_ab']:.1f}°M  {l['distance_mi']:.2f} mi"
        d.text((mx, my - 10 * scale), txt, font=f_small, fill=RED, anchor="mb",
               stroke_width=max(1, round(2 * scale)), stroke_fill=(255, 255, 255))

    # ---- sites: topo X + label
    f_label = ImageFont.truetype(str(SANS_B), round(18 * scale))
    arm = 9 * scale
    for s in view["sites"]:
        x, y = px(s["lat"], s["lon"])
        for col, w in (((255, 255, 255), round(6 * scale)), ((0, 0, 0), max(2, round(2.5 * scale)))):
            d.line([(x - arm, y - arm), (x + arm, y + arm)], fill=col, width=w)
            d.line([(x - arm, y + arm), (x + arm, y - arm)], fill=col, width=w)
        label = f"{s['short_name']} · {s['name']}" if s.get("short_name") else s["name"]
        d.text((x + arm + 4 * scale, y), label.upper(), font=f_label, fill=(0, 0, 0), anchor="lm",
               stroke_width=max(1, round(3 * scale)), stroke_fill=(255, 255, 255))

    attributions = [LAYERS[base]["attribution"]]
    if opts.get("sat"):
        attributions.append(LAYERS[opts.get("sat_source", "esri_imagery")]["attribution"])
    return img.convert("RGB"), z, {"attribution": " | ".join(attributions)}


def _nice_scale(max_m: float) -> tuple[float, str, float]:
    """Pick a round scale-bar length <= max_m. Returns (metres, label, unit_factor)."""
    miles = max_m / 1609.344
    for v in (50, 20, 10, 5, 2, 1, 0.5, 0.25, 0.1):
        if v <= miles:
            return v * 1609.344, f"{v:g} mi", v
    return 0.1 * 1609.344, "0.1 mi", 0.1


def _brand(c, right: float, base: float, size: float = 15) -> None:
    """LoRaMapper waypoint-diamond mark + wordmark, right-aligned at (right, base). Pure vector."""
    s = size / 64
    word = size * 0.78
    w_lora = pdfmetrics.stringWidth("LoRa", "Exo2-ExtraBold", word)
    w_mapper = pdfmetrics.stringWidth("Mapper", "Exo2-ExtraBold", word)
    tx = right - w_lora - w_mapper
    c.setFont("Exo2-ExtraBold", word)
    c.setFillColorRGB(*BRAND_INK)
    c.drawString(tx, base, "LoRa")
    c.setFillColorRGB(*BRAND_ORANGE_TEXT)
    c.drawString(tx + w_lora, base, "Mapper")
    cx, cy = tx - size * 0.52, base + word * 0.36
    P = lambda x, y: (cx + (x - 32) * s, cy + (32 - y) * s)  # mark is drawn in a 64-unit box, y down
    path = c.beginPath()
    for ring in (((32, 6), (56, 32), (32, 58), (8, 32)), ((32, 18), (19, 32), (32, 46), (45, 32))):
        path.moveTo(*P(*ring[0]))
        for pt in ring[1:]:
            path.lineTo(*P(*pt))
        path.close()
    c.setFillColorRGB(*BRAND_ORANGE)
    c.drawPath(path, stroke=0, fill=1, fillMode=FILL_EVEN_ODD)  # inner diamond is a hole
    c.setFillColorRGB(*BRAND_NAVY)
    c.circle(cx, cy, 5 * s, stroke=0, fill=1)
    c.setFillColorRGB(0, 0, 0)


def build_pdf(view: dict, project: dict, coverage: list[dict], opts: dict) -> bytes:
    _register_fonts()
    paper = TABLOID if opts.get("paper") == "tabloid" else letter
    page = landscape(paper) if opts.get("orientation", "landscape") == "landscape" else portrait(paper)
    pw, ph = page
    margin = 0.4 * inch
    footer_h = 1.55 * inch

    img, z, meta = render_map(view, project, coverage, {**opts, "target_px": int(pw / 72 * 200)})

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=page, invariant=1)  # invariant=1: byte-stable output
    c.setTitle(opts.get("title") or project["name"])

    # map frame
    avail_w, avail_h = pw - 2 * margin, ph - 2 * margin - footer_h
    k = min(avail_w / img.width, avail_h / img.height)
    mw, mh = img.width * k, img.height * k
    mx, my = margin + (avail_w - mw) / 2, margin + footer_h + (avail_h - mh) / 2
    c.setFillColorRGB(1, 1, 1)
    c.rect(0, 0, pw, ph, fill=1, stroke=0)
    c.setFillColorRGB(0, 0, 0)
    jpg = io.BytesIO()
    img.save(jpg, format="JPEG", quality=88, optimize=True)  # fixed settings -> stable output
    jpg.seek(0)
    c.drawImage(ImageReader(jpg), mx, my, mw, mh)
    c.setLineWidth(1.2)
    c.rect(mx, my, mw, mh)

    # brand strip in the top margin
    _brand(c, pw - margin, ph - margin + 7, size=15)
    c.setFont("Exo2", 7)
    c.setFillColorRGB(0.36, 0.40, 0.46)
    c.drawString(margin, ph - margin + 9, f"Map LoRa nodes for deployment planning  ·  {REPO_URL}")
    c.setFillColorRGB(0, 0, 0)

    # title block
    fy = margin + footer_h - 0.3 * inch
    c.setFont("Exo2-ExtraBold", 17)
    c.setFillColorRGB(*BRAND_NAVY)
    c.drawString(margin, fy, opts.get("title") or project["name"])
    c.setFillColorRGB(0, 0, 0)
    c.setFont("PTSansNarrow", 9)
    decl = view.get("declination")
    c.drawString(margin, fy - 14,
                 f"LoRaMapper  |  {view['date']}  |  {project['freq_mhz']:g} MHz  |  "
                 f"{view['magnetic_model']}" + (f" declination {decl:+.2f}°" if decl is not None else ""))
    c.drawString(margin, fy - 26, meta["attribution"])

    # scale bar (valid at map centre latitude)
    lat_c = (opts["bounds"]["n"] + opts["bounds"]["s"]) / 2
    m_per_img_px = ground_resolution(lat_c, z)
    m_per_pt = m_per_img_px / k
    bar_m, bar_label, _ = _nice_scale(m_per_pt * 2.2 * inch)
    bar_pt = bar_m / m_per_pt
    bx, by = margin, fy - 52
    c.setLineWidth(0.8)
    for i in range(4):
        x0 = bx + bar_pt * i / 4
        c.setFillColorRGB(0, 0, 0) if i % 2 == 0 else c.setFillColorRGB(1, 1, 1)
        c.rect(x0, by, bar_pt / 4, 5, fill=1, stroke=1)
    c.setFillColorRGB(0, 0, 0)
    c.setFont("PTSansNarrow", 8)
    c.drawString(bx, by - 10, "0")
    c.drawRightString(bx + bar_pt, by - 10, bar_label)
    c.drawString(bx + bar_pt + 6, by, "(at centre latitude)")

    # north arrow (true + magnetic)
    ax, ay = margin + 3.3 * inch, fy - 50
    c.setLineWidth(1)
    c.line(ax, ay - 18, ax, ay + 18)
    p = c.beginPath(); p.moveTo(ax, ay + 24); p.lineTo(ax - 4, ay + 14); p.lineTo(ax + 4, ay + 14); p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.setFont("PTSansNarrow-Bold", 8)
    c.drawCentredString(ax, ay + 27, "TN")
    if decl is not None:
        ang = math.radians(decl)
        ex, ey = ax + 24 * math.sin(ang), ay - 18 + 42 * math.cos(ang)
        c.setDash(2, 1.5)
        c.line(ax, ay - 18, ex, ey)
        c.setDash()
        c.drawString(ex + 2, ey, "MN")
        c.setFont("PTSansNarrow", 7)
        c.drawCentredString(ax, ay - 28, f"{abs(decl):.1f}° {'E' if decl >= 0 else 'W'}")

    # legend
    lx, ly = margin + 4.0 * inch, fy - 4
    c.setFont("PTSansNarrow", 8)
    items = [("x", "Site"), ("red", "Link (true / magnetic bearing)"), ("range", "LoRa range circle"),
             ("obst", "Obstacle"), ("gap", "Coverage gap")]
    for i, (kind, label) in enumerate(items):
        yy = ly - i * 12
        if kind == "x":
            c.setLineWidth(1.4); c.line(lx, yy - 3, lx + 7, yy + 4); c.line(lx, yy + 4, lx + 7, yy - 3)
        elif kind == "red":
            c.setStrokeColorRGB(*(v / 255 for v in RED)); c.setLineWidth(2); c.line(lx - 2, yy, lx + 10, yy)
        elif kind == "range":
            c.setStrokeColorRGB(0.5, 0.7, 0.9); c.setFillColorRGB(0.81, 0.9, 1.0)
            c.circle(lx + 4, yy, 4.5, fill=1, stroke=1)
        elif kind == "obst":
            c.setStrokeColorRGB(*(v / 255 for v in OBST)); c.setFillColorRGB(0.8, 0.7, 0.6)
            c.rect(lx, yy - 4, 9, 8, fill=1, stroke=1)
        elif kind == "gap":
            c.setStrokeColorRGB(*(v / 255 for v in GAP)); c.setLineWidth(0.7)
            for j in range(3):
                c.line(lx + j * 3, yy - 4, lx + j * 3 + 4, yy + 4)
        c.setStrokeColorRGB(0, 0, 0); c.setFillColorRGB(0, 0, 0); c.setLineWidth(1)
        c.drawString(lx + 15, yy - 3, label)

    # link table
    tx = margin + 5.4 * inch
    col = [0, 1.75, 2.3, 2.8, 3.3, 3.8]
    headers = ["Link", "Dist mi", "True°", "Back°", "Mag°", "Obstacles"]
    ty = fy
    c.setFont("PTSansNarrow-Bold", 8)
    for h, cx in zip(headers, col):
        c.drawString(tx + cx * inch, ty, h)
    c.setFont("PTSansNarrow", 8)
    max_rows = 8
    for i, l in enumerate(view["links"][:max_rows]):
        yy = ty - 11 * (i + 1)
        row = [f"{l.get('short_a') or l['name_a']} > {l.get('short_b') or l['name_b']}"[:34], f"{l['distance_mi']:.2f}", f"{l['true_ab']:.1f}",
               f"{l['true_ba']:.1f}", f"{l['mag_ab']:.1f}",
               ", ".join(h["name"] or h["kind"] for h in l["obstacle_hits"])[:30] or "-"]
        for v, cx in zip(row, col):
            if tx + cx * inch < pw - margin:
                c.drawString(tx + cx * inch, yy, v)
    if len(view["links"]) > max_rows:
        c.drawString(tx, ty - 11 * (max_rows + 1), f"+ {len(view['links']) - max_rows} more links")

    c.showPage()
    c.save()
    return buf.getvalue()
