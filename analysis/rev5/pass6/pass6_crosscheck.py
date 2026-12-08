#!/usr/bin/env python3
"""Pass 6 cross-check: method A (pcbnew, pass6_pcb.py) against method B (Gerbers,
pass6_gerber.py) on V5; method B on the built V4.1; rev-1 outline from both.

Usage: pass6_crosscheck.py A_DIR B_V5_DIR B_V41_DIR B_LEDFIX_DIR [REV1_DRC_JSON] > crosscheck.md

Every value in metrics.json is compared after flattening (nested keys joined
with '.'). Lengths agree within 0.002 mm, ratios within 0.002, areas within
1 % (0.005 mm2 floor); text, lists and counts must match exactly. Values the
two methods measure differently by design are listed apart and not counted:
  - silk stroke counts: A counts drawn objects, B counts plotted strokes
    (the set of widths below 0.15 mm is compared instead);
  - board-artwork silk area: KiCad 9 plots footprint text fields without
    %TO.C, so B cannot tell them from board artwork;
  - courtyard, DRC, text-height and J5-room values: pcbnew only (no Gerber courtyards);
  - build statistics: B only.
"""
import csv
import json
import math
import os
import sys

A, B, C, L = sys.argv[1:5]
R1DRC = sys.argv[5] if len(sys.argv) > 5 else None

NOT_COMPARED = {
    "board_art_mm2": "B: footprint text fields carry no %TO.C, so they count as artwork",
    "_widths.": "A counts objects, B counts strokes (thin-width sets compared instead)",
}
A_ONLY = ("courtyard", "drc_", "_small_text", "rev1_pcb", "j5_room", "m2.courtyard", "j8.f_courtyards", "u1_body.courtyards")
B_ONLY = ("build_stats", "pads_total", "n_vias", "edge_segments")
SKIP = ("rows", "verdicts")


def load(d):
    return json.load(open(os.path.join(d, "metrics.json")))


def flat(m, pre=""):
    out = {}
    for k, v in m.items():
        key = f"{pre}{k}"
        if isinstance(v, dict):
            out.update(flat(v, key + "."))
        else:
            out[key] = v
    return out


def thin(m):
    for s in ("F", "B"):
        w = m.get(f"silk_{s}_widths", {})
        m[f"silk_{s}_thin_widths"] = sorted(k for k in w if 0 < float(k) < 0.15 - 1e-6)


def tol(key):
    k = key.lower()
    if k.endswith("_mm2") or k.endswith(".area") or k.endswith(".paste") or k.endswith(".cu"):
        return "area"
    if any(t in k for t in ("ratio", "inside", "cover_min", "under_paste")):
        return 0.002
    return 0.002


def same(key, a, b):
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return a == b
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    t = tol(key)
    if t == "area":
        return abs(a - b) <= max(0.005, 0.01 * max(abs(a), abs(b)))
    return abs(a - b) <= t + 1e-9


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.4f}".rstrip("0").rstrip(".") if not math.isnan(v) else "nan"
    if isinstance(v, list):
        return " ".join(str(x) for x in v) if v else "(none)"
    return str(v)


ma, mb, mc, ml = load(A), load(B), load(C), load(L)
for m in (ma, mb, mc):
    thin(m)
fa, fb, fc = flat(ma), flat(mb), flat(mc)
keys = sorted(set(fa) | set(fb))
dis, rows, apart = 0, [], []
for k in keys:
    if k.split(".")[0] in SKIP:
        continue
    why = next((v for s, v in NOT_COMPARED.items() if s in k), None)
    if why:
        apart.append((k, fa.get(k), fb.get(k), why))
        continue
    if k not in fb and any(k.startswith(p) or p in k for p in A_ONLY):
        apart.append((k, fa.get(k), None, "pcbnew only"))
        continue
    if k not in fa and any(k.startswith(p) for p in B_ONLY):
        apart.append((k, None, fb.get(k), "Gerber only"))
        continue
    ok = k in fa and k in fb and same(k, fa[k], fb[k])
    dis += not ok
    v41 = fc.get(k)
    tag41 = "—" if k not in fc else ("same" if k in fb and same(k, fb[k], v41) else "**differs**")
    rows.append((k, fa.get(k), fb.get(k), "yes" if ok else "**NO**", v41, tag41))

print("# Pass 6 cross-check\n")
print("Method A: pcbnew (`pass6_pcb.py`); method B: Gerber X2 + Excellon (`pass6_gerber.py`). "
      "Both feed `pass6_rules.evaluate`, so this table tests the two extractions. Tolerances: "
      "lengths 0.002 mm, ratios 0.002, areas 1 % (0.005 mm2 floor), everything else exact.\n")
