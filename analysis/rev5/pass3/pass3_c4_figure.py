#!/usr/bin/env python3
"""Rev5 Pass 3: the C4 GND island (R5-003), drawn from the Gerbers, V5 beside V4.1.

Usage: pass3_c4_figure.py V5_DIR V41_DIR OUT_DIR
Writes c4_island_V5_vs_V41.svg (B.Cu around U3/C4; the GND pour grey, the
isolated V5 island red, other copper coloured by net, nets labelled) and
c4_island.txt: the island's size, the copper that encloses it, and whether a
0.6 mm GND via fits inside it where F.Cu is also GND pour (one way to join it).
"""
import collections
import os
import sys

from shapely.geometry import Point, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import NO_NET, func_kind, pad_label, parse_gerber  # noqa: E402

V5, V41, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
WIN = box(206.0, 149.0, 220.0, 161.0)
VIA_R = 0.3
PALETTE = ["#1f77b4", "#2ca02c", "#9467bd", "#8c564b", "#e377c2", "#17becf", "#bcbd22", "#ff7f0e", "#7f7f7f",
           "#393b79", "#637939", "#8c6d31"]
T = []


def load(d):
    out = {}
    for l, f in (("F", "F_Cu"), ("B", "B_Cu")):
        objs = parse_gerber(os.path.join(d, f"WavetableController-{f}.gbr"))
        for o in objs:
            k = func_kind(o["func"])
            if o["kind"] == "region":
                k = "pad" if o["pad"] else ("zone" if k == "track" else k)
            o["ck"], o["lab"] = k, pad_label(o["pad"])
        out[l] = objs
    return out


def analyse(tag, d):
    cu = load(d)
    b = [o for o in cu["B"] if o["geom"].intersects(WIN)]
    c4 = [o for o in cu["B"] if o["lab"] == "C4.2"][0]["geom"]
    gnd_b = unary_union([o["geom"] for o in cu["B"] if o["net"] == "GND" and o["ck"] == "zone"])
    parts = list(getattr(gnd_b, "geoms", [gnd_b]))
    near = [p for p in parts if p.intersects(c4.buffer(0.6))]
    island = min(near, key=lambda p: p.area) if near else None
    small = island if island is not None and island.area < 50 else None
    T.append(f"## {tag}")
    if small is None:
        T.append(f"C4.2 reaches the GND pour piece of {island.area:.0f} mm2 (the main pour): no small island")
    else:
        x0, y0, x1, y1 = small.bounds
        T.append(f"C4.2 sits on a GND pour island of {small.area:.2f} mm2, bbox ({x0:.2f}, {y0:.2f})-({x1:.2f}, {y1:.2f})")
        ring = small.buffer(0.8).difference(small)
        enc = collections.Counter()
        for o in b:
            if o["net"] != "GND" and o["geom"].intersects(ring):
                enc[(o["net"], o["ck"], o["lab"] or (f"{o['width']:.2f} mm" if o["kind"] == "draw" else ""))] += 1
        T.append("copper within 0.8 mm of the island: " + "; ".join(f"{n} {k} {lab}".strip() for (n, k, lab) in sorted(enc)))
        gnd_f = unary_union([o["geom"] for o in cu["F"] if o["net"] == "GND" and o["ck"] == "zone"])
        room = small.buffer(-VIA_R - 0.05).intersection(gnd_f.buffer(-VIA_R - 0.05))
        busy = unary_union([o["geom"] for o in cu["B"] if o["ck"] == "pad" and o["net"] not in NO_NET]).buffer(VIA_R + 0.1)
        room = room.difference(busy)
        if room.is_empty:
            T.append("a 0.6 mm GND via does not fit inside the island where F.Cu is GND pour")
        else:
            p = room.representative_point()
            T.append(f"a 0.6 mm GND via fits inside the island over F.Cu GND pour: {room.area:.2f} mm2 of room, "
                     f"e.g. at ({p.x:.2f}, {p.y:.2f})")
    return b, small


