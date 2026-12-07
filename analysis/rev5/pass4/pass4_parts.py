#!/usr/bin/env python3
"""Rev5 Pass 4, method B: every BOM part number checked against what the catalogue
and the manufacturer's drawing say it is, not against the BOM's own text.

Usage: pass4_parts.py LCSC_JSON BOM_XLS SCH_NETLIST_XML PCB OUT_DIR
  LCSC_JSON  pass4/catalogue/lcsc_parts.json (catalogue facts per C-number, with sources)
  BOM_XLS    rev5/Manifold_BOM_Rev5.xls, used only for which C-number goes on which designators
  SCH_NETLIST_XML, PCB  as in pass4_join.py (read only)

For each BOM line:
  value     catalogue Resistance / Capacitance / Inductance vs the schematic value;
            for parts the schematic names by part number, the catalogue's
            manufacturer part number vs the schematic value
  package   the catalogue package vs the copper itself: pad count, pitch and
            exposed pad measured in pcbnew (not the footprint's name); for chips,
            whether the pads span the body length of that chip size
  voltage   capacitor voltage rating vs the highest voltage its nets can carry
            (NET_VMAX below, each bound with its reason)
and three land patterns against the manufacturer's recommended layout
(rev5/datasheets): P2 (Shouhan TYPE-C16PIN), U1 (H11L1SR2M), J1 (SOFNG DC-050-T20).

Writes parts.csv, land_patterns.csv, metrics.json, summary.txt.
"""
import collections
import csv
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew
import xlrd

LCSC, BOM, NET, PCB, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
M, S = {}, []


def say(s=""):
    S.append(s)


def mm(v):
    return pcbnew.ToMM(v)


cat = {p["lcsc"]: p for p in json.load(open(LCSC))["parts"]}
sh = xlrd.open_workbook(BOM).sheet_by_index(0)
hdr = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
lines = [(r, str(sh.cell_value(r, hdr.index("JLCPCB Part #"))).strip(),
          [x.strip() for x in str(sh.cell_value(r, hdr.index("Designator"))).split(",") if x.strip()])
         for r in range(1, sh.nrows)]

root = ET.parse(NET).getroot()
sch = {c.get("ref"): c.findtext("value") or "" for c in root.find("components")}
pin_net = collections.defaultdict(dict)
for n in root.find("nets"):
    for nd in n.findall("node"):
        pin_net[nd.get("ref")][nd.get("pin")] = n.get("name")

board = pcbnew.LoadBoard(PCB)


def local_footprint(ref):
    """A copy of the footprint with flip, rotation and position undone: the
    footprint as drawn in its library (top view)."""
    f = pcbnew.FOOTPRINT(board.FindFootprintByReference(ref))
    if f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(0)
    f.SetPosition(pcbnew.VECTOR2I(0, 0))
    return f


def pads(ref):
    out = []
    fp = local_footprint(ref)  # keep the copy alive while its pads are read
    for p in fp.Pads():
        if not p.IsOnCopperLayer() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            continue  # paste-only pads
        s, d = p.GetSize(pcbnew.F_Cu), p.GetDrillSize()
        out.append({"num": p.GetNumber(), "x": mm(p.GetPosition().x), "y": mm(p.GetPosition().y),
                    "w": mm(s.x), "h": mm(s.y), "dx": mm(d.x), "dy": mm(d.y),
                    "kind": {pcbnew.PAD_ATTRIB_PTH: "PTH", pcbnew.PAD_ATTRIB_SMD: "SMD",
                             pcbnew.PAD_ATTRIB_NPTH: "NPTH", pcbnew.PAD_ATTRIB_CONN: "CONN"}[p.GetAttribute()]})
    return out


# ------------------------------------------------------------------ values
MULT = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6}


def cat_number(text, unit):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([pnuµμmkKM]?)" + unit + r"\s*", text or "")
    return float(m.group(1)) * MULT[m.group(2)] if m else None


def sch_number(ref, v):
    t = (v.split() or [""])[0]
    if ref.startswith("R"):
        m = re.fullmatch(r"(\d+)([RKM])(\d+)", t, re.I)
        if m:
            return float(f"{m.group(1)}.{m.group(3)}") * {"R": 1, "K": 1e3, "M": 1e6}[m.group(2).upper()]
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([RKM]?)", t, re.I)
        return float(m.group(1)) * {"": 1, "R": 1, "K": 1e3, "M": 1e6}[m.group(2).upper()] if m else None
    unit = {"C": "F", "L": "H"}.get(ref[0])
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([PNUM]?)" + unit, t, re.I) if unit else None
    return float(m.group(1)) * MULT[m.group(2).lower()] if m else None


