#!/usr/bin/env python3
"""Rev5 Pass 6 mechanical rules, shared by method A (pcbnew) and method B (Gerbers).

Each method builds the same model and calls evaluate(model):
  outline   shapely Polygon of the board
  pads      list of dict(ref, num, x, y, smd, cu={'F': geom, 'B': geom}, hole=None|dict(geom, w, plated))
            one entry per pad instance (a footprint may repeat a number); NPTH holes are pads
            with no copper and hole.plated False
  copper    {'F': [(net, geom)], 'B': [...]}: every copper object (pads, tracks, vias, pours)
  paste     {'F': [geom], 'B': [geom]}; mask {'F': [geom], 'B': [geom]} (openings)
  silk      {'F': [(owner, geom)], 'B': [...]}; owner = refdes or '' for board artwork
  courtyard {ref: (side, geom)} or None (the Gerbers carry no courtyards)
  side      {ref: 'F'|'B'} where known (A: footprint side; B: side of the SMD copper or, for
            through-hole parts, of the silk that names them), may be partial
Drawing values below are from the archived maker documents (rev5/datasheets/); each
constant names its page. Nothing here reads a design file.
"""
import collections
import csv
import json
import math
import os
import re

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

# ---------------------------------------------------------------- references
JLC = dict(silk_line=0.15, silk_text=1.0, pad_to_silk=0.15, edge_cu=0.20, slot_w=0.5, slot_ratio=2.0)
# JLCPCB capabilities page, archived as rev5/datasheets/JLCPCB_capabilities_2026-12-08.txt: legend line >= 0.15,
# text height >= 1.0, pad to silkscreen 0.15, copper to routed edge >= 0.2, plated slot width >= 0.5 (2-layer),
# slot length >= 2 x width
NHD = dict(w=82.0, h=47.5, pin_from_edge=2.50, pitch=2.54, pins=20, hole_dx=77.0, hole_dy=43.0, hole_d=2.50,
           fpc_tail=2.0)  # Newhaven NHD-2.7-12864WDW3 p3 (mechanical drawing)
WURTH = dict(pad_w=2.8, pad_h=1.0, col_x=2.2, pitch=1.5, term_in=1.65, term_out=2.70, term_w=0.9)
# Würth 150505M173300 p1: land pattern 2.8 x 1.0 pads, 1.6 apart (x = ±2.2), rows 1.5 apart (4.0 overall);
# body terminals 0.9 ±0.2 wide, inner tips 3.3 ±0.2 apart, 5.4 ±0.1 overall; polarity mark at pin 1 (cathode)
CUI = dict(slot_trs=(0.8, 1.5), slot_sw=(0.8, 1.5), hole=1.2, t_trs=0.20, t_sw=0.40, edge_from_s=3.5, bushing=3.3)
# Same Sky (CUI) SJ1-352XN p2: recommended PCB layout 5 x 1.5 x 0.8 slots, 5 x Ø1.2 holes; connector edge
# 3.5 ahead of the sleeve (pin 1) slot row; bushing 3.30 ahead of the body; terminals 1-3 t=0.20, 10-11 t=0.40
CUI_TERM = {"S": ("1 sleeve", 0.20), "T": ("2 tip", 0.20), "R": ("3 ring", 0.20),
            "TN": ("10 tip switch", 0.40), "RN": ("11 ring switch", 0.40)}  # SJ1-352XN p2 table, SJ1-3525N column
SOFNG = dict(front_from_peg16=5.0, front_from_peg20=9.5)  # SOFNG DC-050-T20 p1 P.C.B LAYOUT (as Pass 4)
SHOUHAN = dict(front_from_front_slot=2.60)  # Shouhan TYPE-C16PIN p1 side view: 4.20 between tabs, 2.60 to the face
ALPS = dict(stem_from_pins=5.85, tol=0.25)  # Alps SKHH catalogue, Drawing No.15 (SKHHLUA010): stem 5.85±0.25 ahead of pins
ONSEMI_U1 = dict(body_w=6.60, body_l=8.89)  # onsemi H11L1M p10: body 6.10-6.60 x 8.13-8.89 (max used)
M2 = dict(drill=2.2, iso7380=1.75, iso14580=1.90, generic=2.20, courtyard=2.45)
# KiCad 9.0.9 stock MountingHole_2.2mm_M2{,_ISO7380,_ISO14580}: head circles r 2.20 / 1.75 / 1.90,
# courtyard r 2.45 (generic)
TI_EP = {"U3": dict(cover=1.00, src="SLOS314B p27 (DGN0008G): exposed pad 9, 100 % printed solder coverage"),
         "U6": dict(cover=0.87, src="SLVSAT8E p36 (DSG0008A): exposed pad 9, 87 % printed solder coverage")}
EP_PAD = {"U3": "9", "U4": "15", "U6": "9"}
TOP_EDGE_PARTS = ("J1", "P2", "SW1", "TAC_SHIFT_L1", "TAC_SHIFT_R1", "J3", "J4", "J5", "J6")


def nat(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(s))]


def f2(v):
    return f"{v:.2f}"


class Model:
    def __init__(self, m):
        self.m = m
        self.outline = m["outline"]
        self.edge = self.outline.exterior
        self.pads = m["pads"]
        self.by_ref = {}
        for p in self.pads:
            self.by_ref.setdefault(p["ref"], []).append(p)

    def ref_pads(self, ref, num=None, cu=True):
        return [p for p in self.by_ref.get(ref, []) if (num is None or p["num"] == num) and (p["cu"] or not cu)]

    def centroid(self, ref):
        ps = self.ref_pads(ref)
        seen = {(round(p["x"], 3), round(p["y"], 3)) for p in ps}
        if not seen:
            return None
        return (sum(x for x, _ in seen) / len(seen), sum(y for _, y in seen) / len(seen))

    def side_of(self, ref):
        s = self.m.get("side", {}).get(ref)
        if s:
            return s
        ps = self.ref_pads(ref)
        if ps and all(p["smd"] for p in ps):
            return "F" if any("F" in p["cu"] for p in ps) else "B"
        return None


