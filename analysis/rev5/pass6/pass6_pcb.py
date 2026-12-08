#!/usr/bin/env python3
"""Rev5 Pass 6, method A: mechanical and assembly checks from pcbnew.

Usage: pass6_pcb.py PCB DRC_JSON OUT_DIR [REV1_PCB]
  PCB       rev5/WavetableController.kicad_pcb (read only)
  DRC_JSON  analysis/rev5/baseline/drc_baseline.json (KiCad 9 DRC of the same pcb)
  REV1_PCB  optional: the rev-1 top-level pcb, for the outline and SW1 rows only

Builds the pass6_rules model from pcbnew objects: board outline, every pad's copper,
paste and mask shape (pad shape grown by the pad's own margin), holes, copper per net
(tracks, vias, pads, zone fills), silkscreen (shapes, texts, fields) and courtyards.
It also splits the DRC silk warnings by owner. Writes rows.csv, metrics.json,
summary.txt and one CSV per table.
"""
import collections
import csv
import json
import math
import os
import sys

import pcbnew
from shapely.affinity import scale, translate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pass6_rules as rules  # noqa: E402

T = pcbnew.ToMM
ERR = pcbnew.FromMM(0.0005)
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
STOCK_DIR = os.path.join(REPO, "rev5", "datasheets", "KiCad_9.0.9_stock_footprints.pretty")
STOCK = {"J3": "Jack_3.5mm_CUI_SJ1-3525N_Horizontal", "J4": "Jack_3.5mm_CUI_SJ1-3525N_Horizontal",
         "J5": "Jack_3.5mm_CUI_SJ1-3525N_Horizontal", "J6": "Jack_3.5mm_CUI_SJ1-3525N_Horizontal",
         "LED1": "LED_RGB_5050-6", "LED2": "LED_RGB_5050-6", "REF**": "MountingHole_2.2mm_M2"}


