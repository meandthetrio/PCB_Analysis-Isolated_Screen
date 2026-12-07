#!/usr/bin/env python3
"""Rev5 Pass 4, method B for the position file: each CPL row against the copper
in the Gerbers (no pcbnew), for V5 and for the built V4.1.

Usage: pass4_placement.py V5_GERBER_DIR V5_POS V41_GERBER_DIR V41_POS OUT_DIR

For every reference in a position file:
  side     the layer its pads are on (SMD pads on B.Cu = bottom) vs the row's Layer
  offset   the row's Mid X/Y vs the centre of the part's pad bounding box. KiCad
           exports the footprint origin; JLCPCB asks for the part centre. Where
           they differ the assembler has to move the part in its preview
  pin 1    angle of the pad-centre -> pin-1 vector
Across V4.1 -> V5, for references in both position files:
  the row's change in position and rotation vs the change in the copper (pad
  centre moved by the same amount; pin-1 vector turned by the rotation change,
  sign reversed on the bottom side, where the footprint is mirrored).
Within V5, parts with the same pad pattern must show one fixed relation between
row rotation and pin-1 angle; a row that breaks it has a rotation the copper
does not support.
Also: whether each part's copper (pad sizes and relative positions) is the same
on V5 as on the built V4.1.

Writes rows_V5.csv, rows_V4.1.csv, v41_to_v5.csv, metrics.json, summary.txt.
"""
import collections
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gerber_x2 import func_kind, parse_gerber  # noqa: E402

V5, POS5, V41, POS41, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
M, S = {}, []


def say(s=""):
    S.append(s)


def parts_from_gerber(d):
    """ref -> {layer: [(pin, func, geom)]} from the pad flashes/regions of both copper layers."""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for lay, f in (("F", "F_Cu"), ("B", "B_Cu")):
        for o in parse_gerber(os.path.join(d, f"WavetableController-{f}.gbr")):
            if not o["pad"] or func_kind(o["func"]) != "pad":
                continue
            ref, pin = (o["pad"].split(",") + [""])[:2]
            out[ref][lay].append((pin, (o["func"] or "").split(",")[0], o["geom"]))
    return out


def read_pos(path):
    rows = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            rows[r["Designator"]] = (float(r["Mid X"]), -float(r["Mid Y"]), float(r["Rotation"]),
                                     r["Layer"].strip().lower())
    return rows


def describe(pads):
    smd = [p for p in pads["B"] + pads["F"] if p[1] == "SMDPad"]
    side = ("bottom" if all(p in pads["B"] for p in smd) else "top" if all(p in pads["F"] for p in smd) else "both") \
        if smd else "through-hole"
    lay = pads["B"] if side in ("bottom", "through-hole") and pads["B"] else pads["F"]
    xs = [v for p in lay for v in (p[2].bounds[0], p[2].bounds[2])]
    ys = [v for p in lay for v in (p[2].bounds[1], p[2].bounds[3])]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    p1 = [p[2].centroid for p in lay if p[0] in ("1", "A1")]
    ang = None
    if p1:
        px, py = sum(p.x for p in p1) / len(p1), sum(p.y for p in p1) / len(p1)
        if math.hypot(px - cx, py - cy) > 0.05:
            ang = math.degrees(math.atan2(-(py - cy), px - cx)) % 360  # maths convention, y up
    sig = sorted((p[0], round(p[2].area, 3), round(p[2].centroid.x - cx, 2), round(p[2].centroid.y - cy, 2))
                 for p in lay)
    shape = tuple(sorted(round(p[2].area, 2) for p in lay))
    return {"side": side, "cx": cx, "cy": cy, "pin1": ang, "sig": sig, "shape": (len(lay), shape)}


def adiff(a, b):
    return (a - b + 180) % 360 - 180


