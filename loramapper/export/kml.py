"""KML export (Google Earth)."""

from __future__ import annotations

from xml.sax.saxutils import escape


def _coords(ring) -> str:
    return " ".join(f"{p[1]:.7f},{p[0]:.7f},0" for p in ring)


def export(view: dict, project: dict) -> str:
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
        f"<name>{escape(project['name'])}</name>",
        '<Style id="site"><IconStyle><Icon><href>http://maps.google.com/mapfiles/kml/shapes/cross-hairs.png</href></Icon></IconStyle></Style>',
        '<Style id="link"><LineStyle><color>ff0000d0</color><width>3</width></LineStyle></Style>',
        '<Style id="range"><LineStyle><color>ffe6b37f</color><width>1</width></LineStyle><PolyStyle><color>2effe6cf</color></PolyStyle></Style>',
        '<Style id="obstacle"><LineStyle><color>ff2a4a7a</color><width>2</width></LineStyle><PolyStyle><color>552a4a7a</color></PolyStyle></Style>',
        '<Style id="aoi"><LineStyle><color>ff333333</color><width>2</width></LineStyle><PolyStyle><fill>0</fill></PolyStyle></Style>',
        "<Folder><name>Sites</name>",
    ]
    for s in view["sites"]:
        label = f"{s['short_name']} · {s['name']}" if s.get("short_name") else s["name"]
        out.append(f"<Placemark><name>{escape(label)}</name><styleUrl>#site</styleUrl>"
                   f"<description>{escape(s['formats']['dd'])} | {escape(s['formats']['mgrs'])}</description>"
                   f"<Point><coordinates>{s['lon']:.7f},{s['lat']:.7f},0</coordinates></Point></Placemark>")
    out.append("</Folder><Folder><name>Range circles</name>")
    for s in view["sites"]:
        for c in s["circles"]:
            out.append(f"<Placemark><name>{escape(s['name'])} {c['radius_mi']:.2f} mi</name><styleUrl>#range</styleUrl>"
                       f"<Polygon><outerBoundaryIs><LinearRing><coordinates>{_coords(c['ring'])}</coordinates>"
                       f"</LinearRing></outerBoundaryIs></Polygon></Placemark>")
    out.append("</Folder><Folder><name>Links</name>")
    for l in view["links"]:
        desc = (f"{l['distance_mi']:.3f} mi / {l['distance_km']:.3f} km; true {l['true_ab']:.1f}° / back {l['true_ba']:.1f}°; "
                f"magnetic {l['mag_ab']:.1f}° (decl {l['declination']:+.2f}°)")
        out.append(f"<Placemark><name>{escape(l['name_a'])} - {escape(l['name_b'])}</name><styleUrl>#link</styleUrl>"
                   f"<description>{escape(desc)}</description>"
                   f"<LineString><tessellate>1</tessellate><coordinates>{_coords(l['line'])}</coordinates></LineString></Placemark>")
    out.append("</Folder><Folder><name>Obstacles</name>")
    for o in project["obstacles"]:
        name = escape(o["name"] or o["kind"])
        if o["geom_type"] == "polygon":
            ring = o["coords"] + o["coords"][:1]
            out.append(f"<Placemark><name>{name}</name><styleUrl>#obstacle</styleUrl><Polygon><outerBoundaryIs><LinearRing>"
                       f"<coordinates>{_coords(ring)}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")
        else:
            out.append(f"<Placemark><name>{name}</name><styleUrl>#obstacle</styleUrl><LineString>"
                       f"<coordinates>{_coords(o['coords'])}</coordinates></LineString></Placemark>")
    out.append("</Folder><Folder><name>Areas of interest</name>")
    for a in project["aois"]:
        ring = a["coords"] + a["coords"][:1]
        out.append(f"<Placemark><name>{escape(a['name'])}</name><styleUrl>#aoi</styleUrl><Polygon><outerBoundaryIs><LinearRing>"
                   f"<coordinates>{_coords(ring)}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")
    out.append("</Folder></Document></kml>")
    return "\n".join(out)
