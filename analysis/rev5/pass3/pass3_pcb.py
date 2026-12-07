#!/usr/bin/env python3
"""Rev5 Pass 3, method A: connectivity from KiCad (schematic netlist + pcbnew).

Usage: pass3_pcb.py PCB SCH_NETLIST_XML OUT_DIR [--refill SAVE_AS]
  PCB              rev5/WavetableController.kicad_pcb (read only)
  SCH_NETLIST_XML  kicad-cli sch export netlist --format kicadxml of the Rev5 schematic
  OUT_DIR          scratch directory
  --refill SAVE_AS refill every zone in memory first (pcbnew ZONE_FILLER) and save the
                   refilled board to SAVE_AS (a scratch path), so KiCad's DRC can be run
                   on it too. Never point SAVE_AS at the design file.

Writes:
  pin_nets.csv      every schematic pin and pcb pad: schematic net, pcb pad net, match
  net_partition.csv every schematic net: its pins, the pcb nets those pins carry
  single_pin.csv    schematic nets with one pin, and pcb nets with one pad
  copper_groups.csv per net: connected pieces of copper (pads, tracks, vias, zone
                    islands; same-layer touching joins, vias and PTH pads join layers)
  vias.csv          every via: the layers on which it touches other copper of its net
  summary.txt, metrics.json
The copper model: pads as pcbnew's effective polygons, tracks as round-ended
strokes, vias as their pad circle on each layer, zones as their stored fill
(or a fresh fill with --refill). Two items join when their shapes touch on a
copper layer they share.
"""
import collections
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew
from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

args = sys.argv[1:]
REFILL = None
if "--refill" in args:
    i = args.index("--refill")
    REFILL = args[i + 1]
    del args[i:i + 2]
PCB, NETXML, OUT = args[:3]
if REFILL and os.path.abspath(REFILL) == os.path.abspath(PCB):
    sys.exit("--refill SAVE_AS must not be the design file")
os.makedirs(OUT, exist_ok=True)

TOMM = pcbnew.ToMM
board = pcbnew.LoadBoard(PCB)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LNAME = {F: "F.Cu", B: "B.Cu"}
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


def sps_to_shapely(sps, split=False):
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
    if split:
        return polys
    return make_valid(unary_union(polys)) if polys else Polygon()


def xy(p):
    return (TOMM(p.x), TOMM(p.y))


if REFILL:
    filler = pcbnew.ZONE_FILLER(board)
    zones = board.Zones()
    filler.Fill(zones)
    os.makedirs(os.path.dirname(os.path.abspath(REFILL)), exist_ok=True)
    if not pcbnew.SaveBoard(REFILL, board) or not os.path.exists(REFILL):
        sys.exit(f"could not save the refilled board to {REFILL}")
    say(f"# zones refilled in memory and saved to {os.path.basename(REFILL)} (scratch)")

# ----------------------------------------------------------- 1. schematic netlist
root = ET.parse(NETXML).getroot()
sch_pin = {}          # (ref, pin) -> net
sch_info = {}         # (ref, pin) -> (pinfunction, pintype)
sch_nets = collections.defaultdict(set)
for n in root.find("nets"):
    for x in n.findall("node"):
        k = (x.get("ref"), x.get("pin"))
        sch_pin[k] = n.get("name")
        sch_info[k] = (x.get("pinfunction") or "", x.get("pintype") or "")
        sch_nets[n.get("name")].add(k)
sch_refs = {c.get("ref") for c in root.find("components")}

# ----------------------------------------------------------- 2. pcb pads
pcb_pad = collections.defaultdict(set)   # (ref, num) -> {net}
pads = []                                # (key, pad)
unnumbered = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        num = pad.GetNumber()
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not pad.IsOnCopperLayer():
            continue  # NPTH holes and paste-only apertures (U3, U4, U6 exposed-pad paste)
        if not num:
            unnumbered.append((ref, pad.GetNetname(), xy(pad.GetPosition())))
            continue
        pcb_pad[(ref, num)].add(pad.GetNetname())
        pads.append(((ref, num), pad))
pcb_refs = {fp.GetReference() for fp in board.GetFootprints()}
pcb_nets = collections.defaultdict(set)
for k, ns in pcb_pad.items():
    for n in ns:
        if n:
            pcb_nets[n].add(k)

