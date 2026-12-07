#!/usr/bin/env python3
"""Pass 3 cross-check: KiCad (pass3_pcb.py + DRC) vs fab files (pass3_gerber.py),
with the built V4.1 Gerbers alongside.

Usage: pass3_crosscheck.py A_DIR A_REFILL_DIR V5_DIR V41_DIR DRC_JSON DRC_REFILL_JSON > crosscheck.md
  A_DIR            pass3_pcb.py on the Rev5 pcb as stored
  A_REFILL_DIR     pass3_pcb.py with --refill (every zone refilled in memory)
  V5_DIR, V41_DIR  pass3_gerber.py on rev5/ManifoldGerbs_V5 and prior_V4.1/ManifoldGerbs_V4.1
  DRC_JSON         Pass 1 DRC of the pcb as stored (analysis/rev5/pass1/results/drc/drc_jlc_hard.json)
  DRC_REFILL_JSON  KiCad DRC of the refilled scratch copy
"""
import csv
import json
import os
import sys

A, AR, V5, V41, DRC, DRCR = sys.argv[1:7]
out = []


def js(d):
    return json.load(open(os.path.join(d, "metrics.json")))


def rows(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))


def row(item, a, b, c, ok, note=""):
    out.append(f"| {item} | {a} | {b} | {c} | {'yes' if ok else '**NO**'} | {note} |")


ma, mr, m5, m41 = js(A), js(AR), js(V5), js(V41)
d, dr = json.load(open(DRC)), json.load(open(DRCR))


def opens_txt(op):
    return "; ".join(f"{n}: " + " / ".join(f"{len(g)} pads" if len(g) > 3 else " ".join(g) for g in gl)
                     for n, gl in op) or "none"


# 1. pin-level net assignment
pa = rows(A, "pin_nets.csv")
diff_a = [r for r in pa if r["status"] == "DIFFERENT"]
pcb_only = {f"{r['ref']}.{r['pin']}" for r in pa if r["status"] == "pcb only"}
sch_only = {f"{r['ref']}.{r['pin']}" for r in pa if r["status"] == "schematic only"}
d5 = m5["x2_vs_sch_pin_net_differences"]
b_nc = {x[0] for x in d5 if x[2] is None and x[1] in ("N/C", "")}
b_unnum = {x[:-1] for x in b_nc if x.endswith(".")}  # unnumbered pads: X2 label "REF." (pin empty)
b_pcb_only = b_nc - {x + "." for x in b_unnum}
a_unnum = {r for r, _, _ in ma["unnumbered_pads"]}
b_sch_only = {x[0] for x in d5 if x[1] is None}
b_other = [x for x in d5 if x[0] not in b_nc | b_sch_only]
d41 = m41["x2_vs_sch_pin_net_differences"]
d41_other = [x for x in d41 if not (x[2] is None and x[1] in ("N/C", "")) and x[1] is not None]
row("Pad net = schematic net, pin by pin",
    f"{ma['pin_status'].get('same', 0)} same, {len(diff_a)} different; pcb-only pads {len(pcb_only)}, schematic-only pins "
    f"{len(sch_only)}",
    f"X2 pad net vs schematic: {len(b_other)} different; N/C pads with no pin {len(b_pcb_only)} (+ unnumbered on "
    f"{' '.join(sorted(b_unnum))}); pins with no pad {len(b_sch_only)}",
    f"vs the Rev5 schematic: {len(d41_other)} pads differ (V4.1 predates the audio-output rework): "
    + ", ".join(sorted({x[0].split('.')[0] for x in d41_other})),
    not diff_a and not b_other and pcb_only == b_pcb_only and sch_only == b_sch_only and a_unnum == b_unnum,
    "pcb-only = " + " ".join(sorted(pcb_only)) + "; schematic-only = " + " ".join(sorted(sch_only))
    + f"; unnumbered copper pads (A) on {' '.join(sorted(a_unnum))}")

