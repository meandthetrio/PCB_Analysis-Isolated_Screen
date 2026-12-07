#!/usr/bin/env python3
"""Rev5 Pass 5, method A: signal circuits from the schematic netlist + pcbnew copper.

Usage: pass5_pcb.py SCH_NETLIST_XML PCB OUT_DIR
  SCH_NETLIST_XML  kicad-cli sch export netlist --format kicadxml of the Rev5 schematic
  PCB              rev5/WavetableController.kicad_pcb (read only)

Pin nets and pin functions come from the schematic netlist; part values from the
schematic value fields (no power rating or tolerance: the schematic carries none);
pad centres, tracks and vias per net from pcbnew. The rules are pass5_rules.py.

Writes rows.csv (one row per check), copper.csv (per signal net: track length per
layer, vias, widths), chains.csv (F-030 sums), summary.txt, metrics.json.
"""
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pass5_rules as rules  # noqa: E402

NET, PCB, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)


def sch_number(ref, v):
    """Schematic value text -> ohms / farads (same parser as pass4_parts.py)."""
    t = (v.split() or [""])[0]
    if ref.startswith("R"):
        m = re.fullmatch(r"(\d+)([RKM])(\d+)", t, re.I)
        if m:
            return float(f"{m.group(1)}.{m.group(3)}") * {"R": 1, "K": 1e3, "M": 1e6}[m.group(2).upper()]
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([RKM]?)", t, re.I)
        return float(m.group(1)) * {"": 1, "R": 1, "K": 1e3, "M": 1e6}[m.group(2).upper()] if m else None
    if ref.startswith("C"):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([PNUM]?)F", t, re.I)
        mult = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3}
        return float(m.group(1)) * mult[m.group(2).lower()] if m else None
    return None


root = ET.parse(NET).getroot()
pads, func, val = {}, {}, {}
for c in root.find("components"):
    v = sch_number(c.get("ref"), c.findtext("value") or "")
    if v is not None:
        val[c.get("ref")] = v
for n in root.find("nets"):
    name = n.get("name")
    for nd in n.findall("node"):
        k = (nd.get("ref"), nd.get("pin"))
        single = len(n.findall("node")) == 1 and name.startswith("unconnected-")
        pads[k] = "" if single else name
        func[k] = nd.get("pinfunction") or ""

board = pcbnew.LoadBoard(PCB)
TOMM = pcbnew.ToMM
xy = {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        xy[(fp.GetReference(), p.GetNumber())] = (TOMM(p.GetPosition().x), TOMM(p.GetPosition().y))

copper = {}
for t in board.GetTracks():
    n = t.GetNetname()
    d = copper.setdefault(n, {"length": 0.0, "vias": 0, "wmin": None, "wmax": None, "segs": 0, "F": 0.0, "B": 0.0})
    if t.GetClass() == "PCB_VIA":
        d["vias"] += 1
        continue
    if t.GetClass() != "PCB_TRACK":
        sys.exit(f"track class {t.GetClass()} not handled")
    L, w = TOMM(t.GetLength()), TOMM(t.GetWidth())
    d["length"] += L
    d["segs"] += 1
    d["F" if t.GetLayer() == pcbnew.F_Cu else "B"] += L
    d["wmin"] = w if d["wmin"] is None else min(d["wmin"], w)
    d["wmax"] = w if d["wmax"] is None else max(d["wmax"], w)

model = dict(pads=pads, func=func, xy=xy, val=val, power={}, tol={}, copper=copper)
rows, M = rules.evaluate(model)

with open(os.path.join(OUT, "rows.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, ["key", "group", "item", "measured", "verdict", "rule", "extra"])
    w.writeheader()
    w.writerows(rows)

# copper for every net that touches a signal part, rails and ground excluded
SIG = re.compile(r"^(J[3-8]|P[12]|U[1-4]|MK1|R([1-6]|1[2-9]|2[02-3])|C([236-9]|1[0-2])|D1|ENC.*|TAC.*)$")
nets = sorted({n for (r, p), n in pads.items() if SIG.match(r) and n and n != "GND" and not n.startswith("/+")
               and n != "Net-(U4-VDD)"}, key=rules.nat)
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

M["rows"] = len(rows)
M["verdicts"] = {v: sum(r["verdict"] == v for r in rows) for v in sorted({r["verdict"] for r in rows})}
M["signal_nets"] = len(nets)
json.dump(M, open(os.path.join(OUT, "metrics.json"), "w"), indent=1, sort_keys=True)
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("Pass 5 method A (schematic netlist + pcbnew)\n")
    for r in rows:
        fh.write(f"[{r['verdict']}] {r['key']}: {r['measured']}" + (f" ({r['extra']})" if r["extra"] else "") + "\n")
print(f"method A: {len(rows)} rows {M['verdicts']}; {len(nets)} signal nets")
