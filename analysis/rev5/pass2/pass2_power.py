#!/usr/bin/env python3
"""Rev5 Pass 2, method A: power distribution from the KiCad files.

Usage: pass2_power.py PCB SCH_NETLIST_XML OUT_DIR
  PCB              rev5/WavetableController.kicad_pcb
  SCH_NETLIST_XML  kicad-cli sch export netlist --format kicadxml of
                   rev5/WavetableController.kicad_sch
  OUT_DIR          scratch directory for CSVs and summary.txt

Reads the schematic netlist for topology and the .kicad_pcb (pcbnew) for
copper. Writes:
  rail_map.csv      every pin on every power net, schematic vs pcb membership
  rail_copper.csv   per power net: track length per layer, widths, vias,
                    IPC-2221 capacity of the narrowest track
  paths.csv         lowest-resistance copper path from each rail's source pad
                    to every other pad on the rail (length, resistance,
                    narrowest width on the path, vias)
  decoupling.csv    capacitors on the same net as each power pin of interest:
                    centre-to-centre distance and copper path length
  thermals.csv      every GND pad that meets the GND pour: spokes counted
                    from KiCad's own zone fill, plus GND tracks on the pad
  led_drive.csv     each LED die: GPIO, transistor, resistor, colour and
                    polarity per the fitted Wurth part, computed currents
  summary.txt       the numbers PASS2_POWER.md quotes

pass2_gerber.py re-measures the copper and thermal items from the V5 Gerbers
without pcbnew (SOURCE_OF_TRUTH rule 6); pass2_crosscheck.py compares them.

Constants marked [DS ...] are datasheet values; the datasheets are archived
in rev5/datasheets/ (see README there). Copper model: 1 oz = 35 um outer
copper, rho = 1.72e-8 ohm*m (20 C), pads and pour treated as zero
resistance, via barrel 25 um plating.
"""
import collections
import csv
import heapq
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew
from shapely import make_valid
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

PCB, NETXML, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)

CU_T = 0.035e-3            # m, 1 oz
RHO = 1.72e-8              # ohm*m
RS_MOHM = RHO / CU_T * 1e3  # mohm per square = 0.491
VIA_PLATE = 25e-6          # m
BOARD_T = 1.6e-3           # m


def ipc2221_ext(width_mm, dt=10.0):
    """IPC-2221 external-layer current (A) for a 1 oz track of width_mm."""
    w_mil = width_mm / 0.0254
    a = w_mil * (CU_T / 25.4e-6)
    return 0.048 * dt ** 0.44 * a ** 0.725


# ------------------------------------------------------------------ netlist
sch = ET.parse(NETXML).getroot()
sch_val = {c.get("ref"): c.findtext("value") for c in sch.iter("comp")}
sch_nets = {}
for n in sch.iter("net"):
    sch_nets[n.get("name")] = [(x.get("ref"), x.get("pin"), x.get("pinfunction") or "") for x in n.iter("node")]

# Power nets in power-flow order, with the pad treated as each net's source.
RAILS = [
    ("Net-(SW1-A)", "J1.2"), ("Net-(D3-A)", "SW1.2"), ("Net-(D2-A)", "J1.1"),
    ("Net-(D2-K)", "D2.1"), ("Net-(FB3-Pad2)", "FB3.2"), ("Net-(FB4-Pad2)", "FB4.2"),
    ("Net-(C15-Pad1)", "FB5.2"), ("/+9V_FLAG", "FB6.2"), ("Net-(C17-Pad1)", "R29.2"),
    ("/DSY_VIN", "R30.2"), ("Net-(U6-SW)", "U6.7"), ("/+3V3_OLED", "L1.2"),
    ("/+3V3_D", "A1.38"), ("/+3V3_A", "A1.21"), ("Net-(U4-VDD)", "FB2.2"), ("/+5V_USB", "P2.A4"),
]
LED_NETS = sorted(k for k in sch_nets if k.startswith(("Net-(LED", "Net-(Q", "/LED_")))