say(f"# Pass 3 method A: {os.path.basename(PCB)} + schematic netlist")
say(f"schematic: {len(sch_refs)} symbols, {len(sch_nets)} nets, {len(sch_pin)} pins")
say(f"pcb: {len(pcb_refs)} footprints, {len(pcb_nets)} nets on pads, {len(pcb_pad)} numbered pads "
    f"(+{len(unnumbered)} unnumbered copper pads)")
say(f"symbols not on pcb: {sorted(sch_refs - pcb_refs)}; footprints not in schematic: {sorted(pcb_refs - sch_refs)}")
M["sch_symbols"], M["sch_nets"], M["sch_pins"] = len(sch_refs), len(sch_nets), len(sch_pin)
M["pcb_footprints"], M["pcb_nets"], M["pcb_pads"] = len(pcb_refs), len(pcb_nets), len(pcb_pad)
M["sym_not_on_pcb"], M["fp_not_in_sch"] = sorted(sch_refs - pcb_refs), sorted(pcb_refs - sch_refs)
M["unnumbered_pads"] = [(r, n, [round(v, 3) for v in p]) for r, n, p in unnumbered]

# pin-level comparison
rows, mism, sch_only, pcb_only = [], [], [], []
for k in sorted(set(sch_pin) | set(pcb_pad)):
    sn = sch_pin.get(k)
    pn = pcb_pad.get(k)
    pns = ";".join(sorted(pn)) if pn else None
    if sn is None:
        st = "pcb only"
        pcb_only.append(k)
    elif pn is None:
        st = "schematic only"
        sch_only.append(k)
    elif pn == {sn}:
        st = "same"
    elif sn.startswith("unconnected-") and pn == {""}:
        st = "same (no-connect, no pcb net)"
    else:
        st = "DIFFERENT"
        mism.append((k, sn, pns))
    rows.append([k[0], k[1], *sch_info.get(k, ("", "")), sn or "", pns if pns is not None else "", st])
write_csv("pin_nets.csv", ["ref", "pin", "pinfunction", "pintype", "sch_net", "pcb_net", "status"], rows)
M["pin_status"] = dict(collections.Counter(r[-1] for r in rows))
say(f"\n## Pin-level: {M['pin_status']}")
for k, sn, pns in mism:
    say(f"  DIFFERENT {k[0]}.{k[1]}: schematic {sn}, pcb {pns}")
say(f"  schematic-only pins: {[f'{r}.{p}' for r, p in sch_only]}")
say(f"  pcb-only pads: {[f'{r}.{p}' for r, p in pcb_only]}")
M["pin_mismatch"] = [[f"{k[0]}.{k[1]}", sn, pns] for k, sn, pns in mism]
M["sch_only_pins"] = [f"{r}.{p}" for r, p in sch_only]
M["pcb_only_pads"] = [f"{r}.{p}" for r, p in pcb_only]

# partition comparison (independent of net names)
rows, split, merged = [], [], []
for n, pins in sorted(sch_nets.items()):
    carried = collections.Counter()
    for k in pins:
        for pn in pcb_pad.get(k, {"<no pad>"}):
            carried[pn] += 1
    rows.append([n, len(pins), " ".join(sorted(f"{r}.{p}" for r, p in pins)),
                 ";".join(f"{x}:{c}" for x, c in sorted(carried.items()))])
    real = {x for x in carried if x not in ("<no pad>", "")}
    if len(real) > 1:
        split.append(n)
for pn, ks in pcb_nets.items():
    sn = {sch_pin.get(k, "<not in sch>") for k in ks}
    if len(sn) > 1:
        merged.append((pn, sorted(sn)))
write_csv("net_partition.csv", ["sch_net", "pins", "pin_list", "pcb_nets:count"], rows)
M["sch_nets_split_on_pcb"], M["pcb_nets_merging_sch_nets"] = split, merged
say(f"## Partition: schematic nets carried by >1 pcb net: {split}; pcb nets spanning >1 schematic net: {merged}")

# single-pin nets
rows = []
for n, pins in sorted(sch_nets.items()):
    if len(pins) == 1:
        (k,) = pins
        rows.append(["schematic", n, f"{k[0]}.{k[1]}", *sch_info[k], ";".join(sorted(pcb_pad.get(k, {"<no pad>"})))])
