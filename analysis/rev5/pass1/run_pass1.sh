#!/usr/bin/env bash
# Rebuild all Pass 1 evidence for Rev5 and copy it into analysis/rev5/pass1/results/.
#
#   1. KiCad DRC, JLCPCB hard limits        (run_jlc_drc.sh + jlcpcb_2layer_1oz.kicad_dru)
#   2. KiCad DRC, margin probe               (jlcpcb_margin_probe.kicad_dru)
#   3. pcbnew extraction of the Rev5 pcb     (pass1_extract.py)
#   4. Gerber/drill verification, V5         (pass1_gerber_verify.py)
#   5. Gerber/drill verification, built V4.1 (pass1_gerber_verify.py)
#   6. three-way cross-check table           (pass1_crosscheck.py)
#
# Scratch work goes to kicad_out/rev5_pass1* (git-ignored); the design files
# in rev5/ are only read. Usage: analysis/rev5/pass1/run_pass1.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/pass1
S=kicad_out/rev5_pass1
R=$P/results

$P/run_jlc_drc.sh "$S" "$P/jlcpcb_2layer_1oz.kicad_dru" >/dev/null
$P/run_jlc_drc.sh "${S}_probe" "$P/jlcpcb_margin_probe.kicad_dru" >/dev/null
python3 $P/summarize_drc.py "$S/drc_jlc.json" > "$S/drc_summary.txt"
python3 $P/summarize_drc.py "${S}_probe/drc_jlc.json" > "${S}_probe/drc_summary.txt"
python3 $P/pass1_extract.py rev5/WavetableController.kicad_pcb "$S/extract" > "$S/extract/summary.txt"
python3 $P/pass1_gerber_verify.py rev5/ManifoldGerbs_V5 "$S/verify_V5" >/dev/null
python3 $P/pass1_gerber_verify.py rev5/prior_V4.1/ManifoldGerbs_V4.1 "$S/verify_V4.1" >/dev/null
python3 $P/pass1_crosscheck.py "$S/extract" "$S/verify_V5" "$S/verify_V4.1" > "$S/crosscheck.md"

rm -rf "$R"
mkdir -p "$R/drc" "$R/extract_pcb" "$R/verify_V5" "$R/verify_V4.1"
cp "$S/drc_jlc.json" "$R/drc/drc_jlc_hard.json"
cp "$S/drc_summary.txt" "$R/drc/drc_jlc_hard_summary.txt"
cp "${S}_probe/drc_jlc.json" "$R/drc/drc_jlc_probe.json"
cp "${S}_probe/drc_summary.txt" "$R/drc/drc_jlc_probe_summary.txt"
cp "$S"/extract/*.csv "$S/extract/summary.txt" "$R/extract_pcb/"
cp "$S"/verify_V5/* "$R/verify_V5/"
cp "$S"/verify_V4.1/* "$R/verify_V4.1/"
cp "$S/crosscheck.md" "$R/crosscheck.md"
echo "Pass 1 evidence written to $R"
grep -c '| \*\*NO\*\*' "$R/crosscheck.md" | sed 's/^/cross-check disagreements: /' || true
