#!/usr/bin/env python3
"""Geometric diff of two Gerber/drill sets (aperture-number independent).

Usage: gerber_geom_diff.py DIR_A DIR_B
  e.g. gerber_geom_diff.py rev5/prior_V4.1/ManifoldGerbs_V4.1 rev5/ManifoldGerbs_V5
       gerber_geom_diff.py rev5/ManifoldGerbs_V5 kicad_out/rev5/gerbers

Compares flashes (position + aperture shape/size), draws (endpoints +
aperture size), region counts and drill holes, so renumbered apertures and
reordered output don't show up as differences. Pour polygon vertices are not
compared here; diff the G36..G37 blocks for that. Drill slots are compared by
count only, and only route-mode (G00/G01) slots are parsed, so export drills
with --excellon-oval-format route.

Reuses parse_gerber/parse_drill from ../gerber_analyze.py (only the function
definitions are executed, not its top-level run)."""
import collections
import os
import sys

PARSER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gerber_analyze.py")
src = open(PARSER).read()
src = src[:src.index("\nlayers = {}")]
ns = {"__name__": "gerber_analyze_defs"}
exec(compile(src, PARSER, "exec"), ns)
parse_gerber, parse_drill = ns["parse_gerber"], ns["parse_drill"]
A, B = sys.argv[1], sys.argv[2]
P = "/WavetableController-"


def r(v):
    return round(v, 3)


def geom(g):
    aps = g["apertures"]
    fl = collections.Counter()
    for x, y, d in g["flashes"]:
        ap = aps.get(d, ("?", [], None))
        fl[(r(x), r(y), ap[0], tuple(r(p) for p in ap[1]))] += 1
    dr = collections.Counter()
    for x1, y1, x2, y2, d in g["draws"]:
        ap = aps.get(d, ("?", [], None))
        a, b = sorted([(r(x1), r(y1)), (r(x2), r(y2))])
        dr[(a, b, tuple(r(p) for p in ap[1]))] += 1
    return fl, dr


for lay in ["F_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Paste", "B_Paste", "Edge_Cuts"]:
    ga, gb = parse_gerber(A + P + lay + ".gbr"), parse_gerber(B + P + lay + ".gbr")
    (fa, da), (fb, db) = geom(ga), geom(gb)
    print(f"{lay:10s} flashes A={sum(fa.values()):5d} B={sum(fb.values()):5d} onlyA={sum((fa-fb).values()):4d} onlyB={sum((fb-fa).values()):4d} | "
          f"draws A={sum(da.values()):6d} B={sum(db.values()):6d} onlyA={sum((da-db).values()):4d} onlyB={sum((db-da).values()):4d} | "
          f"regions A={ga['regions']} B={gb['regions']}")
    for k in list((fa - fb).keys())[:4]:
        print("     flash only in A:", k)
    for k in list((fb - fa).keys())[:4]:
        print("     flash only in B:", k)
    for k in list((da - db).keys())[:3]:
        print("     draw only in A:", k)
    for k in list((db - da).keys())[:3]:
        print("     draw only in B:", k)

for d in ["PTH", "NPTH"]:
    ha, hb = parse_drill(A + P + d + ".drl"), parse_drill(B + P + d + ".drl")
    ca = collections.Counter((r(x), r(y), r(dia)) for x, y, dia in ha[1])
    cb = collections.Counter((r(x), r(y), r(dia)) for x, y, dia in hb[1])
    print(f"{d:5s} holes A={sum(ca.values())} B={sum(cb.values())} onlyA={sum((ca-cb).values())} onlyB={sum((cb-ca).values())} "
          f"slots A={len(ha[2])} B={len(hb[2])}")
    for k in list((ca - cb).keys())[:4]:
        print("     hole only in A:", k)
    for k in list((cb - ca).keys())[:4]:
        print("     hole only in B:", k)
