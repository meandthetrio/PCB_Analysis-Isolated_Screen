#!/usr/bin/env python3
"""Pass 1 independent verification from the fab files (Gerber X2 + Excellon).

Usage: pass1_gerber_verify.py GERBER_DIR OUT_DIR
  e.g. pass1_gerber_verify.py rev5/ManifoldGerbs_V5 kicad_out/rev5_pass1/verify_V5
       pass1_gerber_verify.py rev5/prior_V4.1/ManifoldGerbs_V4.1 kicad_out/rev5_pass1/verify_V4.1

Re-measures the Pass 1 quantities without pcbnew, from what the fab
receives: copper, mask and Edge.Cuts Gerbers and the PTH/NPTH drill files.
It shares no code with pass1_extract.py (which reads the .kicad_pcb), so
agreement between the two is an independent check (SOURCE_OF_TRUTH rule 6),
and it runs unchanged on the built V4.1 set, which has no .kicad_pcb.

Gerber model: KiCad 9 X2 output. Every object carries its net (%TO.N) and
pad (%TO.P) attribute; the aperture function (%TA.AperFunction) tells pads,
vias, tracks and pours apart. Shapes handled: C, R, O and the RoundRect
macro (a 4-corner polygon grown by the corner radius), linear draws with
round apertures, and G36/G37 regions. The script stops if it meets anything
else (arcs, clear polarity, step-repeat, other macros), so a silent
mis-parse is not possible. Coordinates are flipped to pcbnew's Y-down frame
so positions match pass1_extract.py. Circles are polygonised with 128
segments (error < 0.0001 mm at r = 0.3 mm).

Writes CSVs and metrics.json to OUT_DIR and prints the summary.
"""
import collections
import csv
import json
import math
import os
import re
import sys

from shapely import make_valid
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

GDIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PFX = os.path.join(GDIR, "WavetableController-")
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


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def r4(v):
    return round(v, 4)


# --------------------------------------------------------------------- load
cu = {}
for lname, fname in (("F.Cu", "F_Cu"), ("B.Cu", "B_Cu")):
    cu[lname] = parse_gerber(PFX + fname + ".gbr")
mask = {"F.Cu": parse_gerber(PFX + "F_Mask.gbr"), "B.Cu": parse_gerber(PFX + "B_Mask.gbr")}
edge_objs = parse_gerber(PFX + "Edge_Cuts.gbr")
edge_lines = unary_union([o["line"] for o in edge_objs if o["kind"] == "draw"])
outline = max(polygonize(edge_lines), key=lambda p: p.area)
board_polys = list(polygonize(edge_lines))
holes = parse_drill(PFX + "PTH.drl", True) + parse_drill(PFX + "NPTH.drl", False)

for lname, objs in cu.items():
    for i, o in enumerate(objs):
        o["layer"] = lname
        o["ckind"] = func_kind(o["func"]) if o["kind"] != "region" or o["pad"] is None else "pad"
        if o["kind"] == "region" and o["pad"] is None and o["ckind"] == "track":
            o["ckind"] = "zone"
        o["label"] = pad_label(o["pad"]) or (
            f"{o['ckind']} {o['net']} {lname}" if o["ckind"] == "zone" else
            f"track {o.get('width', 0):.2f}mm {lname}" if o["ckind"] == "track" else
            f"via @({o['at'][0]:.3f},{o['at'][1]:.3f})" if o["ckind"] == "via" else o["ckind"])
        # objects with no net get a unique key so they never count as "same net"
        o["netkey"] = o["net"] if o["net"] not in NO_NET and o["net"] is not None else f"#nonet{lname}{i}"

trees = {l: STRtree([o["geom"] for o in objs]) for l, objs in cu.items()}

