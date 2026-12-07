#!/usr/bin/env python3
"""Rev5 Pass 2, method B: power copper re-measured from the fab files.

Usage: pass2_gerber.py GERBER_DIR PATHS_CSV OUT_DIR
  GERBER_DIR  rev5/ManifoldGerbs_V5 (or prior_V4.1/ManifoldGerbs_V4.1)
  PATHS_CSV   paths.csv from pass2_power.py: the (net, from, to) pairs to
              measure. Only the pad names are taken from it, not the values.
  OUT_DIR     scratch directory

No pcbnew and no schematic: copper, nets and pad names come from the Gerber
X2 attributes (%TO.N net, %TO.P pad), via drills from the PTH drill file.
Writes:
  rail_copper.csv  per power net: draw length per layer, widths, via count
  paths.csv        lowest-resistance copper path for each requested pair
  pad_centres.csv  centre of every pad flash on a power net (for distances)
  thermals.csv     every GND pad flash that meets the GND pour region:
                   spokes counted from the pour polygons
  led_nets.csv     net of every LED, Q and LED-resistor pad (topology check)
  summary.txt
Same copper model as pass2_power.py (35 um, 1.72e-8 ohm*m, pads and pour = 0).
"""
import collections
import csv
import heapq
import math
import os
import sys

from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import func_kind, pad_label, parse_drill, parse_gerber  # noqa: E402

GDIR, PATHS, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
PFX = os.path.join(GDIR, "WavetableController-")
CU_T, RHO, VIA_PLATE, BOARD_T = 0.035e-3, 1.72e-8, 25e-6, 1.6e-3
RS_MOHM = RHO / CU_T * 1e3
GAP = 0.5  # GND zone thermal gap; only used to size the ring the spokes cross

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

with open(PATHS) as f:
    pairs = [(r["net"], r["from"], r["to"]) for r in csv.DictReader(f)]
NETS = list(dict.fromkeys(n for n, _, _ in pairs))

S = []


def say(*a):
    s = " ".join(str(x) for x in a)
    S.append(s)
    print(s)


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def r3(v):
    return round(v, 3)


say(f"# Pass 2 Gerber re-measure: {os.path.relpath(GDIR)}")

# 1. copper per net
rows = []
for net in NETS:
    lens, widths, vias = collections.defaultdict(float), collections.Counter(), 0
    for l, objs in cu.items():
        for o in objs:
            if o["net"] != net:
                continue
            if o["ck"] == "track" and o["kind"] == "draw":
                lens[l] += o["line"].length
                widths[r3(o["width"])] += o["line"].length
            if o["ck"] == "via" and l == "F":
                vias += 1
    zone = any(o["ck"] == "zone" and o["net"] == net for objs in cu.values() for o in objs)
    rows.append([net, r3(lens["F"]), r3(lens["B"]), min(widths) if widths else "",
                 ";".join(f"{w}:{x:.2f}" for w, x in sorted(widths.items())), vias, zone])
    say(f"{net:16s} F {lens['F']:7.2f}  B {lens['B']:7.2f}  min width {min(widths) if widths else '-'}  vias {vias}"
        f"{'  ZONE' if zone else ''}")
write_csv("rail_copper.csv", ["net", "len_F_mm", "len_B_mm", "min_width_mm", "width_mm:length_mm", "vias",
                              "has_zone"], rows)


# 2. graph per net from draws, via flashes and pad flashes
def node(p, l):
    return (round(p[0], 4), round(p[1], 4), l)


def build(net):
    g = collections.defaultdict(list)

    def edge(a, b, r, length, w, v=0):
        g[a].append((b, r, length, w, v))
        g[b].append((a, r, length, w, v))

    draws = [o for objs in cu.values() for o in objs if o["net"] == net and o["kind"] == "draw" and o["ck"] == "track"]
    vflash = [o for o in cu["F"] if o["net"] == net and o["ck"] == "via"]
    pads = [o for objs in cu.values() for o in objs if o["net"] == net and o["ck"] == "pad"]
    ends = [(c, o["layer"]) for o in draws for c in (o["line"].coords[0], o["line"].coords[-1])]
    ends += [(o["at"], l) for o in vflash for l in ("F", "B")]
    nodes = set()
    for o in draws:
        line, w, l = o["line"], o["width"], o["layer"]
        cuts = {0.0, line.length}
        for p, pl in ends:
            if pl == l and line.distance(Point(p)) < 1e-4:
                cuts.add(line.project(Point(p)))
        cuts = sorted(cuts)
        for d0, d1 in zip(cuts, cuts[1:]):
            if d1 - d0 < 1e-6:
                continue
            a, b = line.interpolate(d0).coords[0], line.interpolate(d1).coords[0]
            na, nb = node(a, l), node(b, l)
            nodes |= {na, nb}
            edge(na, nb, RS_MOHM * (d1 - d0) / w, d1 - d0, w)
    # overlapping draw ends join (shapely: an end inside another draw's copper)
    for o in draws:
        for c in (o["line"].coords[0], o["line"].coords[-1]):
            n0 = node(c, o["layer"])
            for o2 in draws:
                if o2 is o or o2["layer"] != o["layer"]:
                    continue
                for c2 in (o2["line"].coords[0], o2["line"].coords[-1]):
                    if n0 != node(c2, o2["layer"]) and math.dist(c, c2) <= max(o["width"], o2["width"]) / 2:
                        edge(n0, node(c2, o2["layer"]), 0.0, 0.0, 99.0)
    for v in vflash:
        h = min(holes, key=lambda hh: math.dist(hh["center"], v["at"]))
        r_via = RHO * BOARD_T / (math.pi * h["w"] * 1e-3 * VIA_PLATE) * 1e3
        nf, nb = node(v["at"], "F"), node(v["at"], "B")
        nodes |= {nf, nb}
        edge(nf, nb, r_via, 0.0, 99.0, 1)
        for n in list(nodes):
            if n not in (nf, nb) and v["geom"].buffer(1e-4).contains(Point(n[:2])):
                edge(n, nf if n[2] == "F" else nb, 0.0, 0.0, 99.0)
    for o in pads:
        geom = o["geom"].buffer(1e-4)
        for n in nodes:
            if n[2] == o["layer"] and geom.contains(Point(n[:2])):
                edge(o["lab"], n, 0.0, 0.0, 99.0)
        # a through-hole pad flashed on both layers joins its two layers
        g[o["lab"]]
    return g


