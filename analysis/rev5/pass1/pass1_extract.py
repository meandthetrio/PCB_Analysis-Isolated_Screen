#!/usr/bin/env python3
"""Pass 1 complete extraction from a .kicad_pcb (pcbnew + shapely).

Usage: pass1_extract.py PCB OUT_DIR

Writes per-item CSVs to OUT_DIR and prints summary tables. Every measurement
is over the whole board (SOURCE_OF_TRUTH rule 2); thresholds are the JLCPCB
2-layer 1 oz values fetched 2026-12-07 and are only used to sort/flag, the
CSVs hold every item.

Geometry: pads, tracks, vias and zone fills become shapely shapes from
pcbnew's own polygons; holes come from pcbnew's effective hole shape (so
oval slots are slots). Distances are edge-to-edge in mm.
"""
import collections
import csv
import math
import os
import sys

import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

PCB, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
b = pcbnew.LoadBoard(PCB)
mm = pcbnew.ToMM
CU = [(pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")]
MASK = {pcbnew.F_Cu: pcbnew.F_Mask, pcbnew.B_Cu: pcbnew.B_Mask}
ERR = pcbnew.ERROR_INSIDE


def sps_to_shapely(sps):
    polys = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        ext = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hc = sps.Hole(i, h)
            holes.append([(mm(hc.CPoint(j).x), mm(hc.CPoint(j).y)) for j in range(hc.PointCount())])
        if len(ext) >= 3:
            polys.append(Polygon(ext, holes))
    return unary_union(polys) if polys else Polygon()


def pad_poly(p, layer, grow=0):
    s = pcbnew.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(s, layer, int(grow), int(pcbnew.FromMM(0.001)), ERR)
    return sps_to_shapely(s)


def hole_shape(obj):
    """(shapely shape, min width mm, length mm) for a pad or via hole."""
    hs = obj.GetEffectiveHoleShape()
    seg, w = hs.GetSeg(), mm(hs.GetWidth())
    a, c = (mm(seg.A.x), mm(seg.A.y)), (mm(seg.B.x), mm(seg.B.y))
    length = math.dist(a, c) + w
    geom = Point(a).buffer(w / 2, 64) if a == c else LineString([a, c]).buffer(w / 2, 64)
    return geom, w, length


def ref(p):
    return f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------- collect
tracks, vias = [], []
for t in b.GetTracks():
    cls = t.GetClass()
    if cls == "PCB_VIA":
        vias.append(t)
    elif cls in ("PCB_TRACK", "PCB_ARC"):
        tracks.append(t)

pads = [p for f in b.GetFootprints() for p in f.Pads()]
copper = collections.defaultdict(list)  # layer -> [(geom, kind, net, label)]
for t in tracks:
    w = mm(t.GetWidth())
    if t.GetClass() == "PCB_ARC":
        pts = [t.GetStart(), t.GetMid(), t.GetEnd()]
        line = LineString([(mm(q.x), mm(q.y)) for q in pts])
    else:
        line = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
    lname = b.GetLayerName(t.GetLayer())
    copper[lname].append((line.buffer(w / 2, 32), "track", t.GetNetname(), f"track {w:.2f}mm {lname}"))
for v in vias:
    for lid, lname in CU:
        r = mm(v.GetWidth(lid)) / 2
        copper[lname].append((Point(mm(v.GetPosition().x), mm(v.GetPosition().y)).buffer(r, 64),
                              "via", v.GetNetname(), f"via @({mm(v.GetPosition().x):.3f},{mm(v.GetPosition().y):.3f})"))
for p in pads:
    for lid, lname in CU:
        if p.IsOnLayer(lid) and p.FlashLayer(lid):
            copper[lname].append((pad_poly(p, lid), "pad", p.GetNetname(), ref(p)))
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for lid, lname in CU:
        if z.IsOnLayer(lid):
            g = sps_to_shapely(z.GetFilledPolysList(lid))
            if not g.is_empty:
                copper[lname].append((g, "zone", z.GetNetname(), f"zone {z.GetNetname()} {lname}"))

outline_sps = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline_sps)
board = sps_to_shapely(outline_sps)
edge = board.boundary

holes = []  # (geom, kind, net, label, width, length)
for v in vias:
    g, w, L = hole_shape(v)
    holes.append((g, "via", v.GetNetname(), f"via {v.GetNetname()} @({mm(v.GetPosition().x):.3f},{mm(v.GetPosition().y):.3f})", w, L))
for p in pads:
    # Not p.HasDrilledHole(): it is False for oval (milled) holes, which
    # would silently drop every slot from the hole tables.
    if p.GetDrillSizeX() > 0 and p.GetDrillSizeY() > 0:
        g, w, L = hole_shape(p)
        kind = "npth" if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else "pth"
        holes.append((g, kind, p.GetNetname(), ref(p), w, L))

print(f"# Pass 1 extraction: {os.path.basename(PCB)}")
print(f"tracks {len(tracks)}, vias {len(vias)}, pads {len(pads)}, holes {len(holes)}, "
      f"board {board.bounds[2]-board.bounds[0]:.2f} x {board.bounds[3]-board.bounds[1]:.2f} mm")

# ---------------------------------------------------------- T1 track widths
rows, by_w, thin = [], collections.Counter(), collections.defaultdict(lambda: [0, 0.0])
for t in tracks:
    w, L = round(mm(t.GetWidth()), 3), mm(t.GetLength())
    lname = b.GetLayerName(t.GetLayer())
    by_w[w] += 1
    rows.append([t.GetNetname(), lname, w, round(L, 3),
                 round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3),
                 round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3)])
    if w <= 0.1:
        thin[(t.GetNetname(), lname)][0] += 1
        thin[(t.GetNetname(), lname)][1] += L
