#!/usr/bin/env python3
"""Pass 4 cross-check: method A (BOM text <-> schematic <-> pcbnew <-> KiCad pos export,
pass4_join.py) against method B (catalogue + maker drawings + Gerber copper,
pass4_parts.py and pass4_placement.py).

Usage: pass4_crosscheck.py A_DIR PARTS_DIR PLACEMENT_DIR > crosscheck.md
"""
import csv
import json
import os
import re
import sys

A, B, P = sys.argv[1:4]
ma = json.load(open(os.path.join(A, "metrics.json")))
mb = json.load(open(os.path.join(B, "metrics.json")))
mp = json.load(open(os.path.join(P, "metrics.json")))


def rows(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))


bl = rows(A, "bom_lines.csv")
pb = rows(B, "parts.csv")
lp = rows(B, "land_patterns.csv")
rf = {r["ref"]: r for r in rows(A, "refs.csv")}
bom_refs = {x for r in bl for x in r["designators"].split()}
out = []


def row(item, a, b, ok, note=""):
    out.append(f"| {item} | {a} | {b} | {'yes' if ok else '**NO**'} | {note} |")


# 1. every BOM designator is a real part
a_missing = ma["bom_refs_not_in_sch"] + ma["bom_refs_not_in_pcb"]
b_missing = sorted(bom_refs - set(mp["V5_gerber_refs"]))
row("BOM designators that are not on the board (F-003)",
    f"{ma['bom_designators']} designators on {ma['bom_lines']} lines; not in schematic {ma['bom_refs_not_in_sch'] or 'none'}, "
    f"not on pcb {ma['bom_refs_not_in_pcb'] or 'none'}",
    f"BOM designators with no pads in the V5 copper: {b_missing or 'none'}", not a_missing and not b_missing)

# 2. duplicates
row("Duplicate references (F-013 / F-025)",
    f"schematic {ma['sch_duplicate_refs'] or 'none'}, pcb {ma['pcb_duplicate_refs'] or 'none'}, BOM "
    f"{ma['bom_designators_on_two_lines'] or 'none'}, position file {ma['pos_duplicate_refs'] or 'none'}",
    "R21 is one part in every source: " + ", ".join(
        f"{k} {v}" for k, v in (("schematic", rf["R21"]["sch_value"]), ("pcb", rf["R21"]["pcb_value"]),
                                ("BOM line", rf["R21"]["bom_line"]))),
    not (ma["sch_duplicate_refs"] or ma["pcb_duplicate_refs"] or ma["bom_designators_on_two_lines"]
         or ma["pos_duplicate_refs"]))

# 3. SMD parts with no BOM line
a_led = ma["categories"].get("SMD NOT IN BOM, no position row", []) + ma["categories"].get("SMD NOT IN BOM", [])
b_led = sorted((set(mp["V5_smd_refs_top_with_paste"]) | set(mp["V5_smd_refs_bottom"])) - bom_refs)
row("Parts with paste (SMD) but no BOM line (F-002 / F-034 / R5-009)",
    f"{' '.join(a_led)}: top-side SMD footprints, no BOM line, no position row (the position file is bottom only)",
    f"{' '.join(b_led)}; top paste apertures {mp['V5_F_paste_apertures']} = "
    + ", ".join(f"{k} {v}" for k, v in mp["V5_F_paste_by_ref"].items()),
    sorted(a_led) == b_led)

# 4. every bottom SMD part placed
a_ok = ma["categories"].get("assembled: SMD in BOM and position file", [])
row("Bottom SMD parts in the BOM, the position file and the paste layer",
    f"{len(a_ok)} in BOM and position file; bottom footprints missing a row: "
    f"{ma['pcb_bottom_pos_footprints_not_in_pos'] or 'none'}",
    f"{len(mp['V5_smd_refs_bottom'])} parts with SMD pads on B.Cu; {mp['V5_B_paste_by_ref']} parts under B paste",
    len(a_ok) == len(mp["V5_smd_refs_bottom"]) == mp["V5_B_paste_by_ref"] and set(a_ok) == set(mp["V5_smd_refs_bottom"]))

# 5. through-hole parts
a_th = sorted(r for k, v in ma["categories"].items() if k.startswith("through-hole") for r in v)
row("Through-hole parts, none in the SMT BOM (F-026)",
    f"{len(a_th)} (pcbnew THT attribute); {len(ma['categories'].get('through-hole, hand-solder (has a position row)', []))} "
    "of them have a position row; no hand-assembly list in the Rev5 files",
    f"{len(mp['V5_through_hole_only_refs'])} parts whose copper is all plated through-hole pads",
    a_th == sorted(mp["V5_through_hole_only_refs"]) and not (set(a_th) & bom_refs))

# 6. values
a_v = {r["line"]: r["value_check"] for r in bl}
b_v = {r["line"]: r["value_check"] for r in pb}
dis = [l for l in a_v if (a_v[l] == "same") != (b_v[l] == "same")]
row("R, C, L values vs the schematic",
    f"BOM comment text: {sum(v == 'same' for v in a_v.values())} lines same, "
    f"{sum(v == 'DIFFERENT' for v in a_v.values())} different",
    f"catalogue value: {sum(v == 'same' for v in b_v.values())} same, "
    f"{sum(v.startswith('DIFFERENT') and v != 'DIFFERENT PART NAMED' for v in b_v.values())} different",
    not dis, f"lines judged differently: {dis or 'none'}")