# ------------------------------------------------------------------ pcbnew
board = pcbnew.LoadBoard(PCB)
TOMM = pcbnew.ToMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LNAME = {F: "F.Cu", B: "B.Cu"}

pads_by_net = collections.defaultdict(list)
pad_by_key = {}
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if not pad.GetNumber():
            continue
        key = f"{fp.GetReference()}.{pad.GetNumber()}"
        pads_by_net[pad.GetNetname()].append((key, pad))
        pad_by_key.setdefault(key, []).append(pad)  # U6.9: several pads share a number

tracks_by_net = collections.defaultdict(list)
vias_by_net = collections.defaultdict(list)
for t in board.GetTracks():
    if t.GetClass() == "PCB_VIA":
        vias_by_net[t.GetNetname()].append(t)
    elif t.GetClass() == "PCB_TRACK":
        tracks_by_net[t.GetNetname()].append(t)
    else:
        sys.exit(f"unhandled track class {t.GetClass()}")

zone_nets = {z.GetNetname() for z in board.Zones() if not z.GetIsRuleArea()}


def sps_to_shapely(sps):
    polys = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        shell = [(TOMM(o.CPoint(j).x), TOMM(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hc = sps.Hole(i, h)
            holes.append([(TOMM(hc.CPoint(j).x), TOMM(hc.CPoint(j).y)) for j in range(hc.PointCount())])
        if len(shell) >= 3:
            polys.append(make_valid(Polygon(shell, holes)))
    return make_valid(unary_union(polys)) if polys else Polygon()


def pad_layers(pad):
    return [l for l in (F, B) if pad.IsOnLayer(l)]


pad_poly_cache = {}


def pad_poly(pad, layer):
    k = (pad.m_Uuid.AsString(), layer)
    if k not in pad_poly_cache:
        pad_poly_cache[k] = sps_to_shapely(pad.GetEffectivePolygon(layer, pcbnew.ERROR_INSIDE))
    return pad_poly_cache[k]


def xy(p):
    return (TOMM(p.x), TOMM(p.y))


# ------------------------------------------------------------- copper graph
def build_graph(net):
    """Nodes: (x, y, layer) track points and pad keys. Edge weight: (R mohm, length mm, width mm, via)."""
    g = collections.defaultdict(list)

    def edge(a, b, r, length, w, via=0):
        g[a].append((b, r, length, w, via))
        g[b].append((a, r, length, w, via))

    segs = []
    for t in tracks_by_net[net]:
        a, b = xy(t.GetStart()), xy(t.GetEnd())
        segs.append([a, b, TOMM(t.GetWidth()), t.GetLayer()])
    # split segments at T-junctions (an endpoint or via lying inside another segment)
    pts = [(p, s[3]) for s in segs for p in s[:2]] + [(xy(v.GetPosition()), l) for v in vias_by_net[net] for l in (F, B)]
    split = []
    for a, b, w, lay in segs:
        cuts = [a, b]
        for p, pl in pts:
            if pl != lay:
                continue
            seg_len = math.dist(a, b)
            if seg_len == 0:
                continue
            u = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / seg_len ** 2
            if 0 < u < 1:
                q = (a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1]))
                if math.dist(p, q) < 1e-4 and math.dist(p, a) > 1e-4 and math.dist(p, b) > 1e-4:
                    cuts.append(p)
        cuts.sort(key=lambda c: math.dist(a, c))
        for c0, c1 in zip(cuts, cuts[1:]):
            split.append((c0, c1, w, lay))
    nodes = set()
    for a, b, w, lay in split:
        length = math.dist(a, b)
        na, nb = (round(a[0], 4), round(a[1], 4), lay), (round(b[0], 4), round(b[1], 4), lay)
        nodes |= {na, nb}
        edge(na, nb, RS_MOHM * length / w, length, w)
    # coincident or overlapping endpoints on one layer (within half a width)
    seg_w = collections.defaultdict(float)
    for a, b, w, lay in split:
        for p in (a, b):
            k = (round(p[0], 4), round(p[1], 4), lay)
            seg_w[k] = max(seg_w[k], w)
    nl = sorted(nodes)
    for i, n1 in enumerate(nl):
        for n2 in nl[i + 1:]:
            if n2[0] - n1[0] > 1.0:
                break
            if n1[2] == n2[2] and n1 != n2 and math.dist(n1[:2], n2[:2]) <= max(seg_w[n1], seg_w[n2]) / 2:
                edge(n1, n2, 0.0, 0.0, 99.0)
    # vias
    for v in vias_by_net[net]:
        p = xy(v.GetPosition())
        d = TOMM(v.GetDrillValue()) * 1e-3
        r_via = RHO * BOARD_T / (math.pi * d * VIA_PLATE) * 1e3
        nf, nb = (round(p[0], 4), round(p[1], 4), F), (round(p[0], 4), round(p[1], 4), B)
        nodes |= {nf, nb}
        edge(nf, nb, r_via, 0.0, 99.0, via=1)
        # a track end inside the via pad joins it
        rad = TOMM(v.GetWidth(F)) / 2
        for n in list(nodes):
            if n[2] in (F, B) and n not in (nf, nb) and math.dist(n[:2], p) <= rad:
                edge(n, nf if n[2] == F else nb, 0.0, 0.0, 99.0)
    # pads: a node on the pad's copper on that layer joins the pad
    for key, pad in pads_by_net[net]:
        for lay in pad_layers(pad):
            poly = pad_poly(pad, lay)
            for n in nodes:
                if n[2] == lay and poly.buffer(1e-4).contains(Point(n[:2])):
                    edge(key, n, 0.0, 0.0, 99.0)
    return g


def dijkstra(g, src):
    best = {src: (0.0, 0.0, 99.0, 0)}
    heap = [(0.0, 0, src)]
    tie = 0
    while heap:
        r, _, n = heapq.heappop(heap)
        _, length, wmin, nv = best[n]
        if best.get(n, (1e18,))[0] < r:
            continue
        for m, er, el, ew, ev in g[n]:
            cand = (r + er, length + el, min(wmin, ew), nv + ev)
            if cand[0] < best.get(m, (1e18,))[0] - 1e-12:
                best[m] = cand
                tie += 1
                heapq.heappush(heap, (cand[0], tie, m))
    return best


# ------------------------------------------------------------------ outputs
def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


S = []
M = collections.OrderedDict()


def say(*a):
    s = " ".join(str(x) for x in a)
    S.append(s)
    print(s)


def r3(v):
    return round(v, 3)


say("# Pass 2 power extraction (pcbnew + schematic netlist)")
say(f"pcb: {PCB}")

# 1. rail map
rows = []
diffs = []
for net, _src in RAILS + [(n, None) for n in LED_NETS]:
    s_pins = {f"{r}.{p}": fn for r, p, fn in sch_nets.get(net, [])}
    p_pins = {k for k, _ in pads_by_net.get(net, [])}
    for k in sorted(set(s_pins) | p_pins):
        rows.append([net, k, s_pins.get(k, ""), k in s_pins, k in p_pins])
        if (k in s_pins) != (k in p_pins):
            diffs.append((net, k))
write_csv("rail_map.csv", ["net", "pin", "pinfunction", "in_sch", "in_pcb"], rows)
M["rail_map_pins"] = len(rows)
M["rail_map_sch_pcb_diffs"] = diffs
say(f"\n## Rail map: {len(rows)} pins on {len(RAILS)} power nets + {len(LED_NETS)} LED-drive nets; "
    f"schematic vs pcb membership differences: {len(diffs)} {diffs if diffs else ''}")

# 2. copper per rail
rows = []
say("\n## Copper per power net (tracks; no power net has a zone)" if not (zone_nets - {"GND"})
    else f"\n## Copper per power net; zones on {zone_nets}")
for net, src in RAILS:
    tr = tracks_by_net[net]
    lens = collections.defaultdict(float)
    widths = collections.Counter()
    for t in tr:
        lens[LNAME[t.GetLayer()]] += TOMM(t.GetLength())
        widths[r3(TOMM(t.GetWidth()))] += TOMM(t.GetLength())
    wmin = min(widths) if widths else None
    cap = ipc2221_ext(wmin) if wmin else None
    rows.append([net, len(tr), r3(lens["F.Cu"]), r3(lens["B.Cu"]), wmin,
                 ";".join(f"{w}:{l:.2f}" for w, l in sorted(widths.items())), len(vias_by_net[net]),
                 net in zone_nets, r3(cap) if cap else ""])
    say(f"{net:16s} tracks {len(tr):3d}  F {lens['F.Cu']:7.2f} mm  B {lens['B.Cu']:7.2f} mm  "
        f"min width {wmin}  vias {len(vias_by_net[net])}  IPC-2221 @min width {cap:.2f} A" if cap else
        f"{net:16s} no tracks")
write_csv("rail_copper.csv", ["net", "tracks", "len_F_mm", "len_B_mm", "min_width_mm", "width_mm:length_mm",
                              "vias", "has_zone", "ipc2221_A_at_min_width_dT10"], rows)

# 3. paths
rows = []
graphs = {}
say("\n## Copper paths from each rail's source pad (lowest resistance; pads/pour = 0)")
unreached = []
for net, src in RAILS:
    g = graphs[net] = build_graph(net)
    best = dijkstra(g, src)
    for key, _pad in sorted(pads_by_net[net], key=lambda kp: kp[0]):
        if key == src:
            continue
        if key not in best:
            unreached.append((net, key))
            rows.append([net, src, key, "", "", "", "", "UNREACHED"])
            continue
        r, length, wmin, nv = best[key]
        rows.append([net, src, key, r3(length), r3(r), wmin if wmin < 99 else "", nv, ""])
# de-duplicate pads that share a number (U6.9)
seen, dedup = set(), []
for row in rows:
    if (row[0], row[2]) not in seen:
        seen.add((row[0], row[2]))
        dedup.append(row)
rows = dedup
write_csv("paths.csv", ["net", "from", "to", "length_mm", "R_mohm", "min_width_mm", "vias", "note"], rows)
for row in rows:
    say(f"{row[0]:16s} {row[1]:>7s} -> {row[2]:8s} {row[3]!s:>8} mm {row[4]!s:>8} mohm  min w {row[5]!s:>5}  vias {row[6]} {row[7]}")
M["paths_unreached"] = unreached

# 4. decoupling: capacitors on the net of each power pin of interest
POWER_PINS = ["U6.2", "U6.6", "J8.2", "P1.4", "U1.6", "U3.6", "U4.5", "A1.39", "A1.38", "A1.21"]
rows = []
say("\n## Decoupling: capacitors on each power pin's net (centre distance; copper path length)")
for pin in POWER_PINS:
    pad = pad_by_key[pin][0]
    net = pad.GetNetname()
    best = dijkstra(graphs[net], pin) if net in graphs else dijkstra(build_graph(net), pin)
    caps = sorted({k for k, _ in pads_by_net[net] if k.startswith("C")})
    for ck in caps:
        cp = pad_by_key[ck][0]
        d = math.dist(xy(pad.GetPosition()), xy(cp.GetPosition()))
        path = best.get(ck)
        cref = ck.split(".")[0]
        rows.append([pin, net, ck, sch_val.get(cref, ""), LNAME.get(cp.GetParentFootprint().GetLayer(), "?"),
                     r3(d), r3(path[1]) if path else "", r3(path[0]) if path else "",
                     (path[2] if path[2] < 99 else "") if path else ""])
    near = sorted((r for r in rows if r[0] == pin), key=lambda r: r[5])
    say(f"{pin:6s} {net:12s} " + "; ".join(f"{r[2]} {r[3]} {r[5]:.2f} mm (path {r[6]} mm)" for r in near))
write_csv("decoupling.csv", ["power_pin", "net", "cap_pad", "cap_value", "cap_side", "centre_dist_mm",
                             "path_len_mm", "path_R_mohm", "path_min_width_mm"], rows)
# U6 switching loop, GND side: straight distances only (GND is the pour)
loop = []
for a, b in (("C25.2", "U6.1"), ("C26.2", "U6.1"), ("C25.1", "U6.2"), ("L1.1", "U6.7"), ("C26.1", "L1.2"),
             ("C26.1", "U6.6")):
    pa, pb = pad_by_key[a][0], pad_by_key[b][0]
    loop.append((a, b, pa.GetNetname(), r3(math.dist(xy(pa.GetPosition()), xy(pb.GetPosition())))))
say("U6 loop (pad centre to pad centre): " + "; ".join(f"{a}-{b} ({n}) {d} mm" for a, b, n, d in loop))
sides = {r: LNAME[board.FindFootprintByReference(r).GetLayer()] for r in ("U6", "L1", "C25", "C26", "C23", "C24")}
say(f"U6 loop sides: {sides}")
M["u6_loop"] = loop
M["u6_sides"] = sides

# 5. thermals: spokes counted from KiCad's zone fill
gnd_zone = [z for z in board.Zones() if z.GetNetname() == "GND"]
gap = max(TOMM(z.GetThermalReliefGap()) for z in gnd_zone)
spoke_w = max(TOMM(z.GetThermalReliefSpokeWidth()) for z in gnd_zone)
fill = {}
for lay in (F, B):
    fill[lay] = make_valid(unary_union([sps_to_shapely(z.GetFilledPolysList(lay)) for z in gnd_zone
                                        if z.IsOnLayer(lay)]))
rows = []
for key, pad in pads_by_net["GND"]:
    for lay in pad_layers(pad):
        poly = pad_poly(pad, lay)
        if not fill[lay].intersects(poly.buffer(gap + 0.05)):
            continue
        ring = poly.buffer(gap * 0.5).difference(poly.buffer(0.02))
        inter = fill[lay].intersection(ring)
        parts = [q for q in getattr(inter, "geoms", [inter]) if q.area > 1e-4]
        solid = inter.area > 0.8 * ring.area
        ends = []
        for t in tracks_by_net["GND"]:
            if t.GetLayer() != lay:
                continue
            for a, b in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
                if poly.buffer(1e-3).contains(Point(xy(a))):
                    other = [k for k, pp in pads_by_net["GND"] if k != key and lay in pad_layers(pp)
                             and pad_poly(pp, lay).buffer(1e-3).contains(Point(xy(b)))]
                    where = other[0] if other else ("pour" if fill[lay].buffer(1e-3).contains(Point(xy(b))) else "open")
                    ends.append(f"{TOMM(t.GetWidth())}mm->{where}")
        n_tr = len(ends)
        conn = pad.GetLocalZoneConnection()
        fp_conn = pad.GetParentFootprint().GetLocalZoneConnection()
        rows.append([key, LNAME[lay], dict((f"{r}.{p}", fn) for r, p, fn in sch_nets["GND"]).get(key, ""),
                     "solid" if solid else len(parts), n_tr, " ".join(ends), int(conn), int(fp_conn)])
rows.sort(key=lambda r: (r[3] if isinstance(r[3], int) else 99, r[0], r[1]))
write_csv("thermals.csv", ["pad", "layer", "pinfunction", "spokes", "gnd_tracks_on_pad", "gnd_track_far_ends",
                           "pad_zone_conn_override", "fp_zone_conn_override"], rows)
low = [r for r in rows if isinstance(r[3], int) and r[3] < 2]
say(f"\n## GND thermals (zone gap {gap} mm, spoke {spoke_w} mm, IPC-2221 per spoke {ipc2221_ext(spoke_w):.2f} A): "
    f"{len(rows)} pad-layer connections to the pour, {len(low)} with fewer than 2 spokes")
for r in low:
    say(f"  {r[0]:16s} {r[1]} func='{r[2]}' spokes {r[3]} gnd tracks on pad {r[4]} {r[5]}")
M["thermal_low"] = [(r[0], r[1], r[3], r[4], r[5]) for r in low]

# 6. LED drive (Wurth 150505M173300, user-confirmed 2026-12-07)
# [DS Wurth 150505M173300 rev 003.000 p1] pin 1 B-, 2 B+, 3 R-, 4 R+, 5 G-, 6 G+ (- = cathode, + = anode);
# IF 30 mA, VREV 5 V, PDiss R 72 / G 102 / B 102 mW.  [p2] VF @20 mA typ/max: R 2.0/2.4, G 3.2/3.4, B 3.2/3.4 V.
WURTH = {"1": ("B", "cathode"), "2": ("B", "anode"), "3": ("R", "cathode"), "4": ("R", "anode"),
         "5": ("G", "cathode"), "6": ("G", "anode")}
VF = {"R": (2.0, 2.4), "G": (3.2, 3.4), "B": (3.2, 3.4)}
PDISS = {"R": 72.0, "G": 102.0, "B": 102.0}
IF_MAX = 30.0
# [DS JSCJ MMBT3904 p1] VCE(sat) <= 0.3 V and VBE(sat) <= 0.95 V at IC 50 mA / IB 5 mA; hFE 100-300 at 10 mA.
VCESAT_MAX, VBESAT_MAX, HFE_MIN = 0.3, 0.95, 100
# [DS STM32H750 DS12556 Rev 8 p94 Table 10] IIO 20 mA per pin (except Px_C), sum 140 mA;
# p129: VOH >= VDD - 0.4 V at IIO = -8 mA.  [DS Seed3 v2.1 p6] Daisy pin -> STM32 pin.
DAISY_STM32 = {"24": "PB1", "25": "PA7", "26": "PA6", "27": "PC1", "30": "PA4", "31": "PA1"}
THREE_V3_ONLY = {"24", "25", "28", "29", "30"}  # [DS Seed3 v2.1 p4]
# Supply to the LED resistors: /+9V_FLAG = 9.0 V barrel - two bridge diodes - ferrite drop.
# Bounds: 0 to 0.9 V for the bridge ([DS 1N5817W p1] VF <= 0.45 V at 1 A per diode, two conduct).
V_IN = 9.0
V_FLAG = {"ceiling": V_IN, "low": V_IN - 0.9}
R_RATING_MW = 100.0  # BOM C23151 / C23193: 0603, 100 mW

pin_of = {}
for net, nodes in sch_nets.items():
    for r, p, fn in nodes:
        pin_of[(r, p)] = net
rows = []
say("\n## LED drive (Wurth 150505M173300 pinout)")
for led in ("LED1", "LED2"):
    for cath in ("1", "3", "5"):
        anode = str(int(cath) + 1)
        colour = WURTH[cath][0]
        cnet = pin_of[(led, cath)]
        anet = pin_of[(led, anode)]
        q = next(r for r, p, fn in sch_nets[cnet] if r.startswith("Q"))
        rres = next(r for r, p, fn in sch_nets[anet] if r.startswith("R"))
        rres_other = [p for r, p, fn in sch_nets[anet] if r == rres][0]
        rres_far = pin_of[(rres, "2" if rres_other == "1" else "1")]
        bnet = pin_of[(q, "1")]
        rb = next(r for r, p, fn in sch_nets[bnet] if r.startswith("R"))
        rb_pin = [p for r, p, fn in sch_nets[bnet] if r == rb][0]
        gnet = pin_of[(rb, "2" if rb_pin == "1" else "1")]
        dpin = next(p for r, p, fn in sch_nets[gnet] if r == "A1")
        ohm = float(sch_val[rres].rstrip("Rr"))
        rb_ohm = float(sch_val[rb].rstrip("Kk")) * (1000 if sch_val[rb].upper().endswith("K") else 1)
        emitter = pin_of[(q, "2")]
        i_mid = (V_FLAG["low"] - VF[colour][0] - VCESAT_MAX) / ohm * 1e3
        i_low = (V_FLAG["low"] - VF[colour][1] - VCESAT_MAX) / ohm * 1e3
        i_ceiling = V_FLAG["ceiling"] / ohm * 1e3  # VF = 0, VCE = 0: an upper bound no part can exceed
        i_hi = (V_FLAG["ceiling"] - VF[colour][0]) / ohm * 1e3
        p_res = (i_hi / 1e3) ** 2 * ohm * 1e3
        p_led = i_hi * VF[colour][1]
        ib_min = (3.3 - 0.4 - VBESAT_MAX) / rb_ohm * 1e3
        ib_max = 3.3 / rb_ohm * 1e3
        polarity = "forward" if (rres_far == "/+9V_FLAG" and WURTH[anode][1] == "anode"
                                 and WURTH[cath][1] == "cathode" and emitter == "GND") else "CHECK"
        rows.append([led, colour, f"{led}.{anode}", f"{led}.{cath}", rres, sch_val[rres], rres_far, q, emitter, rb,
                     sch_val[rb], gnet, dpin, DAISY_STM32.get(dpin, "?"), dpin in THREE_V3_ONLY, polarity,
                     r3(i_low), r3(i_mid), r3(i_hi), r3(i_ceiling), IF_MAX, r3(p_res), R_RATING_MW, r3(p_led),
                     PDISS[colour], r3(ib_min), r3(ib_max), r3(i_hi / ib_min)])
        say(f"{led} {colour}: +9V_FLAG -> {rres} {sch_val[rres]} -> {led}.{anode} (anode) -> {led}.{cath} (cathode) -> "
            f"{q} C, E={emitter}; base {rb} {sch_val[rb]} <- {gnet} (Daisy pin {dpin} {DAISY_STM32.get(dpin)}"
            f"{', 3.3 V-only' if dpin in THREE_V3_ONLY else ''}) | {polarity} | IF {i_low:.1f}-{i_hi:.1f} mA "
            f"(ceiling {i_ceiling:.1f}) vs {IF_MAX} | R {p_res:.0f} mW vs {R_RATING_MW:.0f} | LED {p_led:.0f} mW vs "
            f"{PDISS[colour]:.0f} | IB {ib_min:.2f}-{ib_max:.2f} mA, forced beta <= {i_hi / ib_min:.1f}")
write_csv("led_drive.csv", ["led", "colour", "anode_pad", "cathode_pad", "anode_R", "anode_R_value", "anode_R_supply",
                            "Q", "Q_emitter", "base_R", "base_R_value", "gpio_net", "daisy_pin", "stm32_pin",
                            "daisy_3v3_only", "polarity", "IF_low_mA", "IF_mid_mA", "IF_high_mA",
                            "IF_ceiling_mA", "IF_max_mA", "P_R_high_mW", "P_R_rating_mW", "P_LED_high_mW",
                            "P_LED_max_mW", "IB_min_mA", "IB_max_mA", "forced_beta_max"], rows)
M["led"] = {f"{r[0]} {r[1]}": dict(polarity=r[15], IF=(r[16], r[18]), ceiling=r[19], P_R=r[21], P_LED=r[23],
                                    IB=(r[25], r[26]), beta=r[27], gpio=r[11], pin=r[12], stm32=r[13])
            for r in rows}

# 7. input current budget
# Copper resistance of the input path: J1 -> bridge -> FB3..FB6 and the return J1.2 <- SW1 <- bridge,
# from the paths above (worst polarity), plus the ferrite DCR and the bridge drop.
PR = {(r[0], r[1], r[2]): float(r[4]) for r in csv.reader(open(os.path.join(OUT, "paths.csv"))) if r[4] not in ("", "R_mohm")}
fwd = max(PR[("Net-(D2-A)", "J1.1", "D2.2")], PR[("Net-(D2-A)", "J1.1", "D5.1")]) \
    + max(PR[("Net-(D2-K)", "D2.1", "FB3.1")], PR[("Net-(D2-K)", "D2.1", "D3.1")] + PR[("Net-(D2-K)", "D2.1", "FB3.1")]) \
    + PR[("Net-(FB3-Pad2)", "FB3.2", "FB4.1")] + PR[("Net-(FB4-Pad2)", "FB4.2", "FB5.1")] \
    + PR[("Net-(C15-Pad1)", "FB5.2", "FB6.1")]
ret = PR[("Net-(SW1-A)", "J1.2", "SW1.1")] + max(PR[("Net-(D3-A)", "SW1.2", "D3.2")], PR[("Net-(D3-A)", "SW1.2", "D4.1")])
R_CU_IN = (fwd + ret) / 1e3            # ohm
R_FB = 4 * 0.050                       # [DS BLM18PG121SN1D / BOM C14709] DCR <= 50 mohm, 2 A rated, x4 in series
V_BRIDGE_MAX = 0.9                     # [DS 1N5817W] VF <= 0.45 V at 1 A, two diodes conduct
R_FILT = 3.3 + 3.3                     # R29 + R30 (BOM C2960677: 3.3 ohm 1 W 2512)
R_CU_DSY = (PR[("/+9V_FLAG", "FB6.2", "R29.1")] + PR[("Net-(C17-Pad1)", "R29.2", "R30.1")]
            + PR[("/DSY_VIN", "R30.2", "A1.39")]) / 1e3
I_OLED = 0.375                         # [DS NHD-2.7-12864WDW3 p7] IDD max, VDD 3.3 V, 100 % on
ETA = 0.85                             # [DS TPS6217x Fig. 13] ~88 % at 0.5 A, VIN 8-9 V; 0.85 used as a floor
I_LED = sum(r[18] for r in rows) / 1e3  # all six dies on, IF_high
NECK_IN = ipc2221_ext(0.2)             # 0.2 mm segment on Net-(C15-Pad1), all input current
say(f"\n## Input budget (9.0 V in; bridge <= {V_BRIDGE_MAX} V; ferrites <= {R_FB:.2f} ohm; input copper "
    f"{R_CU_IN * 1e3:.0f} mohm; R29+R30 {R_FILT} ohm + {R_CU_DSY * 1e3:.0f} mohm copper)")
budget = []
for i_d in (0.1, 0.2, 0.3, 0.4, 0.5):
    v_flag = 9.0
    for _ in range(5):
        i_u6 = 3.3 * I_OLED / (ETA * v_flag)
        i_tot = i_u6 + I_LED + i_d
        v_flag = 9.0 - V_BRIDGE_MAX - i_tot * (R_FB + R_CU_IN)
    v_dsy = v_flag - i_d * (R_FILT + R_CU_DSY)
    budget.append([i_d, r3(i_u6), r3(I_LED), r3(i_tot), r3(v_flag), r3(v_dsy), r3(i_d ** 2 * 3.3), r3(NECK_IN)])
    say(f"Daisy VIN {i_d:.1f} A: U6 in {i_u6:.3f} A, LEDs {I_LED:.3f} A, total {i_tot:.3f} A "
        f"(bridge 1 A, ferrite 2 A, 0.2 mm input neck {NECK_IN:.2f} A @dT10) -> /+9V_FLAG >= {v_flag:.2f} V, "
        f"DSY_VIN >= {v_dsy:.2f} V (Seed3 min 4 V), R29/R30 {i_d ** 2 * 3.3:.3f} W each (1 W)")
i_d_vin = (budget[0][4] - 4.0) / (R_FILT + R_CU_DSY)
say(f"Daisy current at which DSY_VIN would reach 4.0 V: {i_d_vin:.2f} A; at which R29/R30 reach 1 W: "
    f"{math.sqrt(1 / 3.3):.2f} A; at which the input total reaches the 0.2 mm neck's ΔT10 capacity: "
    f"{NECK_IN - budget[0][1] - I_LED:.2f} A")
write_csv("input_budget.csv", ["I_daisy_A", "I_U6_in_A", "I_LED_A", "I_total_A", "V_9VFLAG_min_V", "V_DSY_VIN_min_V",
                               "P_R29_R30_each_W", "neck_0p2_capacity_A"], budget)
M["input_budget"] = budget
M["input_copper_mohm"] = r3(R_CU_IN * 1e3)

with open(os.path.join(OUT, "summary.txt"), "w") as f:
    f.write("\n".join(S) + "\n")
with open(os.path.join(OUT, "metrics.json"), "w") as f:
    json.dump(M, f, indent=1, default=str)
