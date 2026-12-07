#!/usr/bin/env python3
"""Rev5 Pass 4, method A: BOM <-> schematic <-> pcb <-> position file, joined by reference.

Usage: pass4_join.py BOM_XLS SCH_NETLIST_XML PCB POS_CSV KICAD_POS_CSV OUT_DIR
  BOM_XLS          rev5/Manifold_BOM_Rev5.xls (Trey's JLCPCB BOM, read only)
  SCH_NETLIST_XML  kicad-cli sch export netlist --format kicadxml of the Rev5 schematic
  PCB              rev5/WavetableController.kicad_pcb (read only, through pcbnew)
  POS_CSV          rev5/WavetableController-bottom-posV5.csv (Trey's JLCPCB CPL)
  KICAD_POS_CSV    kicad-cli pcb export pos --side back --format csv --units mm of the same pcb
  OUT_DIR          scratch directory

Writes
  refs.csv       one row per reference found anywhere: presence in each source, side,
                 mounting (pcbnew footprint attributes), values and footprints, category
  bom_lines.csv  one row per BOM line: decoded comment, value parsed from it vs the
                 schematic value, BOM package vs the pcb footprint
  pos_check.csv  Trey's position file vs a fresh KiCad export, row by row
  metrics.json, summary.txt

The BOM's Comment column carries UTF-8 text that was decoded as Mac Roman once
(℃ shows as ‚ÑÉ, Ω as Œ©); it is re-encoded here. Its Footprint column holds Excel
numbers for chip sizes (603.0 = 0603). Values in the BOM are parsed from the
comment by unit (Ω for R, F for C, H for L); parts whose schematic value is a part
name (ICs, connectors, diodes) are left to method B (pass4_parts.py), which checks
the LCSC catalogue entry.
"""
import collections
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew
import xlrd

BOM, NET, PCB, POS, KPOS, OUT = sys.argv[1:7]
os.makedirs(OUT, exist_ok=True)
M, S = {}, []


def say(s=""):
    S.append(s)


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def natural(ref):
    m = re.match(r"([A-Za-z_]+?)(\d*)$", ref.replace("*", ""))
    return (m.group(1), int(m.group(2)) if m and m.group(2) else 0, ref) if m else (ref, 0, ref)


# ---------------------------------------------------------------- BOM
def demojibake(t):
    try:
        return t.encode("mac_roman").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return t


def bom_package(raw):
    if isinstance(raw, float):
        return f"{int(raw):04d}"
    return " ".join(str(raw).split())


sh = xlrd.open_workbook(BOM).sheet_by_index(0)
hdr = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
col = {h: i for i, h in enumerate(hdr) if h}
bom_lines, bom_ref, dup_bom = [], {}, []
decoded = 0
for r in range(1, sh.nrows):
    raw = str(sh.cell_value(r, col["Comment"]))
    com = " ".join(demojibake(raw).split())
    decoded += com != " ".join(raw.split())
    refs = [x.strip() for x in str(sh.cell_value(r, col["Designator"])).split(",") if x.strip()]
    line = {"line": r, "comment": com, "refs": refs, "pkg_raw": sh.cell_value(r, col["Footprint"]),
            "pkg": bom_package(sh.cell_value(r, col["Footprint"])),
            "lcsc": str(sh.cell_value(r, col["JLCPCB Part #"])).strip()}
    bom_lines.append(line)
    for x in refs:
        if x in bom_ref:
            dup_bom.append(x)
        bom_ref[x] = line
lcsc_count = collections.Counter(l["lcsc"] for l in bom_lines)
M["bom_lines"] = len(bom_lines)
M["bom_designators"] = sum(len(l["refs"]) for l in bom_lines)
M["bom_unique_designators"] = len(bom_ref)
M["bom_designators_on_two_lines"] = sorted(set(dup_bom), key=natural)
M["bom_lcsc_on_two_lines"] = sorted(k for k, v in lcsc_count.items() if v > 1)
M["bom_comments_re_decoded_from_mac_roman"] = decoded
M["bom_columns"] = hdr

