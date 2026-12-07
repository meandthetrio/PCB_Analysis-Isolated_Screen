#!/usr/bin/env python3
"""Rev5 Pass 3, method B: copper connectivity rebuilt from the fab files alone.

Usage: pass3_gerber.py GERBER_DIR OUT_DIR [SCH_NETLIST_XML]
  GERBER_DIR       rev5/ManifoldGerbs_V5 or rev5/prior_V4.1/ManifoldGerbs_V4.1
  OUT_DIR          scratch directory
  SCH_NETLIST_XML  optional: the Rev5 schematic netlist, used as a second intent

No pcbnew. All copper on F.Cu and B.Cu is merged per layer without looking at
net names, so the pieces it falls into are what the etched board connects;
plated holes (vias and component holes, from the PTH drill file) join the two
layers where they pass through copper on both. Then the pad flashes (X2 %TO.P
ref,pin and %TO.N net) are placed in those pieces and compared with an intent:
  - the Gerber's own pad net attributes (always), and
  - the schematic netlist (when given).
An intent net whose pins land in more than one piece is an open; a piece that
holds pins of more than one intent net is a short.
Writes:
  pad_nets.csv      every pad: X2 net, schematic net, copper piece
  pieces.csv        every copper piece: layers, pads, X2 nets of its objects, area
  vias.csv          every via flash: whether it touches other copper on each layer
  summary.txt, metrics.json
"""
import collections
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET

from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import NO_NET, func_kind, pad_label, parse_drill, parse_gerber  # noqa: E402

GDIR, OUT = sys.argv[1:3]
NETXML = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
PFX = os.path.join(GDIR, "WavetableController-")
S, M = [], {}


def say(*a):
    s = " ".join(str(x) for x in a)
    S.append(s)
    print(s)


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


cu = {l: parse_gerber(PFX + f + ".gbr") for l, f in (("F", "F_Cu"), ("B", "B_Cu"))}
holes = parse_drill(PFX + "PTH.drl", True)
for l, objs in cu.items():
    for o in objs:
        o["layer"] = l
        k = func_kind(o["func"])
        if o["kind"] == "region":
            k = "pad" if o["pad"] else ("zone" if k == "track" else k)
        o["ck"] = k
        o["lab"] = pad_label(o["pad"])
        o["net"] = o["net"] or ""
say(f"# Pass 3 method B: {os.path.relpath(GDIR)}")
say("objects: " + ", ".join(f"{l}.Cu {len(o)}" for l, o in cu.items()) + f"; plated holes {len(holes)}")

# 1. pieces of copper per layer, nets ignored
islands = {}
for l, objs in cu.items():
    u = unary_union([o["geom"] for o in objs])
    islands[l] = list(getattr(u, "geoms", [u]))
    tree = STRtree(islands[l])
    for o in objs:
        p = o["geom"].representative_point()
        hit = [int(i) for i in tree.query(p, predicate="intersects")]
        if len(hit) != 1:
            sys.exit(f"object on {l} maps to {len(hit)} islands")
        o["isl"] = (l, hit[0])
say("copper islands: " + ", ".join(f"{l}.Cu {len(v)}" for l, v in islands.items()))

parent = {}


