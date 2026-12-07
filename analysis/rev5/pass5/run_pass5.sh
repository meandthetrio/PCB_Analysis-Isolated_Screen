#!/usr/bin/env bash
# Rebuild all Pass 5 evidence for Rev5 and copy it into analysis/rev5/pass5/results/.
#
#   1. schematic netlist (kicad-cli)
#   2. method A: schematic netlist + pcbnew copper                      (pass5_pcb.py)
#   3. method B: V5 Gerber X2 pad nets and copper + BOM -> catalogue
#      values; then the built V4.1 Gerbers (no BOM was supplied)        (pass5_gerber.py)
#   4. cross-check table                                                (pass5_crosscheck.py)
#
# Both methods feed the same circuit rules (pass5_rules.py), so the cross-check
# tests the inputs; the thresholds are cited in PASS5_SIGNALS.md.
# Scratch work goes to kicad_out/rev5_pass5 (git-ignored); rev5/ is only read.
# Usage: analysis/rev5/pass5/run_pass5.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass5
S=kicad_out/rev5_pass5
R=$P/results
rm -rf "$S"
mkdir -p "$S"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" rev5/WavetableController.kicad_sch >/dev/null
python3 $P/pass5_pcb.py "$S/sch_netlist.xml" rev5/WavetableController.kicad_pcb "$S/A"
python3 $P/pass5_gerber.py rev5/ManifoldGerbs_V5 "$S/B_V5" rev5/Manifold_BOM_Rev5.xls \
    analysis/rev5/pass4/catalogue/lcsc_parts.json
python3 $P/pass5_gerber.py rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/B_V41"
python3 $P/pass5_crosscheck.py "$S/A" "$S/B_V5" "$S/B_V41" > "$S/crosscheck.md"

rm -rf "$R"
mkdir -p "$R/pcbnew" "$R/gerber_V5" "$R/gerber_V41"
cp "$S"/A/* "$R/pcbnew/"
cp "$S"/B_V5/* "$R/gerber_V5/"
cp "$S"/B_V41/* "$R/gerber_V41/"
cp "$S/crosscheck.md" "$R/"
echo "Pass 5 evidence written to $R"
tail -1 "$R/crosscheck.md"