def norm_pn(s):
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


# ------------------------------------------------------------------ packages from copper
def clusters(vals, tol=0.1):
    """Distinct coordinates, merging values closer than tol (pads in one row are
    not always on exactly the same line)."""
    out = []
    for v in sorted(vals):
        if out and v - out[-1][-1] < tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(c) / len(c) for c in out]


def pitch(ps):
    d = [b - a for v in (clusters(p["x"] for p in ps), clusters(p["y"] for p in ps)) for a, b in zip(v, v[1:])]
    return round(min(d), 2) if d else None


def copper_shape(ref):
    ps = [p for p in pads(ref) if p["kind"] != "NPTH"]
    nums = collections.Counter(p["num"] for p in ps)
    area = sorted(ps, key=lambda p: -p["w"] * p["h"])
    ep = len(area) > 2 and area[0]["w"] * area[0]["h"] > 2.5 * area[-1]["w"] * area[-1]["h"] and \
        abs(area[0]["x"]) < 0.3 and abs(area[0]["y"]) < 0.3
    sig = [p for p in ps if not (ep and p["num"] == area[0]["num"]) and p["kind"] == "SMD"]
    return {"pads": len(ps), "numbers": len(nums), "signal_pads": len({p["num"] for p in sig}), "ep": ep,
            "pitch": pitch(sig) if len(sig) > 2 else None, "all": ps}


# (signal pins, pitch mm, exposed pad) for each catalogue package family; the
# pitches are the JEDEC / maker nominal values for these packages
FAMILY = {"SOT-23": (3, 0.95, False), "SOT-666": (6, 0.5, False), "SOD-323": (2, None, False),
          "SOD-123FL": (2, None, False), "MSOP-8-EP": (8, 0.65, True), "TDFN-14-EP(3x3)": (14, 0.4, True),
          "WSON-8-EP(2x2)": (8, 0.5, True), "SOP-6-2.54mm": (6, 2.54, False)}
# chip sizes: body length x width in mm (EIA nominal); the can is a 6.3 mm diameter
CHIP = {"0603": (1.6, 0.8), "0805": (2.0, 1.25), "0806": (2.0, 1.6), "1210": (3.2, 2.5), "2512": (6.4, 3.2),
        "SMD,D6.3xL7.7mm": (6.6, 6.6), "SMD,6.3x7.7mm": (6.6, 6.6)}


def chip_check(ref, pkg):
    ps = [p for p in pads(ref) if p["kind"] == "SMD"]
    if len(ps) != 2:
        return False, f"{len(ps)} SMD pads"
    a, b = ps
    along_x = abs(a["x"] - b["x"]) > abs(a["y"] - b["y"])
    c = abs(a["x"] - b["x"]) if along_x else abs(a["y"] - b["y"])
    ln = (a["w"] + b["w"]) / 2 if along_x else (a["h"] + b["h"]) / 2
    inner, outer = c - ln, c + ln
    body = CHIP[pkg][0]
    ok = inner < body <= outer + 0.01  # both terminals (at the body ends) reach copper
    return ok, f"pads {inner:.2f}-{outer:.2f} mm across vs body {body} mm"


# ------------------------------------------------------------------ net voltage bounds
NET_VMAX = {
    "adapter": (12.0, "J1 barrel jack: the adapter in use is 9 V (Q-R5-7); 12 V is the jack's own catalogue/datasheet "
                      "maximum (C114916: 3 A, 12 V DC), so no supply above it is expected"),
    "3v3": (3.6, "3.3 V rails (U6 output, Seed3 3V3_A/3V3_D) with 10 % margin"),
    "usb": (5.5, "USB VBUS 5 V (+10 %)"),
    "signal": (3.6, "signals inside the 3.3 V domain (U3 and U4 run from /+3V3_A, encoders and MIDI from 3.3 V)"),
}
ADAPTER_NETS = {"Net-(D2-K)", "Net-(C15-Pad1)", "/+9V_FLAG", "Net-(C17-Pad1)", "/DSY_VIN", "Net-(D2-A)", "Net-(D3-A)",
                "Net-(SW1-A)", "Net-(FB3-Pad2)", "Net-(FB4-Pad2)"}