# ---------------------------------------------------------------- schematic
root = ET.parse(NET).getroot()
sch, sch_count = {}, collections.Counter()
for c in root.find("components"):
    ref = c.get("ref")
    sch_count[ref] += 1
    props = {p.get("name"): p.get("value") for p in c.findall("property")}
    sch[ref] = {"value": c.findtext("value") or "", "fp": c.findtext("footprint") or "",
                "dnp": "dnp" in props, "no_bom": "exclude_from_bom" in props,
                "no_board": "exclude_from_board" in props}
M["sch_symbols"] = len(sch)
M["sch_duplicate_refs"] = sorted(r for r, n in sch_count.items() if n > 1)
M["sch_flags"] = {k: sorted((r for r, s in sch.items() if s[k]), key=natural) for k in ("dnp", "no_bom", "no_board")}

# ---------------------------------------------------------------- pcb
board = pcbnew.LoadBoard(PCB)
pcb, pcb_count = {}, collections.Counter()
for f in board.GetFootprints():
    ref = f.GetReference()
    pcb_count[ref] += 1
    a = f.GetAttributes()
    kinds = collections.Counter({pcbnew.PAD_ATTRIB_PTH: "PTH", pcbnew.PAD_ATTRIB_SMD: "SMD",
                                 pcbnew.PAD_ATTRIB_NPTH: "NPTH", pcbnew.PAD_ATTRIB_CONN: "CONN"}[p.GetAttribute()]
                                for p in f.Pads())
    pcb[ref] = {"value": f.GetValue(), "fp": f.GetFPIDAsString(), "side": "bottom" if f.IsFlipped() else "top",
                "mount": "SMD" if a & pcbnew.FP_SMD else ("THT" if a & pcbnew.FP_THROUGH_HOLE else "other"),
                "no_bom": bool(a & pcbnew.FP_EXCLUDE_FROM_BOM), "no_pos": bool(a & pcbnew.FP_EXCLUDE_FROM_POS_FILES),
                "dnp": f.IsDNP(), "pads": " ".join(f"{k}:{v}" for k, v in sorted(kinds.items()))}
M["pcb_footprints"] = sum(pcb_count.values())
M["pcb_duplicate_refs"] = sorted(r for r, n in pcb_count.items() if n > 1)
M["pcb_by_side_mount"] = dict(sorted(collections.Counter(f"{p['side']} {p['mount']}" + (" no-pos" if p["no_pos"] else "")
                                                         + (" no-bom" if p["no_bom"] else "") for p in pcb.values()).items()))


# ---------------------------------------------------------------- position files
def read_pos(path, ref_k, x_k, y_k, rot_k, side_k):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    out, cnt = {}, collections.Counter()
    for r in rows:
        cnt[r[ref_k]] += 1
        out[r[ref_k]] = (float(r[x_k]), float(r[y_k]), float(r[rot_k]), r[side_k].strip().lower())
    return out, [k for k, v in cnt.items() if v > 1], list(rows[0].keys()) if rows else []


pos, pos_dup, pos_cols = read_pos(POS, "Designator", "Mid X", "Mid Y", "Rotation", "Layer")
kpos, _, _ = read_pos(KPOS, "Ref", "PosX", "PosY", "Rot", "Side")
M["pos_rows"] = len(pos)
M["pos_columns"] = pos_cols
M["pos_duplicate_refs"] = pos_dup
M["pos_sides"] = dict(collections.Counter(v[3] for v in pos.values()))
pc_rows, pc_diff = [], []
for ref in sorted(set(pos) | set(kpos), key=natural):
    a, b = pos.get(ref), kpos.get(ref)
    same = a is not None and b is not None and all(abs(a[i] - b[i]) < 1e-6 for i in range(3)) and a[3] == b[3]
    if not same:
        pc_diff.append(ref)
    pc_rows.append([ref, *(a or ("",) * 4), *(b or ("",) * 4), "same" if same else "DIFFERENT"])
write_csv("pos_check.csv", ["ref", "trey_x", "trey_y", "trey_rot", "trey_layer", "kicad_x", "kicad_y", "kicad_rot",
                            "kicad_side", "status"], pc_rows)
M["pos_vs_kicad_export_differences"] = pc_diff
M["kicad_export_rows"] = len(kpos)

