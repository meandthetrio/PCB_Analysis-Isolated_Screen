#!/usr/bin/env python3
"""Summarise a Pass 1 DRC JSON: counts by (type, rule) and every fab-relevant
item. Silk, text and library-link categories are counted but not listed
(silk is Pass 6; library warnings are known noise).

Usage: summarize_drc.py DRC_JSON"""
import collections
import json
import re
import sys

d = json.load(open(sys.argv[1]))
QUIET = ("silk", "lib_footprint", "text_", "footprint_type")


def rule_of(v):
    m = re.search(r"rule '([^']+)'", v["description"])
    return m.group(1) if m else ""


c = collections.Counter((v["type"], rule_of(v)) for v in d["violations"])
print("## Counts (type, rule)")
for (t, r), n in sorted(c.items()):
    print(f"  {n:4d}  {t}  {r}")
print("\n## Fab-relevant items")
for v in d["violations"]:
    if v["type"].startswith(QUIET):
        continue
    items = " | ".join(
        f"{i['description']} @({i['pos']['x']:.3f},{i['pos']['y']:.3f})" for i in v["items"])
    print(f"  [{v['type']}] {v['description']} :: {items}")
print(f"\n## Unconnected: {len(d.get('unconnected_items', []))}")
