#!/usr/bin/env bash
# Rebuild all Pass 4 evidence for Rev5 and copy it into analysis/rev5/pass4/results/.
#
#   1. schematic netlist and a fresh KiCad position export (kicad-cli)
#   2. method A: BOM text <-> schematic <-> pcbnew <-> position file    (pass4_join.py)
#   3. method B: BOM part numbers vs catalogue, measured copper and the
#      makers' drawings in rev5/datasheets                              (pass4_parts.py)
#   4. method B: position rows vs Gerber copper, V5 and built V4.1      (pass4_placement.py)
#   5. cross-check table                                                (pass4_crosscheck.py)
#
# The catalogue facts (pass4/catalogue/lcsc_parts.json) were read from the LCSC and
# JLCPCB part pages on 2026-12-07 and are an input here, not rebuilt.
# Scratch work goes to kicad_out/rev5_pass4 (git-ignored); rev5/ is only read.
# Usage: analysis/rev5/pass4/run_pass4.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass4
S=kicad_out/rev5_pass4
R=$P/results
rm -rf "$S/A" "$S/B" "$S/P" "$S/sch_netlist.xml" "$S/kicad_pos_back.csv"
mkdir -p "$S"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" rev5/WavetableController.kicad_sch >/dev/null
kicad-cli pcb export pos --side back --format csv --units mm -o "$S/kicad_pos_back.csv" \
    rev5/WavetableController.kicad_pcb >/dev/null
python3 $P/pass4_join.py rev5/Manifold_BOM_Rev5.xls "$S/sch_netlist.xml" rev5/WavetableController.kicad_pcb \
    rev5/WavetableController-bottom-posV5.csv "$S/kicad_pos_back.csv" "$S/A" >/dev/null
python3 $P/pass4_parts.py $P/catalogue/lcsc_parts.json rev5/Manifold_BOM_Rev5.xls "$S/sch_netlist.xml" \
    rev5/WavetableController.kicad_pcb "$S/B" >/dev/null
python3 $P/pass4_placement.py rev5/ManifoldGerbs_V5 rev5/WavetableController-bottom-posV5.csv \
    rev5/prior_V4.1/ManifoldGerbs_V4.1 rev5/prior_V4.1/WavetableController-bottom-posv4_1.csv "$S/P" >/dev/null
python3 $P/pass4_crosscheck.py "$S/A" "$S/B" "$S/P" > "$S/crosscheck.md"

rm -rf "$R"
mkdir -p "$R/join" "$R/parts" "$R/placement"
cp "$S"/A/* "$R/join/"
cp "$S"/B/* "$R/parts/"
cp "$S"/P/* "$R/placement/"
cp "$S/crosscheck.md" "$R/"
echo "Pass 4 evidence written to $R"
grep -c '| \*\*NO\*\*' "$R/crosscheck.md" | sed 's/^/cross-check disagreements: /' || true
