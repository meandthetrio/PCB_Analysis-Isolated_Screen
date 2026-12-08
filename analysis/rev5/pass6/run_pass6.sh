#!/usr/bin/env bash
# Rebuild all Pass 6 (mechanical and assembly) evidence for Rev5 and copy it into
# analysis/rev5/pass6/results/.
#
#   1. method A: pcbnew outline, pads, holes, courtyards, paste, mask, silk, plus the
#      Pass 0 DRC silk/courtyard items; rev-1 top-level pcb for the outline rows   (pass6_pcb.py)
#   2. method B: the same model from Gerber X2 + Excellon only, on V5, on the built
#      V4.1 and (outline rows only) on the rev-1 fab set Manifold_Gerb_LedFix      (pass6_gerber.py)
#   3. KiCad DRC of the rev-1 top-level pcb (scratch copy) for its SW1 edge rows (F-010)
#   4. cross-check table A vs B, V4.1 column, V4.1 -> V5 part moves               (pass6_crosscheck.py)
#   5. ENCL1/ENCR1 vs the fitted Alpha RE111F drawing and the tab-slot fix's clearance
#      (encoder_tabs.py, method A only; added 2026-12-08 for R5-014)
#
# Both methods feed the same rules (pass6_rules.py); the thresholds come from the
# maker documents archived in rev5/datasheets/ and are cited in PASS6_MECHANICAL.md.
# Scratch work goes to kicad_out/rev5_pass6 (git-ignored); rev5/ is only read.
# Usage: analysis/rev5/pass6/run_pass6.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass6
S=kicad_out/rev5_pass6
R=$P/results
rm -rf "$S"
mkdir -p "$S"

python3 $P/pass6_pcb.py rev5/WavetableController.kicad_pcb analysis/rev5/baseline/drc_baseline.json "$S/pcbnew" \
    WavetableController.kicad_pcb 2>&1 | { grep -v ': Debug: ' || true; }
python3 $P/encoder_tabs.py rev5/WavetableController.kicad_pcb rev5/datasheets/KiCad_9.0.9_stock_footprints.pretty \
    "$S/pcbnew" 2>&1 | { grep -v ': Debug: ' || true; } >/dev/null
python3 $P/pass6_gerber.py rev5/ManifoldGerbs_V5 "$S/gerber_V5"
python3 $P/pass6_gerber.py rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/gerber_V41"
python3 $P/pass6_gerber.py Manifold_Gerb_LedFix "$S/gerber_LedFix" --outline-only
# rev-1 DRC (F-010): on a scratch copy of the stale top-level rev-1 pcb, report only
mkdir -p "$S/rev1_drc"
cp WavetableController.kicad_pcb WavetableController.kicad_pro "$S/rev1_drc/"
kicad-cli pcb drc --format json -o "$S/rev1_drc/drc.json" "$S/rev1_drc/WavetableController.kicad_pcb" >/dev/null
python3 $P/pass6_crosscheck.py "$S/pcbnew" "$S/gerber_V5" "$S/gerber_V41" "$S/gerber_LedFix" "$S/rev1_drc/drc.json" > "$S/crosscheck.md"

rm -rf "$R"
for d in pcbnew gerber_V5 gerber_V41 gerber_LedFix; do
    mkdir -p "$R/$d"
    cp "$S/$d"/* "$R/$d/"
done
cp "$S/crosscheck.md" "$R/"
echo "Pass 6 evidence written to $R"
tail -1 "$R/crosscheck.md"