write_csv("tracks.csv", ["net", "layer", "width_mm", "length_mm", "x1", "y1", "x2", "y2"], rows)
print("\n## T1 track widths (segments):", dict(sorted(by_w.items())), "min", min(by_w))
print("## T1b nets carrying 0.10 mm track")
for (net, lname), (n, L) in sorted(thin.items(), key=lambda kv: -kv[1][1]):
    print(f"  {net:24s} {lname}  {n:3d} seg  {L:7.2f} mm")
write_csv("tracks_0p10_by_net.csv", ["net", "layer", "segments", "length_mm"],
          [[k[0], k[1], v[0], round(v[1], 3)] for k, v in sorted(thin.items())])

# ------------------------------------------------------------- T2 vias
vc = collections.Counter((round(mm(v.GetDrill()), 3), round(mm(v.GetWidth(pcbnew.F_Cu)), 3)) for v in vias)
print("\n## T2 vias (drill, pad):", dict(vc),
      "| min ring", min((mm(v.GetWidth(pcbnew.F_Cu)) - mm(v.GetDrill())) / 2 for v in vias))

# ------------------------------------------------------ T3 drill inventory
inv = collections.defaultdict(list)
slots = []
for g, kind, net, label, w, L in holes:
    if L - w > 1e-6:
        slots.append([kind, label, net, round(w, 3), round(L, 3), round(L / w, 2)])
    else:
        inv[(kind, round(w, 3))].append(label)
print("\n## T3 round holes by kind and diameter")
for (kind, d), labels in sorted(inv.items()):
    refs = sorted({lb.split(".")[0] if kind != "via" else "via" for lb in labels})
    print(f"  {kind:5s} {d:5.3f} mm x{len(labels):3d}  {', '.join(refs)[:90]}")
print(f"## T3b slots: {len(slots)} (kind, label, net, width, length, L/W)")
for s in sorted(slots, key=lambda s: (s[0], s[3])):
    print("  ", s)
write_csv("slots.csv", ["kind", "label", "net", "width_mm", "length_mm", "len_over_width"], slots)