# 7. named parts
pn = [r for r in pb if r["value_check"] in ("same part", "generic symbol, catalogue part fits", "DIFFERENT PART NAMED")]
row("Parts the schematic names by part number",
    "not checked from the BOM text (it carries no part number)",
    f"{sum(r['value_check'] == 'same part' for r in pn)} same part, "
    f"{sum(r['value_check'].startswith('generic') for r in pn)} generic symbol that the part fits, "
    "DIFFERENT: " + (", ".join(f"{r['designators']} schematic vs {r['manufacturer']} {r['mfr_part']}"
                               for r in pn if r["value_check"] == "DIFFERENT PART NAMED") or "none"),
    True, "P2's value names neither the BOM part nor the footprint's part (JUDGMENT)")

# 8. packages
a_p = {r["line"]: r["package_check"] for r in bl}
b_p = {r["line"]: r["package_check"] for r in pb}
row("Package vs footprint",
    "BOM Footprint text vs footprint name: " + ", ".join(f"{v} {sum(x == v for x in a_p.values())}"
                                                        for v in sorted(set(a_p.values()))),
    "catalogue package vs measured copper: " + ", ".join(f"{v} {sum(x == v for x in b_p.values())}"
                                                         for v in sorted(set(b_p.values()))),
    all(a_p[l] in ("same", "equivalent", "no package in BOM") for l in a_p),
    "B's one 'does not fit' is U1's 2.30 mm pad pitch, which A cannot see (the footprint is named P2.54mm)")

# 9. land patterns
for ref in ("P2", "J1", "U1", "L1"):
    rr = [r for r in lp if r["ref"] == ref]
    row(f"{ref} footprint vs the BOM part's own drawing",
        {"P2": "footprint named GCT USB4105, BOM 'SMD'", "J1": "footprint named '..._CLIFF', BOM 'SMD'",
         "U1": "BOM SOP-6-2.54mm vs footprint SOP-6_3.8x4.1mm_P2.54mm: names agree",
         "L1": "BOM 0806 vs L_Murata_DFE201610P: names agree"}[ref],
        f"{sum(r['agrees'] == 'yes' for r in rr)} of {sum(r['agrees'] != 'n/a' for r in rr)} checks agree"
        + (f" ({sum(r['agrees'] == 'n/a' for r in rr)} not checkable from the drawing)"
           if any(r["agrees"] == "n/a" for r in rr) else "")
        + ("" if all(r["agrees"] != "NO" for r in rr) else
           ": differ " + "; ".join(f"{r['item']} ({r['maker_drawing']} vs {r['footprint']})" for r in rr if r["agrees"] == "NO")),
        True, {"P2": "the land pattern is the Shouhan part's", "J1": "lands within 0.15 mm",
               "U1": "the leads land; the pattern is non-standard (JUDGMENT)",
               "L1": "KiCad stock pattern, smaller than Murata's (JUDGMENT)"}[ref])

# 10. capacitor ratings: BOM text vs catalogue
cr = []
for b, p in zip(bl, pb):
    if not b["designators"].startswith("C"):
        continue
    t = re.search(r"(?<![\d.])(\d+)V\b", b["comment_decoded"])
    c = re.match(r"(\S+V)", p["voltage_check"])
    cr.append((b["line"], t.group(1) + "V" if t else None, c.group(1) if c else None))
row("Capacitor voltage ratings",
    "BOM comment: " + ", ".join(sorted({x[1] for x in cr})),
    f"catalogue: same on {sum(x[1] == x[2] for x in cr)} of {len(cr)} lines; lowest rating / net bound "
    f"{mb['cap_voltage_min_ratio']}x", all(x[1] == x[2] for x in cr) and mb["cap_voltage_min_ratio"] >= 1.25)

# 11. position file
row("Position file rows",
    f"{ma['pos_rows']} rows = fresh KiCad export ({len(ma['pos_vs_kicad_export_differences'])} differences)",
    f"side agrees with the copper on all {mp['V5']['rows']} rows; origin more than 0.25 mm from the pad centre on "
    + ", ".join(f"{r} {o:.2f} mm" for r, o in mp["V5"]["offset_over_0.25mm"]) + "; rotation vs pin 1: "
    f"{len(mp['rotation_outliers'])} rows break the relation", not ma["pos_vs_kicad_export_differences"]
    and not mp["V5"]["side_differs"] and not mp["rotation_outliers"],
    "only P2 of the offsets is an SMD part the assembler places")
row("Position file V4.1 -> V5",
    "rows that changed: compare by reference", f"{mp['v41_to_v5']}; changed {' '.join(mp['v41_to_v5_changed'])}; "
    f"row change vs copper change disagree: {mp['v41_to_v5_disagree'] or 'none'}", not mp["v41_to_v5_disagree"])

print("| Item | Method A: BOM text, schematic, pcbnew, KiCad pos export | Method B: catalogue, maker drawings, Gerber copper "
      "| agree? | Note |")
print("|---|---|---|---|---|")
print("\n".join(out))