# Label every hole from the pad/via flashes that contain its centre.
for h in holes:
    h["label"], h["net"], h["pads"] = "", "", {}
    for lname, objs in cu.items():
        c = Point(h["center"])
        hits = [objs[j] for j in trees[lname].query(c, predicate="intersects")
                if objs[j]["ckind"] in ("pad", "via")]
        if hits:
            h["pads"][lname] = hits
            lab = next((o for o in hits if o["pad"]), hits[0])
            h["label"] = h["label"] or (lab["label"] if lab["ckind"] == "pad" else "via")
            h["net"] = h["net"] or (lab["net"] if lab["net"] not in NO_NET else "")
    if h["kind"] == "via":
        h["label"] = f"via {h['net']} @({h['center'][0]:.3f},{h['center'][1]:.3f})"
    elif h["kind"] == "npth":
        # NPTH holes have no copper pad; the mask opening carries the refdes.
        comps = {o["comp"] for m in mask.values() for o in m
                 if o["comp"] and o["geom"].contains(Point(h["center"]))}
        h["label"] = (",".join(sorted(comps)) or "npth") + f" @({h['center'][0]:.3f},{h['center'][1]:.3f})"
    elif not h["label"]:
        h["label"] = f"{h['kind']} @({h['center'][0]:.3f},{h['center'][1]:.3f})"

M = collections.OrderedDict()  # metrics.json
out = []


def p(*a):
    s = " ".join(str(x) for x in a)
    out.append(s)
    print(s)


bx = outline.bounds
p(f"# Pass 1 Gerber verification: {os.path.relpath(GDIR)}")
p(f"objects F.Cu {len(cu['F.Cu'])}, B.Cu {len(cu['B.Cu'])}; holes {len(holes)} "
  f"(slots {sum(h['slot'] for h in holes)}); outline {bx[2]-bx[0]:.2f} x {bx[3]-bx[1]:.2f} mm, "
  f"{len(board_polys)} closed edge loops")
M["board_mm"] = [round(bx[2] - bx[0], 3), round(bx[3] - bx[1], 3)]

# ------------------------------------------------------------ G1 track widths
widths = collections.Counter()
thin = collections.defaultdict(lambda: [0, 0.0])
for lname, objs in cu.items():
    for o in objs:
        if o["kind"] == "draw" and o["ckind"] == "track":
            widths[round(o["width"], 3)] += 1
            if o["width"] <= 0.1 + 1e-9:
                k = (o["net"], lname)
                thin[k][0] += 1
                thin[k][1] += o["line"].length
p("\n## G1 conductor draw widths (segments):", dict(sorted(widths.items())))
p("## G1b nets carrying 0.10 mm track")
for (net, lname), (n, L) in sorted(thin.items(), key=lambda kv: -kv[1][1]):
    p(f"  {net:24s} {lname}  {n:3d} seg  {L:7.2f} mm")
p(f"  total {sum(v[1] for v in thin.values()):.2f} mm on {len({k[0] for k in thin})} nets")
write_csv("tracks_0p10_by_net.csv", ["net", "layer", "segments", "length_mm"],
          [[k[0], k[1], v[0], round(v[1], 3)] for k, v in sorted(thin.items())])
M["track_widths"] = {str(k): v for k, v in sorted(widths.items())}
M["thin_by_net"] = {f"{k[0]}|{k[1]}": round(v[1], 2) for k, v in thin.items()}

# ---------------------------------------------------- G2/G3 drills and slots
inv = collections.defaultdict(list)
slot_rows = []
for h in holes:
    if h["slot"]:
        slot_rows.append([h["kind"], h["label"], h["net"], round(h["w"], 3), round(h["len"], 3),
                          round(h["len"] / h["w"], 2)])
    else:
        inv[(h["kind"], round(h["w"], 3))].append(h["label"])
p("\n## G3 round holes by kind and diameter (drill files)")
for (kind, d), labels in sorted(inv.items()):
    refs = sorted({lb.split(".")[0] if kind != "via" else "via" for lb in labels})
    p(f"  {kind:5s} {d:5.3f} mm x{len(labels):3d}  {', '.join(refs)[:90]}")
p(f"## G3b slots: {len(slot_rows)} (kind, label, net, width, length, L/W)")
for s in sorted(slot_rows, key=lambda s: (s[0], s[3], s[1])):
    p("  ", s)
write_csv("slots.csv", ["kind", "label", "net", "width_mm", "length_mm", "len_over_width"], slot_rows)
M["holes_by_kind_dia"] = {f"{k[0]} {k[1]}": len(v) for k, v in sorted(inv.items())}
M["slots"] = sorted([s[:2] + s[3:] for s in slot_rows])

