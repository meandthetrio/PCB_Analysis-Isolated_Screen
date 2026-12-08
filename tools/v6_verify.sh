#!/usr/bin/env bash
# Verify v6/ against rev5/ (run tools/v6_build.sh first). Scratch work goes to
# kicad_out/v6_verify (git-ignored); the summaries are copied to analysis/v6/results/.
#
#   0. baseline: Rev5 plotted here == Trey's V5 Gerbers (geometric diff and copper locality, expect 0)
#   1. Gerber + drill diff, v6 plot vs Rev5 plot                     (gerber_geom_diff.py)   method B
#   2. every copper/mask/paste/drill difference inside the windows   (v6_copper_locality.py) method B
#   3. smallest gap from moved/new copper to other-net copper        (v6_clearance.py)       method B
#   4. connectivity from the Gerbers alone vs the schematic netlist  (pass3_gerber.py)       method B
#   5. KiCad DRC with the JLCPCB rules: Rev5, Rev5 re-saved, v6      (run_jlc_drc.sh)        method A
#      (silk_overlap and silk_over_copper stop at 199 items on Rev5, so their lists depend on
#      object order; the re-saved Rev5 has the same order as v6, so it is the like-for-like baseline)
#   6. schematic parity (kicad-cli pcb drc --schematic-parity), Rev5 and v6                  method A
#   7. silk of the moved parts and the outline under them            (v6_silk_edge_check.py) method A
#   8. figure from the Gerbers                                       (v6_figure.py)
set -euo pipefail
cd "$(dirname "$0")/.."
S=kicad_out/v6_verify
R=analysis/v6/results
DRU=analysis/rev5/pass1/jlcpcb_2layer_1oz.kicad_dru
WIN="/TAC_SHIFT_L=TAC_SHIFT_L1@94,61,112,73 /TAC_SHIFT_R=TAC_SHIFT_R1@233,61,251,75"
rm -rf "$S"; mkdir -p "$S" "$R"
q() { grep -v -e Debug -e "assert " || true; }

for d in rev5 v6; do
  mkdir -p "$S/plot_$d"
  kicad-cli pcb export gerbers --board-plot-params -o "$S/plot_$d/" $d/WavetableController.kicad_pcb >/dev/null 2>&1
  kicad-cli pcb export drill --excellon-separate-th --excellon-oval-format route -o "$S/plot_$d/" $d/WavetableController.kicad_pcb >/dev/null 2>&1
done
{
  echo "# 0. baseline: V5 fab Gerbers vs Rev5 plotted here"
  python3 analysis/rev5/gerber_geom_diff.py rev5/ManifoldGerbs_V5 "$S/plot_rev5"
  python3 tools/v6_copper_locality.py rev5/ManifoldGerbs_V5 "$S/plot_rev5"
  echo; echo "# 1. v6 plot vs Rev5 plot (flashes, draws, holes)"
  python3 analysis/rev5/gerber_geom_diff.py "$S/plot_rev5" "$S/plot_v6"
  echo; echo "# 2. copper locality, V5 fab vs v6 plot"
  python3 tools/v6_copper_locality.py rev5/ManifoldGerbs_V5 "$S/plot_v6"
} > "$R/gerber_diff.txt"
{
  for d in rev5/ManifoldGerbs_V5 "$S/plot_v6"; do echo "## $d"; python3 tools/v6_clearance.py $d $WIN; echo; done
} > "$R/clearance.txt"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" v6/WavetableController.kicad_sch >/dev/null
python3 analysis/rev5/pass3/pass3_gerber.py rev5/ManifoldGerbs_V5 "$S/B_V5" "$S/sch_netlist.xml" >/dev/null
python3 analysis/rev5/pass3/pass3_gerber.py "$S/plot_v6" "$S/B_v6" "$S/sch_netlist.xml" >/dev/null
cp "$S/B_v6/summary.txt" "$R/connectivity_gerber_v6.txt"
{ echo "# diff of pass3_gerber.py summaries, V5 fab vs v6 plot"; diff "$S/B_V5/summary.txt" "$S/B_v6/summary.txt" || true; } > "$R/connectivity_diff.txt"