def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def join(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb


for l in islands:
    for i in range(len(islands[l])):
        find((l, i))
trees = {l: STRtree(v) for l, v in islands.items()}
hole_rows = []
for h in holes:
    p = Point(h["center"])
    hit = {l: [int(i) for i in trees[l].query(p, predicate="intersects")] for l in islands}
    if hit["F"] and hit["B"]:
        join(("F", hit["F"][0]), ("B", hit["B"][0]))
    hole_rows.append((h, hit))
M["plated_holes_joining_layers"] = sum(1 for _, hit in hole_rows if hit["F"] and hit["B"])
M["plated_holes_one_layer"] = [[h["kind"], round(h["center"][0], 3), round(h["center"][1], 3),
                                "F" if hit["F"] else "B"] for h, hit in hole_rows if bool(hit["F"]) != bool(hit["B"])]
M["plated_holes_no_copper"] = [[h["kind"], round(h["center"][0], 3), round(h["center"][1], 3)]
                               for h, hit in hole_rows if not hit["F"] and not hit["B"]]

piece = {}  # island -> piece id
for k in parent:
    piece[k] = find(k)
pid = {r: i for i, r in enumerate(sorted(set(piece.values())))}
members = collections.defaultdict(list)
for objs in cu.values():
    for o in objs:
        o["piece"] = pid[piece[o["isl"]]]
        members[o["piece"]].append(o)
say(f"connected copper pieces (both layers): {len(pid)}")

# 2. pads and intents
pad_piece = collections.defaultdict(set)
pad_x2 = collections.defaultdict(set)
for objs in cu.values():
    for o in objs:
        if o["ck"] == "pad" and o["lab"]:
            pad_piece[o["lab"]].add(o["piece"])
            pad_x2[o["lab"]].add(o["net"])
sch = {}
if NETXML:
    root = ET.parse(NETXML).getroot()
    for n in root.find("nets"):
        for x in n.findall("node"):
            sch[f"{x.get('ref')}.{x.get('pin')}"] = n.get("name")


def check(intent, name):
    nets = collections.defaultdict(set)
    for lab, n in intent.items():
        if n not in NO_NET and not n.startswith("unconnected-"):
            nets[n].add(lab)
    opens, shorts = [], []
    for n, labs in sorted(nets.items()):
        ps = collections.defaultdict(list)
        for lab in labs:
            for p in pad_piece.get(lab, ()):
                ps[p].append(lab)
        if len(ps) > 1:
            opens.append((n, sorted((sorted(v) for v in ps.values()), key=lambda v: (-len(v), v))))
    by_piece = collections.defaultdict(set)
    for lab, n in intent.items():
        if n not in NO_NET and not n.startswith("unconnected-"):
            for p in pad_piece.get(lab, ()):
                by_piece[p].add(n)
    for p, ns in by_piece.items():
        if len(ns) > 1:
            shorts.append((p, sorted(ns)))
    missing = sorted(lab for lab in intent if lab not in pad_piece and intent[lab]
                     and not intent[lab].startswith("unconnected-"))
    M[f"{name}_opens"], M[f"{name}_shorts"], M[f"{name}_pins_without_pad"] = opens, shorts, missing
    say(f"\n## Intent = {name}: {len(nets)} nets with pins; opens {len(opens)}, shorts {len(shorts)}")
    for n, groups in opens:
        for g in groups:
            say(f"    OPEN {n}: piece with {len(g)} pads: {' '.join(g) if len(g) <= 10 else ' '.join(g[:10]) + ' ...'}")
    for p, ns in shorts:
        say(f"    SHORT piece {p}: {ns}")
    if missing:
        say(f"    intent pins with no pad flash: {missing}")


x2_intent = {lab: (sorted(ns - set(NO_NET))[0] if ns - set(NO_NET) else "N/C") for lab, ns in pad_x2.items()}
multi = {lab: ns for lab, ns in pad_x2.items() if len(ns - set(NO_NET)) > 1}
if multi:
    say(f"pads flashed with more than one net: {multi}")
check(x2_intent, "x2")
if sch:
    check(sch, "sch")
    diff = sorted((lab, x2_intent.get(lab), sch.get(lab)) for lab in set(sch) | set(x2_intent)
                  if (x2_intent.get(lab) or "") != (sch.get(lab) or "")
                  and not ((sch.get(lab) or "").startswith("unconnected-") and lab in x2_intent))
    M["x2_vs_sch_pin_net_differences"] = diff
    say(f"## Pad net attribute vs schematic: {len(diff)} differences")
    for d in diff:
        say(f"    {d}")

rows = []
for lab in sorted(set(pad_piece) | set(sch)):
    rows.append([lab, ";".join(sorted(pad_x2.get(lab, set()))), sch.get(lab, ""),
                 ";".join(str(p) for p in sorted(pad_piece.get(lab, set())))])
write_csv("pad_nets.csv", ["pad", "x2_net", "sch_net", "piece"], rows)

# no-net pads: what copper do they sit in?
nonet = sorted(lab for lab, n in x2_intent.items() if n in NO_NET)
M["no_net_pads"] = []
for lab in nonet:
    ps = pad_piece[lab]
    others = sorted({o["net"] for p in ps for o in members[p] if o["net"] not in NO_NET})
    M["no_net_pads"].append([lab, sorted(ps), others])
say(f"\n## Pads with no net (N/C): {len(nonet)}: {' '.join(nonet)}; any sharing copper with a net: "
    f"{[r for r in M['no_net_pads'] if r[2]]}")

# 3. pieces
rows, floating = [], []
for p, objs in sorted(members.items()):
    labs = sorted({o["lab"] for o in objs if o["ck"] == "pad" and o["lab"]})
    nets = sorted({o["net"] for o in objs if o["net"] not in NO_NET})
    geom = unary_union([islands[o["isl"][0]][o["isl"][1]] for o in objs])
    x0, y0, x1, y1 = geom.bounds
    kinds = collections.Counter(o["ck"] for o in objs)
    layers = "+".join(sorted({o["layer"] + ".Cu" for o in objs}))
    rows.append([p, layers, len(labs), " ".join(labs[:40]), ";".join(nets), kinds["track"], kinds["via"], kinds["zone"],
                 round(geom.area, 3), f"{x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}"])
    if not labs:
        floating.append(rows[-1])
write_csv("pieces.csv", ["piece", "layers", "n_pads", "pads", "x2_nets", "draws", "via_flashes", "pour_regions",
                         "area_mm2", "bbox_mm"], rows)
M["pieces"] = len(rows)
M["floating_pieces"] = [[r[1], r[4], r[5], r[6], r[7], r[8], r[9]] for r in floating]
say(f"\n## Copper pieces with no pad: {len(floating)}")
for r in floating:
    say(f"    {r[4] or '(no net)'} on {r[1]}: draws {r[5]}, via flashes {r[6]}, pour regions {r[7]}, {r[8]} mm2, bbox {r[9]}")

# GND pieces
gnd = collections.defaultdict(list)
for objs in cu.values():
    for o in objs:
        if o["net"] == "GND":
            gnd[o["piece"]].append(o)
M["gnd_pieces"] = []
say(f"\n## GND copper falls into {len(gnd)} piece(s)")
for p, objs in sorted(gnd.items(), key=lambda kv: -len(kv[1])):
    labs = sorted({o["lab"] for o in objs if o["ck"] == "pad"})
    pours = [o for o in objs if o["ck"] == "zone"]
    area = sum(o["geom"].area for o in pours)
    bb = unary_union([o["geom"] for o in objs]).bounds
    M["gnd_pieces"].append([p, len(labs), labs if len(labs) < 10 else len(labs), len(pours), round(area, 2),
                            [round(v, 2) for v in bb]])
    say(f"    piece {p}: {len(labs)} pads{': ' + ' '.join(labs) if len(labs) < 10 else ''}; pour regions {len(pours)} "
        f"({area:.2f} mm2); bbox {', '.join(f'{v:.2f}' for v in bb)}")

# 4. vias: other copper on each layer's island
rows = []
by_isl = collections.defaultdict(list)
for objs in cu.values():
    for o in objs:
        by_isl[o["isl"]].append(o)
vf = collections.defaultdict(dict)
for objs in cu.values():
    for o in objs:
        if o["ck"] == "via":
            k = (o["net"], round(o["at"][0], 3), round(o["at"][1], 3))
            others = [q for q in by_isl[o["isl"]] if not (q["ck"] == "via" and q["at"] == o["at"])]
            vf[k][o["layer"]] = len(others)
for k, d in sorted(vf.items()):
    rows.append([k[0], k[1], k[2], d.get("F", "-"), d.get("B", "-")])
write_csv("vias.csv", ["net", "x_mm", "y_mm", "F_other_objects", "B_other_objects"], rows)
one = [r for r in rows if r[3] == 0 or r[4] == 0]
M["vias"], M["vias_one_layer"] = len(rows), one
say(f"\n## Via flashes: {len(rows)}; touching nothing else on one layer: {len(one)}")
for r in one:
    say(f"    {r[0]} at ({r[1]}, {r[2]}): other objects on F {r[3]}, on B {r[4]}")

with open(os.path.join(OUT, "metrics.json"), "w") as fh:
    json.dump(M, fh, indent=1, default=str)
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