# ------------------------------------------------------------ G4 rings
ring_rows = []
for h in holes:
    if h["kind"] == "npth":
        continue
    worst, wl = 99.0, ""
    for lname in ("F.Cu", "B.Cu"):
        hits = h["pads"].get(lname)
        if not hits:
            worst, wl = -1.0, lname + " (no pad)"
            continue
        pg = unary_union([o["geom"] for o in hits])
        r = pg.boundary.distance(h["geom"]) if h["geom"].within(pg) else -h["geom"].difference(pg).area
        if r < worst:
            worst, wl = r, lname
    ring_rows.append([h["label"], h["net"], round(h["w"], 3), round(h["len"], 3), wl, r4(worst)])
ring_rows.sort(key=lambda r: r[5])
write_csv("annular_rings.csv", ["item", "net", "hole_w_mm", "hole_len_mm", "worst_layer", "ring_mm"], ring_rows)
p("\n## G4 plated annular rings (pad flashes containing the hole, both layers) below 0.25 mm")
for r in ring_rows:
    if not r[0].startswith("via") and r[5] < 0.25:
        p("  ", r)
vr = [r[5] for r in ring_rows if r[0].startswith("via")]
pr = [r[5] for r in ring_rows if not r[0].startswith("via")]
p(f"   PTH holes: {len(pr)}, min {min(pr):.4f}; vias: {len(vr)}, min ring {min(vr):.4f}")
M["rings_below_0p25"] = [[r[0], r[2], r[3], r[5]] for r in ring_rows if not r[0].startswith("via") and r[5] < 0.25]
M["via_ring_min"] = r4(min(vr))

# ------------------------------------------------------------ G5 hole-to-hole
htree = STRtree([h["geom"] for h in holes])
h2h = []
for i, h in enumerate(holes):
    for j in htree.query(h["geom"].buffer(1.0)):
        if j <= i:
            continue
        g = holes[j]
        h2h.append(["-".join(sorted([h["kind"], g["kind"]])), r4(h["geom"].distance(g["geom"])),
                    h["label"], g["label"]])
h2h.sort(key=lambda r: r[1])
write_csv("hole_to_hole.csv", ["category", "gap_mm", "a", "b"], h2h)
p("\n## G5 hole-to-hole: min gap per category (holes within 1 mm)")
seen = set()
for r in h2h:
    if r[0] not in seen:
        seen.add(r[0])
        p("  ", r)
M["hole_to_hole_min"] = {r[0]: r[1] for r in reversed(h2h)}

# ------------------------------------------------- G6 hole to other-net copper
h2c = []
for lname, objs in cu.items():
    for h in holes:
        own = {id(o) for o in h["pads"].get(lname, [])}
        best = None
        for j in trees[lname].query(h["geom"].buffer(1.0)):
            o = objs[j]
            if id(o) in own:
                continue
            if h["kind"] != "npth" and h["net"] and o["net"] == h["net"]:
                continue
            d = h["geom"].distance(o["geom"])
            if best is None or d < best[0]:
                best = (d, o)
        if best:
            o = best[1]
            h2c.append([h["kind"], h["label"], h["net"], lname, r4(best[0]), o["ckind"], o["net"], o["label"]])
h2c.sort(key=lambda r: r[4])
write_csv("hole_to_copper.csv", ["hole_kind", "hole", "hole_net", "layer", "gap_mm", "copper_kind",
                                 "copper_net", "copper"], h2c)
p("\n## G6 hole edge to nearest other-net copper (NPTH: any copper), min per (hole kind, copper kind)")
seen = set()
for r in h2c:
    k = (r[0], r[5])
    if k not in seen:
        seen.add(k)
        p("  ", r)
M["hole_to_copper_min"] = {f"{r[0]}->{r[5]}": [r[4], r[1], r[7]] for r in reversed(h2c)}

# --------------------------------------------------------- G7 copper to edge
c2e = []
outside = []
for lname, objs in cu.items():
    for o in objs:
        d = o["geom"].distance(edge_lines)
        c2e.append([lname, o["ckind"], o["net"], o["label"], r4(d)])
        if not o["geom"].within(outline):
            outside.append([lname, o["label"]])