mkdir -p "$S/resave_src"
cp rev5/WavetableController.kicad_pro rev5/WavetableController.kicad_sch "$S/resave_src/"
python3 -c "
import pcbnew, sys
b = pcbnew.LoadBoard('rev5/WavetableController.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save('$S/resave_src/WavetableController.kicad_pcb')" 2>&1 | q
for d in rev5 "$S/resave_src" v6; do
  n=$(basename $d); [ "$n" = resave_src ] && n=resave
  analysis/rev5/pass1/run_jlc_drc.sh "$S/drc_$n" "$DRU" "$d" >/dev/null 2>&1
  python3 analysis/rev5/pass1/summarize_drc.py "$S/drc_$n/drc_jlc.json" > "$S/drc_$n/summary.txt"
  kicad-cli pcb drc --schematic-parity --format json --severity-all -o "$S/parity_$n.json" \
      "$S/drc_$n/proj/WavetableController.kicad_pcb" >/dev/null 2>&1 || true
done
cp "$S/drc_v6/summary.txt" "$R/drc_jlc_v6_summary.txt"
python3 - "$S" > "$R/drc_compare.txt" <<'PY'
import collections, json, re, sys
S = sys.argv[1]
def load(n):
    return json.load(open(f"{S}/drc_{n}/drc_jlc.json"))
def groups(j):
    c = collections.Counter()
    for v in j["violations"]:
        rs = sorted({m for i in v["items"] for m in re.findall(r"(?:of|field of) ([A-Za-z_]+\d*)", i["description"])})
        c[(v["type"], tuple(rs))] += 1
    return c
runs = {n: load(n) for n in ("rev5", "resave", "v6")}
print("# KiCad DRC, JLCPCB rules (analysis/rev5/pass1/jlcpcb_2layer_1oz.kicad_dru)")
print("counts by type:")
types = sorted({v["type"] for j in runs.values() for v in j["violations"]})
print(f"  {'type':28s} {'rev5':>6s} {'resave':>7s} {'v6':>6s}")
for t in types:
    print(f"  {t:28s} " + " ".join(f"{sum(v['type'] == t for v in runs[n]['violations']):6d}" for n in runs))
print("unconnected items: " + ", ".join(f"{n} {len(j['unconnected_items'])}" for n, j in runs.items()))
for n, j in runs.items():
    for u in j["unconnected_items"]:
        print(f"  {n}: " + " | ".join(f"{i['description']} @({i['pos']['x']:.2f},{i['pos']['y']:.2f})" for i in u["items"]))
a, b = groups(runs["resave"]), groups(runs["v6"])
print("violations grouped by (type, parts named), re-saved Rev5 vs v6:")
print("  only re-saved Rev5:", dict(a - b) or "none")
print("  only v6:", dict(b - a) or "none")
print("items naming TAC_SHIFT_L1/R1 (other than library-link warnings):")
for n, j in runs.items():
    for v in j["violations"]:
        if v["type"].startswith("lib_"):
            continue
        if any("TAC_SHIFT" in i["description"] for i in v["items"]) and not v["type"].startswith("silk"):
            print(f"  {n}: [{v['type']}] " + " | ".join(f"{i['description']} @({i['pos']['x']:.3f},{i['pos']['y']:.3f})" for i in v["items"]))
print("schematic parity:")
for n in runs:
    p = json.load(open(f"{S}/parity_{n}.json")).get("schematic_parity", [])
    print(f"  {n}: {len(p)} items " + str(sorted(collections.Counter(x['type'] for x in p).items())))
PY
python3 tools/v6_silk_edge_check.py rev5/WavetableController.kicad_pcb v6/WavetableController.kicad_pcb TAC_SHIFT_L1 TAC_SHIFT_R1 2>&1 | q > "$R/silk_edge.txt"
if python3 -c "import matplotlib" 2>/dev/null; then
  python3 tools/v6_figure.py rev5/ManifoldGerbs_V5 "$S/plot_v6" analysis/v6/v6_shift_buttons.png >/dev/null
else
  echo "figure skipped: matplotlib missing (pip install matplotlib)" >&2
fi
sha256sum rev5/WavetableController.kicad_pcb v6/WavetableController.kicad_pro v6/WavetableController.kicad_sch v6/WavetableController.kicad_pcb > "$R/sha256.txt"
grep -h "RESULT\|smallest gap" "$R/gerber_diff.txt" "$R/clearance.txt"
cat "$R/drc_compare.txt"
