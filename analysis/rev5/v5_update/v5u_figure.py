#!/usr/bin/env python3
"""Figure for Trey's 2026-12-08 Gerber-only update: C4 (B.Cu) and the MIDI jack J6
sleeve (B.Cu), V5 beside the update, drawn from the Gerbers only.

Usage: v5u_figure.py V5_DIR NEW_DIR OUT.png   (needs matplotlib)
Light grey: GND pour in the main piece. Red: GND copper NOT joined to the main piece.
Dark grey: other GND pads/tracks. Orange: Net-(U3-BYPASS). Blue: J6.S. Outline: other copper.
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from shapely.geometry import box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import pad_label, parse_gerber  # noqa: E402

OLD, NEW, OUT = sys.argv[1:4]
AREAS = [("C4 / U3 (B.Cu)", box(206.0, 150.0, 218.0, 160.0)), ("J6 sleeve (B.Cu)", box(204.0, 62.5, 217.0, 72.0))]


def patch(ax, g, win, **kw):
    g = g.intersection(win)
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        v, c = [], []
        for r in [p.exterior, *p.interiors]:
            xs = list(r.coords)
            v += xs
            c += [Path.MOVETO] + [Path.LINETO] * (len(xs) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), **kw))


def panel(ax, d, win, title):
    objs = parse_gerber(os.path.join(d, "WavetableController-B_Cu.gbr"))
    gnd = unary_union([o["geom"] for o in objs if o["net"] == "GND"])
    parts = list(getattr(gnd, "geoms", [gnd]))
    main = max(parts, key=lambda g: g.area)
    for o in objs:
        if o["net"] != "GND" and pad_label(o["pad"]) != "J6.S" and o["net"] != "Net-(U3-BYPASS)":
            patch(ax, o["geom"], win, facecolor="none", edgecolor="#4a5568", linewidth=0.6, zorder=2)
    patch(ax, main, win, facecolor="#d4d4d4", edgecolor="#9a9a9a", linewidth=0.3, zorder=1)
    for g in parts:
        if g is not main:
            patch(ax, g, win, facecolor="#d62728", edgecolor="none", zorder=3)
    for o in objs:
        lab = pad_label(o["pad"]) if o["pad"] else ""
        if o["net"] == "GND" and o["kind"] != "region":
            patch(ax, o["geom"], win, facecolor="#6b6b6b", edgecolor="none", zorder=3)
        if o["net"] == "Net-(U3-BYPASS)":
            patch(ax, o["geom"], win, facecolor="#e8730c", edgecolor="none", zorder=4)
        if lab == "J6.S":
            patch(ax, o["geom"], win, facecolor="#2b6cb0", edgecolor="none", zorder=4)
        if lab in ("C4.1", "C4.2", "U3.1", "U3.2", "J6.S", "C2.2", "C3.1"):
            c = o["geom"].centroid
            ax.text(c.x, c.y, lab, fontsize=6, ha="center", va="center", color="white" if lab != "C3.1" else "black",
                    fontweight="bold", zorder=6)
    x0, y0, x1, y1 = win.bounds
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=6)


fig, axs = plt.subplots(2, 2, figsize=(11, 9))
for row, (name, win) in enumerate(AREAS):
    panel(axs[row][0], OLD, win, f"V5 (2026-12-04): {name}")
    panel(axs[row][1], NEW, win, f"Trey's update (2026-12-08): {name}")
fig.suptitle("Trey's 2026-12-08 Gerbers vs V5, B.Cu viewed from the top (from the Gerbers; mm)\n"
             "grey = main GND pour, red = GND copper cut off from it, orange = C4 BYPASS net, "
             "blue = J6 sleeve, outlines = other nets", fontsize=9)
fig.tight_layout()
fig.savefig(OUT, dpi=200)
print("wrote", OUT)