c2e.sort(key=lambda r: r[4])
write_csv("copper_to_edge.csv", ["layer", "kind", "net", "item", "edge_gap_mm"], c2e)
p("\n## G7 copper to board edge (Edge.Cuts centreline): items < 0.5 mm")
for r in c2e:
    if r[4] < 0.5:
        p("  ", r)
p("   copper outside the outline:", outside)
p("   min zone-to-edge:", next((r for r in c2e if r[1] == "zone"), None))
M["edge_below_0p5"] = sorted({(r[0], r[1], r[3], r[4]) for r in c2e if r[4] < 0.5})
M["edge_zone_min"] = next((r[4] for r in c2e if r[1] == "zone"), None)

# ------------------------------------------------ G8 SMD pad gaps, other nets
smd = []
for lname, objs in cu.items():
    for o in objs:
        f = (o["func"] or "").split(",")[0]
        # SMDPad, or HeatsinkPad not centred on a drill hole: the U6 thermal
        # via pads are HeatsinkPad too but are plated through-hole pads; the
        # exposed pad between them is SMD.
        if o["ckind"] == "pad" and o["kind"] == "flash" and f in ("SMDPad", "HeatsinkPad"):
            if f == "SMDPad" or not any(math.dist(o["at"], h["center"]) < 0.005 for h in holes):
                smd.append(o)
        elif o["ckind"] == "pad" and o["kind"] == "region" and f == "SMDPad":
            smd.append(o)
stree = STRtree([o["geom"] for o in smd])
gaps = []
for i, o in enumerate(smd):
    for j in stree.query(o["geom"].buffer(0.5)):
        q = smd[j]
        if j <= i or q["layer"] != o["layer"] or q["netkey"] == o["netkey"] or q["label"] == o["label"]:
            continue
        gaps.append([o["layer"], r4(o["geom"].distance(q["geom"])), o["label"], o["net"], q["label"], q["net"]])
gaps.sort(key=lambda r: r[1])
write_csv("smd_pad_gaps.csv", ["layer", "gap_mm", "pad_a", "net_a", "pad_b", "net_b"], gaps)
p(f"\n## G8 SMD pad-to-pad gaps, different nets: {len(gaps)} pairs within 0.5 mm; min {gaps[0][1]}")
for r in gaps:
    if r[1] < 0.2:
        p("  ", r)
M["smd_gaps_below_0p2"] = sorted([[r[2], r[4], r[1]] for r in gaps if r[1] < 0.2])

# ----------------------------------- G9 all copper, different nets, < 0.2 mm
cc = []
for lname, objs in cu.items():
    t = trees[lname]
    for i, o in enumerate(objs):
        for j in t.query(o["geom"], predicate="dwithin", distance=0.2):
            if j <= i:
                continue
            q = objs[j]
            if q["netkey"] == o["netkey"]:
                continue
            if o["pad"] and q["pad"] and o["pad"] == q["pad"]:
                continue  # two flashes of one pad (e.g. a pad and its own region)
            d = o["geom"].distance(q["geom"])
            cc.append([lname, r4(d), o["ckind"], o["label"], o["net"], q["ckind"], q["label"], q["net"]])
cc.sort(key=lambda r: r[1])
write_csv("copper_gaps_lt_0p2.csv", ["layer", "gap_mm", "kind_a", "a", "net_a", "kind_b", "b", "net_b"], cc)
p(f"\n## G9 copper-to-copper, different nets, all object kinds: {len(cc)} pairs <= 0.2 mm "
  f"({sum(r[1] < 0.1995 for r in cc)} below 0.1995; the rest are at Trey's 0.200 clearance)")
cat = collections.Counter()
for r in cc:
    cat[(r[0], "-".join(sorted([r[2], r[5]])), r[1])] += 1
for k, n in sorted(cat.items(), key=lambda kv: kv[0][2]):
    p(f"   {k[0]} {k[1]:12s} {k[2]:.4f} mm x{n}")
p("   pairs below 0.1995 mm that are not SMD pad-pad:",
  [r for r in cc if r[1] < 0.1995 and not (r[2] == "pad" and r[5] == "pad")])
M["copper_gap_min"] = cc[0][1] if cc else None
M["copper_gaps_below_0p1995"] = sorted({(r[0], r[3].split(".")[0], r[6].split(".")[0], r[1]) for r in cc
                                        if r[1] < 0.1995})

