#!/usr/bin/env python3
"""Pass 1 cross-check: pcbnew extraction (Rev5 pcb) vs Gerber verification
(V5 fab set) vs Gerber verification (built V4.1 fab set).

Usage: pass1_crosscheck.py PCBNEW_DIR V5_DIR V41_DIR > crosscheck.md
  PCBNEW_DIR  output of pass1_extract.py on rev5/WavetableController.kicad_pcb
  V5_DIR      output of pass1_gerber_verify.py on rev5/ManifoldGerbs_V5
  V41_DIR     output of pass1_gerber_verify.py on rev5/prior_V4.1/ManifoldGerbs_V4.1

Prints a Markdown table, one row per Pass 1 item: the value each method
measured and whether pcbnew and the V5 Gerbers agree within TOL (polygon
approximation plus the drill file's 0.001 mm coordinate rounding).
"""
import collections
import csv
import os
import sys

PC, V5, V41 = sys.argv[1:4]
TOL = 0.002


def rows(d, name):
    with open(os.path.join(d, name)) as f:
        return list(csv.DictReader(f))


def f(x):
    return float(x)


def base(label):
    """Strip the position suffix so NPTH/via labels compare across methods."""
    return label.split(" @")[0]


out = []


def row(item, pc, v5, v41, agree, note=""):
    out.append(f"| {item} | {pc} | {v5} | {v41} | {'yes' if agree else '**NO**'} | {note} |")


# 1. 0.10 mm track per net
def thin(d):
    return {(r["net"], r["layer"]): f(r["length_mm"]) for r in rows(d, "tracks_0p10_by_net.csv")}


t_pc, t_5, t_41 = thin(PC), thin(V5), thin(V41)
agree = t_pc.keys() == t_5.keys() and all(abs(t_pc[k] - t_5[k]) < 0.01 for k in t_pc)
row("0.10 mm track: net/layer groups, total length",
    f"{len(t_pc)} groups, {sum(t_pc.values()):.2f} mm", f"{len(t_5)} groups, {sum(t_5.values()):.2f} mm",
    f"{len(t_41)} groups, {sum(t_41.values()):.2f} mm"
    + (" (same groups)" if t_41.keys() == t_5.keys() else " (groups differ)"), agree)


# 2. SMD pad gaps
def smd(d):
    s = {}
    for r in rows(d, "smd_pad_gaps.csv"):
        s[tuple(sorted([r["pad_a"], r["pad_b"]]))] = f(r["gap_mm"])
    return s


s_pc, s_5, s_41 = smd(PC), smd(V5), smd(V41)
lo = lambda s: sorted(k for k, v in s.items() if v < 0.1505)
agree = s_pc.keys() == s_5.keys() and all(abs(s_pc[k] - s_5[k]) < TOL for k in s_pc)
row("SMD pad-pad (different nets) pairs within 0.5 mm; pairs at 0.150 mm",
    f"{len(s_pc)}; {len(lo(s_pc))} (U3/U4)", f"{len(s_5)}; {len(lo(s_5))}", f"{len(s_41)}; {len(lo(s_41))}",
    agree and lo(s_pc) == lo(s_5), "same pairs" if lo(s_41) == lo(s_5) else "")


# 3. annular rings below 0.25 mm (PTH)
def rings(d):
    c = collections.defaultdict(list)
    for r in rows(d, "annular_rings.csv"):
        if not r["item"].startswith("via") and f(r["ring_mm"]) < 0.25:
            c[(r["item"], r["hole_w_mm"], r["hole_len_mm"])].append(f(r["ring_mm"]))
    return c


r_pc, r_5, r_41 = rings(PC), rings(V5), rings(V41)
for key in sorted(r_pc, key=lambda k: min(r_pc[k])):
    a, b, c = r_pc.get(key, []), r_5.get(key, []), r_41.get(key, [])
    row(f"PTH ring {key[0]} (hole {key[1]}×{key[2]})",
        f"{min(a):.4f} ×{len(a)}", f"{min(b):.4f} ×{len(b)}" if b else "—",
        f"{min(c):.4f} ×{len(c)}" if c else "—",
        bool(b) and len(a) == len(b) and abs(min(a) - min(b)) < TOL)
extra = set(r_5) - set(r_pc)
if extra:
    row("PTH rings < 0.25 only in V5 Gerbers", "—", str(sorted(extra)), "", False)


def vring(d):
    return min(f(r["ring_mm"]) for r in rows(d, "annular_rings.csv") if r["item"].startswith("via"))


row("Via ring min", f"{vring(PC):.4f}", f"{vring(V5):.4f}", f"{vring(V41):.4f}",
    abs(vring(PC) - vring(V5)) < TOL, "drill-file coordinates are rounded to 0.001 mm")


