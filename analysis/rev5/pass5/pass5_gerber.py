#!/usr/bin/env python3
"""Rev5 Pass 5, method B: signal circuits from the fab Gerbers + BOM part numbers.

Usage: pass5_gerber.py GERBER_DIR OUT_DIR [BOM_XLS CATALOGUE_JSON]
  GERBER_DIR      rev5/ManifoldGerbs_V5 or rev5/prior_V4.1/ManifoldGerbs_V4.1
  BOM_XLS         rev5/Manifold_BOM_Rev5.xls (designator -> JLCPCB/LCSC number)
  CATALOGUE_JSON  analysis/rev5/pass4/catalogue/lcsc_parts.json (LCSC number -> value)

Pin nets, pin functions and pad centres come from the copper layers' X2 pad
attributes (%TO.P, %TO.N); tracks and vias per net from the copper draws and
ViaPad flashes. Part values come from the BOM's LCSC number and the catalogue's
Resistance / Capacitance / Power / Tolerance, never from the schematic or the
.kicad_pcb. Without a BOM (V4.1: none was supplied) value-dependent rows are n/a.
The rules are pass5_rules.py; outputs as pass5_pcb.py, plus pads.csv (every pad's net).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import pass5_rules as rules  # noqa: E402
from gerber_x2 import func_kind, parse_gerber  # noqa: E402

GDIR, OUT = sys.argv[1:3]
BOM, CAT = (sys.argv[3:5] + [None, None])[:2]
os.makedirs(OUT, exist_ok=True)

pads, func, xy = {}, {}, {}
copper = {}


def cu(n):
    return copper.setdefault(n, {"length": 0.0, "vias": 0, "wmin": None, "wmax": None, "segs": 0, "F": 0.0, "B": 0.0})


for L in ("F_Cu", "B_Cu"):
    for o in parse_gerber(os.path.join(GDIR, f"WavetableController-{L}.gbr")):
        k = func_kind(o["func"])
        if k == "pad" and o["pad"]:
            f = o["pad"].split(",")
            key = (f[0], f[1])
            net = o["net"] or ""
            if key in pads and pads[key] != net:
                sys.exit(f"pad {key} on two nets: {pads[key]} / {net}")
            pads[key] = net
            func[key] = f[2] if len(f) > 2 else ""
            if key not in xy:
                c = o["at"] if o["kind"] == "flash" else (o["geom"].centroid.x, o["geom"].centroid.y)
                xy[key] = (round(c[0], 6), round(c[1], 6))
        elif k == "via" and o["kind"] == "flash" and L == "F_Cu":
            cu(o["net"] or "")["vias"] += 1
        elif k == "track" and o["kind"] == "draw":
            d = cu(o["net"] or "")
            Ln, w = o["line"].length, o["width"]
            d["length"] += Ln
            d["segs"] += 1
            d["F" if L == "F_Cu" else "B"] += Ln
            d["wmin"] = w if d["wmin"] is None else min(d["wmin"], w)
            d["wmax"] = w if d["wmax"] is None else max(d["wmax"], w)

val, power, tol = {}, {}, {}
if BOM:
    import xlrd

    MULT = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6}

    def cat_number(text, unit):
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([pnuµμmkKM]?)" + unit + r"\s*", text or "")
        return float(m.group(1)) * MULT[m.group(2)] if m else None

    cat = {p["lcsc"]: p for p in json.load(open(CAT))["parts"]}
    sh = xlrd.open_workbook(BOM).sheet_by_index(0)
    hdr = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
    for r in range(1, sh.nrows):
        pn = str(sh.cell_value(r, hdr.index("JLCPCB Part #"))).strip()
        refs = [x.strip() for x in str(sh.cell_value(r, hdr.index("Designator"))).split(",") if x.strip()]
        a = cat[pn]["attributes"]
        for ref in refs:
            v = cat_number(a.get("Resistance"), "Ω") if ref.startswith("R") else \
                cat_number(a.get("Capacitance"), "F") if ref.startswith("C") else None
            if v is not None:
                val[ref] = v
            if a.get("Power(Watts)"):
                power[ref] = cat_number(a["Power(Watts)"], "W")
            if a.get("Tolerance"):
                tol[ref] = a["Tolerance"]

model = dict(pads=pads, func=func, xy=xy, val=val, power=power, tol=tol, copper=copper)
rows, M = rules.evaluate(model)

with open(os.path.join(OUT, "rows.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, ["key", "group", "item", "measured", "verdict", "rule", "extra"])
    w.writeheader()
    w.writerows(rows)

SIG = re.compile(r"^(J[3-8]|P[12]|U[1-4]|MK1|R([1-6]|1[2-9]|2[02-3])|C([236-9]|1[0-2])|D1|ENC.*|TAC.*)$")
nets = sorted({n for (r, p), n in pads.items() if SIG.match(r) and n and n not in ("GND", "N/C")
               and not n.startswith(("/+", "unconnected-")) and n != "Net-(U4-VDD)"}, key=rules.nat)
with open(os.path.join(OUT, "copper.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["net", "length_mm", "F_mm", "B_mm", "vias", "segments", "wmin_mm", "wmax_mm"])
    for n in nets:
        d = copper.get(n, {"length": 0.0, "vias": 0, "wmin": None, "wmax": None, "segs": 0, "F": 0.0, "B": 0.0})
        w.writerow([n, f"{d['length']:.3f}", f"{d['F']:.3f}", f"{d['B']:.3f}", d["vias"], d["segs"],
                    "" if d["wmin"] is None else f"{d['wmin']:.3f}", "" if d["wmax"] is None else f"{d['wmax']:.3f}"])
with open(os.path.join(OUT, "chains.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["chain", "nets", "length_mm", "vias", "missing_nets"])
    for name, ns in rules.chains().items():
        have = [n for n in ns if n in copper]
        w.writerow([name, " ".join(ns), f"{sum(copper[n]['length'] for n in have):.3f}",
                    sum(copper[n]["vias"] for n in have), " ".join(n for n in ns if n not in copper)])

with open(os.path.join(OUT, "pads.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "pin", "net", "function", "x_mm", "y_mm"])
    for (r, p) in sorted(pads, key=lambda k: (rules.nat(k[0]), rules.nat(k[1]))):
        w.writerow([r, p, pads[(r, p)], func[(r, p)], f"{xy[(r, p)][0]:.4f}", f"{xy[(r, p)][1]:.4f}"])

M["rows"] = len(rows)
M["verdicts"] = {v: sum(r["verdict"] == v for r in rows) for v in sorted({r["verdict"] for r in rows})}
M["signal_nets"] = len(nets)
M["values_from_bom"] = len(val)
json.dump(M, open(os.path.join(OUT, "metrics.json"), "w"), indent=1, sort_keys=True)
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write(f"Pass 5 method B (Gerber X2{' + BOM/catalogue values' if BOM else ', no values'}): {GDIR}\n")
    for r in rows:
        fh.write(f"[{r['verdict']}] {r['key']}: {r['measured']}" + (f" ({r['extra']})" if r["extra"] else "") + "\n")
print(f"method B {GDIR}: {len(rows)} rows {M['verdicts']}; {len(nets)} signal nets; {len(val)} values")