builds = {}
for tag, gd, pp in (("V5", V5, POS5), ("V4.1", V41, POS41)):
    g = parts_from_gerber(gd)
    pos = read_pos(pp)
    rows, info = [], {}
    for ref in sorted(pos):
        x, y, rot, layer = pos[ref]
        if ref not in g:
            rows.append([ref, x, y, rot, layer, "NO COPPER", "", "", "", ""])
            continue
        d = describe(g[ref])
        info[ref] = d
        off = math.hypot(x - d["cx"], y - d["cy"])
        side_ok = d["side"] == layer or d["side"] == "through-hole"
        rows.append([ref, x, y, rot, layer, d["side"], round(d["cx"], 3), round(d["cy"], 3), round(off, 3),
                     "" if d["pin1"] is None else round(d["pin1"], 1), "" if side_ok else "SIDE DIFFERS"])
    with open(os.path.join(OUT, f"rows_{tag}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ref", "pos_x", "pos_y_pcb", "rot", "layer", "copper_side", "pad_centre_x", "pad_centre_y",
                    "origin_offset_mm", "pin1_angle", "flag"])
        w.writerows(rows)
    builds[tag] = (g, pos, info, rows)
    M[tag] = {"rows": len(rows), "no_copper": [r[0] for r in rows if r[5] == "NO COPPER"],
              "side_differs": [r[0] for r in rows if r[-1] == "SIDE DIFFERS"],
              "offset_over_0.25mm": sorted(([r[0], r[8]] for r in rows if isinstance(r[8], float) and r[8] > 0.25),
                                           key=lambda t: -t[1])}

# ------------------------------------------------------------- rotation consistency within V5
g5, pos5, info5, _ = builds["V5"]
groups = collections.defaultdict(list)
for ref, d in info5.items():
    if d["pin1"] is not None:
        groups[(d["side"], d["shape"])].append(ref)
best = None
for sgn in (1, -1):  # bottom side: pin-1 angle = const - rotation (mirrored) or + rotation
    spread, out = 0.0, []
    for key, refs in groups.items():
        s = sgn if key[0] == "bottom" else 1
        rel = {r: (info5[r]["pin1"] - s * pos5[r][2]) % 360 for r in refs}
        mode = collections.Counter(round(v) % 360 for v in rel.values()).most_common(1)[0][0]
        near = [v for v in rel.values() if abs(adiff(v, mode)) <= 2]
        base = round((mode + sum(adiff(v, mode) for v in near) / len(near)) % 360, 1)
        for r, v in rel.items():
            dv = abs(adiff(v, base))
            spread += dv
            if dv > 2:
                out.append([r, round(v, 1), base])
    M.setdefault("rotation_rows_breaking_relation_by_sign", {})["+rotation" if sgn == 1 else "-rotation"] = len(out)
    if best is None or spread < best[0]:
        best = (spread, sgn, out)
_, sgn, outliers = best
tested = {k: v for k, v in groups.items() if len({pos5[r][2] for r in v}) > 1}
M["rotation_relation_bottom"] = "pin-1 angle = constant - rotation" if sgn == -1 else "pin-1 angle = constant + rotation"
M["rotation_groups"] = len(groups)
M["rotation_groups_with_several_rotations"] = len(tested)
M["rotation_instances_tested"] = sum(len(v) for v in tested.values())
M["rotation_outliers"] = outliers

# ------------------------------------------------------------- V4.1 -> V5
g41, pos41, info41, _ = builds["V4.1"]
vrows = []
for ref in sorted(set(pos5) | set(pos41)):
    a, b = pos41.get(ref), pos5.get(ref)
    da, db = info41.get(ref), info5.get(ref)
    if not (a and b and da and db):
        vrows.append([ref, "V5 only" if b and not a else "V4.1 only" if a and not b else "no copper", "", "", "", "",
                      "", ""])
        continue
    dpos = (b[0] - a[0], b[1] - a[1])
    dcop = (db["cx"] - da["cx"], db["cy"] - da["cy"])
    drot = adiff(b[2], a[2])
    s = sgn if db["side"] == "bottom" else 1
    dpin = adiff(db["pin1"], da["pin1"]) if db["pin1"] is not None and da["pin1"] is not None else None
    move_ok = math.hypot(dpos[0] - dcop[0], dpos[1] - dcop[1]) < 0.01
    rot_ok = dpin is None or abs(adiff(dpin, s * drot)) < 1
    same_cu = da["sig"] == db["sig"]
    changed = math.hypot(*dpos) > 0.001 or abs(drot) > 0.01 or not same_cu
    vrows.append([ref, "same row" if not changed else "changed", f"{dpos[0]:+.3f},{dpos[1]:+.3f}", f"{drot:+.1f}",
                  f"{dcop[0]:+.3f},{dcop[1]:+.3f}", "" if dpin is None else f"{dpin:+.1f}",
                  "same" if same_cu else "DIFFERENT", "agree" if move_ok and rot_ok else "DISAGREE"])
with open(os.path.join(OUT, "v41_to_v5.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "pos_row", "row_moved_dx_dy", "row_rotated", "copper_moved_dx_dy", "pin1_turned",
                "copper_pattern", "row_vs_copper"])
    w.writerows(vrows)