# ---------------------------------------------------- T4 annular rings
ring_rows = []
for p in pads:
    if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
        continue
    hg, hw, hl = hole_shape(p)
    worst, worst_layer = 99.0, ""
    for lid, lname in CU:
        if not (p.IsOnLayer(lid) and p.FlashLayer(lid)):
            continue
        pg = pad_poly(p, lid)
        r = pg.exterior.distance(hg) if hg.within(pg) else -hg.difference(pg).area
        if r < worst:
            worst, worst_layer = r, lname
    ring_rows.append([ref(p), p.GetNetname(), round(hw, 3), round(hl, 3), worst_layer, round(worst, 4)])
for v in vias:
    ring = (mm(v.GetWidth(pcbnew.F_Cu)) - mm(v.GetDrill())) / 2
    ring_rows.append([f"via@({mm(v.GetPosition().x):.3f},{mm(v.GetPosition().y):.3f})", v.GetNetname(),
                      round(mm(v.GetDrill()), 3), round(mm(v.GetDrill()), 3), "both", round(ring, 4)])
ring_rows.sort(key=lambda r: r[5])
write_csv("annular_rings.csv", ["item", "net", "hole_w_mm", "hole_len_mm", "worst_layer", "ring_mm"], ring_rows)
print("\n## T4 PTH annular rings below 0.25 mm (recommended); abs min 0.18")
for r in ring_rows:
    if not r[0].startswith("via") and r[5] < 0.25:
        print("  ", r)
pth_rings = [r[5] for r in ring_rows if not r[0].startswith("via")]
print(f"   PTH pads: {len(pth_rings)}, min {min(pth_rings):.4f}; vias min ring "
      f"{min(r[5] for r in ring_rows if r[0].startswith('via')):.4f}")

# ---------------------------------------------------- T5 hole-to-hole
tree = STRtree([h[0] for h in holes])
h2h = []
for i, (g, kind, net, label, w, L) in enumerate(holes):
    for j in tree.query(g.buffer(1.0)):
        if j <= i:
            continue
        gap = g.distance(holes[j][0])
        cat = "-".join(sorted([kind, holes[j][1]]))
        h2h.append([cat, round(gap, 4), label, holes[j][3]])
h2h.sort(key=lambda r: r[1])
write_csv("hole_to_hole.csv", ["category", "gap_mm", "a", "b"], h2h)
print("\n## T5 hole-to-hole: min gap per category (holes within 1 mm)")
seen = set()
for r in h2h:
    if r[0] not in seen:
        seen.add(r[0])
        print("  ", r)
print("   all gaps < 0.45 mm:", [r for r in h2h if r[1] < 0.45])

# ------------------------------------------- T6 hole to copper (other net)
h2c = []
for lname in ("F.Cu", "B.Cu"):
    items = copper[lname]
    ctree = STRtree([c[0] for c in items])
    for g, kind, net, label, w, L in holes:
        best = None
        for j in ctree.query(g.buffer(1.0)):
            cg, ckind, cnet, clabel = items[j]
            if kind != "npth" and (cnet == net or clabel == label):
                continue  # same net, or the hole's own pad
            if kind == "npth" and ckind == "pad" and clabel == label:
                continue
            d = g.distance(cg)
            if best is None or d < best[0]:
                best = (d, ckind, cnet, clabel)
        if best:
            h2c.append([kind, label, net, lname, round(best[0], 4), best[1], best[2], best[3]])
h2c.sort(key=lambda r: r[4])
write_csv("hole_to_copper.csv", ["hole_kind", "hole", "hole_net", "layer", "gap_mm", "copper_kind", "copper_net", "copper"], h2c)
print("\n## T6 hole edge to nearest other-net copper (NPTH: any copper), min per (hole kind, copper kind)")
seen = set()
for r in h2c:
    k = (r[0], r[5])
    if k not in seen:
        seen.add(k)
        print("  ", r)

