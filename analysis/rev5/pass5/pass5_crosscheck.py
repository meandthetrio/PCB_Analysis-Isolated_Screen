#!/usr/bin/env python3
"""Pass 5 cross-check: method A (schematic + pcbnew, pass5_pcb.py) against method B
(Gerber X2 + BOM/catalogue, pass5_gerber.py) on V5, and method B on the built V4.1.

Usage: pass5_crosscheck.py A_DIR B_V5_DIR B_V41_DIR > crosscheck.md
A row agrees when both methods measure the same text. Where A's verdict is n/a
because the schematic carries no power rating, the row is marked "B only".
"""
import csv
import os
import sys

A, B, C = sys.argv[1:4]


def rows(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))


a = {r["key"]: r for r in rows(A, "rows.csv")}
b = {r["key"]: r for r in rows(B, "rows.csv")}
c = {r["key"]: r for r in rows(C, "rows.csv")}
out, dis = [], 0
print("## Circuit rows\n")
print("| Item | Method A: schematic + pcbnew | Method B: Gerber X2 + BOM/catalogue (V5) | agree? | "
      "Built V4.1 (method B, no values) |")
print("|---|---|---|---|---|")
for k in b:
    ra, rb, rc = a.get(k), b[k], c.get(k)
    if ra is None:
        ok, tag = False, "**NO** (A has no row)"
    elif ra["measured"] == rb["measured"] and ra["verdict"] == rb["verdict"]:
        ok, tag = True, "yes"
    elif ra["measured"] == rb["measured"] and ra["verdict"] == "n/a":
        ok, tag = True, "B only (no rating in the schematic)"
    else:
        ok, tag = False, "**NO**"
    dis += not ok
    if rc is None:
        v41 = "row not produced (values unknown)" if k.split(".")[-1] in ("values", "headroom", "current",
                                                                          "pullup", "RA_short", "RC_rating",
                                                                          "pin_fault") else "—"
    elif rc["measured"] == rb["measured"] and rc["verdict"] == rb["verdict"]:
        v41 = "same as V5"
    else:
        v41 = f"{rc['verdict']}: {rc['measured']}"
    fa = f"{ra['verdict']}: {ra['measured']}" if ra else "—"
    fb = f"{rb['verdict']}: {rb['measured']}" + (f" *({rb['extra']})*" if rb["extra"] else "")
    print(f"| {rb['item']} | {fa} | {fb} | {tag} | {v41} |".replace("\n", " "))

ca = {r["net"]: r for r in rows(A, "copper.csv")}
cb = {r["net"]: r for r in rows(B, "copper.csv")}
cc = {r["net"]: r for r in rows(C, "copper.csv")}
same = [n for n in ca if n in cb and all(abs(float(ca[n][f] or 0) - float(cb[n][f] or 0)) < 0.002
                                         for f in ("length_mm", "F_mm", "B_mm", "wmin_mm", "wmax_mm"))
        and ca[n]["vias"] == cb[n]["vias"]]
print("\n## Copper per signal net\n")
print(f"- Method A vs method B on V5: {len(same)} of {len(ca)} nets identical in length per layer (±0.002 mm), "
      f"vias and widths; nets only in one: {sorted(set(ca) ^ set(cb)) or 'none'}")
chg = [n for n in cb if n in cc and (abs(float(cb[n]["length_mm"]) - float(cc[n]["length_mm"])) > 0.002
                                     or cb[n]["vias"] != cc[n]["vias"])]
print(f"- V4.1 vs V5 (method B): nets only on V5 {sorted(set(cb) - set(cc)) or 'none'}; only on V4.1 "
      f"{sorted(set(cc) - set(cb)) or 'none'}; changed copper: "
      + (", ".join(f"{n} {cc[n]['length_mm']} → {cb[n]['length_mm']} mm, vias {cc[n]['vias']} → {cb[n]['vias']}"
                   for n in chg) or "none"))
dis += len(ca) - len(same) + len(set(ca) ^ set(cb))
ka, kb = rows(A, "chains.csv"), rows(B, "chains.csv")
print("\n| Chain (F-030 / F-028) | A length mm | A vias | B length mm | B vias | agree? |")
print("|---|---|---|---|---|---|")
for x, y in zip(ka, kb):
    ok = x["chain"] == y["chain"] and abs(float(x["length_mm"]) - float(y["length_mm"])) < 0.005 \
        and x["vias"] == y["vias"]
    dis += not ok
    print(f"| {x['chain']} | {x['length_mm']} | {x['vias']} | {y['length_mm']} | {y['vias']} | "
          f"{'yes' if ok else '**NO**'} |")

pb = {(r["ref"], r["pin"]): r["net"] for r in rows(B, "pads.csv")}
pc = {(r["ref"], r["pin"]): r["net"] for r in rows(C, "pads.csv")}
d = sorted(k for k in set(pb) | set(pc) if pb.get(k) != pc.get(k))
print(f"\n## Pad nets V4.1 → V5 (method B)\n\n{len(d)} pads differ:\n")
for k in d:
    print(f"- {k[0]}.{k[1]}: V4.1 {pc.get(k, '(no pad)')} → V5 {pb.get(k, '(no pad)')}")
print(f"\nDisagreements between method A and method B: {dis}")