# 2. partition
row("Schematic nets vs pcb nets as pin sets (names ignored)",
    f"split {len(ma['sch_nets_split_on_pcb'])}, merged {len(ma['pcb_nets_merging_sch_nets'])}",
    "X2 net names equal the schematic's on every common pin (row above), so the partitions are equal", "",
    not ma["sch_nets_split_on_pcb"] and not ma["pcb_nets_merging_sch_nets"] and not b_other)

# 3. opens
row("Opens: a net's pads in more than one piece of copper",
    f"stored fill: {opens_txt(ma['opens'])}; refilled: {opens_txt(mr['opens'])}",
    f"schematic intent: {opens_txt(m5['sch_opens'])}; X2 intent: {opens_txt(m5['x2_opens'])}",
    f"X2 intent: {opens_txt(m41['x2_opens'])}",
    [n for n, _ in ma["opens"]] == [n for n, _ in m5["sch_opens"]] == [n for n, _ in m5["x2_opens"]]
    and ma["opens"][0][1][-1] == m5["sch_opens"][0][1][-1] if ma["opens"] else not m5["sch_opens"],
    "the lone piece is C4.2 in both methods; KiCad DRC: "
    f"{len(d['unconnected_items'])} unconnected item (stored), {len(dr['unconnected_items'])} (refilled), "
    "both 'Zone [GND] … Zone [GND]'")

# 4. shorts
drc_shorts = [v for v in d["violations"] if v["type"] in ("shorting_items", "clearance") and
              any("[" in i["description"] for i in v["items"]) and v["type"] == "shorting_items"]
row("Shorts: one piece of copper holding pads of two nets",
    f"KiCad DRC shorting_items: {len(drc_shorts)}",
    f"schematic intent {len(m5['sch_shorts'])}, X2 intent {len(m5['x2_shorts'])}",
    f"X2 intent {len(m41['x2_shorts'])}", not drc_shorts and not m5["sch_shorts"] and not m5["x2_shorts"])

# 5. floating copper
row("Copper with no pad (floating islands, orphan tracks or vias)",
    f"{len(ma['floating_groups'])} groups", f"{len(m5['floating_pieces'])} pieces", f"{len(m41['floating_pieces'])} pieces",
    len(ma["floating_groups"]) == len(m5["floating_pieces"]) == 0)

# 6. GND pour islands
isl_a = sorted(ma["gnd_zone_islands"], key=lambda r: r[1])
isl_r = sorted(mr["gnd_zone_islands"], key=lambda r: r[1])
lone_a = [r for r in isl_a if r[3] == 1]
g5 = m5["gnd_pieces"]
lone_b = [p for p in g5 if p[1] == 1]
row("GND pour: islands, and the one that reaches only C4.2",
    f"{len(isl_a)} islands (stored), {len(isl_r)} (refilled); lone island {lone_a[0][0]} {lone_a[0][1]} mm2, bbox {lone_a[0][2]}"
    if lone_a else f"{len(isl_a)} islands, none alone",
    f"{sum(p[3] for p in g5)} pour regions in {len(g5)} pieces; lone piece: pads {lone_b[0][2]}, {lone_b[0][4]} mm2, bbox "
    f"{lone_b[0][5]}" if lone_b else f"{len(g5)} pieces",
    f"{sum(p[3] for p in m41['gnd_pieces'])} pour regions in {len(m41['gnd_pieces'])} piece: C4.2 on the main pour",
    bool(lone_a) and bool(lone_b) and abs(lone_a[0][1] - lone_b[0][4]) < 0.02 and len(isl_a) == sum(p[3] for p in g5)
    and [r[1] for r in isl_a] == [r[1] for r in isl_r],
    "a fresh fill gives the same islands, so the stored fill is current")