# ---------------------------------------------------------------- values
MULT = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6}
UNIT = {"R": "Ω", "C": "F", "L": "H"}


def kind(ref):
    p = re.match(r"[A-Za-z_]+", ref).group(0)
    return "FB" if p == "FB" else (p if p in UNIT else None)


def sch_number(ref, v):
    """Schematic values: 0R, 220R, 47K, 5K1, 3.3R, 10k, 100NF, 2.2UF, 2.2UH <part>."""
    k = kind(ref)
    t = v.split()[0] if v.split() else ""
    if k == "R":
        m = re.fullmatch(r"(\d+)([RKM])(\d+)", t, re.I)
        if m:
            return float(f"{m.group(1)}.{m.group(3)}") * (1 if m.group(2).upper() == "R" else MULT[m.group(2).upper()])
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([RKM]?)", t, re.I)
        if m:
            u = m.group(2).upper()
            return float(m.group(1)) * (1 if u in ("", "R") else MULT[u])
    if k in ("C", "L"):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([PNUM]?)" + UNIT[k], t, re.I)
        if m:
            return float(m.group(1)) * MULT[m.group(2).lower()]
    return None


def bom_number(ref, com):
    k = kind(ref)
    if k not in UNIT:
        return None
    m = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)\s*([pnuµμmkKM]?)" + UNIT[k] + r"(?![a-zA-Z])", com)
    return float(m.group(1)) * MULT[m.group(2)] if m else None