def svg_panel(objs, island, x_off, title):
    minx, miny, maxx, maxy = WIN.bounds
    s = 40.0
    out = [f'<g transform="translate({x_off},30)">',
           f'<rect x="0" y="0" width="{(maxx - minx) * s}" height="{(maxy - miny) * s}" fill="#ffffff" stroke="#000"/>',
           f'<text x="4" y="-8" font-size="16" font-family="sans-serif">{title}</text>']
    nets = sorted({o["net"] for o in objs if o["net"] not in NO_NET and o["net"] != "GND"})
    col = {n: PALETTE[i % len(PALETTE)] for i, n in enumerate(nets)}

    def path(g, fill, opacity=1.0, stroke="none"):
        g = g.intersection(WIN)
        if g.is_empty:
            return ""
        polys = getattr(g, "geoms", [g])
        d = []
        for p in polys:
            if p.geom_type != "Polygon":
                continue
            for ring in [p.exterior, *p.interiors]:
                pts = [((x - minx) * s, (y - miny) * s) for x, y in ring.coords]
                d.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z")
        return (f'<path d="{" ".join(d)}" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" '
                f'fill-rule="evenodd"/>') if d else ""

    for o in objs:
        if o["net"] == "GND" and o["ck"] == "zone":
            out.append(path(o["geom"], "#c8c8c8"))
    if island is not None:
        out.append(path(island, "#d62728"))
    for o in objs:
        if o["ck"] == "zone":
            continue
        fill = "#808080" if o["net"] == "GND" else col.get(o["net"], "#000000")
        out.append(path(o["geom"], fill, 0.85))
    labelled = set()
    for o in sorted(objs, key=lambda o: o["kind"] != "draw"):  # label nets on tracks first, pads second
        n = o["net"]
        if n in labelled or n in NO_NET or o["ck"] == "zone":
            continue
        if o["kind"] == "draw" or o["ck"] == "pad":
            c = o["geom"].intersection(WIN).representative_point()
            if c.is_empty:
                continue
            labelled.add(n)
            out.append(f'<text x="{(c.x - minx) * s + 3:.1f}" y="{(c.y - miny) * s - 3:.1f}" font-size="11" '
                       f'font-family="sans-serif" fill="{col.get(n, "#404040")}">{n}</text>')
    for o in objs:
        if o["ck"] == "pad" and o["lab"].split(".")[0] in ("C4", "U3", "C2", "C3"):
            c = o["geom"].centroid
            if WIN.contains(c):
                out.append(f'<text x="{(c.x - minx) * s:.1f}" y="{(c.y - miny) * s + 4:.1f}" font-size="10" '
                           f'font-family="sans-serif" font-weight="bold" text-anchor="middle">{o["lab"]}</text>')
    out.append("</g>")
    return "\n".join(out)


b5, isl5 = analyse("V5 (Rev5, next build)", V5)
b41, isl41 = analyse("V4.1 (built boards)", V41)
w = (WIN.bounds[2] - WIN.bounds[0]) * 40
h = (WIN.bounds[3] - WIN.bounds[1]) * 40
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2 * w + 60}" height="{h + 70}" '
       f'viewBox="0 0 {2 * w + 60} {h + 70}">',
       '<rect width="100%" height="100%" fill="#f4f4f4"/>',
       svg_panel(b5, isl5, 10, "V5 B.Cu (bottom, viewed from the top): red = GND island holding only C4.2"),
       svg_panel(b41, isl41, w + 50, "V4.1 B.Cu (built boards): C4.2 on the main GND pour"),
       f'<text x="10" y="{h + 60}" font-size="11" font-family="sans-serif">x {WIN.bounds[0]:.0f}-{WIN.bounds[2]:.0f} mm, '
       f'y {WIN.bounds[1]:.0f}-{WIN.bounds[3]:.0f} mm (pcbnew coordinates); grey = GND pour, dark grey = GND tracks/pads</text>',
       "</svg>"]
with open(os.path.join(OUT, "c4_island_V5_vs_V41.svg"), "w") as fh:
    fh.write("\n".join(svg))
with open(os.path.join(OUT, "c4_island.txt"), "w") as fh:
    fh.write("\n".join(T) + "\n")
print("\n".join(T))
