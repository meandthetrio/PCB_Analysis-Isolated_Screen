#!/usr/bin/env bash
# Check Trey's 2026-12-08 Gerber-only update (rev5/ManifoldGerbs_V5_2026-12-08) against
# the V5 fab set (rev5/ManifoldGerbs_V5). Method B only: no KiCad files came with it.
#
#   1. geometric diff: flashes, draws, holes                       (gerber_geom_diff.py)
#   2. every copper/mask/paste/drill difference inside two windows (tools/v6_copper_locality.py)
#   3. pad nets, copper pieces of C4.2/J6.S, stubs, silkscreen     (v5u_checks.py)
#   4. connectivity from the Gerbers vs the Rev5 schematic netlist (pass3/pass3_gerber.py)
#   5. Pass 1 fab-limit checks, sorted diff vs V5                  (pass1/pass1_gerber_verify.py)
#   6. smallest gap from the changed copper to other-net copper    (tools/v6_clearance.py)
#   7. figure                                                      (v5u_figure.py, needs matplotlib)
# Scratch: kicad_out/v5_update (git-ignored). Results: analysis/rev5/v5_update/results/.
set -euo pipefail
cd "$(dirname "$0")/../../.."
P=analysis/rev5/v5_update
R=$P/results
S=kicad_out/v5_update
A=rev5/ManifoldGerbs_V5
B=rev5/ManifoldGerbs_V5_2026-12-08
rm -rf "$S"; mkdir -p "$S" "$R"

python3 analysis/rev5/gerber_geom_diff.py $A $B > "$R/geom_diff.txt"
python3 tools/v6_copper_locality.py $A $B "C4_U3@205,148,219,160" "J6.S@207,62,214,68" > "$R/locality.txt"
python3 $P/v5u_checks.py $A $B > "$R/checks.txt"

kicad-cli sch export netlist --format kicadxml -o "$S/sch_netlist.xml" rev5/WavetableController.kicad_sch >/dev/null
for t in V5:$A update:$B; do
  n=${t%%:*}; g=${t#*:}
  python3 analysis/rev5/pass3/pass3_gerber.py $g "$S/conn_$n" "$S/sch_netlist.xml" >/dev/null
  python3 analysis/rev5/pass1/pass1_gerber_verify.py $g "$S/p1_$n" >/dev/null
done
cp "$S/conn_update/summary.txt" "$R/connectivity_update.txt"
{ echo "# pass3_gerber.py summary, V5 -> update (intent: X2 pad nets, then the Rev5 schematic)"
  diff "$S/conn_V5/summary.txt" "$S/conn_update/summary.txt" || true; } > "$R/connectivity_diff.txt"
cp "$S/p1_update/summary.txt" "$R/pass1_update_summary.txt"
{ echo "# pass1_gerber_verify.py, V5 -> update: every CSV, rows sorted (ties between equal"
  echo "# distances can name a different, equally near neighbour; those rows are not changes)"
  for f in $(ls "$S/p1_update" | grep csv); do
    d=$(diff <(sort "$S/p1_V5/$f") <(sort "$S/p1_update/$f") || true)
    [ -n "$d" ] && { echo "## $f"; echo "$d"; }
  done; true; } > "$R/pass1_diff.txt"
{ for g in $A $B; do echo "## $g"
  python3 tools/v6_clearance.py $g "Net-(U3-BYPASS)=C4@208,150,217,159" "Net-(C2-Pad2)=C2@209,150,213,154" "N/C=J6@203,63,218,72"
  echo; done; } > "$R/clearance.txt"
if python3 -c "import matplotlib" 2>/dev/null; then
  python3 $P/v5u_figure.py $A $B $P/v5u_figure.png 2>/dev/null >/dev/null
else
  echo "figure skipped: matplotlib missing (pip install matplotlib)" >&2
fi
grep -h "RESULT\|smallest gap" "$R/locality.txt" "$R/clearance.txt"
grep -h "^## Intent\|GND copper falls" "$R/connectivity_update.txt"