for n, ks in sorted(pcb_nets.items()):
    if len(ks) == 1:
        (k,) = ks
        rows.append(["pcb", n, f"{k[0]}.{k[1]}", *sch_info.get(k, ("", "")), sch_pin.get(k, "<not in sch>")])
write_csv("single_pin.csv", ["side", "net", "pin", "pinfunction", "pintype", "other_side_net"], rows)
M["single_pin_sch"] = [r[1] for r in rows if r[0] == "schematic"]
M["single_pin_pcb"] = [r[1] for r in rows if r[0] == "pcb"]
say(f"## Single-pin nets: schematic {len(M['single_pin_sch'])}, pcb {len(M['single_pin_pcb'])}: {M['single_pin_pcb']}")

# ----------------------------------------------------------- 3. copper groups per net
items_by_net = collections.defaultdict(list)   # net -> [dict(kind, name, layer, geom, key)]
for k, pad in pads:
    n = pad.GetNetname()
    if not n:
        continue
    for lay in (F, B):
        if pad.IsOnLayer(lay) and pad.FlashLayer(lay):
            items_by_net[n].append(dict(kind="pad", name=f"{k[0]}.{k[1]}", layer=lay,
                                        geom=sps_to_shapely(pad.GetEffectivePolygon(lay, pcbnew.ERROR_INSIDE)),
                                        key=("pad", pad.m_Uuid.AsString())))
vias = []
for t in board.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        vias.append(t)
        for lay in (F, B):
            if t.FlashLayer(lay):
                items_by_net[n].append(dict(kind="via", name=f"via@{xy(t.GetPosition())[0]:.3f},{xy(t.GetPosition())[1]:.3f}",
                                            layer=lay, geom=Point(xy(t.GetPosition())).buffer(TOMM(t.GetWidth(lay)) / 2, quad_segs=32),
                                            key=("via", t.m_Uuid.AsString())))
    elif t.GetClass() == "PCB_TRACK":
        g = LineString([xy(t.GetStart()), xy(t.GetEnd())]) if t.GetStart() != t.GetEnd() else Point(xy(t.GetStart()))
        items_by_net[n].append(dict(kind="track", name=f"track {TOMM(t.GetWidth()):.2f}", layer=t.GetLayer(),
                                    geom=g.buffer(TOMM(t.GetWidth()) / 2, quad_segs=32), key=("track", t.m_Uuid.AsString())))
    else:
        sys.exit(f"unhandled track class {t.GetClass()}")
for z in board.Zones():
    if z.GetIsRuleArea():
        continue
    for lay in (F, B):
        if not z.IsOnLayer(lay):
            continue
        for i, poly in enumerate(sps_to_shapely(z.GetFilledPolysList(lay), split=True)):
            items_by_net[z.GetNetname()].append(dict(kind="zone", name=f"{z.GetNetname()} zone island {LNAME[lay]} #{i}",
                                                     layer=lay, geom=poly, key=("zone", z.m_Uuid.AsString(), lay, i)))


def groups_for(net):
    items = items_by_net[net]
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b

    for lay in (F, B):
        idx = [i for i, it in enumerate(items) if it["layer"] == lay]
        if not idx:
            continue
        tree = STRtree([items[i]["geom"] for i in idx])
        for a, i in enumerate(idx):
            for b in tree.query(items[i]["geom"], predicate="intersects"):
                j = idx[int(b)]
                if j != i:
                    join(i, j)
    # same object on both layers (vias, PTH pads) joins the layers
    first = {}
    for i, it in enumerate(items):
        if it["kind"] in ("via", "pad"):
            if it["key"] in first:
                join(i, first[it["key"]])
            else:
                first[it["key"]] = i
    g = collections.defaultdict(list)
    for i in range(len(items)):
        g[find(i)].append(items[i])
    return list(g.values()), items


