#!/usr/bin/env python3
"""V6 check, method B (Gerber X2 only): the smallest gap from each moved or new copper
object to copper of any other net on the same layer.

Objects checked: every pad of the named footprints (%TO.P), and every track of the named
nets that touches the window given with it (the moved switch and its reroute). "Other net" means a different %TO.N; no-net copper (the
switch pegs) counts as different from everything, including other no-net copper.

Usage: v6_clearance.py GERBER_DIR NET=REF@x0,y0,x1,y1 ...
  e.g. /TAC_SHIFT_L=TAC_SHIFT_L1@94,61,112,73
"""
import os
import sys

from shapely.geometry import box
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analysis", "rev5"))
from gerber_x2 import NO_NET, func_kind, pad_label, parse_gerber  # noqa: E402

D = sys.argv[1]
pairs = [a.split("=") for a in sys.argv[2:]]
worst = 99.0
for lay in ("F_Cu", "B_Cu"):
    objs = parse_gerber(os.path.join(D, f"WavetableController-{lay}.gbr"))
    tree = STRtree([o["geom"] for o in objs])
    for net, spec in pairs:
        refs, win = spec.split("@")
        refs, win = refs.split(","), box(*map(float, win.split(",")))
        mine = [o for o in objs if (o["kind"] == "draw" and o["net"] == net and o["geom"].intersects(win))
                or (o["pad"] and pad_label(o["pad"]).split(".")[0] in refs)]
        for o in mine:
            nearest, what = 99.0, ""
            for i in tree.query(o["geom"].buffer(3.0)):
                q = objs[int(i)]
                if q is o:
                    continue
                same = q["net"] == o["net"] and q["net"] not in NO_NET
                if same:
                    continue
                d = o["geom"].distance(q["geom"])
                if d < nearest:
                    nearest = d
                    kind = "pour" if q["kind"] == "region" and not q["pad"] else func_kind(q["func"])
                    what = f"{q['net'] or '(no net)'} {kind} {pad_label(q['pad']) if q['pad'] else ''}".strip()
            if o["pad"]:
                c = o["geom"].centroid
                lab = f"pad {pad_label(o['pad']) if not pad_label(o['pad']).endswith('.') else pad_label(o['pad']) + 'peg'} ({c.x:.2f},{c.y:.2f})"
            else:
                (x1, y1), (x2, y2) = list(o["line"].coords)[0], list(o["line"].coords)[-1]
                lab = f"track ({x1:.3f},{y1:.3f})-({x2:.3f},{y2:.3f})"
            worst = min(worst, nearest)
            print(f"{lay:5s} {net:14s} {lab:32s} nearest other-net copper {nearest:6.3f} mm: {what}")
print(f"smallest gap: {worst:.3f} mm (net class Default clearance 0.2; JLCPCB 2-layer min 0.1)")
