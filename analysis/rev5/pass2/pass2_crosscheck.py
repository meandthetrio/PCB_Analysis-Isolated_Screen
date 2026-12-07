#!/usr/bin/env python3
"""Pass 2 cross-check: pcbnew + schematic (pass2_power.py) vs V5 Gerbers
(pass2_gerber.py), with the built V4.1 Gerbers alongside.

Usage: pass2_crosscheck.py A_DIR V5_DIR V41_DIR DRC_JSON > crosscheck.md
  A_DIR     pass2_power.py output (Rev5 pcb + schematic netlist)
  V5_DIR    pass2_gerber.py output on rev5/ManifoldGerbs_V5
  V41_DIR   pass2_gerber.py output on rev5/prior_V4.1/ManifoldGerbs_V4.1
  DRC_JSON  Pass 1 DRC run (analysis/rev5/pass1/results/drc/drc_jlc_hard.json),
            for KiCad's own starved-thermal list
"""
import csv
import json
import math
import os
import re
import sys

A, V5, V41, DRC = sys.argv[1:5]
out = []


def rows(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))


def row(item, a, b, c, ok, note=""):
    out.append(f"| {item} | {a} | {b} | {c} | {'yes' if ok else '**NO**'} | {note} |")


# 1. copper per net
ca = {r["net"]: r for r in rows(A, "rail_copper.csv")}
cb = {r["net"]: r for r in rows(V5, "rail_copper.csv")}
cc = {r["net"]: r for r in rows(V41, "rail_copper.csv")}
for net in ca:
    a, b, c = ca[net], cb.get(net), cc.get(net)
    fa = f"F {a['len_F_mm']} / B {a['len_B_mm']} mm, min {a['min_width_mm']}, vias {a['vias']}"
    fb = f"F {b['len_F_mm']} / B {b['len_B_mm']} mm, min {b['min_width_mm']}, vias {b['vias']}" if b else "—"
    fc = f"F {c['len_F_mm']} / B {c['len_B_mm']} mm, min {c['min_width_mm']}, vias {c['vias']}" if c else "—"
    ok = bool(b) and all(abs(float(a[k]) - float(b[k])) < 0.01 for k in ("len_F_mm", "len_B_mm")) \
        and float(a["min_width_mm"]) == float(b["min_width_mm"]) and int(a["vias"]) == int(b["vias"])
    row(f"Copper on `{net}`", fa, fb, fc, ok, "same on V4.1" if c and fb == fc else ("V4.1 differs" if c else ""))

# 2. paths
pa = {(r["net"], r["from"], r["to"]): r for r in rows(A, "paths.csv")}
pb = {(r["net"], r["from"], r["to"]): r for r in rows(V5, "paths.csv")}
pc = {(r["net"], r["from"], r["to"]): r for r in rows(V41, "paths.csv")}
bad = [k for k in pa if k not in pb or pb[k]["note"] or abs(float(pa[k]["R_mohm"]) - float(pb[k]["R_mohm"])) > 0.01
       or abs(float(pa[k]["length_mm"]) - float(pb[k]["length_mm"])) > 0.002]
same41 = [k for k in pa if k in pc and not pc[k]["note"] and abs(float(pa[k]["R_mohm"]) - float(pc[k]["R_mohm"])) < 0.01]
row("Copper paths (length, resistance, narrowest width, vias) from each rail's source pad",
    f"{len(pa)} paths", f"{len(pa) - len(bad)} agree within 0.01 mohm / 0.002 mm",
    f"{len(same41)} identical; differ: " + ", ".join(f"{k[2]} ({pc[k]['note'] or pc[k]['R_mohm'] + ' mohm'})"
                                               for k in pa if k in pc and k not in same41),
    not bad, "; ".join(f"{k}" for k in bad))

# 3. decoupling centre distances from Gerber pad flashes
cent = {r["pad"]: (float(r["x_mm"]), float(r["y_mm"])) for r in rows(V5, "pad_centres.csv")}
da = rows(A, "decoupling.csv")
worst = 0.0
for r in da:
    d = math.dist(cent[r["power_pin"]], cent[r["cap_pad"]])
    worst = max(worst, abs(d - float(r["centre_dist_mm"])))