def net_bound(net):
    if net == "GND":
        return 0.0, "ground"
    if net in ADAPTER_NETS or net.startswith("Net-(FB"):
        return NET_VMAX["adapter"]
    if "3V3" in net:
        return NET_VMAX["3v3"]
    if "5V_USB" in net:
        return NET_VMAX["usb"]
    return NET_VMAX["signal"]


# ------------------------------------------------------------------ per BOM line
rows, bad, volt_rows = [], [], []
for line, lc, refs in lines:
    c = cat.get(lc)
    if not c or not c.get("mfr_part"):
        rows.append([line, lc, " ".join(refs), "", "", "", "NO CATALOGUE ENTRY", "", "", "", "", ""])
        bad.append((line, "no catalogue entry"))
        continue
    attrs = c.get("attributes") or {}
    pkg = c.get("package") or ""
    k = re.match(r"[A-Z]+", refs[0]).group(0)
    # value
    if k in ("R", "C", "L"):
        field, unit = {"R": ("Resistance", "Ω"), "C": ("Capacitance", "F"), "L": ("Inductance", "H")}[k]
        cv = cat_number(attrs.get(field, ""), unit)
        sv = {r: sch_number(r, sch.get(r, "")) for r in refs}
        ok = cv is not None and all(v is not None and abs(v - cv) <= 1e-9 * max(cv, 1e-12) for v in sv.values())
        vstat = "same" if ok else "DIFFERENT"
        vnote = f"catalogue {attrs.get(field)}; schematic {', '.join(sorted({sch.get(r, '') for r in refs}))}"
        if k == "L":
            pn = sch.get(refs[0], "").split()[1:]
            if pn:
                same_pn = norm_pn(pn[0]) == norm_pn(c["mfr_part"])
                vnote += f"; schematic part {pn[0]} vs catalogue {c['mfr_part']}: {'same' if same_pn else 'DIFFERENT'}"
                ok = ok and same_pn
                vstat = "same" if ok else "DIFFERENT"
    elif k == "FB":
        vstat, vnote = "no value in schematic", f"catalogue {c['mfr_part']}, {attrs.get('Impedance @ Frequency')}"
    else:
        sv = sorted({sch.get(r, "") for r in refs})
        s0 = norm_pn(sv[0])
        mp = norm_pn(c["mfr_part"])
        if s0 and (mp.startswith(s0) or s0.startswith(mp)):
            vstat = "same part"
        elif sv[0] in ("D_Schottky",) and "SCHOTTKY" in (c.get("description") or "").upper():
            vstat = "generic symbol, catalogue part fits"
        elif sv[0] in ("Barrel_Jack",) and "Power Jack" in attrs.get("Connector Type", ""):
            vstat = "generic symbol, catalogue part fits"
        elif sv[0].startswith("Micro_SD_Card") and "MicroSD" in attrs.get("Card Type", ""):
            vstat = "generic symbol, catalogue part fits"
        else:
            vstat = "DIFFERENT PART NAMED"
        vnote = f"schematic '{sv[0]}' vs catalogue {c['manufacturer']} {c['mfr_part']}"
    if vstat.startswith("DIFFERENT"):
        bad.append((line, vstat))
    # package, from the copper
    notes, pok = [], True
    for r in refs:
        if pkg in CHIP:
            ok, n = chip_check(r, pkg)
        elif pkg in FAMILY:
            want_n, want_p, want_ep = FAMILY[pkg]
            cs = copper_shape(r)
            ok = cs["signal_pads"] == want_n and cs["ep"] == want_ep and (
                want_p is None or (cs["pitch"] is not None and abs(cs["pitch"] - want_p) <= 0.05))
            n = (f"{cs['signal_pads']} signal pads{' + exposed pad' if cs['ep'] else ''}, pitch {cs['pitch']} "
                 f"(want {want_n}{' + EP' if want_ep else ''}, {want_p})")
        else:
            ok, n = None, "catalogue package 'SMD': see the land-pattern table"
        pok = pok if ok is None else (pok and ok)
        notes.append(n)
    pstat = "land pattern table" if pkg not in CHIP and pkg not in FAMILY else ("fits" if pok else "DOES NOT FIT")
    if pstat == "DOES NOT FIT":
        bad.append((line, f"package: {'; '.join(sorted(set(notes)))}"))
    # voltage
    vr = attrs.get("Voltage Rating")
    vrat = cat_number(vr or "", "V") if k == "C" else None
    vcheck = ""
    if vrat is not None:
        worst = max((net_bound(n) + (n,) for r in refs for n in pin_net.get(r, {}).values()), key=lambda t: t[0])
        margin = vrat / worst[0] if worst[0] else math.inf
        vcheck = f"{vr} vs {worst[2]} ≤ {worst[0]:g} V ({margin:.1f}x)"
        volt_rows.append([line, " ".join(refs), vr, worst[2], worst[0], round(margin, 2), worst[1]])
        if margin < 1.25:
            bad.append((line, f"voltage margin {margin:.2f}"))
    rows.append([line, lc, " ".join(refs), c["manufacturer"], c["mfr_part"], pkg, vstat, vnote, pstat,
                 "; ".join(sorted(set(notes))), vcheck, c.get("source", "")])

