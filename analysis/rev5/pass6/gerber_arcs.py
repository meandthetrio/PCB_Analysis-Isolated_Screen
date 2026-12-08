#!/usr/bin/env python3
"""Arc-aware Gerber reader for the Rev5 Pass 6 mechanical layers.

The shared reader (../gerber_x2.py) stops on arcs, which KiCad 9 writes on the
silkscreen layers (G75 + G02/G03 with I/J offsets). This reader adds circular
interpolation, in single-quadrant-free (G75) mode only, and otherwise keeps the
shared reader's rules: it reuses gerber_x2.flash_geom for apertures, keeps the
X2 attributes (%TO.C component, %TO.P pad, %TO.N net, %TA.AperFunction), flips
Y to pcbnew's Y-down frame, and stops on anything it does not handle (clear
polarity, step-repeat, G74 arcs, unknown macros). It does not import pcbnew.

parse(path) -> list of dict(kind, geom, line, width, func, comp, pad, net, at)
  kind: flash | draw | arc | region. For draws and arcs, line is the centre
  line (LineString) and width the aperture diameter.
"""
import math
import os
import re
import sys

from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gerber_x2 import QS, flash_geom  # noqa: E402

ARC_STEP_DEG = 2.0  # chord step for arcs: sagitta < 0.0002 mm at r = 3 mm