def dijkstra(g, src):
    best = {src: (0.0, 0.0, 99.0, 0)}
    heap, tie = [(0.0, 0, src)], 0
    while heap:
        r, _, n = heapq.heappop(heap)
        if r > best[n][0] + 1e-12:
            continue
        _, length, wmin, nv = best[n]
        for m, er, el, ew, ev in g[n]:
            cand = (r + er, length + el, min(wmin, ew), nv + ev)
            if cand[0] < best.get(m, (1e18,))[0] - 1e-12:
                best[m] = cand
                tie += 1
                heapq.heappush(heap, (cand[0], tie, m))
    return best


rows = []
say("\n## Paths")
cache = {}
for net, a, b in pairs:
    if (net, a) not in cache:
        cache[(net, a)] = dijkstra(build(net), a)
    res = cache[(net, a)].get(b)
    if res is None:
        rows.append([net, a, b, "", "", "", "", "UNREACHED"])
    else:
        rows.append([net, a, b, r3(res[1]), r3(res[0]), res[2] if res[2] < 99 else "", res[3], ""])
    say(f"{net:16s} {a:>7s} -> {b:8s} {rows[-1][3]!s:>8} mm {rows[-1][4]!s:>8} mohm min w {rows[-1][5]!s:>5} "
        f"vias {rows[-1][6]} {rows[-1][7]}")
write_csv("paths.csv", ["net", "from", "to", "length_mm", "R_mohm", "min_width_mm", "vias", "note"], rows)

# 3. pad centres on power nets (flash position; first flash wins for multi-layer pads)
rows, seen = [], set()
for objs in cu.values():
    for o in objs:
        if o["ck"] == "pad" and o["lab"] and o["lab"] not in seen and (o["net"] in NETS or o["net"] == "GND"):
            seen.add(o["lab"])
            c = o["at"] if o["at"] else o["geom"].centroid.coords[0]
            rows.append([o["lab"], o["net"], o["layer"], r3(c[0]), r3(c[1])])
write_csv("pad_centres.csv", ["pad", "net", "layer", "x_mm", "y_mm"], rows)

# 4. thermals from the pour polygons
rows = []
for l, objs in cu.items():
    pour = unary_union([o["geom"] for o in objs if o["ck"] == "zone" and o["net"] == "GND"])
    for o in objs:
        if o["ck"] != "pad" or o["net"] != "GND":
            continue
        if not pour.intersects(o["geom"].buffer(GAP + 0.05)):
            continue
        ring = o["geom"].buffer(GAP * 0.5).difference(o["geom"].buffer(0.02))
        inter = pour.intersection(ring)
        parts = [q for q in getattr(inter, "geoms", [inter]) if q.area > 1e-4]
        solid = inter.area > 0.8 * ring.area
        rows.append([o["lab"], f"{l}.Cu", "solid" if solid else len(parts)])
# a pad number may be flashed several times (U6.9): keep the best connection per pad and layer
best = {}
for lab, lay, sp in rows:
    k = (lab, lay)
    score = 99 if sp == "solid" else sp
    if k not in best or score > (99 if best[k] == "solid" else best[k]):
        best[k] = sp
rows = sorted([[k[0], k[1], v] for k, v in best.items()], key=lambda r: (r[2] if isinstance(r[2], int) else 99, r[0]))
write_csv("thermals.csv", ["pad", "layer", "spokes"], rows)
low = [r for r in rows if isinstance(r[2], int) and r[2] < 2]
say(f"\n## GND thermals from the pour polygons: {len(rows)} pad-layer connections, {len(low)} with fewer than 2 spokes")
say("  " + ", ".join(f"{r[0]} {r[1]} {r[2]}" for r in low))

# 5. LED-drive topology from pad nets
rows = []
for objs in cu.values():
    for o in objs:
        if o["ck"] == "pad" and o["lab"].split(".")[0] in (
                "LED1", "LED2", "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "R21", "R24", "R25", "R26", "R27", "R28",
                "R35", "R36", "R37", "R38", "R39", "R40"):
            rows.append([o["lab"], o["net"], o["pad"].split(",")[2] if o["pad"].count(",") >= 2 else ""])
rows = sorted({tuple(r) for r in rows})
write_csv("led_nets.csv", ["pad", "net", "pad_function"], rows)
nets = collections.defaultdict(set)
for lab, net, _ in rows:
    nets[net].add(lab)
say("\n## LED-drive pad nets (Gerber)")
for lab, net, fn in rows:
    if lab.startswith("LED"):
        others = sorted(nets[net] - {lab})
        say(f"  {lab} ({fn}) net {net}: {others}")
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