M["v41_to_v5"] = dict(collections.Counter(r[1] for r in vrows))
M["v41_to_v5_changed"] = [r[0] for r in vrows if r[1] == "changed"]
M["v41_to_v5_disagree"] = [r[0] for r in vrows if r[7] == "DISAGREE"]
M["v41_to_v5_copper_pattern_changed"] = [r[0] for r in vrows if r[6] == "DIFFERENT"]
cu_all = {}
for ref in sorted(set(g5) | set(g41)):
    if ref in g5 and ref in g41:
        cu_all[ref] = describe(g5[ref])["sig"] == describe(g41[ref])["sig"]
M["copper_pattern_same_as_V41_all_parts"] = sum(cu_all.values())
M["copper_pattern_changed_all_parts"] = [r for r, v in cu_all.items() if not v]
M["parts_V5_only"] = sorted(set(g5) - set(g41))
M["parts_V41_only"] = sorted(set(g41) - set(g5))

# inventory of the V5 copper, for the cross-check with the BOM join
kinds = {ref: {p[1] for lay in ("F", "B") for p in g5[ref][lay]} for ref in g5}
M["V5_gerber_refs"] = sorted(g5)
M["V5_smd_refs_top"] = sorted(r for r in g5 if any(p[1] == "SMDPad" for p in g5[r]["F"]))
M["V5_smd_refs_bottom"] = sorted(r for r in g5 if any(p[1] == "SMDPad" for p in g5[r]["B"]))
M["V5_through_hole_only_refs"] = sorted(r for r, k in kinds.items() if k and k <= {"ComponentPad"})
for lay in ("F", "B"):  # paste carries no pad attributes: assign each aperture to the copper pad under it
    paste = parse_gerber(os.path.join(V5, f"WavetableController-{lay}_Paste.gbr"))
    M[f"V5_{lay}_paste_apertures"] = len(paste)
    by = collections.Counter()
    for o in paste:
        c = o["geom"].centroid
        hit = [r for r in g5 for p in g5[r][lay] if p[2].contains(c)]
        by[hit[0] if hit else "(no pad)"] += 1
    M[f"V5_{lay}_paste_by_ref"] = dict(sorted(by.items())) if lay == "F" else len(by)
M["V5_smd_refs_top_with_paste"] = sorted(r for r in M["V5_F_paste_by_ref"] if r != "(no pad)")
with open(os.path.join(OUT, "metrics.json"), "w") as fh:
    json.dump(M, fh, indent=1)

say("# Pass 4 method B: position file vs Gerber copper (V5 and built V4.1)")
for tag in ("V5", "V4.1"):
    m = M[tag]
    say(f"{tag}: {m['rows']} rows; no copper for {m['no_copper'] or 'none'}; side differs {m['side_differs'] or 'none'}; "
        f"origin more than 0.25 mm from the pad centre: {len(m['offset_over_0.25mm'])}")
    for r, o in m["offset_over_0.25mm"]:
        say(f"  {r}: {o:.2f} mm")
say(f"rotation vs pin 1 (V5): bottom side follows '{M['rotation_relation_bottom']}'; {M['rotation_groups']} pad patterns, "
    f"{M['rotation_groups_with_several_rotations']} with more than one rotation ({M['rotation_instances_tested']} parts); "
    f"rows that break the relation: {M['rotation_outliers'] or 'none'} (rows breaking each candidate relation: "
    f"{M['rotation_rows_breaking_relation_by_sign']})")
say(f"V4.1 -> V5 rows: {M['v41_to_v5']}; changed: {' '.join(M['v41_to_v5_changed']) or 'none'}; "
    f"row change vs copper change disagree: {M['v41_to_v5_disagree'] or 'none'}")
say(f"copper pattern changed since V4.1 (all parts): {M['copper_pattern_changed_all_parts'] or 'none'}; "
    f"parts new in V5: {M['parts_V5_only'] or 'none'}; gone: {M['parts_V41_only'] or 'none'}")
for r in vrows:
    if r[1] == "changed":
        say(f"  {r[0]}: row moved {r[2]} rot {r[3]}; copper moved {r[4]}, pin 1 turned {r[5]}; pattern {r[6]}: {r[7]}")
with open(os.path.join(OUT, "summary.txt"), "w") as fh:
    fh.write("\n".join(S) + "\n")
print("\n".join(S))