def fmt(x, k):
    if x is None:
        return ""
    for div, pre in ((1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p")):
        if abs(x) >= div * 0.999 or (x == 0 and div == 1):
            return f"{x / div:g}{pre}{UNIT[k]}"
    return f"{x:g}{UNIT[k]}"


# ---------------------------------------------------------------- packages
# BOM Footprint text -> (pcb footprint pattern, how they relate). Chip sizes are
# handled generically below; the named packages are listed one by one.
CHIP_METRIC = {"0603": "1608", "0805": "2012", "0806": "2016", "1210": "3225", "2512": "6332"}
NAMED = {
    "SOD-323": (r":D_SOD-323$", "same package"),
    "SOD-123FL": (r":D_SOD-123F$", "KiCad's SOD-123F is the flat-lead SOD-123 (SOD-123FL)"),
    "SOP-6-2.54mm": (r":SOP-6_[\d.x]+mm_P2\.54mm", "6 pins at 2.54 mm in both; body size is not in the BOM text (method B)"),
    "MSOP-8-EP": (r":HVSSOP-8-1EP_3x3mm_P0\.65mm", "TI's DGN package: MSOP-8 PowerPAD = HVSSOP-8 with exposed pad"),
    "SMD,D6.3xL7.7mm": (r":CP_Elec_6\.3x7\.7$", "same can, 6.3 mm x 7.7 mm"),
    "SMD,6.3x7.7mm": (r":CP_Elec_6\.3x7\.7$", "same can, 6.3 mm x 7.7 mm"),
    "SOT-666": (r":SOT-666$", "same package"),
    "TDFN-14-EP(3x3)": (r":DFN-14-1EP_3x3mm_P0\.4mm", "14 pins, exposed pad, 3 mm x 3 mm"),
    "WSON-8-EP(2x2)": (r":WSON-8-1EP_2x2mm_P0\.5mm", "8 pins, exposed pad, 2 mm x 2 mm"),
    "SOT-23": (r":SOT-23$", "same package"),
}


def package_check(pkg, fps):
    if pkg == "SMD":
        return "no package in BOM", "the BOM says only 'SMD'; method B compares the catalogue part with the footprint"
    if re.fullmatch(r"\d{4}", pkg):
        met = CHIP_METRIC.get(pkg)
        ok = all(re.search(rf"_{pkg}_", f) or (met and (f"_{met}Metric" in f or re.search(rf"[A-Z]{met}\d", f)))
                 for f in fps)
        return ("same" if ok else "MISMATCH"), f"chip size {pkg} (metric {met})"
    if pkg in NAMED:
        pat, why = NAMED[pkg]
        ok = all(re.search(pat, f) for f in fps)
        return ("same" if why == "same package" else "equivalent") if ok else "MISMATCH", why
    return "NOT CHECKED", "no rule for this BOM package text"


# ---------------------------------------------------------------- BOM lines
bl_rows, value_bad, pkg_bad, sch_pcb_bad = [], [], [], []
for l in bom_lines:
    refs = l["refs"]
    k = kind(refs[0])
    sv = sorted({sch.get(r, {}).get("value", "(not in schematic)") for r in refs})
    fps = sorted({pcb.get(r, {}).get("fp", "(not on pcb)") for r in refs})
    bv = bom_number(refs[0], l["comment"])
    sn = {r: sch_number(r, sch.get(r, {}).get("value", "")) for r in refs}
    if k in UNIT:
        nums = set(sn.values())
        if None in nums:
            vstat = "schematic value not parsed"
        elif bv is None:
            vstat = "BOM value not parsed"
        else:
            vstat = "same" if all(abs(n - bv) <= 1e-9 * max(abs(bv), 1e-12) for n in nums) else "DIFFERENT"
        vnote = f"BOM {fmt(bv, k)}; schematic " + ", ".join(sorted({fmt(n, k) for n in nums if n is not None}))
    elif k == "FB":
        vstat, vnote = "no value in schematic", "schematic value 'FerriteBead'; BOM impedance " + (
            (re.search(r"\d+Ω@\d+MHz", l["comment"]) or [""])[0])
    else:
        vstat, vnote = "part name (method B)", "schematic value " + ", ".join(sv)
    if vstat == "DIFFERENT":
        value_bad.append(l["line"])
    pstat, pnote = package_check(l["pkg"], fps)
    if pstat in ("MISMATCH", "NOT CHECKED"):
        pkg_bad.append(l["line"])
    bl_rows.append([l["line"], l["lcsc"], " ".join(refs), len(refs), l["comment"], l["pkg"], " | ".join(sv),
                    vstat, vnote, " | ".join(f.split(":")[-1] for f in fps), pstat, pnote])
write_csv("bom_lines.csv", ["line", "lcsc", "designators", "qty", "comment_decoded", "bom_package", "sch_values",
                            "value_check", "value_note", "pcb_footprints", "package_check", "package_note"], bl_rows)
M["value_check"] = dict(collections.Counter(r[7] for r in bl_rows))
M["value_check_different_lines"] = value_bad
M["package_check"] = dict(collections.Counter(r[10] for r in bl_rows))
M["package_check_problem_lines"] = pkg_bad

# ---------------------------------------------------------------- per reference
allrefs = sorted(set(sch) | set(pcb) | set(bom_ref) | set(pos), key=natural)
rf_rows, cats = [], collections.defaultdict(list)
for ref in allrefs:
    s, p, b, q = sch.get(ref), pcb.get(ref), bom_ref.get(ref), pos.get(ref)
    if p is None:
        cat = "BOM only (no board position)" if b else ("schematic only" if s else "position file only")
    elif p["no_bom"] and p["no_pos"] and s is None:
        cat = "pcb only, excluded from BOM and position (mechanical)"
    elif p["mount"] == "SMD" and b and q:
        cat = "assembled: SMD in BOM and position file"
    elif p["mount"] == "SMD" and not b:
        cat = "SMD NOT IN BOM" + ("" if q else ", no position row")
    elif p["mount"] == "SMD":
        cat = "SMD in BOM, NO POSITION ROW"
    elif p["mount"] == "THT" and b:
        cat = "through-hole in the SMT BOM"
    else:
        cat = "through-hole, hand-solder" + (" (has a position row)" if q else "")
    cats[cat].append(ref)
    if s and p:
        if s["value"] != p["value"] or s["fp"] != p["fp"]:
            sch_pcb_bad.append(ref)
    rf_rows.append([ref, "y" if s else "", "y" if p else "", b["line"] if b else "", "y" if q else "",
                    p["side"] if p else "", p["mount"] if p else "", p["pads"] if p else "",
                    " ".join(k for k in ("no_bom", "no_pos", "dnp") if p and p[k]),
                    s["value"] if s else "", p["value"] if p else "",
                    s["fp"].split(":")[-1] if s else "", p["fp"].split(":")[-1] if p else "", cat])
write_csv("refs.csv", ["ref", "in_sch", "in_pcb", "bom_line", "in_pos", "pcb_side", "pcb_mount", "pcb_pads",
                       "pcb_flags", "sch_value", "pcb_value", "sch_footprint", "pcb_footprint", "category"], rf_rows)
M["categories"] = {k: sorted(v, key=natural) for k, v in sorted(cats.items())}
M["sch_vs_pcb_value_or_footprint_differences"] = sch_pcb_bad
M["refs_total"] = len(allrefs)
M["bom_refs_not_in_sch"] = sorted(set(bom_ref) - set(sch), key=natural)
M["bom_refs_not_in_pcb"] = sorted(set(bom_ref) - set(pcb), key=natural)
M["pos_refs_not_in_pcb"] = sorted(set(pos) - set(pcb), key=natural)
M["pos_refs_not_in_bom"] = sorted(set(pos) - set(bom_ref), key=natural)
M["bom_refs_not_in_pos"] = sorted(set(bom_ref) - set(pos), key=natural)
exp_pos = {r for r, p in pcb.items() if p["side"] == "bottom" and not p["no_pos"]}
M["pcb_bottom_pos_footprints_not_in_pos"] = sorted(exp_pos - set(pos), key=natural)
M["pos_refs_not_bottom_pos_footprints"] = sorted(set(pos) - exp_pos, key=natural)
M["hand_solder"] = [[r, pcb[r]["value"], pcb[r]["side"], pcb[r]["fp"].split(":")[-1], "pos row" if r in pos else ""]
                    for r in sorted((r for r, p in pcb.items() if p["mount"] == "THT"), key=natural)]

with open(os.path.join(OUT, "metrics.json"), "w") as fh:
    json.dump(M, fh, indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- summary
say("# Pass 4 method A: BOM <-> schematic <-> pcb <-> position file")
say(f"BOM: {M['bom_lines']} lines, {M['bom_designators']} designators ({M['bom_unique_designators']} unique), "
    f"{decoded} comments re-decoded; designators on two lines: {M['bom_designators_on_two_lines'] or 'none'}; "
    f"LCSC numbers on two lines: {M['bom_lcsc_on_two_lines'] or 'none'}")
say(f"schematic: {M['sch_symbols']} symbols, duplicate refs {M['sch_duplicate_refs'] or 'none'}, flags "
    f"{ {k: v for k, v in M['sch_flags'].items() if v} or 'none'}")
say(f"pcb: {M['pcb_footprints']} footprints, duplicate refs {M['pcb_duplicate_refs'] or 'none'}; {M['pcb_by_side_mount']}")
say(f"position file: {M['pos_rows']} rows {M['pos_sides']}; vs fresh KiCad export ({M['kicad_export_rows']} rows): "
    f"{len(pc_diff)} differences")
say(f"pcb bottom footprints that should have a position row but don't: {M['pcb_bottom_pos_footprints_not_in_pos'] or 'none'}")
say(f"BOM refs not in schematic {M['bom_refs_not_in_sch'] or 'none'}, not on pcb {M['bom_refs_not_in_pcb'] or 'none'}, "
    f"not in position file {M['bom_refs_not_in_pos'] or 'none'}")
say(f"schematic vs pcb value/footprint differences: {sch_pcb_bad or 'none'}")
say("")
say("## Categories")
for k, v in M["categories"].items():
    say(f"- {k} ({len(v)}): {' '.join(v)}")
say("")
say(f"## BOM lines: values {M['value_check']}; packages {M['package_check']}")
for r in bl_rows:
    if r[7] not in ("same",) or r[10] not in ("same",):
        say(f"- line {r[0]} {r[1]} {r[2]}: value {r[7]} ({r[8]}); package {r[10]} ({r[5]} vs {r[9]}: {r[11]})")
say("")
say("## Through-hole parts (hand-solder)")
for r in M["hand_solder"]:
    say(f"- {r[0]} {r[1]} ({r[2]}, {r[3]}) {r[4]}")
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
print("\n".join(S))