def pad_geom(p):
    g = [v for v in p["cu"].values() if v is not None]
    return unary_union(g) if g else (p["hole"]["geom"] if p["hole"] else Point(p["x"], p["y"]))


def outline_only(m):
    """Outline shape and SW1's anchor pads against it (also used on the rev-1 board)."""
    M = Model(m)
    o = M.outline
    x0, y0, x1, y1 = o.bounds
    coords = list(o.exterior.coords)[:-1]
    n = len(coords)
    orient = 1 if o.exterior.is_ccw else -1
    concave = 0
    for i in range(n):
        ax, ay = coords[i - 1]
        bx, by = coords[i]
        cx, cy = coords[(i + 1) % n]
        if ((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) * orient < -1e-6:
            concave += 1
    top = [c for c in coords if abs(c[1] - y0) < 0.02]
    r_corner = x1 - max(c[0] for c in top) if top else float("nan")
    res = dict(outline=dict(w=round(x1 - x0, 3), h=round(y1 - y0, 3), area=round(o.area, 1), vertices=n, concave=concave,
                            corner_r=round(r_corner, 2), x0=round(x0, 3), y0=round(y0, 3)))
    sw = [p for p in M.ref_pads("SW1") if p["num"] == ""]
    if sw:
        res["sw1_edge"] = round(min(M.edge.distance(pad_geom(p)) for p in sw), 4)
        res["sw1_at"] = ", ".join(f"({p['x']:.2f},{p['y']:.2f})" for p in sw)
    return res


def evaluate(m):
    M = Model(m)
    rows, tables, metrics = [], {}, {}

    def row(key, group, item, measured, verdict, rule, extra=""):
        rows.append(dict(key=key, group=group, item=item, measured=measured, verdict=verdict, rule=rule, extra=extra))

    # ---------------------------------------------------------------- outline
    om = outline_only(m)
    metrics["outline"] = om["outline"]
    x0, y0 = om["outline"]["x0"], om["outline"]["y0"]
    o = M.outline
    row("outline.size", "outline", "Board outline bounding box",
        f"{om['outline']['w']:.2f} x {om['outline']['h']:.2f} mm, area {o.area:.1f} mm2",
        "info", "rev-1 F-035: 165.1 x 101.6", f"top edge y = {y0:.3f}; corner radius {om['outline']['corner_r']:.2f} mm")
    row("outline.notch", "outline", "Concave vertices (a notch needs at least two)", str(om["outline"]["concave"]),
        "PASS (no notch)" if om["outline"]["concave"] == 0 else "notch present", "rev-1 F-010 said SW1 sits in an Edge.Cuts notch")
    if "sw1_edge" in om:
        metrics["sw1_edge"] = om["sw1_edge"]
        row("sw1.edge", "outline", "SW1 anchor pads to the board edge", f"{om['sw1_edge']:.4f} mm",
            "PASS" if om["sw1_edge"] >= JLC["edge_cu"] else "VIOLATION", "JLCPCB copper to routed edge >= 0.20 mm",
            "anchor centres " + om["sw1_at"])

    # ------------------------------------------------------------------ holes
    npth = [p for p in M.pads if p["hole"] and not p["hole"]["plated"]]
    by_d = {}
    for p in npth:
        k = f"{p['hole']['w']:.2f}" + ("" if abs(p["hole"]["w"] - p["hole"]["h"]) < 1e-3 else f"x{p['hole']['h']:.2f}")
        by_d.setdefault(k, []).append(p["ref"] or "?")
    tables["npth"] = [dict(size=k, count=len(v), refs=" ".join(sorted(set(v), key=nat))) for k, v in sorted(by_d.items())]
    row("holes.npth", "holes", "Non-plated holes", f"{len(npth)}: " + "; ".join(f"Ø{k} x{len(v)}" for k, v in sorted(by_d.items())),
        "info", "rev-1 F-032: 28 NPTH, all component pegs")

    # ---------------------------------------------------------------- M2 hole
    m2 = [p for p in npth if abs(p["hole"]["w"] - M2["drill"]) < 0.05 and abs(p["hole"]["h"] - M2["drill"]) < 0.05]
    tables["m2_copper"] = []
    if len(m2) == 1:
        h = m2[0]
        c = Point(h["x"], h["y"])
        r = h["hole"]["w"] / 2
        metrics["m2"] = dict(x=round(h["x"], 3), y=round(h["y"], 3), d=round(2 * r, 3))
        for L in ("F", "B"):
            best = None
            nets_in = {}
            for net, g in m["copper"][L]:
                dd = g.distance(c)
                if best is None or dd < best[0]:
                    best = (dd, net)
                for name, rad in (("iso7380", M2["iso7380"]), ("iso14580", M2["iso14580"]),
                                  ("generic", M2["generic"]), ("courtyard", M2["courtyard"])):
                    if dd < rad:
                        nets_in.setdefault(name, set()).add(net or "(no net)")
            metrics["m2"][f"cu_{L}"] = round(best[0] - r, 4)
            metrics["m2"][f"net_{L}"] = best[1]
            for name in ("iso7380", "iso14580", "generic", "courtyard"):
                tables["m2_copper"].append(dict(layer=L, radius=name, r_mm=M2[name],
                                                nets=" ".join(sorted(nets_in.get(name, []), key=nat)) or "none"))
            row(f"m2.cu_{L}", "holes", f"M2 hole: copper on {L}.Cu, hole edge to nearest copper",
                f"{best[0] - r:.3f} mm ({best[1] or 'no net'}; {best[0]:.3f} from centre)",
                "info", "KiCad stock M2 heads: ISO 7380 r 1.75, ISO 14580 r 1.90, generic r 2.20, courtyard r 2.45",
                "nets under a head of r 1.90: " + (" ".join(sorted(nets_in.get("iso14580", []), key=nat)) or "none"))
        others = []
        for q in M.pads:
            if q is h or not q["ref"] or q["ref"] == h["ref"]:
                continue
            others.append((pad_geom(q).distance(c), q["ref"], q["num"]))
        others.sort()
        dmin, rref, rnum = others[0]
        metrics["m2"]["pad"] = round(dmin, 3)
        metrics["m2"]["pad_ref"] = f"{rref}.{rnum}"
        metrics["m2"]["edge"] = round(M.edge.distance(c) - r, 3)
        row("m2.parts", "holes", "M2 hole centre to the nearest pad of another part", f"{dmin:.3f} mm ({rref}.{rnum})",
            "PASS" if dmin >= M2["courtyard"] else "JUDGMENT", "outside the generic M2 courtyard r 2.45",
            f"hole edge to board edge {M.edge.distance(c) - r:.2f} mm")
        if m.get("courtyard"):
            hits = sorted((ref for ref, (s, g) in m["courtyard"].items() if ref != h["ref"] and g.distance(c) < M2["courtyard"]),
                          key=nat)
            dcy = min((g.distance(c), ref) for ref, (s, g) in m["courtyard"].items() if ref != h["ref"])
            metrics["m2"]["courtyard"] = round(dcy[0], 3)
            row("m2.courtyards", "holes", "Other parts' courtyards within r 2.45 of the M2 hole",
                " ".join(hits) or "none", "PASS" if not hits else "JUDGMENT", "generic M2 courtyard r 2.45",
                f"nearest courtyard {dcy[1]} at {dcy[0]:.3f} mm from the centre")
    else:
        row("m2.found", "holes", "M2 hole (Ø2.2 NPTH)", str(len(m2)), "n/a", "exactly one expected (R5-008)")

    # ------------------------------------------------------ panel-edge parts
    ey = y0
    tables["edge_parts"] = []

    def edge_row(ref, front, how, ref_note):
        beyond = ey - front
        tables["edge_parts"].append(dict(ref=ref, front_y=round(front, 3), beyond_edge=round(beyond, 3), basis=how))
        metrics.setdefault("edge", {})[ref] = round(beyond, 3)
        row(f"edge.{ref}", "panel", f"{ref}: {how} relative to the top edge",
            f"{beyond:+.2f} mm ({'beyond' if beyond > 0 else 'behind'} the edge)", "info", ref_note)

    for ref in ("J3", "J4", "J5", "J6"):
        s = M.ref_pads(ref, "S")
        if s:
            body = s[0]["y"] - CUI["edge_from_s"]
            edge_row(ref, body, "CUI body front (connector edge)", "SJ1-352XN p2: connector edge 3.5 ahead of the sleeve slot")
            tables["edge_parts"][-1]["bushing_beyond_edge"] = round(ey - (body - CUI["bushing"]), 3)
    j1 = sorted((p for p in M.ref_pads("J1", cu=False) if p["hole"] and not p["hole"]["plated"]),
                key=lambda p: -p["hole"]["w"] * p["hole"]["h"])
    if len(j1) == 2:
        big, small = j1  # Ø2.0 hole, then the 2.0 x 1.5 slot for the Ø1.6 drawing peg
        f1, f2_ = big["y"] - SOFNG["front_from_peg20"], small["y"] - SOFNG["front_from_peg16"]
        edge_row("J1", (f1 + f2_) / 2, "SOFNG body front", f"DC-050-T20 p1: front 9.5 ahead of the Ø2.0 peg, 5.0 ahead of the "
                 f"Ø1.6 peg (the two give {f1:.2f} / {f2_:.2f})")
    p2 = sorted((p for p in M.ref_pads("P2", "S1") if p["hole"]), key=lambda p: p["y"])
    if p2:
        fs = p2[0]["y"]
        edge_row("P2", fs - SHOUHAN["front_from_front_slot"], "Shouhan shell front", "TYPE-C16PIN p1: face 2.60 ahead of the front tabs")
    for ref in ("TAC_SHIFT_L1", "TAC_SHIFT_R1"):
        pins = [p for p in M.ref_pads(ref) if p["num"] in ("1", "2")]
        if pins:
            py = sum(p["y"] for p in pins) / len(pins)
            edge_row(ref, py - ALPS["stem_from_pins"], "Alps stem front", "SKHH Drawing No.15: stem 5.85 ±0.25 ahead of the pins")
    sws = [g for owner, g in m["silk"]["B"] if owner == "SW1"] + [g for owner, g in m["silk"]["F"] if owner == "SW1"]
    if sws:
        edge_row("SW1", min(g.bounds[1] for g in sws), "silk actuator outline (no maker drawing)",
                 "footprint silk only: the E-Switch drawing host does not resolve")

    # jack slots vs the CUI terminals and JLCPCB's slot rules
    tables["jack_slots"] = []
    for ref in ("J3", "J4", "J5", "J6"):
        for p in sorted(M.ref_pads(ref), key=lambda q: nat(q["num"])):
            if p["num"] not in CUI_TERM or not p["hole"]:
                continue
            term, t = CUI_TERM[p["num"]]
            w, ln = p["hole"]["w"], p["hole"]["h"]
            tables["jack_slots"].append(dict(ref=ref, pad=p["num"], cui_terminal=term, terminal_t=t, slot_w=round(w, 3),
                                             slot_l=round(ln, 3), w_minus_t=round(w - t, 3), l_over_w=round(ln / w, 3),
                                             jlc_width_ok=w >= JLC["slot_w"] - 1e-6, jlc_ratio_ok=ln / w >= JLC["slot_ratio"] - 1e-6,
                                             cui_slot=f"{CUI['slot_trs'][0]} x {CUI['slot_trs'][1]}"))
    js = tables["jack_slots"]
    if js:
        groups = {}
        for r in js:
            groups.setdefault((r["pad"] in ("T", "R", "S"), r["slot_w"], r["slot_l"], r["terminal_t"]), []).append(r)
        parts = []
        for (trs, w, ln, t), rs in sorted(groups.items(), reverse=True):
            parts.append(f"{'T/R/S' if trs else 'TN/RN'} {len(rs)} x {w:.2f} x {ln:.2f} (terminal t {t:.2f}, gap {w - t:.2f}; "
                         f"width {'ok' if rs[0]['jlc_width_ok'] else 'below 0.5'}; L/W {ln / w:.2f})")
        nw = sum(not r["jlc_width_ok"] for r in js)
        nr = sum(not r["jlc_ratio_ok"] for r in js)
        metrics["jack_slots"] = dict(n=len(js), below_width=nw, below_ratio=nr,
                                     sizes=sorted({f"{r['pad']}:{r['slot_w']:.2f}x{r['slot_l']:.2f}" for r in js}))
        row("jack.slots", "land", "J3-J6 plated slots vs CUI terminals and JLCPCB slot rules", "; ".join(parts),
            "VIOLATION" if nw or nr else "PASS",
            "CUI SJ1-352XN p2 (5 x 0.8 x 1.5 slots; t 0.20 / 0.40); JLCPCB plated slot >= 0.5 wide, L >= 2 W",
            f"{nw} below the width minimum, {nr} below L/W 2 (R5-013, R5-014)")

    # jack pitch along the edge
    xs = sorted((M.centroid(r)[0], r) for r in ("J5", "J4", "J3", "J6") if M.centroid(r))
    tables["jack_x"] = [dict(ref=r, x=round(x, 3)) for x, r in xs]

    # ---------------------------------------------------------- part centres
    tables["centres"] = []
    for ref in sorted(M.by_ref, key=nat):
        c = M.centroid(ref)
        if ref and c:
            tables["centres"].append(dict(ref=ref, side=M.side_of(ref) or "", x=round(c[0], 4), y=round(c[1], 4)))

    # ------------------------------------------------------------- J8 module
    hdr = sorted(M.ref_pads("J8"), key=lambda p: int(p["num"]) if p["num"].isdigit() else 0)
    if len(hdr) == NHD["pins"]:
        p1, p20 = hdr[0], hdr[-1]
        ux, uy = (p20["x"] - p1["x"]), (p20["y"] - p1["y"])
        span = math.hypot(ux, uy)
        ux, uy = ux / span, uy / span
        cx, cy = (p1["x"] + p20["x"]) / 2, (p1["y"] + p20["y"]) / 2
        best = None
        for sgn in (1, -1):  # the module hangs to one side of the header row
            nx, ny = -uy * sgn, ux * sgn
            def P(a, b):  # noqa: E306  a along the row from centre, b away from the row
                return (cx + ux * a + nx * b, cy + uy * a + ny * b)
            a0, a1 = -NHD["w"] / 2, NHD["w"] / 2
            b0, b1 = -NHD["pin_from_edge"], NHD["h"] - NHD["pin_from_edge"]
            rect = Polygon([P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)])
            inside = rect.intersection(o).area / rect.area
            # front view of the module: pin 1 sits at the right-hand end when the module hangs below the row
            if best is None or inside > best[0]:
                best = (inside, rect, sgn, P)
        inside, rect, sgn, P = best
        metrics["j8"] = dict(span=round(span, 3), inside=round(inside, 4), edge_margin=round(o.exterior.distance(rect) if inside > 0.9999 else -1, 3),
                             rect=[round(v, 3) for v in rect.bounds])
        row("j8.pitch", "display", "J8 header: pin 1 to pin 20", f"{span:.3f} mm", "PASS" if abs(span - 48.26) < 0.01 else "VIOLATION",
            "NHD p3: P2.54 x 19 = 48.26")
        row("j8.outline", "display", "NHD module outline (82 x 47.5, header centred, row 2.5 from the edge) inside the board",
            f"{inside * 100:.2f} % inside; module x {rect.bounds[0]:.2f}-{rect.bounds[2]:.2f}, y {rect.bounds[1]:.2f}-{rect.bounds[3]:.2f}",
            "PASS" if inside > 0.9999 else "VIOLATION", "NHD p3 mechanical drawing",
            f"module edge to board edge {o.exterior.distance(rect):.2f} mm; FPC tail 2.0 below the far edge")
        tail = rect.buffer(0)  # module only; the 2 mm FPC tail is listed separately
        jp = {id(p) for p in hdr}
        fpads = sorted({q["ref"] for q in M.pads if id(q) not in jp and q["ref"] != "J8" and "F" in q["cu"]
                        and q["smd"] and M.side_of(q["ref"]) == "F" and pad_geom(q).intersects(tail)}, key=nat)
        tht = sorted({q["ref"] for q in M.pads if id(q) not in jp and q["ref"] not in ("J8", "") and q["hole"]
                      and q["hole"]["plated"] and q["hole"]["w"] >= 0.5 and Point(q["x"], q["y"]).within(tail)}, key=nat)
        npth_in = sorted({q["ref"] or "?" for q in M.pads if q["hole"] and not q["hole"]["plated"]
                          and Point(q["x"], q["y"]).within(tail)}, key=nat)
        metrics["j8"]["f_smd_under"] = fpads
        metrics["j8"]["tht_under"] = tht
        row("j8.f_smd", "display", "Top-side SMD pads under the module", " ".join(fpads) or "none",
            "PASS" if not fpads else "JUDGMENT", "nothing taller than the header gap may sit under the module")
        row("j8.tht", "display", "Through-hole parts whose leads come up under the module", " ".join(tht) or "none",
            "info", "lead ends must be trimmed below the module's rear (header height)",
            ("NPTH under the module: " + " ".join(npth_in)) if npth_in else "")
        holes = []
        for a in (-NHD["hole_dx"] / 2, NHD["hole_dx"] / 2):
            for b in (-NHD["pin_from_edge"] + (NHD["h"] - NHD["hole_dy"]) / 2,
                      -NHD["pin_from_edge"] + (NHD["h"] + NHD["hole_dy"]) / 2):
                hx, hy = P(a, b)
                near = [q for q in M.pads if q["hole"] and math.hypot(q["x"] - hx, q["y"] - hy) < 1.5]
                holes.append((round(hx, 2), round(hy, 2), len(near)))
        metrics["j8"]["module_holes"] = holes
        row("j8.holes", "display", "Board holes at the module's 4 x Ø2.5 mounting holes (77 x 43)",
            f"{sum(1 for h in holes if h[2])} of 4", "JUDGMENT" if not any(h[2] for h in holes) else "info",
            "NHD p3: 4 x Ø2.50 on 77 x 43", "module positions " + " ".join(f"({x},{y})" for x, y, _ in holes))
        if m.get("courtyard"):
            hit = sorted((ref for ref, (s, g) in m["courtyard"].items() if s == "F" and ref != "J8" and g.intersects(rect)), key=nat)
            near = sorted(((g.distance(rect), ref) for ref, (s, g) in m["courtyard"].items() if s == "F" and ref != "J8"))[:3]
            metrics["j8"]["f_courtyards"] = hit
            row("j8.courtyards", "display", "Top-side courtyards overlapping the module outline", " ".join(hit) or "none",
                "PASS" if not hit else "JUDGMENT", "KiCad courtyards (A only)",
                "nearest: " + ", ".join(f"{r} {d:.2f} mm" for d, r in near))
        else:
            near = sorted(((pad_geom(q).distance(rect), q["ref"]) for q in M.pads
                           if q["ref"] not in ("J8", "") and M.side_of(q["ref"]) == "F" and not pad_geom(q).intersects(rect)))
            seen, lst = set(), []
            for d, r in near:
                if r not in seen:
                    seen.add(r)
                    lst.append(f"{r} {d:.2f} mm")
                if len(lst) == 3:
                    break
            row("j8.near", "display", "Nearest top-side part pads outside the module", ", ".join(lst), "info", "pads (B has no courtyards)")

    # --------------------------------------------------------- LED land pattern
    tables["led"] = []
    for ref in ("LED1", "LED2"):
        ps = sorted(M.ref_pads(ref), key=lambda p: nat(p["num"]))
        if len(ps) != 6:
            continue
        cxl = sum(p["x"] for p in ps) / 6
        cyl = sum(p["y"] for p in ps) / 6
        loc = {p["num"]: (p["x"] - cxl, p["y"] - cyl, pad_geom(p)) for p in ps}
        ys = sorted({round(v[1], 3) for v in loc.values()})
        pitch = (ys[-1] - ys[0]) / 2
        colx = sum(abs(v[0]) for v in loc.values()) / 6
        b = loc["1"][2].bounds
        pw, ph = b[2] - b[0], b[3] - b[1]
        cover = []
        for num, (lx, ly, g) in loc.items():
            row_i = round(ly / pitch) if pitch else 0
            sx = 1 if lx > 0 else -1
            ty = cyl + row_i * WURTH["pitch"]
            term = box(cxl + sx * WURTH["term_in"], ty - WURTH["term_w"] / 2, cxl + sx * WURTH["term_out"], ty + WURTH["term_w"] / 2)
            cover.append(g.intersection(term).area / term.area)
        # pin-1 mark: the filled silk piece of this part nearest a pad
        su = unary_union([g for owner, g in m["silk"]["F"] if owner == ref and g.area > 0])
        marks = []
        for g in getattr(su, "geoms", [su]):
            if g.is_empty:
                continue
            rr = g.minimum_rotated_rectangle
            e = sorted(math.dist(a, b) for a, b in zip(rr.exterior.coords, list(rr.exterior.coords)[1:]))
            if e[0] > 0 and e[-1] / e[0] < 3 and g.area < 1.0:
                marks.append(g)
        mark_pad = ""
        if marks:
            mk = min(marks, key=lambda g: g.area)
            mark_pad = min(loc, key=lambda k: loc[k][2].distance(mk))
        tables["led"].append(dict(ref=ref, pitch=round(pitch, 3), col_x=round(colx, 3), pad=f"{pw:.2f} x {ph:.2f}",
                                  terminal_on_pad_min=round(min(cover), 3), terminal_on_pad_max=round(max(cover), 3),
                                  pin1_mark_pad=mark_pad))
        metrics[f"led_{ref}"] = dict(pitch=round(pitch, 3), col_x=round(colx, 3), pw=round(pw, 3), ph=round(ph, 3),
                                     cover_min=round(min(cover), 3), mark=mark_pad)
        row(f"led.{ref}.pattern", "land", f"{ref} land pattern vs Würth p1 (2.8 x 1.0 pads, x ±2.2, rows 1.5 apart)",
            f"pads {pw:.2f} x {ph:.2f}, x ±{colx:.2f}, rows {pitch:.2f} apart", "JUDGMENT" if abs(pitch - WURTH["pitch"]) > 0.05 else "PASS",
            "Würth 150505M173300 p1 recommended land pattern",
            f"terminal area on its pad: min {min(cover) * 100:.0f} %, max {max(cover) * 100:.0f} %")
        row(f"led.{ref}.pin1", "land", f"{ref} silk polarity mark is next to pad", mark_pad or "no mark found",
            "PASS" if mark_pad == "1" else "JUDGMENT", "Würth p1: polarity mark (cathode) at pin 1")

    # -------------------------------------------------------------- U1 body
    u1 = M.ref_pads("U1")
    if u1:
        cx = sum(p["x"] for p in u1) / len(u1)
        cy = sum(p["y"] for p in u1) / len(u1)
        xs_ = sorted({round(p["x"], 1) for p in u1})
        along_y = len(xs_) == 2  # two columns of pins: the rows run along y
        w, l_ = ONSEMI_U1["body_w"], ONSEMI_U1["body_l"]
        body = box(cx - w / 2, cy - l_ / 2, cx + w / 2, cy + l_ / 2) if along_y else box(cx - l_ / 2, cy - w / 2, cx + l_ / 2, cy + w / 2)
        foreign = []
        for q in M.pads:
            if q["ref"] in ("U1", ""):
                continue
            if "B" in q["cu"] or (q["hole"] is not None):
                foreign.append((pad_geom(q).distance(body), q["ref"], q["num"]))
        foreign.sort()
        under = sorted({r for d, r, _ in foreign if d <= 0}, key=nat)
        lmin = 8.13
        body_min = box(cx - w / 2, cy - lmin / 2, cx + w / 2, cy + lmin / 2) if along_y else box(cx - lmin / 2, cy - w / 2, cx + lmin / 2, cy + w / 2)
        dmin_ = min(pad_geom(q).distance(body_min) for q in M.pads if q["ref"] not in ("U1", "") and ("B" in q["cu"] or q["hole"] is not None))
        ov = max((pad_geom(q).intersection(body).area for q in M.pads if q["ref"] not in ("U1", "") and ("B" in q["cu"])), default=0)
        metrics["u1_body"] = dict(nearest=round(foreign[0][0], 3), nearest_pad=f"{foreign[0][1]}.{foreign[0][2]}", under=under,
                                  pad_overlap_mm2=round(ov, 4), nearest_at_min_length=round(dmin_, 3))
        row("u1.body_pads", "courtyard", "U1 real body (onsemi max 6.60 x 8.89) to the nearest pad of another part",
            f"{foreign[0][0]:.3f} mm ({foreign[0][1]}.{foreign[0][2]})", "PASS" if foreign[0][0] > 0 else "JUDGMENT",
            "onsemi H11L1M p10 body; KiCad's F.Fab body is 3.87 x 6.30",
            "pads under the body: " + (" ".join(under) or "none") + f" (overlap {ov:.3f} mm2); at the 8.13 mm minimum length: {dmin_:.3f} mm")
        if m.get("courtyard"):
            hit = sorted(((g.intersection(body).area, ref) for ref, (s, g) in m["courtyard"].items()
                          if s == "B" and ref != "U1" and g.intersects(body)), reverse=True)
            metrics["u1_body"]["courtyards"] = [f"{r}:{a:.2f}" for a, r in hit]
            row("u1.body_courtyards", "courtyard", "Other bottom-side courtyards overlapping U1's real body",
                ", ".join(f"{r} ({a:.2f} mm2)" for a, r in hit) or "none", "PASS" if not hit else "JUDGMENT",
                "a courtyard overlap means the bodies may collide or crowd rework")

    # ------------------------------------------------------- courtyard overlaps
    if m.get("courtyard"):
        cy_ = m["courtyard"]
        refs = sorted(cy_, key=nat)
        pairs = []
        for i, a in enumerate(refs):
            for b_ in refs[i + 1:]:
                if cy_[a][0] != cy_[b_][0]:
                    continue
                ar = cy_[a][1].intersection(cy_[b_][1]).area
                if ar > 1e-4:
                    pairs.append((a, b_, ar))
        tables["courtyard_overlaps"] = [dict(a=a, b=b_, area=round(ar, 4)) for a, b_, ar in pairs]
        metrics["courtyard_overlaps"] = len(pairs)
        row("courtyard.overlaps", "courtyard", "Same-side courtyard overlaps (footprint courtyards as drawn)",
            str(len(pairs)) + (": " + ", ".join(f"{a}/{b_} {ar:.3f}" for a, b_, ar in pairs[:8]) if pairs else ""),
            "PASS" if not pairs else "JUDGMENT", "KiCad DRC courtyards_overlap (baseline: 0)")
        missing = sorted((r for r in m.get("all_refs", []) if r not in cy_), key=nat)
        metrics["courtyard_missing"] = missing
        row("courtyard.missing", "courtyard", "Footprints with no courtyard", " ".join(missing) or "none",
            "info" if missing else "PASS", "KiCad library convention: every footprint has one")

    # -------------------------------------------------------- paste and mask
    def assign(geoms, side):
        """paste/mask geometry -> the pad instance it overlaps most (same side copper)."""
        out = {}
        cands = ([p for p in M.pads if side in p["cu"] and p["smd"]], [p for p in M.pads if side in p["cu"] and not p["smd"]])
        for g in geoms:
            best = None
            for cand in cands:
                for p in cand:
                    pg = p["cu"][side]
                    if not pg.intersects(g):
                        continue
                    a = pg.intersection(g).area
                    if best is None or a > best[0]:
                        best = (a, p)
                if best:
                    break
            key = id(best[1]) if best else None
            out.setdefault(key, []).append(g)
        return out

    paste_rows = []
    for side in ("F", "B"):
        asg = assign(m["paste"][side], side)
        stacked = {}
        for p in M.pads:
            if side in p["cu"] and p["smd"]:
                k = (p["ref"], round(p["x"], 3), round(p["y"], 3), round(p["cu"][side].area, 4))
                stacked.setdefault(k, []).append(p)
        metrics[f"paste_{side}_apertures"] = len(m["paste"][side])
        metrics[f"paste_{side}_orphans"] = len(asg.get(None, []))
        for k, grp in stacked.items():
            p = grp[0]
            gs = [g for q in grp for g in asg.get(id(q), [])]
            pa = unary_union(gs).area if gs else 0.0
            ca = p["cu"][side].area
            paste_rows.append(dict(ref=p["ref"], num="/".join(sorted((q["num"] for q in grp), key=nat)), side=side,
                                   cu_mm2=round(ca, 4), paste_mm2=round(pa, 4), ratio=round(pa / ca, 3) if ca else 0,
                                   apertures=len(gs)))
        tht_paste = [p for p in M.pads if side in p["cu"] and not p["smd"] and asg.get(id(p))]
        metrics[f"paste_{side}_on_tht"] = sorted({f"{p['ref']}.{p['num']}" for p in tht_paste}, key=nat)
    tables["paste"] = sorted(paste_rows, key=lambda r: (nat(r["ref"]), nat(r["num"]), r["side"]))
    nopaste = sorted({f"{r['ref']}.{r['num']}" for r in paste_rows if r["paste_mm2"] == 0}, key=nat)
    metrics["smd_without_paste"] = nopaste
    row("paste.smd_without", "paste", "SMD pads with no paste", " ".join(nopaste) or "none", "info",
        "exposed pads take paste from separate windows")
    row("paste.orphans", "paste", "Paste apertures over no copper pad",
        f"F {metrics['paste_F_orphans']}, B {metrics['paste_B_orphans']} (of {metrics['paste_F_apertures']} / {metrics['paste_B_apertures']})",
        "PASS" if metrics["paste_F_orphans"] + metrics["paste_B_orphans"] == 0 else "JUDGMENT", "")
    row("paste.on_tht", "paste", "Through-hole pads with paste",
        " ".join(metrics["paste_F_on_tht"] + metrics["paste_B_on_tht"]) or "none",
        "info", "paste on a plated hole runs into it")
    for ref, num in EP_PAD.items():
        r_ = [r for r in paste_rows if r["ref"] == ref and num in r["num"].split("/") and r["side"] == "B" and r["cu_mm2"] > 1.0]
        if not r_:
            continue
        r_ = r_[0]
        cov = r_["ratio"]
        metrics[f"ep_{ref}"] = dict(cu=r_["cu_mm2"], paste=r_["paste_mm2"], ratio=cov, windows=r_["apertures"])
        ti = TI_EP.get(ref)
        row(f"paste.ep_{ref}", "paste", f"{ref} exposed pad {num}: paste coverage",
            f"{cov * 100:.1f} % ({r_['paste_mm2']:.3f} of {r_['cu_mm2']:.3f} mm2, {r_['apertures']} windows)",
            ("JUDGMENT" if cov < ti["cover"] - 0.05 else "PASS") if ti else "info",
            ti["src"] if ti else "no maker stencil archived (Maxim MAX9814 rev3 has none)")
    # U6 thermal holes under paste
    u6h = [p for p in M.ref_pads("U6", "9", cu=False) if p["hole"]]
    if u6h:
        pB = unary_union(m["paste"]["B"])
        under = sum(p["hole"]["geom"].intersection(pB).area for p in u6h)
        tot = sum(p["hole"]["geom"].area for p in u6h)
        mF = unary_union(m["mask"]["F"]) if m["mask"]["F"] else None
        mB = unary_union(m["mask"]["B"])
        tentF = all(mF is None or not p["hole"]["geom"].intersects(mF) for p in u6h)
        openB = all(p["hole"]["geom"].within(mB) for p in u6h)
        metrics["u6_holes"] = dict(n=len(u6h), d=round(u6h[0]["hole"]["w"], 3), under_paste=round(under / tot, 3),
                                   tented_F=tentF, open_B=openB)
        row("paste.u6_holes", "paste", "U6 thermal holes: share of hole area under B paste; F side tented; B side open",
            f"{len(u6h)} x Ø{u6h[0]['hole']['w']:.2f}: {under / tot * 100:.0f} % under paste; F tented: {tentF}; B open: {openB}",
            "JUDGMENT" if under > 0 and openB else "PASS",
            "SLVSAT8E p35 note 5: vias under paste should be filled, plugged or tented")
    # mask: pads without an opening, openings without copper
    npth_g = [p["hole"]["geom"] for p in M.pads if p["hole"] and not p["hole"]["plated"]]
    for side in ("F", "B"):
        mu = unary_union(m["mask"][side]) if m["mask"][side] else Polygon()
        bare = sorted({f"{p['ref']}.{p['num']}" for p in M.pads if side in p["cu"] and p["ref"]
                       and p["cu"][side].intersection(mu).area < 0.5 * p["cu"][side].area}, key=nat)
        cu_all = unary_union([p["cu"][side] for p in M.pads if side in p["cu"]])
        orphan = [g for g in m["mask"][side] if not g.intersects(cu_all) and not any(g.intersects(h) for h in npth_g)]
        metrics[f"mask_{side}"] = dict(openings=len(m["mask"][side]), pads_without=bare, orphans=len(orphan))
        row(f"mask.{side}", "mask", f"{side}.Mask: copper pads without an opening; openings over no pad or NPTH",
            f"{len(bare)} pads ({' '.join(bare[:10])}{' ...' if len(bare) > 10 else ''}); {len(orphan)} openings",
            "info", "pads tented on purpose: thermal vias (U6) only")

    # ------------------------------------------------------------------ silk
    tables["silk"] = []
    for side in ("F", "B"):
        sg = unary_union([g for _, g in m["silk"][side] if g.area > 0])
        inside = sg.intersection(o)
        outside = sg.difference(o).area
        mk = unary_union(m["mask"][side]) if m["mask"][side] else None
        over = sg.intersection(mk).area if mk else 0.0
        near = sg.intersection(mk.buffer(JLC["pad_to_silk"])).area - over if mk else 0.0
        pads_hit = sorted({p["ref"] for p in M.pads if side in p["cu"] and p["ref"] and mk is not None
                           and p["cu"][side].intersection(mk).intersection(sg).area > 1e-4}, key=nat)
        art = unary_union([g for owner, g in m["silk"][side] if owner == "" and g.area > 0])
        d = dict(side=side, silk_mm2=round(sg.area, 2), inside_mm2=round(inside.area, 2), outside_mm2=round(outside, 2),
                 over_mask_openings_mm2=round(over, 3), within_0p15_of_openings_mm2=round(near, 3),
                 board_art_mm2=round(art.area, 2) if not art.is_empty else 0.0, refs_with_silk_on_copper=len(pads_hit))
        tables["silk"].append(d)
        metrics[f"silk_{side}"] = d
        metrics[f"silk_{side}_refs_on_copper"] = pads_hit
        row(f"silk.{side}.area", "silk", f"{side} silk: area inside / outside the outline",
            f"{inside.area:.1f} / {outside:.1f} mm2 (board artwork {d['board_art_mm2']:.1f})", "info",
            "silk outside the outline is cut away with the waste")
        row(f"silk.{side}.on_pads", "silk", f"{side} silk inside solder-mask openings (would print on pads)",
            f"{over:.3f} mm2 over openings; parts whose copper it touches: {len(pads_hit)}",
            "JUDGMENT" if over > 0.01 else "PASS", "JLCPCB pad to silkscreen >= 0.15 mm (the fab clips it)",
            f"{near:.3f} mm2 more within 0.15 mm of an opening")
    widths = m.get("silk_widths", {})
    for side in ("F", "B"):
        w = widths.get(side, {})
        thin = {k: v for k, v in w.items() if k < JLC["silk_line"] - 1e-6 and k > 0}
        metrics[f"silk_{side}_widths"] = {f"{k:.3f}": v for k, v in sorted(w.items())}
        row(f"silk.{side}.width", "silk", f"{side} silk stroke widths (stroked objects by width)",
            ", ".join(f"{k:.3f} x{v}" for k, v in sorted(w.items())) or "none",
            "JUDGMENT" if thin else "PASS", "JLCPCB legend minimum line width 0.15 mm",
            f"{sum(thin.values())} strokes below 0.15")

    # ------------------------------------------------------- Pass 5 handoffs
    s = M.ref_pads("J6", "S")
    if s:
        g = pad_geom(s[0])
        res = []
        for L in ("F", "B"):
            dd = min(((gg.distance(g), net) for net, gg in m["copper"][L] if net not in ("GND", "/GND") and not gg.intersects(g)),
                     default=(float("nan"), ""))
            res.append(f"{L}: {dd[0]:.2f} mm to {dd[1] or 'no net'}")
            metrics.setdefault("j6s", {})[f"noncu_{L}"] = round(dd[0], 3)
        fp_ = min(((pad_geom(q).distance(g), q["ref"], q["num"]) for q in M.pads if q["ref"] not in ("J6", "")), default=None)
        metrics["j6s"]["pad"] = round(fp_[0], 3)
        row("handoff.j6s", "handoff", "J6 sleeve pad: nearest non-GND copper per layer; nearest other part's pad",
            "; ".join(res) + f"; pad {fp_[1]}.{fp_[2]} at {fp_[0]:.2f} mm", "info",
            "room to cut J6.S from GND and add 100 nF to GND (R5-028)")
    return rows, tables, metrics


def write_outputs(out, rows, tables, metrics, title):
    """rows.csv, one CSV per table, metrics.json, summary.txt (same layout for both methods)."""
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "rows.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["key", "group", "item", "measured", "verdict", "rule", "extra"])
        w.writeheader()
        w.writerows(rows)
    for name, tab in tables.items():
        if tab:
            with open(os.path.join(out, f"{name}.csv"), "w", newline="") as fh:
                w = csv.DictWriter(fh, list(tab[0].keys()))
                w.writeheader()
                w.writerows(tab)
    metrics["rows"] = len(rows)
    metrics["verdicts"] = dict(sorted(collections.Counter(r["verdict"] for r in rows).items()))
    with open(os.path.join(out, "metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=1, sort_keys=True, default=str)
    with open(os.path.join(out, "summary.txt"), "w") as fh:
        fh.write(title + "\n")
        for r in rows:
            fh.write(f"[{r['verdict']}] {r['key']}: {r['measured']}" + (f" ({r['extra']})" if r["extra"] else "") + "\n")