print("## V5 metrics, with the built V4.1 (method B)\n")
print("| Metric | A: pcbnew | B: Gerbers V5 | agree? | V4.1 (B) | V4.1 vs V5 |")
print("|---|---|---|---|---|---|")
for k, a, b, ok, c, t in rows:
    print(f"| `{k}` | {fmt(a)} | {fmt(b)} | {ok} | {fmt(c)} | {t} |")

print("\n## Not compared (one method only, or measured differently by design)\n")
print("| Metric | A | B (V5) | why |")
print("|---|---|---|---|")
for k, a, b, why in apart:
    print(f"| `{k}` | {fmt(a)} | {fmt(b)} | {why} |")


def centres(d):
    p = os.path.join(d, "centres.csv")
    return {r["ref"]: r for r in csv.DictReader(open(p))}


ca, cb, cc = centres(A), centres(B), centres(C)
print("\n## Part centres (mean of distinct copper-pad positions): A vs B on V5\n")
miss = sorted(set(ca) ^ set(cb))
worst = max(((math.hypot(float(ca[r]["x"]) - float(cb[r]["x"]), float(ca[r]["y"]) - float(cb[r]["y"])), r)
             for r in set(ca) & set(cb)), default=(0.0, ""))
side_diff = sorted(r for r in set(ca) & set(cb) if ca[r]["side"] != cb[r]["side"] and cb[r]["side"])
side_none = sorted(r for r in set(ca) & set(cb) if not cb[r]["side"])
cdis = len(miss) + (worst[0] > 0.002) + len(side_diff)
dis += cdis
print(f"- parts in A: {len(ca)}, in B: {len(cb)}; in one only: {' '.join(miss) or 'none'}")
print(f"- largest centre difference: {worst[0]:.4f} mm ({worst[1]})")
print(f"- side differs: {' '.join(side_diff) or 'none'}; B could not tell the side of: {' '.join(side_none) or 'none'}")

print("\n## Part moves, built V4.1 → V5 (method B on both Gerber sets)\n")
moved = []
for r in sorted(set(cb) & set(cc)):
    dx = float(cb[r]["x"]) - float(cc[r]["x"])
    dy = float(cb[r]["y"]) - float(cc[r]["y"])
    if math.hypot(dx, dy) > 0.01 or cb[r]["side"] != cc[r]["side"]:
        moved.append((r, dx, dy, cc[r]["side"], cb[r]["side"]))
print(f"- parts on both: {len(set(cb) & set(cc))}; moved more than 0.01 mm or changed side: {len(moved)}")
print(f"- only on V4.1: {' '.join(sorted(set(cc) - set(cb))) or 'none'}; only on V5: {' '.join(sorted(set(cb) - set(cc))) or 'none'}\n")
if moved:
    print("| Part | dx (mm) | dy (mm) | side V4.1 → V5 |")
    print("|---|---|---|---|")
    for r, dx, dy, s0, s1 in sorted(moved, key=lambda t: -math.hypot(t[1], t[2])):
        print(f"| {r} | {dx:+.3f} | {dy:+.3f} | {s0 or '?'} → {s1 or '?'} |")

print("\n## Rev-1 outline (F-010): top-level rev-1 pcb (A) vs Manifold_Gerb_LedFix (B)\n")
r1 = ma.get("rev1_pcb", {})
print("| Metric | A: rev-1 pcb | B: LedFix Gerbers | agree? |")
print("|---|---|---|---|")
for k in ("outline.w", "outline.h", "outline.concave", "sw1_edge"):
    a_ = flat(r1).get(k)
    b_ = flat(ml).get(k)
    ok = a_ is not None and b_ is not None and same(k, a_, b_)
    dis += not ok
    print(f"| `{k}` | {fmt(a_)} | {fmt(b_)} | {'yes' if ok else '**NO**'} |")

if R1DRC:
    d = json.load(open(R1DRC))
    sw = [v for v in d["violations"] if v["type"] in ("copper_edge_clearance", "edge_clearance")
          and any("SW1" in i["description"] for i in v["items"])]
    print(f"\nKiCad {d.get('kicad_version', '')} DRC of the rev-1 top-level pcb (scratch copy), SW1 edge rows: {len(sw)}\n")
    for v in sw:
        print(f"- {v['type']}: {v['description']} — " + "; ".join(i["description"] for i in v["items"]))

print(f"\nDisagreements between method A and method B: {dis}")