rows, opens, floating = [], [], []
via_touch = {}
for net in sorted(items_by_net):
    if not net:
        continue
    grps, items = groups_for(net)
    with_pads = [gp for gp in grps if any(it["kind"] == "pad" for it in gp)]
    for gi, gp in enumerate(sorted(grps, key=lambda gp: (-sum(it["kind"] == "pad" for it in gp),
                                                         sorted(it["name"] for it in gp)))):
        pl = sorted({it["name"] for it in gp if it["kind"] == "pad"})
        geom = unary_union([it["geom"] for it in gp])
        x0, y0, x1, y1 = geom.bounds
        kinds = collections.Counter(it["kind"] for it in gp)
        layers = sorted({LNAME[it["layer"]] for it in gp})
        rows.append([net, gi, len(pl), " ".join(pl), kinds["track"], len({it["key"] for it in gp if it["kind"] == "via"}),
                     kinds["zone"], "+".join(layers), round(geom.area, 3),
                     f"{x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}"])
        if not pl:
            floating.append(rows[-1])
    if len(with_pads) > 1:
        opens.append((net, [sorted({it['name'] for it in gp if it['kind'] == 'pad'}) for gp in with_pads]))
    # via layer use
    for lay in (F, B):
        idx = [i for i, it in enumerate(items) if it["layer"] == lay]
        tree = STRtree([items[i]["geom"] for i in idx])
        for i in idx:
            it = items[i]
            if it["kind"] != "via":
                continue
            hits = [items[idx[int(b)]] for b in tree.query(it["geom"], predicate="intersects")]
            others = [h for h in hits if h["key"] != it["key"]]
            via_touch.setdefault((net, it["name"]), {})[LNAME[lay]] = sorted({h["name"] for h in others})
write_csv("copper_groups.csv", ["net", "group", "n_pads", "pads", "tracks", "vias", "zone_islands", "layers",
                                "area_mm2", "bbox_mm"], rows)
M["nets_with_copper"] = len([n for n in items_by_net if n])
M["opens"] = opens
M["floating_groups"] = [[r[0], r[4], r[5], r[6], r[7], r[8], r[9]] for r in floating]
say(f"\n## Copper groups ({'refilled' if REFILL else 'stored fill'}): {M['nets_with_copper']} nets with copper")
say(f"  nets whose pads sit in more than one copper group (opens): {len(opens)}")
for net, gl in opens:
    for i, pl in enumerate(gl):
        say(f"    {net} group {i}: {len(pl)} pads: {' '.join(pl) if len(pl) <= 12 else ' '.join(pl[:12]) + ' ...'}")
say(f"  copper groups with no pad: {len(floating)}")
for r in floating:
    say(f"    {r[0]}: tracks {r[4]} vias {r[5]} zone islands {r[6]} on {r[7]}, {r[8]} mm2, bbox {r[9]}")

# GND zone islands: which pads each island reaches through the net's copper
gnd_groups, gnd_items = groups_for("GND")
isl_rows = []
for gp in gnd_groups:
    pl = sorted({it["name"] for it in gp if it["kind"] == "pad"})
    for it in gp:
        if it["kind"] == "zone":
            x0, y0, x1, y1 = it["geom"].bounds
            isl_rows.append([it["name"], round(it["geom"].area, 2), f"{x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}", len(pl)])
M["gnd_zone_islands"] = isl_rows
M["gnd_groups"] = [sorted({it["name"] for it in gp if it["kind"] == "pad"}) for gp in gnd_groups]
say(f"\n## GND: {len(gnd_groups)} copper group(s); zone islands per layer: "
    f"{collections.Counter(r[0].split()[3] for r in isl_rows)}")
for r in sorted(isl_rows, key=lambda r: r[1])[:6]:
    say(f"    smallest islands: {r}")

# vias
rows = []
for v in vias:
    n = v.GetNetname()
    name = f"via@{xy(v.GetPosition())[0]:.3f},{xy(v.GetPosition())[1]:.3f}"
    t = via_touch.get((n, name), {})
    used = [l for l in ("F.Cu", "B.Cu") if t.get(l)]
    rows.append([n, name, round(TOMM(v.GetDrillValue()), 3), round(TOMM(v.GetWidth(F)), 3), "+".join(used) or "none",
                 " | ".join(f"{l}: {', '.join(t.get(l, [])[:4])}" for l in ("F.Cu", "B.Cu"))])
write_csv("vias.csv", ["net", "via", "drill_mm", "dia_mm", "layers_connected", "touches"], rows)
dang = [r for r in rows if "+" not in r[4]]
M["vias"], M["vias_one_layer"] = len(rows), [[r[0], r[1], r[4], r[5]] for r in dang]
say(f"\n## Vias: {len(rows)}; connected on fewer than two layers: {len(dang)}")
for r in dang:
    say(f"    {r[0]} {r[1]} connected on {r[4]} ({r[5]})")

with open(os.path.join(OUT, "metrics.json"), "w") as fh:
    json.dump(M, fh, indent=1, default=str)
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