# 7. vias
va = sorted((r[0], r[2]) for r in ma["vias_one_layer"])
vb = sorted((r[0], "B.Cu" if r[4] else "F.Cu") for r in m5["vias_one_layer"])
v41 = sorted((r[0], "B.Cu" if r[4] else "F.Cu") for r in m41["vias_one_layer"])
dv = [i["description"] for v in d["violations"] if v["type"] == "via_dangling" for i in v["items"]]
row("Vias that meet copper on one layer only",
    f"{ma['vias']} vias; " + ", ".join(f"{n} ({l} only)" for n, l in va),
    f"{m5['vias']} via flashes; " + ", ".join(f"{n} ({l} only)" for n, l in vb),
    f"{m41['vias']} via flashes; " + ", ".join(f"{n} ({l} only)" for n, l in v41),
    va == vb, f"KiCad DRC via_dangling: {len(dv)}")

# 8-10. carry-forwards
pc5 = {r["pad"]: r for r in rows(V5, "pad_nets.csv")}
pc41 = {r["pad"]: r for r in rows(V41, "pad_nets.csv")}
grp = {r["net"]: r for r in rows(A, "copper_groups.csv") if r["group"] == "0"}


def same_piece(pc, a, b):
    return a in pc and b in pc and pc[a]["piece"] and pc[a]["piece"] == pc[b]["piece"]


for net, a, b in (("/ENCL_CLICK", "A1.22", "ENCL1.S1"), ("/ENCR_CLICK", "A1.29", "ENCR1.S1")):
    g = grp.get(net, {})
    row(f"F-007: `{net}` {a} ↔ {b}",
        f"one copper group: {g.get('pads', '')} ({g.get('tracks', '?')} tracks, {g.get('vias', '?')} vias)",
        f"same piece: {same_piece(pc5, a, b)}", f"same piece: {same_piece(pc41, a, b)}",
        bool(g) and g.get("pads") == f"{a} {b}" and same_piece(pc5, a, b))
led2 = [r for r in pa if r["ref"] == "LED2"]
row("F-014: LED2 pad nets = schematic",
    f"{sum(r['status'] == 'same' for r in led2)} of {len(led2)} pins same",
    f"{sum(1 for x in d5 if x[0].startswith('LED2.'))} LED2 differences",
    f"{sum(1 for x in d41 if x[0].startswith('LED2.'))} LED2 differences vs the Rev5 schematic",
    all(r["status"] == "same" for r in led2) and not any(x[0].startswith("LED2.") for x in d5))
sp5 = [p for p, r in pc5.items() if r["piece"] == pc5["P1.10"]["piece"]]
sp41 = [p for p, r in pc41.items() if r["piece"] == pc41.get("P1.10", {}).get("piece")]
row("F-022: P1.10 DET_A (`/SWA`) reaches nothing; P1.9 DET_B on GND",
    f"/SWA single-pin: {'/SWA' in ma['single_pin_sch']}; P1.9 = " + [r['pcb_net'] for r in pa if r['ref'] == 'P1' and r['pin'] == '9'][0],
    f"P1.10's piece holds {sp5}; P1.9 X2 net {pc5['P1.9']['x2_net']}",
    f"P1.10's piece holds {sp41}; P1.9 {pc41['P1.9']['x2_net']}",
    "/SWA" in ma["single_pin_sch"] and sp5 == ["P1.10"])
row("Pads with no net: any touching net copper?",
    f"{len(pcb_only)} numbered pads with no pin and no net, {len(ma['unnumbered_pads'])} unnumbered (anchors); "
    "KiCad DRC clearance/shorting checks cover them",
    f"{len(m5['no_net_pads'])} N/C pads; touching net copper: {[r for r in m5['no_net_pads'] if r[2]]}",
    f"{len(m41['no_net_pads'])} N/C pads; touching: {[r for r in m41['no_net_pads'] if r[2]]}",
    not [r for r in m5["no_net_pads"] if r[2]])

print("| Item | KiCad: schematic netlist + pcbnew + DRC (Rev5) | V5 Gerbers (copper merged, nets ignored) | "
      "V4.1 Gerbers (built) | agree? | Note |")
print("|---|---|---|---|---|---|")
print("\n".join(out))
