#!/usr/bin/env python3
"""Rev5 Pass 6, method B: mechanical and assembly checks from the fab files only.

Usage: pass6_gerber.py GERBER_DIR OUT_DIR [--outline-only]
  GERBER_DIR  a KiCad Gerber X2 + Excellon set (rev5/ManifoldGerbs_V5,
              rev5/prior_V4.1/ManifoldGerbs_V4.1, Manifold_Gerb_LedFix)
  --outline-only  outline and SW1 rows only (used for the rev-1 LedFix set)

Builds the same model as pass6_pcb.py (see pass6_rules.py) without pcbnew:
  outline   Edge_Cuts centre lines (lines and arcs) polygonized; the largest face
  pads      every copper flash or region with a %TO.P attribute (ViaPad excluded) is
            one pad instance on its side. A plated component hole joins the
            smallest F and B instances that contain its centre into one
            through-hole pad; instances left without a hole are SMD pads.
            NPTH holes become pads without copper, owned by the %TO.C of the
            mask opening that contains them.
  copper    every copper object with its %TO.N net
  paste/mask  every object on the paste and mask layers
  silk      every silkscreen object, owner = its %TO.C (board artwork: '')
  side      side of a part's SMD pads, else the side carrying most of its silk
It does not import pcbnew or read the .kicad_pcb.
"""
import collections
import glob
import os
import sys

from shapely.geometry import Point
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import gerber_arcs as ga  # noqa: E402
import pass6_rules as rules  # noqa: E402
from gerber_x2 import parse_drill  # noqa: E402


def one(d, pattern):
    hits = glob.glob(os.path.join(d, pattern))
    if len(hits) != 1:
        sys.exit(f"{d}: expected one {pattern}, found {len(hits)}")
    return hits[0]


def pad_key(p):
    f = p.split(",")
    return f[0], (f[1] if len(f) > 1 else "")


def outline_of(d):
    objs = ga.parse(one(d, "*-Edge_Cuts.gbr"))
    lines = [o["line"] for o in objs if o["kind"] in ("draw", "arc")]
    if len(lines) != len(objs):
        sys.exit("Edge_Cuts: flashes or regions present")
    faces = list(polygonize(unary_union(lines)))
    if not faces:
        sys.exit("Edge_Cuts: no closed outline")
    return max(faces, key=lambda g: g.area), len(lines)


def pads_of(d):
    """Pad instances per side, copper per net, and the merged pad list."""
    inst, copper = [], {"F": [], "B": []}
    for s in ("F", "B"):
        for o in ga.parse(one(d, f"*-{s}_Cu.gbr")):
            g = o["geom"]
            if g.is_empty or g.area <= 0:
                continue
            copper[s].append(("" if o["net"] in ("", None, "N/C") else o["net"], g))
            if o["pad"] and not (o["func"] or "").startswith("ViaPad"):
                ref, num = pad_key(o["pad"])
                x, y = o["at"] if o["at"] else (g.centroid.x, g.centroid.y)
                inst.append(dict(ref=ref, num=num, side=s, x=x, y=y, geom=g, func=o["func"] or ""))
    pth = [h for h in parse_drill(one(d, "*-PTH.drl"), True) if h["kind"] == "pth"]
    npth = parse_drill(one(d, "*-NPTH.drl"), False)
    vias = [h for h in parse_drill(one(d, "*-PTH.drl"), True) if h["kind"] == "via"]
    by_side = {s: [i for i in inst if i["side"] == s] for s in ("F", "B")}
    trees = {s: STRtree([i["geom"] for i in by_side[s]]) for s in ("F", "B")}
    used, pads, stats = set(), [], collections.Counter()
    for h in pth:
        c = Point(h["center"])
        cu, src = {}, []
        for s in ("F", "B"):
            cand = [by_side[s][k] for k in trees[s].query(c)
                    if by_side[s][k]["geom"].contains(c) and id(by_side[s][k]) not in used]
            if not cand:
                continue
            best = min(cand, key=lambda i: i["geom"].area)
            used.add(id(best))
            cu[s] = best["geom"]
            src.append(best)
        if not src:
            stats["pth_without_pad"] += 1
            continue
        keys = {(i["ref"], i["num"]) for i in src}
        if len(keys) > 1:
            stats["pth_pad_mismatch"] += 1
        if len(cu) == 1:
            stats["pth_one_side"] += 1
        p0 = src[0]
        pads.append(dict(ref=p0["ref"], num=p0["num"], x=p0["x"], y=p0["y"], smd=False, cu=cu,
                         hole=dict(geom=h["geom"], w=h["w"], h=h["len"], plated=True)))
    for i in inst:
        if id(i) not in used:
            pads.append(dict(ref=i["ref"], num=i["num"], x=i["x"], y=i["y"], smd=True, cu={i["side"]: i["geom"]}, hole=None))
    return pads, copper, npth, vias, stats


