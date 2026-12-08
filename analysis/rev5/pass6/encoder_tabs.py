#!/usr/bin/env python3
"""R5-014 encoder rows: ENCL1/ENCR1 against the fitted encoder's drawing, and the
clearance of an enlarge-only tab-slot fix.

Method A only (pcbnew). The tab slots themselves were measured by two methods in
Pass 1 (pcbnew and the drill file); this script adds the comparison with the
maker's drawing and the clearance check for the fix.

Part (user, 2026-12-08): Tayda A-6331 "ROTARY ENCODER 11mm 20 Detents D shaft With
Switch Vertical", ALPHA, 6.00 mm D shaft, with the datasheet A-6328-3.pdf
(Taiwan Alpha RE111F series), archived as
rev5/datasheets/Alpha_RE111F_encoder_Tayda_A-6328.pdf.

[DS Alpha RE111F p4, RE111F-41 "P.C.B. MOUNTING DETAIL"] 5 x Ø1 +0.2/-0 holes;
  A-C-B 2.5 pitch (5 overall); switch pins 5 apart, 7 above the tab line; tab line
  7.5 above the A-C-B row; tab holes 1.8 (along the tab line) x 2.1, outer span
  13.4 -> tab-hole centres 11.6 apart. Side view: tab 2 wide.
[DS Alpha RE111F p5, RE111F-D1] tab holes 1.8 x 2.6, span 11.1 ± 0.1.
[JLCPCB capabilities 2026-12-08] plated slot length >= 2 x width; slot
  tolerance +0.13/-0.08; PTH annular ring recommended 0.25, absolute 0.18.

Usage: encoder_tabs.py PCB STOCK_FOOTPRINT_DIR OUT_DIR
"""
import csv
import os
import sys

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

mm = pcbnew.ToMM
ERR = pcbnew.FromMM(0.001)
LAYERS = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}

# RE111F-41 drawing, in the footprint frame (x: A-C-B row -> switch row; y: along the row, A at 0)
DS = {"abc_pitch": 2.5, "sw_x": 14.5, "sw_pitch": 5.0, "tab_x": 7.5, "tab_centres": 11.6,
      "tab_hole_along": 1.8, "tab_hole_across": 2.1, "tab_width": 2.0}
FIX = {"slot_along": 1.5, "slot_across": 3.0, "pad_along": 2.0, "pad_across": 3.6}


def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append(Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]))
    return unary_union(out)


def pad_rows(fp):
    rows = []
    for p in fp.Pads():
        q = p.GetFPRelativePosition()
        rows.append((p.GetNumber(), round(mm(q.x), 3), round(mm(q.y), 3),
                     round(mm(p.GetSize(pcbnew.F_Cu).x), 3), round(mm(p.GetSize(pcbnew.F_Cu).y), 3),
                     round(mm(p.GetDrillSize().x), 3), round(mm(p.GetDrillSize().y), 3)))
    return sorted(rows, key=lambda r: (r[1], r[2], r[0]))