def sps(ps):
    polys = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        ext = [(T(o.CPoint(j).x), T(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            holes.append([(T(hh.CPoint(j).x), T(hh.CPoint(j).y)) for j in range(hh.PointCount())])
        if len(ext) >= 3:
            polys.append(Polygon(ext, holes).buffer(0))
    if not polys:
        return Polygon()
    return unary_union(polys) if len(polys) > 1 else polys[0]


def poly_of(item, layer, clearance=0):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, clearance, ERR, pcbnew.ERROR_INSIDE)
    return sps(ps)


def outline_of(board):
    ps = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(ps) or ps.OutlineCount() != 1:
        sys.exit("board outline: expected one closed outline")
    return sps(ps)


def build(board, full=True):
    out = outline_of(board)
    pads, side, courtyard, all_refs = [], {}, {}, []
    paste, mask = {"F": [], "B": []}, {"F": [], "B": []}
    copper = {"F": [], "B": []}
    LAY = {"F": (pcbnew.F_Cu, pcbnew.F_Paste, pcbnew.F_Mask), "B": (pcbnew.B_Cu, pcbnew.B_Paste, pcbnew.B_Mask)}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        ref = "" if ref.startswith("REF") and not full else ref
        all_refs.append(ref)
        side[ref] = "B" if fp.IsFlipped() else "F"
        if full:
            cl = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
            g = sps(fp.GetCourtyard(cl))
            if not g.is_empty:
                courtyard[ref] = (side[ref], g)
        for p in fp.Pads():
            ls = p.GetLayerSet()
            attr = p.GetAttribute()
            cu = {}
            for s, (lc, lp, lm) in LAY.items():
                if ls.Contains(lc) and attr != pcbnew.PAD_ATTRIB_NPTH:
                    cu[s] = poly_of(p, lc)
                    copper[s].append((p.GetNetname(), cu[s]))
                if ls.Contains(lp):
                    mg = p.GetSolderPasteMargin(lp)
                    if mg.x != mg.y:
                        sys.exit(f"{ref}.{p.GetNumber()}: paste margin x != y")
                    paste[s].append(poly_of(p, lc if s in cu else lp, mg.x))
                if ls.Contains(lm):
                    mask[s].append(poly_of(p, lc if ls.Contains(lc) else lm, p.GetSolderMaskExpansion(lm)))
            hole = None
            if p.GetDrillSize().x > 0:
                hs = p.GetEffectiveHoleShape()
                a, b = hs.GetSeg().A, hs.GetSeg().B
                w = T(hs.GetWidth())
                seg = LineString([(T(a.x), T(a.y)), (T(b.x), T(b.y))]) if a != b else Point(T(a.x), T(a.y))
                ln = seg.length + w
                hole = dict(geom=seg.buffer(w / 2, quad_segs=32), w=w, h=ln if a != b else w,
                            plated=attr != pcbnew.PAD_ATTRIB_NPTH)
            if not cu and hole is None:
                continue  # paste-only window
            pads.append(dict(ref=ref, num=p.GetNumber(), x=T(p.GetPosition().x), y=T(p.GetPosition().y),
                             smd=attr in (pcbnew.PAD_ATTRIB_SMD, pcbnew.PAD_ATTRIB_CONN), cu=cu, hole=hole))
    if not full:
        return dict(outline=out, pads=pads, side=side)
    for t in board.GetTracks():
        cls = t.GetClass()
        if cls == "PCB_VIA":
            g = Point(T(t.GetPosition().x), T(t.GetPosition().y)).buffer(T(t.GetWidth(pcbnew.F_Cu)) / 2, quad_segs=32)
            copper["F"].append((t.GetNetname(), g))
            copper["B"].append((t.GetNetname(), g))
        elif cls == "PCB_TRACK":
            s = "F" if t.GetLayer() == pcbnew.F_Cu else "B"
            copper[s].append((t.GetNetname(), poly_of(t, t.GetLayer())))
        else:
            sys.exit(f"track class {cls} not handled")
    for z in board.Zones():
        for s, (lc, _, _) in LAY.items():
            if z.IsOnLayer(lc) and not z.GetIsRuleArea():
                g = sps(z.GetFilledPolysList(lc))
                if not g.is_empty:
                    copper[s].append((z.GetNetname(), g))
    silk = {"F": [], "B": []}
    widths = {"F": collections.Counter(), "B": collections.Counter()}
    small_text = {"F": [], "B": []}
    SL = {pcbnew.F_SilkS: "F", pcbnew.B_SilkS: "B"}

    def add_silk(item, owner):
        L = item.GetLayer()
        if L not in SL:
            return
        if hasattr(item, "IsVisible") and not item.IsVisible():
            return
        if item.GetClass() in ("PCB_TEXT", "PCB_FIELD"):
            ps = pcbnew.SHAPE_POLY_SET()  # the strokes; TransformShapeToPolygon gives the text box
            item.TransformTextToPolySet(ps, 0, ERR, pcbnew.ERROR_INSIDE)
            silk[SL[L]].append((owner, sps(ps)))
        else:
            silk[SL[L]].append((owner, poly_of(item, L)))
        if item.GetClass() == "PCB_SHAPE" and not item.IsFilled():
            widths[SL[L]][round(T(item.GetWidth()), 3)] += 1
        elif item.GetClass() in ("PCB_TEXT", "PCB_FIELD"):
            widths[SL[L]][round(T(item.GetTextThickness()), 3)] += 1
            if T(item.GetTextHeight()) < rules.JLC["silk_text"] - 1e-6:
                small_text[SL[L]].append(f"{owner or 'board'}:{T(item.GetTextHeight()):.2f}")
    for d in board.GetDrawings():
        add_silk(d, "")
    for fp in board.GetFootprints():
        for it in list(fp.GraphicalItems()) + list(fp.GetFields()):
            add_silk(it, fp.GetReference())
    return dict(outline=out, pads=pads, copper=copper, paste=paste, mask=mask, silk=silk, courtyard=courtyard,
                side=side, all_refs=all_refs, silk_widths={k: dict(v) for k, v in widths.items()}, small_text=small_text)


def local_pads(fp):
    """Pad copper and holes in the footprint's own frame (library orientation, top side)."""
    if abs(fp.GetOrientationDegrees()) > 1e-6:
        sys.exit(f"{fp.GetReference()}: rotated footprints not handled")
    x0, y0 = T(fp.GetPosition().x), T(fp.GetPosition().y)
    flip = fp.IsFlipped()
    L = pcbnew.B_Cu if flip else pcbnew.F_Cu

    def loc(g):
        g = translate(g, -x0, -y0)
        return scale(g, 1, -1, origin=(0, 0)) if flip else g
    out = []
    for p in fp.Pads():
        cu = Polygon() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not p.GetLayerSet().Contains(L) else loc(poly_of(p, L))
        hole = None
        if p.GetDrillSize().x > 0:
            hs = p.GetEffectiveHoleShape()
            a, b = hs.GetSeg().A, hs.GetSeg().B
            seg = LineString([(T(a.x), T(a.y)), (T(b.x), T(b.y))]) if a != b else Point(T(a.x), T(a.y))
            hole = loc(seg.buffer(T(hs.GetWidth()) / 2, quad_segs=32))
        c = loc(Point(T(p.GetPosition().x), T(p.GetPosition().y)))
        out.append(dict(num=p.GetNumber(), x=c.x, y=c.y, cu=cu, hole=hole))
    return out


def stock_compare(board):
    """Board footprint pads vs the archived KiCad 9.0.9 stock footprint (geometry; numbers matched by position)."""
    rows, tab = [], []
    for fp in sorted(board.GetFootprints(), key=lambda f: rules.nat(f.GetReference())):
        ref = fp.GetReference()
        if ref not in STOCK:
            continue
        st = pcbnew.FootprintLoad(STOCK_DIR, STOCK[ref])
        if st is None:
            sys.exit(f"stock footprint {STOCK[ref]} not found in {STOCK_DIR}")
        a, b = local_pads(fp), local_pads(st)
        worst, holes_worst, nmap, unmatched = 0.0, 0.0, [], 0
        used = set()
        for q in b:
            cand = [p for p in a if id(p) not in used and math.hypot(p["x"] - q["x"], p["y"] - q["y"]) < 0.01]
            if not cand:
                unmatched += 1
                continue
            p = cand[0]
            used.add(id(p))
            worst = max(worst, p["cu"].symmetric_difference(q["cu"]).area)
            if (p["hole"] is None) != (q["hole"] is None):
                holes_worst = float("inf")
            elif p["hole"] is not None:
                holes_worst = max(holes_worst, p["hole"].symmetric_difference(q["hole"]).area)
            if p["num"] != q["num"]:
                nmap.append(f"{p['num']}={q['num']}")
        unmatched += len(a) - len(used)
        same = unmatched == 0 and worst < 1e-3 and holes_worst < 1e-3
        tab.append(dict(ref=ref, board_fpid=fp.GetFPIDAsString(), stock=STOCK[ref], pads_board=len(a), pads_stock=len(b),
                        unmatched=unmatched, copper_symdiff_max_mm2=round(worst, 5), hole_symdiff_max_mm2=round(holes_worst, 5),
                        renumbered=" ".join(sorted(nmap, key=rules.nat))))
        rows.append(dict(key=f"stock.{ref}", group="land", item=f"{ref} ({fp.GetFPIDAsString()}) pads vs KiCad 9.0.9 {STOCK[ref]} (A only)",
                         measured=("same geometry" if same else "differs") + f": {len(a)} / {len(b)} pads, unmatched {unmatched}, "
                                  f"copper diff {worst:.4f} mm2, hole diff {holes_worst:.4f} mm2",
                         verdict="info", rule="archived stock footprint (rev5/datasheets/KiCad_9.0.9_stock_footprints.pretty)",
                         extra=("pad numbers board=stock: " + " ".join(sorted(nmap, key=rules.nat))) if nmap else "same pad numbers"))
    return rows, tab


def j5_room(model, radius=20.0):
    """Pass 5 handoff (R5-032): B-side area near J5 that no courtyard or through-hole pad uses, against the
    courtyard area of U3, C6, C7, R22, R23 (the parts a respin would move next to J5). An indicator, not a placement."""
    cy = model["courtyard"]
    pads = [p for p in model["pads"] if p["ref"] == "J5" and p["cu"]]
    cx = sum(p["x"] for p in pads) / len(pads)
    cy_ = sum(p["y"] for p in pads) / len(pads)
    disc = Point(cx, cy_).buffer(radius, quad_segs=32).intersection(model["outline"].buffer(-0.5))
    used = [g for ref, (sd, g) in cy.items() if sd == "B"]
    used += [p["hole"]["geom"].buffer(0.5) for p in model["pads"] if p["hole"]]
    free = disc.difference(unary_union(used))
    need = sum(cy[r][1].area for r in ("U3", "C6", "C7", "R22", "R23") if r in cy)
    big = max((g.area for g in getattr(free, "geoms", [free])), default=0.0)
    return dict(centre=(round(cx, 2), round(cy_, 2)), radius=radius, free_mm2=round(free.area, 1),
                largest_piece_mm2=round(big, 1), need_mm2=round(need, 1))


def silk_drc(board, drc):
    """Split the DRC silk warnings by what owns each item."""
    owner = {}
    for d in board.GetDrawings():
        owner[d.m_Uuid.AsString()] = ("board", d.GetClass())
    for fp in board.GetFootprints():
        r = fp.GetReference()
        for it in list(fp.GraphicalItems()) + list(fp.GetFields()):
            owner[it.m_Uuid.AsString()] = (r, it.GetClass())
        for p in fp.Pads():
            owner[p.m_Uuid.AsString()] = (r, "PAD")
    for t in board.GetTracks():
        owner[t.m_Uuid.AsString()] = ("board", t.GetClass())
    for z in board.Zones():
        owner[z.m_Uuid.AsString()] = ("board", "ZONE")
    rows, cnt = [], collections.Counter()
    for v in drc["violations"]:
        if not v["type"].startswith("silk"):
            continue
        kinds = []
        for it in v["items"]:
            o = owner.get(it["uuid"], ("?", "?"))
            desc = it["description"]
            if "Edge.Cuts" in desc:  # outline segments are board PCB_SHAPEs too, but not artwork
                o = ("Edge.Cuts", o[1])
            kinds.append(("edge/hole" if o[0] == "Edge.Cuts" or "NPTH" in desc or "hole" in desc else
                          "artwork" if o == ("board", "PCB_SHAPE") else
                          "board text" if o == ("board", "PCB_TEXT") else
                          f"{o[0]} {'field' if o[1] == 'PCB_FIELD' else 'pad' if o[1] == 'PAD' else 'graphic' if o[1] in ('PCB_SHAPE', 'PCB_TEXT') else o[1]}"))
            rows.append(dict(type=v["type"], uuid=it["uuid"], description=it["description"], owner=o[0], owner_class=o[1],
                             x=it["pos"]["x"], y=it["pos"]["y"]))
        has_art = any(k == "artwork" for k in kinds)
        cnt[(v["type"], "involves board artwork" if has_art else "footprint silk only")] += 1
    return rows, cnt


def main():
    PCB, DRC, OUT = sys.argv[1:4]
    REV1 = sys.argv[4] if len(sys.argv) > 4 else None
    os.makedirs(OUT, exist_ok=True)
    board = pcbnew.LoadBoard(PCB)
    model = build(board)
    rows, tables, M = rules.evaluate(model)

    drc = json.load(open(DRC))
    srows, cnt = silk_drc(board, drc)
    M["drc_silk"] = {f"{t} / {k}": n for (t, k), n in sorted(cnt.items())}
    M["drc_silk_total"] = sum(cnt.values())
    M["drc_courtyards_overlap"] = sum(1 for v in drc["violations"] if v["type"] == "courtyards_overlap")
    by_owner = collections.Counter((r["type"], r["owner"]) for r in srows)
    tables["silk_drc_owners"] = [dict(type=t, owner=o, items=n) for (t, o), n in sorted(by_owner.items(), key=lambda k: (k[0][0], -k[1]))]
    for t in ("silk_overlap", "silk_over_copper", "silk_edge_clearance"):
        art = cnt.get((t, "involves board artwork"), 0)
        rows.append(dict(key=f"drc.{t}", group="silk", item=f"KiCad DRC {t}",
                         measured=f"{art + cnt.get((t, 'footprint silk only'), 0)} ({art} involve the board artwork)",
                         verdict="info", rule="baseline DRC (Pass 0)", extra=""))
    rows.append(dict(key="drc.courtyards_overlap", group="courtyard", item="KiCad DRC courtyards_overlap",
                     measured=str(M["drc_courtyards_overlap"]), verdict="PASS" if M["drc_courtyards_overlap"] == 0 else "JUDGMENT",
                     rule="baseline DRC (Pass 0)", extra=""))
    jr = j5_room(model)
    M["j5_room"] = jr
    rows.append(dict(key="handoff.j5_room", group="handoff", item="B-side area within 20 mm of J5 free of courtyards and holes (A only)",
                     measured=f"{jr['free_mm2']:.1f} mm2 free (largest piece {jr['largest_piece_mm2']:.1f}); U3+C6+C7+R22+R23 "
                              f"courtyards {jr['need_mm2']:.1f} mm2", verdict="info",
                     rule="R5-032 respin: U3, C6/C7, R22/R23 next to J5", extra=f"J5 pad centre {jr['centre']}"))
    srows_, stab = stock_compare(board)
    rows += srows_
    tables["stock_footprints"] = stab
    for sd in ("F", "B"):
        st = model["small_text"][sd]
        M[f"silk_{sd}_small_text"] = len(st)
        rows.append(dict(key=f"silk.{sd}.text_height", group="silk", item=f"{sd} silk texts shorter than 1.0 mm (A only)",
                         measured=f"{len(st)}" + (f": {', '.join(sorted(st)[:6])}{' ...' if len(st) > 6 else ''}" if st else ""),
                         verdict="JUDGMENT" if st else "PASS", rule="JLCPCB legend minimum text height 1.0 mm", extra=""))
    if REV1:
        r1 = rules.outline_only(build(pcbnew.LoadBoard(REV1), full=False))
        M["rev1_pcb"] = r1
        rows.append(dict(key="rev1.outline", group="outline", item="rev-1 top-level pcb: outline and SW1 (for F-010)",
                         measured=f"{r1['outline']['w']:.2f} x {r1['outline']['h']:.2f}, concave vertices "
                                  f"{r1['outline']['concave']}, SW1 anchors {r1.get('sw1_edge', float('nan')):.4f} mm from the edge",
                         verdict="info", rule="rev-1 F-010: notch, 0.000 mm", extra=f"SW1 anchors at {r1.get('sw1_at', '')}"))
    with open(os.path.join(OUT, "silk_drc_items.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["type", "uuid", "description", "owner", "owner_class", "x", "y"])
        w.writeheader()
        w.writerows(sorted(srows, key=lambda r: (r["type"], r["owner"], r["x"], r["y"], r["uuid"])))
    rules.write_outputs(OUT, rows, tables, M, f"Pass 6 method A (pcbnew): {PCB}")
    print(f"method A: {len(rows)} rows {M['verdicts']}")


if __name__ == "__main__":
    main()