def build(d, full=True):
    outline, n_edge = outline_of(d)
    pads, copper, npth, vias, stats = pads_of(d)
    mask, paste, mask_owner = {}, {}, []
    for s in ("F", "B"):
        objs = ga.parse(one(d, f"*-{s}_Mask.gbr"))
        mask[s] = [o["geom"] for o in objs if not o["geom"].is_empty and o["geom"].area > 0]
        mask_owner += [(o["geom"], o["comp"] or "") for o in objs if o["comp"]]
    for h in npth:
        c = Point(h["center"])
        own = sorted({r for g, r in mask_owner if g.contains(c)})
        if len(own) > 1:
            stats["npth_two_owners"] += 1
        if not own:
            stats["npth_no_mask_owner"] += 1
        pads.append(dict(ref=own[0] if own else "", num="", x=h["center"][0], y=h["center"][1], smd=False, cu={},
                         hole=dict(geom=h["geom"], w=h["w"], h=h["len"], plated=False)))
    model = dict(outline=outline, pads=pads, stats=stats, n_edge=n_edge)
    if not full:
        return model
    silk, widths, silk_side = {}, {}, collections.Counter()
    for s in ("F", "B"):
        silk[s], widths[s] = [], collections.Counter()
        for o in ga.parse(one(d, f"*-{s}_Silkscreen.gbr")):
            silk[s].append((o["comp"] or "", o["geom"]))
            if o["kind"] in ("draw", "arc") and o["width"]:
                widths[s][round(o["width"], 3)] += 1
            if o["comp"]:
                silk_side[(o["comp"], s)] += o["geom"].area
        objs = ga.parse(one(d, f"*-{s}_Paste.gbr"))
        paste[s] = [o["geom"] for o in objs if not o["geom"].is_empty and o["geom"].area > 0]
    side = {}
    refs = sorted({p["ref"] for p in pads if p["ref"]}, key=rules.nat)
    for ref in refs:
        smd = collections.Counter(next(iter(p["cu"])) for p in pads if p["ref"] == ref and p["smd"])
        if smd:
            side[ref] = smd.most_common(1)[0][0]
        elif silk_side[(ref, "F")] or silk_side[(ref, "B")]:
            side[ref] = "F" if silk_side[(ref, "F")] >= silk_side[(ref, "B")] else "B"
    model.update(copper=copper, paste=paste, mask=mask, silk=silk, courtyard=None, side=side, all_refs=refs,
                 silk_widths={k: dict(v) for k, v in widths.items()}, n_vias=len(vias))
    return model


def main():
    D, OUT = sys.argv[1:3]
    only = "--outline-only" in sys.argv[3:]
    model = build(D, full=not only)
    if only:
        r = rules.outline_only(model)
        rows = [dict(key="outline.size", group="outline", item="Board outline bounding box",
                     measured=f"{r['outline']['w']:.2f} x {r['outline']['h']:.2f} mm, area {r['outline']['area']:.1f} mm2",
                     verdict="info", rule="", extra=f"top edge y = {r['outline']['y0']:.3f}"),
                dict(key="outline.notch", group="outline", item="Concave vertices (a notch needs at least two)",
                     measured=str(r["outline"]["concave"]), verdict="PASS (no notch)" if r["outline"]["concave"] == 0 else "notch present",
                     rule="rev-1 F-010 said SW1 sits in an Edge.Cuts notch", extra="")]
        if "sw1_edge" in r:
            rows.append(dict(key="sw1.edge", group="outline", item="SW1 anchor pads to the board edge", measured=f"{r['sw1_edge']:.4f} mm",
                             verdict="PASS" if r["sw1_edge"] >= rules.JLC["edge_cu"] else "VIOLATION",
                             rule="JLCPCB copper to routed edge >= 0.20 mm", extra="anchor centres " + r["sw1_at"]))
        M = dict(r)
        tables = {}
    else:
        rows, tables, M = rules.evaluate(model)
        M["n_vias"] = model["n_vias"]
    M["build_stats"] = dict(sorted(model["stats"].items()))
    M["edge_segments"] = model["n_edge"]
    M["pads_total"] = len(model["pads"])
    rows.append(dict(key="build.pads", group="build", item="Pad instances built from copper X2 + drill (method B)",
                     measured=f"{len(model['pads'])}; " + (", ".join(f"{k} {v}" for k, v in sorted(model["stats"].items())) or "every hole matched"),
                     verdict="info", rule="pth_without_pad / pth_pad_mismatch / npth_no_mask_owner should be 0", extra=""))
    rules.write_outputs(OUT, rows, tables, M, f"Pass 6 method B (Gerbers): {D}")
    print(f"method B {D}: {len(rows)} rows {M['verdicts']} build {dict(model['stats'])}")


if __name__ == "__main__":
    main()