# ------------------------------------------------- T7 copper to edge
c2e = []
for lname, items in copper.items():
    for cg, ckind, cnet, clabel in items:
        c2e.append([lname, ckind, cnet, clabel, round(cg.distance(edge), 4)])
c2e.sort(key=lambda r: r[4])
write_csv("copper_to_edge.csv", ["layer", "kind", "net", "item", "edge_gap_mm"], c2e)
print("\n## T7 copper to board edge: items < 0.5 mm")
for r in c2e:
    if r[4] < 0.5:
        print("  ", r)

# ------------------------------------------- T8 SMD pad gaps (different nets)
smd = [(p, lid, lname) for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
       for lid, lname in CU if p.IsOnLayer(lid)]
sg = [pad_poly(p, lid) for p, lid, lname in smd]
stree = STRtree(sg)
gaps = []
for i, (p, lid, lname) in enumerate(smd):
    for j in stree.query(sg[i].buffer(0.5)):
        if j <= i or smd[j][1] != lid:
            continue
        q = smd[j][0]
        if p.GetNetname() and p.GetNetname() == q.GetNetname():
            continue
        gaps.append([lname, round(sg[i].distance(sg[j]), 4), ref(p), p.GetNetname(), ref(q), q.GetNetname()])
gaps.sort(key=lambda r: r[1])
write_csv("smd_pad_gaps.csv", ["layer", "gap_mm", "pad_a", "net_a", "pad_b", "net_b"], gaps)
print(f"\n## T8 SMD pad-to-pad gaps, different nets: {len(gaps)} pairs within 0.5 mm; min {gaps[0][1]}")
for r in gaps:
    if r[1] < 0.2:
        print("  ", r)

# ------------------------------------------------- T9 solder-mask webs
openings = []
for p in pads:
    for lid, lname in CU:
        if p.IsOnLayer(MASK[lid]):
            exp = p.GetSolderMaskExpansion(MASK[lid])
            openings.append((pad_poly(p, lid, exp), lname, ref(p), p.GetNetname(), mm(exp)))
otree = STRtree([o[0] for o in openings])
webs = []
for i, (og, lname, label, net, exp) in enumerate(openings):
    for j in otree.query(og.buffer(0.3)):
        if j <= i or openings[j][1] != lname:
            continue
        webs.append([lname, round(og.distance(openings[j][0]), 4), label, net, openings[j][2], openings[j][3], exp])
webs.sort(key=lambda r: r[1])
write_csv("mask_webs.csv", ["side", "web_mm", "pad_a", "net_a", "pad_b", "net_b", "mask_expansion_mm"], webs)
print(f"\n## T9 solder-mask web between pad openings: {len(openings)} openings; "
      f"expansions used {sorted({round(o[4], 3) for o in openings})}")
print("   webs < 0.10 mm (JLCPCB green 1 oz min mask bridge):", len([w for w in webs if w[1] < 0.1]))
for r in webs[:25]:
    if r[1] < 0.12:
        print("  ", r)
# mask opening to neighbouring track (JLCPCB: keep >= 0.09 mm)
m2t = []
for lname in ("F.Cu", "B.Cu"):
    trk = [c for c in copper[lname] if c[1] == "track"]
    ttree = STRtree([c[0] for c in trk])
    for og, side, label, net, exp in openings:
        if side != lname:
            continue
        for j in ttree.query(og.buffer(0.3)):
            if trk[j][2] == net and net:
                continue
            d = og.distance(trk[j][0])
            m2t.append([lname, round(d, 4), label, net, trk[j][2]])
m2t.sort(key=lambda r: r[1])
write_csv("mask_to_track.csv", ["side", "gap_mm", "pad", "pad_net", "track_net"], m2t)
print("   mask opening to other-net track < 0.09 mm:", [r for r in m2t if r[1] < 0.09][:20])
print("   min mask-opening-to-track:", m2t[0] if m2t else None)
