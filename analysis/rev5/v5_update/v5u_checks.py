#!/usr/bin/env python3
"""Trey's 2026-12-08 Gerber-only update to V5, checked against the V5 fab set.

Method B only (Gerber X2 + Excellon): his KiCad files for this update were not sent.
Trey's description (via the user, 2026-12-08): "flipped C4 position to connect to the
closest ground place. Removed MIDI DIN TRS sleeve from ground."

Reports:
  - pad flashes whose net or pad (%TO.P / %TO.N) changed;
  - for C4.2 and J6.S: which merged copper piece each sits in, per layer, and whether
    that piece is the main GND pour;
  - copper of a changed net that lies wholly inside one pad (a leftover stub);
  - silkscreen strokes added or removed, order-free (arcs kept as raw tokens), with
    the bounding box of each group.

Usage: v5u_checks.py V5_DIR NEW_DIR
"""
import collections
import os
import re
import sys

from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import func_kind, pad_label, parse_gerber  # noqa: E402

OLD, NEW = sys.argv[1:3]
P = "WavetableController-"
WATCH = ("C4.1", "C4.2", "J6.S")


def cu(d, lay):
    return parse_gerber(os.path.join(d, P + lay + ".gbr"))


def pads(objs):
    return {(pad_label(o["pad"]), round(o["geom"].centroid.x, 3), round(o["geom"].centroid.y, 3)): o["net"]
            for o in objs if o["pad"]}


print("# Pad net changes (X2 %TO.N), V5 -> update")
for lay in ("F_Cu", "B_Cu"):
    a, b = pads(cu(OLD, lay)), pads(cu(NEW, lay))
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            print(f"  {lay} {k[0]:6s} at ({k[1]}, {k[2]}): {a.get(k)} -> {b.get(k)}")

print("\n# Which copper piece the watched pads sit in (nets ignored when merging)")
for tag, d in (("V5", OLD), ("update", NEW)):
    for lay in ("F_Cu", "B_Cu"):
        objs = cu(d, lay)
        u = unary_union([o["geom"] for o in objs])
        pieces = list(getattr(u, "geoms", [u]))
        main = max(pieces, key=lambda g: g.area)
        for o in objs:
            lab = pad_label(o["pad"]) if o["pad"] else ""
            if lab not in WATCH:
                continue
            pc = [g for g in pieces if g.intersects(o["geom"])][0]
            gnd = unary_union([q["geom"] for q in objs if q["net"] == "GND"])
            others = [q for q in objs if q is not o and q["geom"].intersects(pc) and q["net"] not in (o["net"],)]
            print(f"  {tag:6s} {lay} {lab:5s} net {o['net'] or '(none)':16s} piece {pc.area:9.2f} mm2"
                  f"{' = main GND pour' if pc is main else ''}; other-net objects in it: {len(others)}; "
                  f"gap to GND copper {0.0 if o['net'] == 'GND' else round(o['geom'].distance(gnd), 3)} mm")

print("\n# Tracks of a changed net lying wholly inside one of its pads (leftover stubs), update")
for lay in ("F_Cu", "B_Cu"):
    objs = cu(NEW, lay)
    pads_ = [o for o in objs if o["pad"]]
    for o in objs:
        if o["kind"] == "draw" and o["net"] in ("Net-(U3-BYPASS)", "Net-(C2-Pad2)"):
            for p in pads_:
                if p["net"] == o["net"] and p["geom"].buffer(1e-6).contains(o["geom"]):
                    c = list(o["line"].coords)
                    print(f"  {lay} {o['net']} {o['width']} mm track ({c[0][0]:.3f},{c[0][1]:.3f})-({c[-1][0]:.3f},{c[-1][1]:.3f})"
                          f" lies wholly inside pad {pad_label(p['pad'])}: no copper effect")


def strokes(path):
    aps, cur, x, y, mode, out = {}, None, 0, 0, "G01", collections.Counter()
    for line in open(path):
        line = line.strip()
        m = re.match(r"%ADD(\d+)(\w+),?([^*]*)\*%", line)
        if m:
            aps[m.group(1)] = (m.group(2), m.group(3))
            continue
        m = re.match(r"^D(\d+)\*$", line)
        if m and int(m.group(1)) >= 10:
            cur = aps.get(m.group(1))
            continue
        if re.match(r"^G0[123]\*$", line):
            mode = line[:3]
        m = re.match(r"^(G0[123])?X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*$", line)
        if m:
            mode = m.group(1) or mode
            nx, ny, dc = int(m.group(2)), int(m.group(3)), m.group(6)
            if dc == "1":
                a, b = sorted([(x, y), (nx, ny)]) if mode == "G01" else ((x, y), (nx, ny))
                out[(mode, a, b, m.group(4), m.group(5), cur)] += 1
            elif dc == "3":
                out[("flash", nx, ny, cur)] += 1
            x, y = nx, ny
    return out


print("\n# Silkscreen strokes, order-free")
for lay in ("F_Silkscreen", "B_Silkscreen"):
    a, b = strokes(os.path.join(OLD, P + lay + ".gbr")), strokes(os.path.join(NEW, P + lay + ".gbr"))
    print(f"  {lay}: {sum(a.values())} -> {sum(b.values())} strokes; only V5 {sum((a - b).values())}, only update {sum((b - a).values())}")
    for tag, c in (("only V5", a - b), ("only update", b - a)):
        pts = [p for k in c for p in k[1:3] if isinstance(p, tuple)]
        if pts:
            xs, ys = [p[0] / 1e6 for p in pts], [-p[1] / 1e6 for p in pts]
            print(f"    {tag}: bbox x {min(xs):.2f}-{max(xs):.2f}, y {min(ys):.2f}-{max(ys):.2f}")
