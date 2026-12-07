#!/usr/bin/env python3
"""Gerber X2 + Excellon reader shared by the Rev5 pass scripts.

Moved unchanged out of pass1/pass1_gerber_verify.py (Pass 1) so Pass 2 can
read the same fab files without pcbnew. It does not import pcbnew, so any
measurement made with it stays independent of the .kicad_pcb (SOURCE_OF_TRUTH
rule 6).

Gerber model: KiCad 9 X2 output. Every object carries its net (%TO.N) and
pad (%TO.P) attribute; the aperture function (%TA.AperFunction) tells pads,
vias, tracks and pours apart. Shapes handled: C, R, O and the RoundRect
macro (a 4-corner polygon grown by the corner radius), linear draws with
round apertures, and G36/G37 regions. parse_gerber stops if it meets
anything else (arcs, clear polarity, step-repeat, other macros), so a silent
mis-parse is not possible. Coordinates are flipped to pcbnew's Y-down frame.
"""
import math
import re
import sys

from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

QS = 32  # quad segments for circles
NO_NET = ("", "N/C")
PAD_FUNCS = ("ComponentPad", "SMDPad", "HeatsinkPad", "ViaPad", "WasherPad",
             "TestPad", "FiducialPad", "CastellatedPad", "ConnectorPad")


def func_kind(func):
    f = (func or "").split(",")[0]
    if f == "ViaPad":
        return "via"
    if f in PAD_FUNCS:
        return "pad"
    if f == "Conductor":
        return "track"
    return f or "?"


# ------------------------------------------------------------- Gerber parse
def flash_geom(ap, x, y):
    shape, p = ap[0], ap[1]
    if shape == "C":
        return Point(x, y).buffer(p[0] / 2, quad_segs=QS)
    if shape == "R":
        return box(x - p[0] / 2, y - p[1] / 2, x + p[0] / 2, y + p[1] / 2)
    if shape == "O":
        w, h = p[0], p[1]
        if abs(w - h) < 1e-9:
            return Point(x, y).buffer(w / 2, quad_segs=QS)
        if w > h:
            return LineString([(x - (w - h) / 2, y), (x + (w - h) / 2, y)]).buffer(h / 2, quad_segs=QS)
        return LineString([(x, y - (h - w) / 2), (x, y + (h - w) / 2)]).buffer(w / 2, quad_segs=QS)
    if shape == "RoundRect":
        r, c, rot = p[0], p[1:9], p[9]
        if abs(rot) > 1e-9:
            sys.exit(f"RoundRect with rotation {rot} not handled")
        # macro Y offsets flip with the coordinate frame
        pts = [(x + c[i], y - c[i + 1]) for i in range(0, 8, 2)]
        return Polygon(pts).buffer(r, quad_segs=QS) if r > 0 else Polygon(pts)
    sys.exit(f"aperture shape {shape} not handled")


def parse_gerber(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    for bad, why in (("%LPC", "clear polarity"), ("%SR", "step-repeat"), ("G75", "arcs"),
                     ("G74", "arcs")):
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
    region = None
    for line in txt.split("\n"):
        line = line.strip()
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
        if line == "G36*":
            region = []
            continue
        if line == "G37*":
            polys = [Polygon(c) for c in region if len(c) >= 3]
            g = make_valid(unary_union([make_valid(p) for p in polys]))
            g = unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type in ("Polygon", "MultiPolygon")])
            objs.append(dict(kind="region", geom=g, func=ta.get("AperFunction"), net=to.get("N"),
                             pad=to.get("P"), comp=to.get("C"), ap=None, at=None))
            region = None
            continue
        m = re.match(r"(?:G0?1)?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0?([123])\*$", line)
        if m and (m.group(1) or m.group(2) or True):
            nx = int(m.group(1)) * scale if m.group(1) is not None else x
            ny = -int(m.group(2)) * scale if m.group(2) is not None else y
            op = m.group(3)
            if region is not None:
                if op == "2":
                    region.append([(nx, ny)])
                elif op == "1":
                    region[-1].append((nx, ny))
            elif op == "3":
                ap = aps[cur]
                objs.append(dict(kind="flash", geom=flash_geom(ap, nx, ny), func=ap[2], net=to.get("N"),
                                 pad=to.get("P"), comp=to.get("C"), ap=ap, at=(nx, ny)))
            elif op == "1":
                ap = aps[cur]
                if ap[0] != "C":
                    sys.exit(f"{path}: draw with non-circular aperture {ap}")
                w = ap[1][0]
                seg = LineString([(x, y), (nx, ny)]) if (x, y) != (nx, ny) else Point(x, y)
                objs.append(dict(kind="draw", geom=seg.buffer(w / 2, quad_segs=QS) if w > 0 else seg,
                                 line=seg, width=w, func=ap[2], net=to.get("N"), pad=to.get("P"),
                                 comp=to.get("C"), ap=ap, at=None))
            x, y = nx, ny
            continue
        m = re.match(r"D(\d+)\*$", line)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        if line in ("G01*", "M02*") or line.startswith(("%FS", "%MO", "%TF", "%LPD", "%AM")) \
                or not line.startswith(("%", "G", "D", "X", "Y")):
            continue  # header lines and macro body
        if line.startswith(("G02", "G03")):
            sys.exit(f"{path}: arc {line} not handled")
    return objs


def pad_label(p):
    if not p:
        return ""
    f = p.split(",")
    return f"{f[0]}.{f[1]}" if len(f) > 1 else f[0]


# -------------------------------------------------------------- drill parse
def parse_drill(path, plated):
    tools, holes = {}, []
    cur = None
    func = None
    x = y = 0.0
    pend = None
    for line in open(path):
        line = line.strip()
        m = re.match(r"; #@! TA\.AperFunction,(.*)", line)
        if m:
            func = m.group(1)
            continue
        m = re.match(r"T(\d+)C([\d.]+)", line)
        if m:
            tools[int(m.group(1))] = (float(m.group(2)), func)
            continue
        m = re.match(r"T(\d+)$", line)
        if m:
            cur = tools.get(int(m.group(1)))
            continue
        m = re.match(r"(G0[01])?(?:X(-?[\d.]+))?(?:Y(-?[\d.]+))?$", line)
        if m and (m.group(2) or m.group(3)) and cur:
            nx = float(m.group(2)) if m.group(2) else x
            ny = -float(m.group(3)) if m.group(3) else y
            if m.group(1) == "G00":
                pend = (nx, ny)
            elif m.group(1) == "G01":
                holes.append(dict(a=pend, b=(nx, ny), w=cur[0], func=cur[1], plated=plated))
                pend = None
            else:
                holes.append(dict(a=(nx, ny), b=(nx, ny), w=cur[0], func=cur[1], plated=plated))
            x, y = nx, ny
    for h in holes:
        a, b, w = h["a"], h["b"], h["w"]
        h["len"] = math.dist(a, b) + w
        h["center"] = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        h["geom"] = (Point(a).buffer(w / 2, quad_segs=QS) if a == b
                     else LineString([a, b]).buffer(w / 2, quad_segs=QS))
        h["slot"] = a != b
        h["kind"] = "npth" if not plated else ("via" if "ViaDrill" in (h["func"] or "") else "pth")
    return holes