# --------------------------------------------------------------- G10 mask
mrows, webs, m2t, exp = [], [], [], collections.Counter()
for lname, mobjs in mask.items():
    opens = [o for o in mobjs if o["kind"] in ("flash", "region", "draw")]
    # expansion: mask flash vs copper pad flash at the same point
    pads_at = collections.defaultdict(list)
    for o in cu[lname]:
        if o["kind"] == "flash" and o["ckind"] in ("pad", "via"):
            pads_at[(round(o["at"][0], 4), round(o["at"][1], 4))].append(o)
    for o in opens:
        if o["kind"] != "flash":
            continue
        for c in pads_at.get((round(o["at"][0], 4), round(o["at"][1], 4)), []):
            if c["ap"][0] == o["ap"][0] and c["ckind"] == "pad":
                dims = [round((a - b) / 2, 4) for a, b in zip(o["ap"][1][:2], c["ap"][1][:2])] \
                    if o["ap"][0] != "RoundRect" else [round(o["ap"][1][0] - c["ap"][1][0], 4)]
                exp[tuple(dims)] += 1
                o["net"], o["padlabel"] = c["net"], c["label"]
    ot = STRtree([o["geom"] for o in opens])
    merged = unary_union([o["geom"] for o in opens])
    for i, o in enumerate(opens):
        for j in ot.query(o["geom"], predicate="dwithin", distance=0.3):
            if j <= i:
                continue
            d = o["geom"].distance(opens[j]["geom"])
            webs.append([lname, r4(d), o.get("padlabel", o["comp"] or ""), opens[j].get("padlabel", opens[j]["comp"] or "")])
    trk = [o for o in cu[lname] if o["ckind"] == "track"]
    tt = STRtree([o["geom"] for o in trk])
    for o in opens:
        for j in tt.query(o["geom"], predicate="dwithin", distance=0.3):
            if o.get("net") and trk[j]["net"] == o.get("net"):
                continue
            m2t.append([lname, r4(o["geom"].distance(trk[j]["geom"])), o.get("padlabel", ""), o.get("net"),
                        trk[j]["net"]])
webs.sort(key=lambda r: r[1])
m2t.sort(key=lambda r: r[1])
write_csv("mask_webs.csv", ["side", "web_mm", "opening_a", "opening_b"], webs)
write_csv("mask_to_track.csv", ["side", "gap_mm", "pad", "pad_net", "track_net"], m2t)
p("\n## G10 solder mask: expansion (mask - copper)/2 per matched pad flash:", dict(exp))
thin_webs = [w for w in webs if 0 < w[1] < 0.1]
p(f"   openings that overlap (web 0): {sum(1 for w in webs if w[1] == 0)}; "
  f"separate openings with web < 0.10 mm: {len(thin_webs)}")
for w in thin_webs[:12]:
    p("  ", w)
p("   min mask-opening-to-other-net-track:", m2t[0] if m2t else None)
M["mask_expansion"] = {str(k): v for k, v in exp.items()}
M["mask_webs_below_0p1"] = sorted([w[1:] for w in thin_webs])
M["mask_to_track_min"] = m2t[0][1] if m2t else None

# ----------------------------------------------------- G11 dangling vias
dang = []
for h in holes:
    if h["kind"] != "via":
        continue
    # KiCad's via_dangling: not connected, or connected on only one layer.
    layers = []
    for lname, objs in cu.items():
        own = {id(o) for o in h["pads"].get(lname, [])}
        vg = unary_union([o["geom"] for o in h["pads"].get(lname, [])]) if own else h["geom"]
        if any(id(objs[j]) not in own and objs[j]["net"] == h["net"]
               for j in trees[lname].query(vg, predicate="intersects")):
            layers.append(lname)
    if len(layers) < 2:
        dang.append([h["label"], "connected on: " + (",".join(layers) or "none")])
p("\n## G11 vias without same-net copper on both layers (KiCad via_dangling):", dang)
M["dangling_vias"] = dang

with open(os.path.join(OUT, "metrics.json"), "w") as f:
    json.dump(M, f, indent=1, default=list)
with open(os.path.join(OUT, "summary.txt"), "w") as f:
    f.write("\n".join(out) + "\n")