with open(os.path.join(OUT, "parts.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["line", "lcsc", "designators", "manufacturer", "mfr_part", "catalogue_package", "value_check",
                "value_note", "package_check", "package_note", "voltage_check", "catalogue_source"])
    w.writerows(rows)
with open(os.path.join(OUT, "cap_voltage.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["line", "designators", "rating", "worst_net", "net_bound_V", "rating_over_bound", "bound_reason"])
    w.writerows(sorted(volt_rows, key=lambda r: r[5]))

# ------------------------------------------------------------------ land patterns vs maker drawings
LP = []


def lp(ref, item, drawing, footprint, ok, note=""):
    LP.append([ref, item, drawing, footprint, "n/a" if ok is None else "yes" if ok else "NO", note])


# P2: Shouhan TYPE-C16PIN, rev5/datasheets/ShouHan_TYPE-C16PIN_LCSC-C393939.pdf p1, "Recommended PCB layout (top view)".
# Dimensions from the front slot pair's centre line; x from the centre line.
p2 = pads("P2")
slots = [p for p in p2 if p["kind"] == "PTH"]
front = [p for p in slots if abs(max(p["dx"], p["dy"]) - 1.40) < 0.02]
rear = [p for p in slots if abs(max(p["dx"], p["dy"]) - 1.70) < 0.02]
y0 = front[0]["y"]
sig = sorted((p for p in p2 if p["kind"] == "SMD"), key=lambda p: (p["x"], p["num"]))
dist = lambda p: abs(y0 - p["y"])  # noqa: E731
lp("P2", "slot columns apart", "8.64", f"{abs(front[0]['x'] - front[1]['x']):.2f} / {abs(rear[0]['x'] - rear[1]['x']):.2f}",
   abs(abs(front[0]["x"] - front[1]["x"]) - 8.64) < 0.02 and abs(abs(rear[0]["x"] - rear[1]["x"]) - 8.64) < 0.02)
lp("P2", "front slots: hole / copper length", "0.60 x 1.40 / 1.80",
   f"{min(front[0]['dx'], front[0]['dy']):.2f} x {max(front[0]['dx'], front[0]['dy']):.2f} / {max(front[0]['w'], front[0]['h']):.2f}",
   abs(max(front[0]["w"], front[0]["h"]) - 1.80) < 0.02 and abs(min(front[0]["dx"], front[0]["dy"]) - 0.60) < 0.02)
lp("P2", "rear slots: hole / copper length; distance from front slots", "0.60 x 1.70 / 2.10; 4.18",
   f"{min(rear[0]['dx'], rear[0]['dy']):.2f} x {max(rear[0]['dx'], rear[0]['dy']):.2f} / {max(rear[0]['w'], rear[0]['h']):.2f}; "
   f"{dist(rear[0]):.2f}",
   abs(max(rear[0]["w"], rear[0]["h"]) - 2.10) < 0.02 and abs(dist(rear[0]) - 4.18) < 0.02)
npth = [p for p in p2 if p["kind"] == "NPTH"]
lp("P2", "locating holes: diameter, apart, from front slots", "Ø0.65, 5.78, 3.68",
   f"Ø{npth[0]['dx']:.2f}, {abs(npth[0]['x'] - npth[1]['x']):.2f}, {dist(npth[0]):.2f}",
   abs(npth[0]["dx"] - 0.65) < 0.02 and abs(abs(npth[0]["x"] - npth[1]["x"]) - 5.78) < 0.02 and abs(dist(npth[0]) - 3.68) < 0.02)
xs = sorted({round(abs(p["x"]), 3) for p in sig})
lp("P2", "signal pad centres, |x| (0.30 wide: 0.25 0.75 1.25 1.75; 0.60 wide: 2.40 3.20)",
   "0.25 0.75 1.25 1.75 2.40 3.20", " ".join(f"{x:.2f}" for x in xs), xs == [0.25, 0.75, 1.25, 1.75, 2.4, 3.2])
wid = {round(abs(p["x"]), 2): round(p["w"], 2) for p in sig}
lp("P2", "signal pad widths", "0.30 (8) / 0.60 (4)", f"{sorted(set(wid.values()))}",
   all(wid[x] == (0.3 if x < 2 else 0.6) for x in wid))
near, far = min(dist(p) - p["h"] / 2 for p in sig), max(dist(p) + p["h"] / 2 for p in sig)
lp("P2", "signal pads from front slots (near edge, far edge)", "4.17, 5.32", f"{near:.2f}, {far:.2f}",
   abs(near - 4.17) <= 0.05 and abs(far - 5.32) <= 0.05, "drawing tolerance ±0.05")
order = [p["num"] for p in sig]
want = ["A1", "B12", "A4", "B9", "B8", "A5", "B7", "A6", "A7", "B6", "A8", "B5", "A9", "B4", "A12", "B1"]
lp("P2", "pin order left to right, top view", "A1/B12 A4/B9 B8 A5 B7 A6 A7 B6 A8 B5 B4/A9 B1/A12",
   " ".join(order), sorted(order[:2]) == ["A1", "B12"] and order[4:12] == want[4:12] and sorted(order[-2:]) == ["A12", "B1"])

# U1: H11L1SR2M, rev5/datasheets/onsemi_H11L1M_LCSC-C20082.pdf p8 (SR2M = SMT lead bend) and p10 (package, land pattern)
u1 = sorted(pads("U1"), key=lambda p: int(p["num"]))
rows_x = sorted({round(p["x"], 1) for p in u1})
col = lambda xv: sorted((p for p in u1 if round(p["x"], 1) == xv), key=lambda p: p["y"])  # noqa: E731
left, right = col(rows_x[0]), col(rows_x[-1])
pit = [round(b["y"] - a["y"], 2) for c in (left, right) for a, b in zip(c, c[1:])]
lp("U1", "pin pitch", "2.54 (BSC)", " ".join(f"{p:.2f}" for p in pit), all(abs(p - 2.54) < 0.05 for p in pit),
   "outer pins sit 0.21-0.25 mm off the 2.54 grid; each 0.41-0.50 mm lead still lies inside its 2.00 mm pad")
cc = right[0]["x"] - left[0]["x"]
lp("U1", "row centre distance", "9.01 (land pattern 10.54 outer, 7.49 inner)", f"{cc:.2f}", abs(cc - 9.01) < 0.3,
   f"pads reach {cc / 2 + left[0]['w'] / 2:.2f} mm from centre; lead tips are at 4.22-4.95 mm (span 8.43-9.90)")
lp("U1", "pad size (across x along the row)", "1.52 x 1.78", f"{left[0]['w']:.2f} x {left[0]['h']:.2f}",
   abs(left[0]["w"] - 1.52) < 0.1 and abs(left[0]["h"] - 1.78) < 0.1)
gap = min(pit) - left[0]["h"]
lp("U1", "copper gap between neighbouring pads", "0.76", f"{gap:.2f}", gap >= 0.76 - 0.05)
tip_lo, tip_hi = 8.43 / 2, 9.90 / 2
lands = all(abs(p["x"]) - p["w"] / 2 <= tip_lo and abs(p["x"]) + p["w"] / 2 >= tip_hi for p in u1) and all(
    abs(p["y"] - k * 2.54) + 0.25 <= p["h"] / 2 for c in (left, right) for p, k in zip(c, (-1, 0, 1)))
lp("U1", "do the leads land on the pads (tips 4.22-4.95 mm out, 0.50 mm wide at 2.54 pitch)", "yes",
   "yes" if lands else "no", lands)
u1fp = local_footprint("U1")
fab = [it for it in u1fp.GraphicalItems() if it.GetLayerName() == "F.Fab" and it.GetClass() == "PCB_SHAPE"]
bb = fab[0].GetBoundingBox() if fab else None
fab_txt = f"{mm(bb.GetWidth()):.2f} x {mm(bb.GetHeight()):.2f}" if bb else "none"
lp("U1", "body outline (F.Fab) vs body", "6.10-6.60 x 8.13-8.89", fab_txt, False,
   "the footprint draws a SOP-6 body about half the real one; the courtyard check in Pass 6 needs the real body")

# L1: Murata DFE201610P, rev5/datasheets/Murata_DFE201610P-2R2M_LCSC-C237554.pdf p5, "Recommended PCB pattern":
# two pads 1.8 mm tall, 0.8 mm apart, 2.4 mm over both.
l1 = sorted(pads("L1"), key=lambda p: p["x"])
gap_l1 = (l1[1]["x"] - l1[1]["w"] / 2) - (l1[0]["x"] + l1[0]["w"] / 2)
out_l1 = (l1[1]["x"] + l1[1]["w"] / 2) - (l1[0]["x"] - l1[0]["w"] / 2)
lp("L1", "gap / outer length / pad height", "0.8 / 2.4 / 1.8", f"{gap_l1:.2f} / {out_l1:.2f} / {l1[0]['h']:.2f}",
   abs(gap_l1 - 0.8) < 0.05 and abs(out_l1 - 2.4) < 0.05 and abs(l1[0]["h"] - 1.8) < 0.05,
   "KiCad's stock L_Murata_DFE201610P: pads stop at the 2.0 mm body ends and are 0.2 mm shorter than Murata's")

# J1: SOFNG DC-050-T20, rev5/datasheets/SOFNG_DC-050-T20_LCSC-C114916.pdf, "P.C.B LAYOUT".
# Drawing (insertion along the axis): front pad column 5.0 behind the front edge, the Ø1.6
# hole on that column, the Ø2.0 hole 4.5 behind it, the rear pad column 6.2 behind the
# front one, pad rows 10.8 apart, pads 2.0 (along the axis) x 2.4, body 14.8 x 8.9.
j1 = pads("J1")
holes = sorted((p for p in j1 if p["kind"] == "NPTH"), key=lambda p: p["x"])
sp = [p for p in j1 if p["kind"] == "SMD"]
cols = sorted({round(p["x"], 2) for p in sp})
rows_y = sorted({round(p["y"], 2) for p in sp})
j1fp = local_footprint("J1")
fabj = [it.GetBoundingBox() for it in j1fp.GraphicalItems()
        if it.GetLayerName() == "F.Fab" and it.GetClass() == "PCB_SHAPE"]
fx0, fx1 = min(mm(b.GetLeft()) for b in fabj), max(mm(b.GetRight()) for b in fabj)
fy0, fy1 = min(mm(b.GetTop()) for b in fabj), max(mm(b.GetBottom()) for b in fabj)
best = None
for sgn, edge in ((1, fx0), (-1, fx1)):  # the front edge is at whichever end fits the drawing
    d = lambda x: sgn * (x - edge)  # noqa: E731  distance behind the front edge
    got = sorted(d(c) for c in cols), sorted(d(h["x"]) for h in holes)
    err = max(abs(got[0][0] - 5.0), abs(got[0][1] - 11.2), abs(got[1][0] - 5.0), abs(got[1][1] - 9.5))
    if best is None or err < best[0]:
        best = (err, got, "low x" if sgn == 1 else "high x")
err, (gc, gh), side = best
lp("J1", "pad columns behind the front edge", "5.0, 11.2", f"{gc[0]:.2f}, {gc[1]:.2f}",
   abs(gc[0] - 5.0) <= 0.2 and abs(gc[1] - 11.2) <= 0.2, f"front edge taken at the F.Fab end at {side}")
lp("J1", "locating holes behind the front edge", "5.0 (Ø1.6), 9.5 (Ø2.0)", f"{gh[0]:.2f}, {gh[1]:.2f}",
   abs(gh[0] - 5.0) <= 0.2 and abs(gh[1] - 9.5) <= 0.2,
   "holes here: " + ", ".join(f"{h['dx']:.2f} x {h['dy']:.2f}" for h in holes) + " mm; pegs (drawing) Ø1.5 and Ø1.1")
lp("J1", "pad rows apart", "10.8", f"{rows_y[-1] - rows_y[0]:.2f}", abs(rows_y[-1] - rows_y[0] - 10.8) <= 0.25)
lp("J1", "pad size (along the axis x across)", "2.0 x 2.4", f"{sp[0]['w']:.2f} x {sp[0]['h']:.2f}",
   sp[0]["w"] >= 2.0 and sp[0]["h"] >= 2.4 - 0.45, "pads 1 mm longer along the axis, 0.4 mm narrower across")
lp("J1", "body outline (F.Fab)", "14.8 x 8.9", f"{fx1 - fx0:.2f} x {fy1 - fy0:.2f}",
   abs(fx1 - fx0 - 14.8) < 0.15 and abs(fy1 - fy0 - 8.9) < 0.2)
lp("J1", "pin numbers on the pads", "not given on the drawing (circuit: 1 centre pin, 2 sleeve, 3 switch)",
   " ".join(sorted(f"{p['num']}@({p['x']:+.1f},{p['y']:+.1f})" for p in sp)), None,
   "pin 1 on both pads of one row, 2 and 3 on the other; which physical terminal is 2 vs 3 cannot be checked from the drawing")

# P1, P2, L1 use KiCad's own footprints for the part numbers they are named after;
# check that the board's copies are those footprints, pad for pad.
STOCK = os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints")


def pad_sig(fp):
    return sorted((p.GetNumber(), round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3),
                   round(mm(p.GetSize(pcbnew.F_Cu).x), 3), round(mm(p.GetSize(pcbnew.F_Cu).y), 3),
                   round(mm(p.GetDrillSize().x), 3), round(mm(p.GetDrillSize().y), 3)) for p in fp.Pads())


for ref in ("P1", "P2", "L1"):
    here = local_footprint(ref)
    lib, name = board.FindFootprintByReference(ref).GetFPIDAsString().split(":", 1)
    stock = pcbnew.FootprintLoad(os.path.join(STOCK, lib + ".pretty"), name)
    lp(ref, "board footprint = KiCad 9 stock footprint, pad for pad", f"{lib}:{name}",
       f"{len(list(here.Pads()))} pads", stock is not None and pad_sig(here) == pad_sig(stock),
       {"P1": "named after the BOM part (Hirose DM3AT-SF-PEJM5); Hirose's drawing was not archived",
        "P2": "GCT USB4105 pattern; the Shouhan drawing rows above check it against the BOM part",
        "L1": "the Murata row above compares it with Murata's own pattern"}[ref])

with open(os.path.join(OUT, "land_patterns.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "item", "maker_drawing", "footprint", "agrees", "note"])
    w.writerows(LP)

M["bom_lines"] = len(lines)
M["catalogue_entries"] = sum(1 for _, lc, _ in lines if cat.get(lc, {}).get("mfr_part"))
M["value_check"] = dict(collections.Counter(r[6] for r in rows))
M["package_check"] = dict(collections.Counter(r[8] for r in rows))
M["problems"] = bad
M["cap_voltage_min_ratio"] = min(r[5] for r in volt_rows) if volt_rows else None
M["land_pattern_disagreements"] = [[r[0], r[1]] for r in LP if r[4] == "NO"]
with open(os.path.join(OUT, "metrics.json"), "w") as fh:
    json.dump(M, fh, indent=1, ensure_ascii=False)

say("# Pass 4 method B: BOM part numbers vs catalogue, copper and maker drawings")
say(f"{M['catalogue_entries']} of {len(lines)} BOM part numbers found in a catalogue")
say(f"values: {M['value_check']}")
say(f"packages (from the copper): {M['package_check']}")
say(f"capacitor voltage: lowest rating / net bound = {M['cap_voltage_min_ratio']}")
for r in sorted(volt_rows, key=lambda r: r[5])[:5]:
    say(f"  line {r[0]} {r[1]}: {r[2]} on {r[3]} (≤ {r[4]:g} V) -> {r[5]}x")
say(f"problems: {bad or 'none'}")
say("")
say("## Not plain matches")
for r in rows:
    if r[6] not in ("same",) or r[8] not in ("fits",):
        say(f"- line {r[0]} {r[2]}: {r[3]} {r[4]} [{r[5]}]: value {r[6]} ({r[7]}); package {r[8]} ({r[9]})")
say("")
say("## Land patterns vs the maker's drawing")
for r in LP:
    say(f"- {r[0]} {r[1]}: drawing {r[2]}; footprint {r[3]}: {r[4]}" + (f" ({r[5]})" if r[5] else ""))
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
print("\n".join(S))
