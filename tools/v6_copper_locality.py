#!/usr/bin/env python3
"""V6 check: every copper, mask and drill difference between two Gerber sets lies
inside the expected windows (the moved parts and their reroutes).

Method B only (Gerber X2 + Excellon, no pcbnew): each layer's copper (pads, tracks,
vias, pour regions) is merged into one shape per set, and the symmetric difference
is split into pieces. A piece of more than MIN_AREA outside every window fails.
gerber_geom_diff.py compares flashes, draws and holes but not pour vertices; this
covers the pour.

Usage: v6_copper_locality.py GERBER_DIR_A GERBER_DIR_B [NAME@x0,y0,x1,y1 ...]
  windows default to the two shift switches (V6 change 1); give others to check another change
"""
import os
import sys

from shapely.geometry import box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analysis", "rev5"))
from gerber_x2 import parse_drill, parse_gerber  # noqa: E402

# x0, y0, x1, y1 in pcbnew mm (Y down): TAC_SHIFT_L1/R1 old + new courtyards and their reroutes,
# grown by the zone clearance and thermal gap so the pour's re-fill around them is inside
WINDOWS = {"TAC_SHIFT_L1": box(94.0, 61.0, 112.0, 73.0), "TAC_SHIFT_R1": box(233.0, 61.0, 251.0, 75.0)}
MIN_AREA = 1e-4  # mm^2; below this is arc-segmentation noise
A, B = sys.argv[1:3]
if len(sys.argv) > 3:
    WINDOWS = {a.split("@")[0]: box(*map(float, a.split("@")[1].split(","))) for a in sys.argv[3:]}
P = "WavetableController-"
allowed = unary_union(list(WINDOWS.values()))
fail = 0
for lay in ("F_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Paste", "B_Paste"):
    ga = unary_union([o["geom"] for o in parse_gerber(os.path.join(A, P + lay + ".gbr"))])
    gb = unary_union([o["geom"] for o in parse_gerber(os.path.join(B, P + lay + ".gbr"))])
    d = ga.symmetric_difference(gb)
    pieces = [g for g in getattr(d, "geoms", [d]) if g.area > MIN_AREA]
    out = [g for g in pieces if g.difference(allowed).area > MIN_AREA]
    where = {}
    for g in pieces:
        for k, w in WINDOWS.items():
            if g.intersects(w):
                where[k] = where.get(k, 0) + g.area
    fail += len(out)
    print(f"{lay:8s} area A {ga.area:9.2f} B {gb.area:9.2f} mm2; differing pieces {len(pieces):3d} "
          f"({d.area:6.2f} mm2): " + ", ".join(f"{k} {v:.2f}" for k, v in where.items())
          + f"; outside the windows: {len(out)}")
    for g in out:
        print("    OUTSIDE:", [round(v, 3) for v in g.bounds], round(g.area, 4))
for name, plated in (("PTH", True), ("NPTH", False)):
    ha = parse_drill(os.path.join(A, P + name + ".drl"), plated)
    hb = parse_drill(os.path.join(B, P + name + ".drl"), plated)
    # a hole is a stroke from a to b of width w (a == b for a round hole)
    key = lambda h: (tuple(round(v, 3) for v in h["a"]), tuple(round(v, 3) for v in h["b"]), round(h["w"], 3))
    sa, sb = {key(h) for h in ha}, {key(h) for h in hb}
    moved = sorted(sa ^ sb)
    out = [k for k in moved if not all(allowed.contains(box(x - 0.01, y - 0.01, x + 0.01, y + 0.01)) for x, y in k[:2])]
    fail += len(out)
    print(f"{name:8s} holes A {len(ha)} B {len(hb)}; only in one set {len(moved)}; outside the windows: {len(out)}")
print("RESULT:", "every difference is inside the windows" if not fail else f"{fail} difference(s) outside the windows")
sys.exit(1 if fail else 0)