# 4. slots
def slots(d):
    return collections.Counter((r["kind"], base(r["label"]).rstrip("."), r["width_mm"], r["length_mm"])
                               for r in rows(d, "slots.csv"))


sl_pc, sl_5, sl_41 = slots(PC), slots(V5), slots(V41)


def slot_sum(c, pred):
    return sum(n for k, n in c.items() if pred(k))


narrow = lambda k: k[0] == "pth" and f(k[2]) < 0.5
short = lambda k: k[0] == "pth" and f(k[3]) / f(k[2]) < 2.0
row("Plated slots narrower than 0.5 mm", slot_sum(sl_pc, narrow), slot_sum(sl_5, narrow), slot_sum(sl_41, narrow),
    slot_sum(sl_pc, narrow) == slot_sum(sl_5, narrow), "all 0.4 × 1.4 mm jack T/R/S; V4.1 adds J7")
row("Plated slots with length < 2 × width", slot_sum(sl_pc, short), slot_sum(sl_5, short),
    slot_sum(sl_41, short), slot_sum(sl_pc, short) == slot_sum(sl_5, short),
    "0.8 × 1.5 jack TN/RN and 1.5 × 2.8 ENC MP")
row("All slots (kind, pad, width, length) identical", f"{sum(sl_pc.values())} slots",
    "same set" if sl_pc == sl_5 else f"differs: {sl_pc - sl_5} / {sl_5 - sl_pc}",
    f"{sum(sl_41.values())} slots", sl_pc == sl_5)


# 5. hole-to-hole
def h2h(d):
    m = {}
    for r in rows(d, "hole_to_hole.csv"):
        m[r["category"]] = min(m.get(r["category"], 99), f(r["gap_mm"]))
    return m


h_pc, h_5, h_41 = h2h(PC), h2h(V5), h2h(V41)
for cat in sorted(h_pc):
    row(f"Hole-to-hole min, {cat}", f"{h_pc[cat]:.4f}", f"{h_5.get(cat, 0):.4f}", f"{h_41.get(cat, 0):.4f}",
        abs(h_pc[cat] - h_5.get(cat, 99)) < TOL)


# 6. hole to copper
def h2c(d):
    m = {}
    for r in rows(d, "hole_to_copper.csv"):
        k = (r["hole_kind"], r["copper_kind"])
        if k not in m or f(r["gap_mm"]) < m[k][0]:
            m[k] = (f(r["gap_mm"]), base(r["hole"]), r["copper"])
    return m


c_pc, c_5, c_41 = h2c(PC), h2c(V5), h2c(V41)
for k in sorted(c_pc, key=lambda k: c_pc[k][0]):
    a, b, c = c_pc[k], c_5.get(k), c_41.get(k)
    row(f"Hole→other-net copper min, {k[0]}→{k[1]}", f"{a[0]:.4f} ({a[1]}→{a[2]})",
        f"{b[0]:.4f} ({b[1]}→{b[2]})" if b else "—", f"{c[0]:.4f}" if c else "—",
        bool(b) and abs(a[0] - b[0]) < TOL)


# 7. edge
def edge(d):
    m = {}
    for r in rows(d, "copper_to_edge.csv"):
        k = r["kind"]
        m[k] = min(m.get(k, 99), f(r["edge_gap_mm"]))
    return m


e_pc, e_5, e_41 = edge(PC), edge(V5), edge(V41)
for k in sorted(e_pc, key=lambda k: e_pc[k]):
    row(f"Copper→board edge min, {k}", f"{e_pc[k]:.4f}", f"{e_5.get(k, 0):.4f}", f"{e_41.get(k, 0):.4f}",
        abs(e_pc[k] - e_5.get(k, 99)) < TOL, "Edge.Cuts arcs are chords in the Gerber" if k == "pad" else "")


# 8. mask
def web(d, key="web_mm"):
    v = [f(r[key]) for r in rows(d, "mask_webs.csv") if f(r[key]) > 0]
    return min(v)


def m2t(d):
    return min(f(r["gap_mm"]) for r in rows(d, "mask_to_track.csv"))


row("Mask web min between separate openings", f"{web(PC):.4f}", f"{web(V5):.4f}", f"{web(V41):.4f}",
    abs(web(PC) - web(V5)) < TOL, "1:1 mask, expansion 0 on every pad")
row("Mask opening → other-net track min", f"{m2t(PC):.4f}", f"{m2t(V5):.4f}", f"{m2t(V41):.4f}",
    abs(m2t(PC) - m2t(V5)) < TOL)

print("| Item | pcbnew (Rev5 pcb) | V5 Gerbers | V4.1 Gerbers (built) | pcb = V5? | Note |")
print("|---|---|---|---|---|---|")
print("\n".join(out))
