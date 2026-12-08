# Analysis folder index

Start here: **`FINAL_REPORT.md`** — the tiered red-flag summary, including the three open questions for Trey. Everything else is supporting material; no findings live only in this README.

## Reports
- `FINAL_REPORT.md` — final summary, Tiers 1–4, questions for Trey
- `FINDINGS.md` — full ledger (F-001…F-035) behind the summary
- `HIGH_LEVEL_PLAN.md` — the pass plan the review followed
- `SOURCE_OF_TRUTH.md` — methodology: which file is authoritative for what, verification rules
- `PASS1_FAB_CONSTRAINTS.md` … `PASS6_MECHANICAL.md` — per-pass detail (fab limits, power, connectivity, BOM, signals, mechanical)
- `REV2_OLED_PLAN.md` — OLED/I2C rev-2 planning

## Rev5 review (`rev5/`, 2026-12-07 to 2026-12-08)
- **`rev5/FINAL_REPORT.md`** — start here for Rev5: the tiered summary, what V5 fixed, firmware list, V6 change list and the open questions
- `rev5/HIGH_LEVEL_PLAN.md` — Rev5 pass plan and status
- `rev5/FINDINGS.md` — Rev5 ledger (R5-xxx), carry-forward table for F-001…F-035, open questions
- `rev5/PASS0_BASELINE.md` — environment, pcb ↔ Gerber equivalence, parser validation, ERC/DRC baselines, change maps
- `rev5/baseline/` — raw ERC/DRC JSON and `baseline_summary.txt`
- `rev5/summarize_baseline.py`, `rev5/gerber_geom_diff.py` — the scripts behind those results
- `rev5/PASS1_FAB_CONSTRAINTS.md` — Rev5 fab limits vs JLCPCB, with a built-V4.1 column
- `rev5/pass1/` — Pass 1 scripts (JLCPCB DRC rule files, pcbnew extraction, Gerber verifier, cross-check; `run_pass1.sh` rebuilds all) and `results/` (DRC JSON, CSV tables, cross-check)
- `rev5/PASS2_POWER.md` — Rev5 power distribution: rail map, U6 buck, LED drive (Würth 150505M173300), input budget, copper, decoupling, GND thermals
- `rev5/PASS3_CONNECTIVITY.md` — Rev5 connectivity: schematic vs pcb pin by pin, copper opens/shorts/islands (C4 has no ground, R5-003), ERC dispositions, symbol-vs-library pins
- `rev5/PASS4_BOM.md` — Rev5 BOM cross-check: BOM ↔ schematic ↔ pcb ↔ position file, every BOM part number against the catalogue and four land patterns against the makers' drawings (LEDs still not in the BOM, R5-009; U1 land pattern, R5-025)
- `rev5/PASS5_SIGNALS.md` — Rev5 signal review: display SPI, MIDI, headphone amp, line and mic inputs, USB, SD and control inputs against their datasheets and MIDI CA-033 (MIDI IN sleeve grounded, R5-028; amp clips above −1.8 dBFS, R5-029)
- `rev5/PASS6_MECHANICAL.md` — Rev5 mechanical and assembly review: outline (no SW1 notch; rev-1 F-010 refuted), M2 hole, edge parts against the makers' drawings, jack slots vs the CUI terminals, display mounting, LED and U1 bodies, paste, mask, silk and courtyards, on V5 and the built V4.1
- `rev5/gerber_x2.py` — shared Gerber X2 / Excellon parser used by the Pass 1 and Pass 2 Gerber scripts
- `rev5/pass2/` — Pass 2 scripts (`pass2_power.py` pcbnew + schematic, `pass2_gerber.py` Gerber re-measure, `pass2_crosscheck.py`; `run_pass2.sh` rebuilds all) and `results/` (rail map, copper paths, decoupling, thermals, LED drive, input budget, cross-check)
- `rev5/pass3/` — Pass 3 scripts (`pass3_pcb.py` pcbnew + netlist, `pass3_gerber.py` merged-copper connectivity from Gerbers, `pass3_symbols.py`, `pass3_c4_figure.py`, `pass3_crosscheck.py`; `run_pass3.sh` rebuilds all) and `results/` (pin nets, copper groups/pieces, vias, symbols, C4 figure, cross-check)
- `rev5/pass4/` — Pass 4 scripts (`pass4_join.py` BOM/schematic/pcbnew/position join, `pass4_parts.py` catalogue + land patterns, `pass4_placement.py` position rows vs Gerber pads on V5 and V4.1, `pass4_crosscheck.py`; `run_pass4.sh` rebuilds all), `catalogue/` (LCSC/JLCPCB records read 2026-12-07) and `results/`
- `rev5/pass5/` — Pass 5 scripts (`pass5_rules.py` the circuit rules and thresholds, `pass5_pcb.py` schematic + pcbnew, `pass5_gerber.py` Gerber X2 + BOM/catalogue on V5 and V4.1, `pass5_crosscheck.py`; `run_pass5.sh` rebuilds all) and `results/`
- `rev5/pass6/` — Pass 6 scripts (`pass6_rules.py` the shared rules and thresholds, `pass6_pcb.py` pcbnew + DRC + stock footprints, `pass6_gerber.py` Gerber X2 + Excellon on V5, V4.1 and the rev-1 outline, `gerber_arcs.py` arc-aware Gerber reader, `pass6_crosscheck.py`; `run_pass6.sh` rebuilds all) and `results/`

## Data files (derived, machine-generated)
Extracted from the fabbed Gerbers, with net names assigned by geometrically cross-referencing copper connectivity against the schematic netlist (anchored at Daisy Seed pins). Net attribution is inferred, not authoritative — `island_*` entries are copper the matcher could not identify.
- `routing_tracks.csv` — every track segment: layer, endpoints, width, length, net
- `routing_pads.csv` — pads: layer, position, shape, size, net
- `routing_vias.csv` — vias: position, drill, pad, net
- `wavetable_board.svg` — rendered board view from the Gerbers
- `gerber_analyze.py` — the parser/matcher script that produced the above (`python3 gerber_analyze.py [GERBER_DIR]`, default the rev-1 LedFix set)
