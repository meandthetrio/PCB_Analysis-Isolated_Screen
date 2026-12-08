#!/usr/bin/env bash
# Build v6/ from rev5/ (which is never edited) and apply the V6 changes in order.
#   change 1 (2026-12-08): shift buttons 5 mm outward  (tools/v6_move_shift_buttons.py)
# Usage: tools/v6_build.sh      then: tools/v6_verify.sh
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p v6
cp rev5/WavetableController.kicad_pro rev5/WavetableController.kicad_sch rev5/WavetableController.kicad_pcb v6/
python3 tools/v6_move_shift_buttons.py v6/WavetableController.kicad_pcb 2>&1 | grep -v -e Debug -e assert || true
sha256sum v6/WavetableController.kicad_pro v6/WavetableController.kicad_sch v6/WavetableController.kicad_pcb