def main(pcb, stock_dir, out):
    os.makedirs(out, exist_ok=True)
    b = pcbnew.LoadBoard(pcb)
    stock = pcbnew.FootprintLoad(stock_dir, "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm")
    st = pad_rows(stock)
    enc = [fp for fp in b.GetFootprints() if fp.GetReference() in ("ENCL1", "ENCR1")]

    # 1. footprint vs KiCad stock, pad for pad
    rows = [["ref", "pad", "x", "y", "pad_w", "pad_h", "drill_w", "drill_h", "stock_pad", "same_as_stock"]]
    for fp in enc:
        for r, s in zip(pad_rows(fp), st):
            same = r[1:] == s[1:] and r[0] == s[0]
            rows.append([fp.GetReference(), *r, s[0] + f" {s[3]}x{s[4]}", "yes" if same else "no"])
    with open(os.path.join(out, "encoder_footprint.csv"), "w", newline="") as f:
        csv.writer(f).writerows(rows)

    # 2. footprint vs RE111F-41 drawing (footprint frame)
    fp = enc[0]
    pr = pad_rows(fp)
    abc = [r for r in pr if r[0] in ("A", "C", "B")]
    sw = [r for r in pr if r[0] in ("S1", "S2")]
    mp = [r for r in pr if r[0] == "MP"]
    tab_c = abs(mp[1][2] - mp[0][2])
    slot_along, slot_across = mp[0][6], mp[0][5]   # drill y = along the tab line, x = across
    hole_lo, hole_hi = DS["tab_centres"] / 2 - DS["tab_hole_along"] / 2, DS["tab_centres"] / 2 + DS["tab_hole_along"] / 2
    slot_lo, slot_hi = tab_c / 2 - slot_along / 2, tab_c / 2 + slot_along / 2
    cmp = [["item", "board", "RE111F-41 drawing", "note"],
           ["A-C-B pitch", abc[1][2] - abc[0][2], DS["abc_pitch"], ""],
           ["A-C-B hole", abc[0][5], "1.0 +0.2/-0", ""],
           ["switch pins from A-C-B row", sw[0][1], DS["sw_x"], "7.5 + 7"],
           ["switch pin pitch", abs(sw[1][2] - sw[0][2]), DS["sw_pitch"], ""],
           ["tab line from A-C-B row", mp[0][1], DS["tab_x"], ""],
           ["tab centres apart", round(tab_c, 3), DS["tab_centres"], "13.4 - 1.8"],
           ["tab hole along the tab line", slot_along, DS["tab_hole_along"], ""],
           ["tab hole across", slot_across, DS["tab_hole_across"], f"tab {DS['tab_width']} wide (side view)"],
           ["tab hole L/W", round(slot_across / slot_along, 2), round(DS["tab_hole_across"] / DS["tab_hole_along"], 2),
            "JLCPCB >= 2"],
           ["hole span from encoder axis", f"{slot_lo:.2f}-{slot_hi:.2f}", f"{hole_lo:.2f}-{hole_hi:.2f}", ""]]
    with open(os.path.join(out, "encoder_vs_datasheet.csv"), "w", newline="") as f:
        csv.writer(f).writerows(cmp)

    # 3. enlarge-only fix: slot 1.5 x 3.0 in a 2.0 x 3.6 pad; clearance to every other copper item
    items = {s: [] for s in LAYERS}
    for t in b.GetTracks():
        for s, L in LAYERS.items():
            if t.IsOnLayer(L):
                ps = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(ps, L, 0, ERR, pcbnew.ERROR_INSIDE)
                kind = "via" if t.GetClass() == "PCB_VIA" else "track"
                items[s].append((kind, t.GetNetname(), polys(ps)))
    tabs = []
    for f2 in b.GetFootprints():
        for p in f2.Pads():
            is_tab = f2.GetReference() in ("ENCL1", "ENCR1") and p.GetNumber() == "MP"
            if is_tab:
                tabs.append((f2.GetReference(), p))
                continue
            for s, L in LAYERS.items():
                if p.IsOnLayer(L):
                    ps = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(ps, L, 0, ERR, pcbnew.ERROR_INSIDE)
                    items[s].append(("pad", f"{f2.GetReference()}.{p.GetNumber()} {p.GetNetname()}", polys(ps)))
    fix = [["ref", "tab_x", "tab_y", "net", "layer", "pad_now_clear", "pad_fix_clear", "pad_fix_nearest",
            "slot_fix_to_track", "slot_fix_nearest_track", "ring_fix_side", "ring_fix_end", "slot_fix_LW"]]
    for ref, p in tabs:
        c = p.GetPosition()
        cx, cy = mm(c.x), mm(c.y)
        # on the board (rotation 90) the tab line runs along board x, the long axis along board y
        ha, hc = FIX["pad_along"] / 2, FIX["pad_across"] / 2
        new_pad = box(cx - ha, cy - hc, cx + ha, cy + hc)
        old = p.GetSize(pcbnew.F_Cu)
        old_pad = box(cx - mm(old.y) / 2, cy - mm(old.x) / 2, cx + mm(old.y) / 2, cy + mm(old.x) / 2)
        r = FIX["slot_along"] / 2
        e = FIX["slot_across"] / 2 - r
        new_slot = unary_union([Point(cx, cy - e).buffer(r, 64), Point(cx, cy + e).buffer(r, 64),
                                box(cx - r, cy - e, cx + r, cy + e)])
        for s in LAYERS:
            dn = min((g.distance(new_pad), f"{k} {n}") for k, n, g in items[s])
            do = min(g.distance(old_pad) for k, n, g in items[s])
            dt = min((g.distance(new_slot), n) for k, n, g in items[s] if k in ("track", "via"))
            fix.append([ref, round(cx, 2), round(cy, 2), p.GetNetname() or "(no net)", s, round(do, 3),
                        round(dn[0], 3), dn[1], round(dt[0], 3), dt[1],
                        round((FIX["pad_along"] - FIX["slot_along"]) / 2, 2),
                        round((FIX["pad_across"] - FIX["slot_across"]) / 2, 2),
                        round(FIX["slot_across"] / FIX["slot_along"], 2)])
    with open(os.path.join(out, "encoder_tab_fix.csv"), "w", newline="") as f:
        csv.writer(f).writerows(fix)

    print("footprint = stock EC11E except:", [r[:2] for r in rows[1:] if r[-1] == "no"])
    for r in cmp[1:]:
        print("  ", " | ".join(str(x) for x in r))
    print(f"fix 1.5x3.0 slot / 2.0x3.6 pad: min pad clearance {min(r[6] for r in fix[1:]):.3f} mm, "
          f"min slot-to-track {min(r[8] for r in fix[1:]):.3f} mm, ring {fix[1][10]} side / {fix[1][11]} end")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