def arc_points(x0, y0, x1, y1, cx, cy, cw):
    """Points along a circular arc from (x0,y0) to (x1,y1) about (cx,cy).

    Coordinates are already in the Y-down frame, where the file's clockwise
    (G02) becomes counter-clockwise; cw is the direction in the FILE frame.
    Equal start and end points give a full circle (G75 rule)."""
    r0 = math.hypot(x0 - cx, y0 - cy)
    r1 = math.hypot(x1 - cx, y1 - cy)
    if abs(r0 - r1) > 0.005:
        sys.exit(f"arc radii differ: {r0:.4f} vs {r1:.4f}")
    a0 = math.atan2(y0 - cy, x0 - cx)
    a1 = math.atan2(y1 - cy, x1 - cx)
    # in the flipped frame a file-clockwise arc runs with increasing angle
    if cw:
        sweep = (a1 - a0) % (2 * math.pi)
    else:
        sweep = -((a0 - a1) % (2 * math.pi))
    if abs(sweep) < 1e-12:
        sweep = 2 * math.pi if cw else -2 * math.pi
    n = max(2, int(abs(math.degrees(sweep)) / ARC_STEP_DEG) + 1)
    pts = [(cx + r0 * math.cos(a0 + sweep * i / n), cy + r0 * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]
    pts[0], pts[-1] = (x0, y0), (x1, y1)  # exact file end points, so outlines close
    return pts


def parse(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    for bad, why in (("%LPC", "clear polarity"), ("%SR", "step-repeat"), ("G74", "single-quadrant arcs")):
        if bad in txt:
            sys.exit(f"{path}: {why} present, not handled")
    m = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", txt)
    if not m or not re.search(r"%MOMM\*%", txt):
        sys.exit(f"{path}: expected %FSLAX..%MOMM")
    scale = 10.0 ** -int(m.group(2))
    macros = set(re.findall(r"%AM([A-Za-z_][A-Za-z0-9_]*)\*", txt))
    if macros - {"RoundRect"}:
        sys.exit(f"{path}: macros {macros} not handled")
    aps, ta, to = {}, {}, {}
    objs = []
    x = y = 0.0
    cur = None
    mode = "G01"
    multi = False
    region = None
    for raw in txt.split("\n"):
        line = raw.strip()
        if not line or line.startswith("G04"):
            continue
        if "\\u" in line and line.startswith(("%TO.", "%TA.")):
            line = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda mm: chr(int(mm.group(1), 16)), line)
        if line.startswith("%TA."):
            k, _, v = line[4:-2].partition(",")
            ta[k] = v
            continue
        if line.startswith("%TO."):
            k, _, v = line[4:-2].partition(",")
            to[k] = v
            continue
        if line.startswith("%TD"):
            k = line[4:-2] if line.startswith("%TD.") else ""
            if not k:
                ta.clear()
                to.clear()
            else:
                ta.pop(k, None)
                to.pop(k, None)
            continue
        m = re.match(r"%ADD(\d+)([A-Za-z_][A-Za-z0-9_]*),?([-\d.X]*)\*%", line)
        if m:
            params = [float(v) for v in m.group(3).split("X")] if m.group(3) else []
            aps[int(m.group(1))] = (m.group(2), params, ta.get("AperFunction"))
            continue
        if line == "G75*":
            multi = True
            continue
        if line in ("G01*", "G02*", "G03*"):
            mode = line[:3]
            continue
        if line == "G36*":
            region = []
            continue
        if line == "G37*":
            polys = [Polygon(c) for c in region if len(c) >= 3]
            g = make_valid(unary_union([make_valid(p) for p in polys]))
            g = unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type in ("Polygon", "MultiPolygon")])
            objs.append(dict(kind="region", geom=g, line=None, width=None, func=ta.get("AperFunction"),
                             comp=to.get("C"), pad=to.get("P"), net=to.get("N"), at=None))
            region = None
            continue
        m = re.match(r"(G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])\*$", line)
        if m:
            if m.group(1):
                mode = "G0" + m.group(1)[-1]
            nx = int(m.group(2)) * scale if m.group(2) is not None else x
            ny = -int(m.group(3)) * scale if m.group(3) is not None else y
            op = m.group(6)
            pts = None
            if op == "1":
                if mode == "G01":
                    pts = [(x, y), (nx, ny)]
                else:
                    if not multi:
                        sys.exit(f"{path}: arc without G75")
                    i = int(m.group(4) or 0) * scale
                    j = -int(m.group(5) or 0) * scale
                    pts = arc_points(x, y, nx, ny, x + i, y + j, cw=(mode == "G02"))
            if region is not None:
                if op == "2":
                    region.append([(nx, ny)])
                elif op == "1":
                    region[-1].extend(pts[1:])
            elif op == "3":
                ap = aps[cur]
                objs.append(dict(kind="flash", geom=flash_geom(ap, nx, ny), line=None, width=None, func=ap[2],
                                 comp=to.get("C"), pad=to.get("P"), net=to.get("N"), at=(nx, ny)))
            elif op == "1":
                ap = aps[cur]
                if ap[0] != "C":
                    sys.exit(f"{path}: draw with non-circular aperture {ap}")
                w = ap[1][0]
                ln = LineString(pts) if len(set(pts)) > 1 else Point(pts[0])
                objs.append(dict(kind="draw" if mode == "G01" else "arc",
                                 geom=ln.buffer(w / 2, quad_segs=QS) if w > 0 else ln,
                                 line=ln, width=w, func=ap[2], comp=to.get("C"), pad=to.get("P"),
                                 net=to.get("N"), at=None))
            x, y = nx, ny
            continue
        m = re.match(r"D(\d+)\*$", line)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        if line == "M02*" or line.startswith(("%FS", "%MO", "%TF", "%LPD", "%AM")) \
                or not line.startswith(("%", "G", "D", "X", "Y")):
            continue  # header lines and macro body
        sys.exit(f"{path}: line not handled: {line}")
    return objs


if __name__ == "__main__":
    for p in sys.argv[1:]:
        o = parse(p)
        kinds = {k: sum(1 for q in o if q["kind"] == k) for k in ("flash", "draw", "arc", "region")}
        u = unary_union([q["geom"] for q in o if not q["geom"].is_empty and q["geom"].area > 0])
        print(f"{os.path.basename(p)}: {kinds}, union area {u.area:.3f} mm2")
