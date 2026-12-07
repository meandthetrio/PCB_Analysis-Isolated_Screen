#!/usr/bin/env python3
"""Summarise a kicad-cli ERC + DRC JSON pair into the Pass 0 baseline tables.

Usage: summarize_baseline.py ERC_JSON DRC_JSON

Prints counts by (type, severity), every error-severity item with its
location and the items it names, every schematic-parity issue, and every
unconnected item. Library-link warnings (Trey's private libs) are counted but
not listed, per CLAUDE.md they are known noise."""
import collections
import json
import sys

erc = json.load(open(sys.argv[1]))
drc = json.load(open(sys.argv[2]))


def items(v):
    return "; ".join(
        f"{i.get('description', '')} @({i['pos']['x']:.2f},{i['pos']['y']:.2f})" if "pos" in i
        else i.get("description", "")
        for i in v.get("items", []))


def table(title, vs):
    c = collections.Counter((v["type"], v["severity"]) for v in vs)
    print(f"\n## {title}: {sum(c.values())} total, "
          f"{sum(n for (t, s), n in c.items() if s == 'error')} error-severity")
    for (t, s), n in c.most_common():
        print(f"  {n:4d}  {t} ({s})")


erc_v = [v for sh in erc["sheets"] for v in sh["violations"]]
table("ERC", erc_v)
print("\n### ERC error-severity items")
for v in erc_v:
    if v["severity"] == "error":
        print(f"  [{v['type']}] {v['description']} :: {items(v)}")

table("DRC", drc["violations"])
print("\n### DRC error-severity items")
for v in drc["violations"]:
    if v["severity"] == "error":
        print(f"  [{v['type']}] {v['description']} :: {items(v)}")

par = drc.get("schematic_parity", [])
print(f"\n### Schematic parity: {len(par)}")
for v in par:
    print(f"  [{v['type']}] {v['description']} :: {items(v)}")

unc = drc.get("unconnected_items", [])
print(f"\n### Unconnected items: {len(unc)}")
for v in unc:
    print(f"  {v['description']} :: {items(v)}")
