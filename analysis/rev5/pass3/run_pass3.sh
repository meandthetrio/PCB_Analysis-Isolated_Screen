#!/usr/bin/env bash
# Rebuild all Pass 3 evidence for Rev5 and copy it into analysis/rev5/pass3/results/.
#
#   1. schematic netlist (kicad-cli)                       -> intent for both methods
#   2. method A: pcbnew + netlist, stored zone fill        (pass3_pcb.py)
#   3. method A again with every zone refilled; KiCad DRC  (pass3_pcb.py --refill, kicad-cli pcb drc)
#      on the refilled scratch copy
#   4. method B: V5 Gerbers, copper merged, no pcbnew      (pass3_gerber.py)
#   5. method B on the built V4.1 Gerbers                  (pass3_gerber.py)
#   6. embedded symbols vs the stock KiCad libraries       (pass3_symbols.py)
#   7. C4 island figure, V5 beside V4.1                    (pass3_c4_figure.py)
#   8. cross-check table                                   (pass3_crosscheck.py)
#
# Scratch work goes to kicad_out/rev5_pass3 (git-ignored); the design files in
# rev5/ are only read (the refilled board is saved to scratch, never over rev5/).
# Usage: analysis/rev5/pass3/run_pass3.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass3
S=kicad_out/rev5_pass3
R=$P/results
STOCK=${KICAD_SYMBOL_DIR:-/usr/share/kicad/symbols}
rm -rf "$S"
mkdir -p "$S/refilled"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" rev5/WavetableController.kicad_sch >/dev/null
python3 $P/pass3_pcb.py rev5/WavetableController.kicad_pcb "$S/sch_netlist.xml" "$S/A" >/dev/null 2>&1
python3 $P/pass3_pcb.py rev5/WavetableController.kicad_pcb "$S/sch_netlist.xml" "$S/A_refill" \
    --refill "$S/refilled/WavetableController.kicad_pcb" >/dev/null 2>&1
cp rev5/WavetableController.kicad_pro "$S/refilled/"
kicad-cli pcb drc --format json --severity-all -o "$S/refilled/drc.json" \
    "$S/refilled/WavetableController.kicad_pcb" >/dev/null 2>&1 || true
python3 $P/pass3_gerber.py rev5/ManifoldGerbs_V5 "$S/B_V5" "$S/sch_netlist.xml" >/dev/null
python3 $P/pass3_gerber.py rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/B_V4.1" "$S/sch_netlist.xml" >/dev/null
python3 $P/pass3_symbols.py rev5/WavetableController.kicad_sch "$STOCK" "$S/symbols" >/dev/null
python3 $P/pass3_c4_figure.py rev5/ManifoldGerbs_V5 rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/figure" >/dev/null
python3 $P/pass3_crosscheck.py "$S/A" "$S/A_refill" "$S/B_V5" "$S/B_V4.1" \
    analysis/rev5/pass1/results/drc/drc_jlc_hard.json "$S/refilled/drc.json" > "$S/crosscheck.md"

# the refilled-copy DRC, without its timestamp, so a re-run leaves the tree clean
python3 - "$S/refilled/drc.json" "$S/drc_refilled_summary.json" <<'EOF'
import collections, json, sys
d = json.load(open(sys.argv[1]))
json.dump({"kicad_version": d.get("kicad_version"),
           "note": "KiCad DRC of a scratch copy of rev5/WavetableController.kicad_pcb after pcbnew ZONE_FILLER refilled every zone; Trey's own rule settings",
           "unconnected_items": d["unconnected_items"],
           "violation_counts": dict(sorted(collections.Counter(v["type"] for v in d["violations"]).items()))},
          open(sys.argv[2], "w"), indent=1)
EOF

rm -rf "$R"
mkdir -p "$R/pcbnew" "$R/pcbnew_refilled" "$R/gerber_V5" "$R/gerber_V4.1" "$R/symbols" "$R/figure"
cp "$S"/A/* "$R/pcbnew/"
cp "$S"/A_refill/* "$R/pcbnew_refilled/"
cp "$S"/B_V5/* "$R/gerber_V5/"
cp "$S"/B_V4.1/* "$R/gerber_V4.1/"
cp "$S"/symbols/* "$R/symbols/"
cp "$S"/figure/* "$R/figure/"
cp "$S/crosscheck.md" "$S/drc_refilled_summary.json" "$R/"
sed -i 's/ (scratch)$//' "$R/pcbnew_refilled/summary.txt"
echo "Pass 3 evidence written to $R"
grep -c '| \*\*NO\*\*' "$R/crosscheck.md" | sed 's/^/cross-check disagreements: /' || true
