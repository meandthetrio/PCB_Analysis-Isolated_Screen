#!/usr/bin/env python3
"""V6 check for moved parts (method A, pcbnew + shapely), written because KiCad's DRC
stops listing silk_overlap and silk_over_copper at 199 items each (both hit the limit
on Rev5), so a DRC diff cannot show silk changes.

For each named footprint, on the board before and after:
  - its silk (graphics and visible text) against board-level silk and every other
    footprint's silk on the same layer (overlap area),
  - its silk against the mask openings of all pads on that side (silk over exposed copper),
  - its pads and courtyard (or the body bbox if it has no courtyard) against the board
    outline, and the top edge's y under its x span.

Usage: v6_silk_edge_check.py PCB_BEFORE PCB_AFTER REF [REF ...]
"""
import sys

import pcbnew
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

mm = pcbnew.ToMM
ERR = pcbnew.FromMM(0.002)
SIDES = {"F": (pcbnew.F_SilkS, pcbnew.F_Mask), "B": (pcbnew.B_SilkS, pcbnew.B_Mask)}


def poly(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, ERR, pcbnew.ERROR_INSIDE)
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(pts) >= 3:
            out.append(Polygon(pts).buffer(0))
    return unary_union(out)


def silk_of(fp, layer):
    gs = [poly(g, layer) for g in fp.GraphicalItems() if g.GetLayer() == layer]
    for t in (fp.Reference(), fp.Value()):
        if t.IsVisible() and t.GetLayer() == layer:
            gs.append(poly(t, layer))
    return unary_union(gs)


def outline(b):
    segs = []
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            sh = d.GetShape()
            if sh == pcbnew.SHAPE_T_SEGMENT:
                segs.append(LineString([(mm(d.GetStart().x), mm(d.GetStart().y)), (mm(d.GetEnd().x), mm(d.GetEnd().y))]))
            else:  # arcs, rects, circles: polygonise
                segs.append(poly(d, pcbnew.Edge_Cuts).boundary)
    return unary_union(segs)


def report(path, refs):
    b = pcbnew.LoadBoard(path)
    edge = outline(b)
    rows = []
    for ref in refs:
        fp = b.FindFootprintByReference(ref)
        for side, (silk, mask) in SIDES.items():
            mine = silk_of(fp, silk)
            if mine.is_empty:
                continue
            board = unary_union([poly(d, silk) for d in b.GetDrawings() if d.GetLayer() == silk])
            others = unary_union([silk_of(f, silk) for f in b.GetFootprints() if f.GetReference() != ref])
            masks = unary_union([poly(p, mask) for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(mask)])
            rows.append(f"  {ref} {side}.Silk: area {mine.area:6.2f} mm2; over board silk {mine.intersection(board).area:6.3f}; "
                        f"over other parts' silk {mine.intersection(others).area:6.3f}; over pad mask openings {mine.intersection(masks).area:6.3f} mm2")
        pads = unary_union([poly(p, pcbnew.F_Cu) for p in fp.Pads()])
        bb = fp.GetBoundingBox(False)
        x0, x1 = mm(bb.GetLeft()), mm(bb.GetRight())
        top = [g for g in getattr(edge, "geoms", [edge])]
        ys = []
        for x in (x0, (x0 + x1) / 2, x1):
            hit = edge.intersection(LineString([(x, 0), (x, 80)]))
            ys.append(min(p.y for p in getattr(hit, "geoms", [hit])) if not hit.is_empty else None)
        rows.append(f"  {ref}: pads {mm(fp.GetPosition().x):.3f},{mm(fp.GetPosition().y):.3f}; pad copper to outline {pads.distance(edge):.3f} mm; "
                    f"body x {x0:.2f}-{x1:.2f}; top edge y under it {ys}")
    return rows


before, after, refs = sys.argv[1], sys.argv[2], sys.argv[3:]
for name, p in (("before", before), ("after", after)):
    print(f"{name}: {p}")
    print("\n".join(report(p, refs)))
