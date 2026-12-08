#!/usr/bin/env bash
# Rebuild all Pass 2 evidence for Rev5 and copy it into analysis/rev5/pass2/results/.
#
#   1. schematic netlist (kicad-cli)               -> topology for method A
#   2. method A: pcbnew + netlist                  (pass2_power.py)
#      LED resistor power vs adapter voltage       (adapter_sweep.py, R5-021)
#   3. method B: V5 Gerbers, no pcbnew             (pass2_gerber.py)
#   4. method B on the built V4.1 Gerbers          (pass2_gerber.py)
#   5. cross-check table                           (pass2_crosscheck.py)
#
# Scratch work goes to kicad_out/rev5_pass2 (git-ignored); the design files in
# rev5/ are only read. Usage: analysis/rev5/pass2/run_pass2.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass2
S=kicad_out/rev5_pass2
R=$P/results
mkdir -p "$S"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" rev5/WavetableController.kicad_sch >/dev/null
python3 $P/pass2_power.py rev5/WavetableController.kicad_pcb "$S/sch_netlist.xml" "$S/A" >/dev/null
python3 $P/adapter_sweep.py "$S/A/led_drive.csv" "$S/A" >/dev/null
python3 $P/pass2_gerber.py rev5/ManifoldGerbs_V5 "$S/A/paths.csv" "$S/B_V5" >/dev/null
python3 $P/pass2_gerber.py rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/A/paths.csv" "$S/B_V4.1" >/dev/null
python3 $P/pass2_crosscheck.py "$S/A" "$S/B_V5" "$S/B_V4.1" \
    analysis/rev5/pass1/results/drc/drc_jlc_hard.json > "$S/crosscheck.md"

rm -rf "$R"
mkdir -p "$R/pcbnew" "$R/gerber_V5" "$R/gerber_V4.1"
cp "$S"/A/* "$R/pcbnew/"
cp "$S"/B_V5/* "$R/gerber_V5/"
cp "$S"/B_V4.1/* "$R/gerber_V4.1/"
cp "$S/crosscheck.md" "$R/crosscheck.md"
echo "Pass 2 evidence written to $R"
grep -c '| \*\*NO\*\*' "$R/crosscheck.md" | sed 's/^/cross-check disagreements: /' || true
