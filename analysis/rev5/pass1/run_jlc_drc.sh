#!/usr/bin/env bash
# Pass 1 detection: run KiCad DRC on a scratch copy of the Rev5 project with
# JLCPCB 2-layer 1 oz limits (fetched 2026-12-07) instead of Trey's rules.
#
# Usage: analysis/rev5/pass1/run_jlc_drc.sh [OUT_DIR] [DRU_FILE] [SRC_DIR]
#   OUT_DIR  default kicad_out/rev5_pass1 (git-ignored scratch)
#   DRU_FILE default analysis/rev5/pass1/jlcpcb_2layer_1oz.kicad_dru
#   SRC_DIR  default rev5 (v6 for the V6 changes; added 2026-12-08)
# Writes OUT_DIR/proj/ (the scratch copy) and OUT_DIR/drc_jlc.json.
# The design files in rev5/ are only read, never written (SOURCE_OF_TRUTH rule 4).
set -euo pipefail
cd "$(dirname "$0")/../../.."
OUT="$(realpath -m "${1:-kicad_out/rev5_pass1}")"
DRU="$(realpath "${2:-analysis/rev5/pass1/jlcpcb_2layer_1oz.kicad_dru}")"
SRC="${3:-rev5}"
rm -rf "$OUT/proj"; mkdir -p "$OUT/proj"
cp "$SRC"/WavetableController.kicad_pro "$SRC"/WavetableController.kicad_sch "$SRC"/WavetableController.kicad_pcb "$OUT/proj/"
cp "$DRU" "$OUT/proj/WavetableController.kicad_dru"

# Board minimums: JLCPCB values where a rule maps 1:1, else 0 so only the
# custom rules decide. Silk/text minimums are left as Trey set them (Pass 6).
python3 - "$OUT/proj/WavetableController.kicad_pro" <<'PY'
import json, sys
p = sys.argv[1]
d = json.load(open(p))
r = d["board"]["design_settings"]["rules"]
r.update({
    "min_track_width": 0.1,
    "min_clearance": 0.1,
    "min_copper_edge_clearance": 0.2,
    "min_via_diameter": 0.25,
    "min_via_annular_width": 0.05,
    "min_through_hole_diameter": 0.15,
    "min_hole_to_hole": 0.2,
    "min_hole_clearance": 0.0,
})
json.dump(d, open(p, "w"), indent=2)
PY

cd "$OUT/proj"
kicad-cli pcb drc --format json --severity-all --all-track-errors \
  -o "$OUT/drc_jlc.json" WavetableController.kicad_pcb
cmp -s WavetableController.kicad_pcb "$OLDPWD/$SRC/WavetableController.kicad_pcb" \
  || { echo "ERROR: DRC modified the scratch pcb copy" >&2; exit 1; }
echo "DRC JSON: $OUT/drc_jlc.json"
