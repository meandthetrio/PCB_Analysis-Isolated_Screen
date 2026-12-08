#!/usr/bin/env python3
"""V6 change 1 figure: the two shift-button corners, V5 beside V6, drawn from the Gerbers
and drill files only (no pcbnew).

Usage: v6_figure.py V5_GERBER_DIR V6_GERBER_DIR OUT.png   (needs matplotlib: pip install matplotlib)
Grey: F.Cu GND pour. Dark grey: other F.Cu copper. Blue outline: B.Cu copper.
Orange: the switch's signal net (/TAC_SHIFT_L or _R), both layers. Green: the switch's
GND pin. White: plated holes. Black: board outline. Dashed: the SKHH stem, Ø3.5, front
5.85 mm ahead of the pins (Alps SKHH catalogue p8, Drawing No.15).
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analysis", "rev5"))
from gerber_x2 import func_kind, pad_label, parse_drill, parse_gerber  # noqa: E402

V5, V6, OUT = sys.argv[1:4]
CORNERS = [("left", "TAC_SHIFT_L1", "/TAC_SHIFT_L", box(92.5, 59.0, 113.5, 76.0)),
           ("right", "TAC_SHIFT_R1", "/TAC_SHIFT_R", box(230.5, 59.0, 254.5, 76.0))]


def load(d):
    g = lambda f: parse_gerber(os.path.join(d, f"WavetableController-{f}.gbr"))
    cu = {"F": g("F_Cu"), "B": g("B_Cu")}
    edge = unary_union([o["geom"] for o in g("Edge_Cuts")])
    holes = parse_drill(os.path.join(d, "WavetableController-PTH.drl"), True)
    return cu, edge, holes


def patch(ax, geom, win, **kw):
    geom = geom.intersection(win)
    for p in getattr(geom, "geoms", [geom]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        verts, codes = [], []
        for ring in [p.exterior, *p.interiors]:
            xs = list(ring.coords)
            verts += xs
            codes += [Path.MOVETO] + [Path.LINETO] * (len(xs) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), **kw))


def panel(ax, data, ref, net, win, title):
    cu, edge, holes = data
    for o in cu["F"]:
        k = func_kind(o["func"])
        zone = o["kind"] == "region" and not o["pad"]
        sig = o["net"] == net
        gpin = pad_label(o["pad"]) == f"{ref}.1"
        if sig or gpin:
            continue
        patch(ax, o["geom"], win, facecolor="#d9d9d9" if zone else "#7a7a7a", edgecolor="none", zorder=1)
    bcu = unary_union([o["geom"] for o in cu["B"] if o["net"] != net])
    patch(ax, bcu, win, facecolor="none", edgecolor="#2b6cb0", linewidth=0.6, zorder=2)
    for l, alpha in (("B", 0.55), ("F", 1.0)):
        sig = unary_union([o["geom"] for o in cu[l] if o["net"] == net])
        patch(ax, sig, win, facecolor="#e8730c", alpha=alpha, edgecolor="#9c4a00", linewidth=0.4, zorder=3)
        gp = unary_union([o["geom"] for o in cu[l] if pad_label(o["pad"]) == f"{ref}.1"])
        patch(ax, gp, win, facecolor="#2f9e44", edgecolor="none", zorder=3)
    for h in holes:
        (x, y), w = h["a"], h["w"]
        if win.contains(Point(x, y)):
            patch(ax, Point(x, y).buffer(w / 2, 32), win, facecolor="white", edgecolor="black", linewidth=0.3, zorder=4)
    patch(ax, edge, win, facecolor="black", edgecolor="none", zorder=5)
    pins = [o for o in cu["F"] if pad_label(o["pad"]) in (f"{ref}.1", f"{ref}.2")]
    xs = [o["geom"].centroid.x for o in pins]
    y_pin = pins[0]["geom"].centroid.y
    cx = sum(xs) / 2
    ax.add_patch(Rectangle((cx - 1.75, y_pin - 5.85), 3.5, 2.85, fill=False, linestyle="--", linewidth=1.0,
                           edgecolor="black", zorder=6))
    ax.text(cx, y_pin - 5.85 + 1.45, f"stem\nx {cx:.2f}", ha="center", va="center", fontsize=6, zorder=7)
    x0, y0, x1, y1 = win.bounds
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=6)


d5, d6 = load(V5), load(V6)
fig, axs = plt.subplots(2, 2, figsize=(11, 8.6))
for row, (side, ref, net, win) in enumerate(CORNERS):
    panel(axs[row][0], d5, ref, net, win, f"V5 (as sent): {ref}, {side} corner")
    panel(axs[row][1], d6, ref, net, win, f"V6: {ref} moved 5.00 mm {'left' if side == 'left' else 'right'}")
fig.suptitle("Shift buttons moved 5 mm outward (from the Gerbers; mm, board coordinates)\n"
             "orange = button signal net (light: B.Cu), green = button GND pin, grey = F.Cu pour, "
             "blue outline = B.Cu, dashed = Ø3.5 stem", fontsize=9)
fig.tight_layout()
fig.savefig(OUT, dpi=200)
print("wrote", OUT)