near = {}
for r in da:
    if r["power_pin"] not in near or float(r["centre_dist_mm"]) < float(near[r["power_pin"]]["centre_dist_mm"]):
        near[r["power_pin"]] = r
row("Power pin → nearest same-net capacitor (centre distance)",
    "; ".join(f"{p} {r['cap_pad']} {float(r['centre_dist_mm']):.2f}" for p, r in near.items()),
    f"{len(da)} pairs re-measured from pad flashes; max difference {worst:.4f} mm", "", worst < 0.002)

# 4. thermals
ta = {(r["pad"], r["layer"]): r["spokes"] for r in rows(A, "thermals.csv")}
tb = {(r["pad"], r["layer"]): r["spokes"] for r in rows(V5, "thermals.csv")}
tc = {(r["pad"], r["layer"]): r["spokes"] for r in rows(V41, "thermals.csv")}
low = lambda t: sorted(k for k, v in t.items() if v.isdigit() and int(v) < 2)
diff = {k: (ta.get(k), tb.get(k)) for k in set(ta) | set(tb) if ta.get(k) != tb.get(k)}
row("GND pad connections to the pour: spoke count per pad and layer",
    f"{len(ta)} pad-layers, {len(low(ta))} with < 2 spokes", f"{len(tb)} pad-layers, {len(low(tb))} with < 2 spokes",
    f"{len(low(tc))} with < 2 spokes; not on V4.1: {sorted(set(low(ta)) - set(low(tc)))}",
    not diff, f"differences {diff}" if diff else "every count identical")
drc = set()
for v in json.load(open(DRC))["violations"]:
    if v["type"] == "starved_thermal":
        for it in v["items"]:
            m = re.match(r"(?:PTH )?[Pp]ad (\S+) \[GND\] of (\S+)", it["description"])
            if m:
                drc.add(f"{m.group(2)}.{m.group(1)}")
geo = {k[0] for k in low(ta)}
tr = {r["pad"]: r["gnd_track_far_ends"] for r in rows(A, "thermals.csv")}
row("KiCad DRC `starved_thermal` (Pass 1) vs geometric < 2 spokes",
    f"DRC: {len(drc)}", f"geometric: {len(geo)}",
    "", drc <= geo,
    "extra in geometric list, each with a GND track: "
    + ", ".join(f"{p} ({tr.get(p, '')})" for p in sorted(geo - drc)))

# 5. LED drive topology from Gerber pad nets
na = {r["led"] + " " + r["colour"]: r for r in rows(A, "led_drive.csv")}
gn5 = {r["pad"]: r["net"] for r in rows(V5, "led_nets.csv")}
gn41 = {r["pad"]: r["net"] for r in rows(V41, "led_nets.csv")}


def chain(gn, r):
    """Re-derive the LED chain from Gerber pad nets only."""
    an, ca_, rr, q, rb = r["anode_pad"], r["cathode_pad"], r["anode_R"], r["Q"], r["base_R"]
    ok = (gn[an] == gn[f"{rr}.1"] or gn[an] == gn[f"{rr}.2"])
    far = gn[f"{rr}.2"] if gn[an] == gn[f"{rr}.1"] else gn[f"{rr}.1"]
    ok &= far == "/+9V_FLAG" and gn[ca_] == gn[f"{q}.3"] and gn[f"{q}.2"] == "GND"
    base = gn[f"{q}.1"]
    gpio = gn[f"{rb}.1"] if gn[f"{rb}.2"] == base else gn[f"{rb}.2"]
    return ok and gpio == r["gpio_net"]


ok5 = [k for k, r in na.items() if chain(gn5, r)]
ok41 = [k for k, r in na.items() if chain(gn41, r)]
row("LED chain per die: GPIO → 1 k → Q base; Q E = GND; Q C → LED odd pad; LED even pad → R → /+9V_FLAG",
    f"{len(na)} dies (schematic netlist)", f"{len(ok5)} of {len(na)} re-derived from pad nets",
    f"{len(ok41)} of {len(na)}", len(ok5) == len(na))

print("| Item | pcbnew + schematic (Rev5) | V5 Gerbers | V4.1 Gerbers (built) | agree? | Note |")
print("|---|---|---|---|---|---|")
print("\n".join(out))
