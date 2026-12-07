# High-Level Plan — WavetableController Rev5 review
Governed by `../SOURCE_OF_TRUTH.md` (§8 for Rev5). Same pass structure as the rev-1 review (`../HIGH_LEVEL_PLAN.md`). Update the status line of each pass when it completes; do not delete completed passes. Findings go in `FINDINGS.md` (R5-xxx); rev-1 findings are re-checked through its carry-forward table.

**Status legend:** `NOT STARTED` · `IN PROGRESS` · `COMPLETE` · `BLOCKED`

**Inputs:** `rev5/` (pcb, sch, pro, V5 Gerbers, V5 bottom position file, Rev5 BOM, Seed3 datasheet). Provenance: `rev5/README.md`.

---

## Pass 0 — Environment & baselines
**Status: COMPLETE** (2026-12-07). Report: `PASS0_BASELINE.md`
- [x] Rev5 inputs committed to `rev5/` with provenance and sha256 (backups, `.DS_Store`, `.kicad_prl`, `fp-info-cache`, Excel lock file left out)
- [x] Tooling: `gerber_analyze.py` takes a folder argument; `kicad_check.sh rev5`; `python3-xlrd` added to the setup script
- [x] pcb ↔ V5 Gerber equivalence: geometrically identical, pours included → single truth for Rev5 (R5-001)
- [x] Parser validated: per-layer track counts by width and via count match pcbnew exactly
- [x] JLCPCB capabilities fetched live 2026-12-07
- [x] ERC baseline: 49 (19 errors). DRC baseline with JLCPCB minimums in a scratch copy: 569 (34 errors) + 1 unconnected + 9 parity. Saved in `baseline/`
- [x] Change maps: rev-1 → Rev5 (parts, nets) and V4.1 → V5 (Gerbers, position file)
- [x] Seed3 datasheet v2.1 archived and read for Table 1
- **Deliverable:** ✅ baselines + R5-001…R5-012 + carry-forward table + Q-R5-1…3
- **Headline:** Rev5's pcb is fab truth, so the rev-1 dual-truth problem is gone. Rev5 reworks the display (SPI Newhaven module on its own buck rail), LED drive, audio output jack and power entry, so most power/signal carry-forwards need fresh checks

## Pass 1 — Fab constraints (check against: pcb = V5 Gerbers; built-board context from V4.1 Gerbers)
**Status: IN PROGRESS** (started 2026-12-07)
- [ ] Full extraction from V5 Gerbers/drills: widths, vias, drill inventory, PTH annular rings, hole-to-hole, copper-to-edge (rerun `gerber_analyze.py rev5/ManifoldGerbs_V5` and extend)
- [ ] R5-002: list the nets carrying the 68 × 0.10 mm segments
- [ ] R5-005 U6 thermal vias (0.25 mm); R5-006 edge clearance; F-005, F-008, F-009, F-016 carry-forwards
- [ ] Re-fetch JLCPCB page if more than a few days have passed since 2026-12-07
- **Deliverable:** `PASS1_FAB_CONSTRAINTS.md`

## Pass 2 — Power distribution (check against: KiCad files)
**Status: NOT STARTED**
- [ ] Fetch datasheets: TPS62172, Murata DFE201610P-2R2M, NHD-2.7-12864WDW3 (supply section), MMBT3904, CLS6B-FKW
- [ ] Rail map: barrel → D2–D5 → `/+9V_FLAG` / `/DSY_VIN` (R29/R30) → Daisy VIN; U6 → `/+3V3_OLED`; Daisy 3v3D/3v3A loads
- [ ] U6 buck vs TPS62172 datasheet (input/output caps, inductor, PG, layout guidance)
- [ ] New LED drive (Q1–Q6) vs Seed3 GPIO ratings and LED Vf (F-001/F-018 carry-forward)
- [ ] R5-004 starved thermals; F-019, F-020, F-021 against Seed3 datasheet (R5-010)
- **Deliverable:** `PASS2_POWER.md`

## Pass 3 — Connectivity (check against: KiCad files)
**Status: NOT STARTED**
- [ ] Full sch ↔ pcb netlist diff (independent of DRC parity); F-014 LED2 confirmation
- [ ] R5-003 GND pour islands; R5-007 ERC dispositions; R5-008 parity items
- [ ] F-007 encoder clicks routed?; F-022 SWA; F-023 dangling vias
- **Deliverable:** `PASS3_CONNECTIVITY.md`

## Pass 4 — Three-way BOM cross-check
**Status: NOT STARTED**
- [ ] Full join: 38 BOM lines / 93 designators ↔ 111 sch ↔ 112 pcb ↔ 99 position rows; values and LCSC part numbers vs schematic
- [ ] R5-009 LEDs (needs Q-R5-3); F-003, F-025, F-026 confirmations
- **Deliverable:** `PASS4_BOM.md`

## Pass 5 — Signal-specific
**Status: NOT STARTED**
- [ ] Display SPI bus (CS/DC/RES/SCLK/SD_IN) vs NHD-2.7-12864WDW3 interface requirements and Seed3 pin tolerance
- [ ] Audio: new output path (U3 → C6/C7 → J5), TPA6110A2 bulk cap (F-031), MAX9814 mic path, run lengths (F-030)
- [ ] USB FS pair (F-028), MIDI (F-029), SD; confirm no I2C remains (F-027)
- **Deliverable:** `PASS5_SIGNALS.md`

## Pass 6 — Mechanical & assembly (check against: Gerbers)
**Status: NOT STARTED**
- [ ] Outline vs rev-1 (identical bbox; SW1 notch, R5-006); M2 mounting hole (R5-008, F-032)
- [ ] J8 display module placement and mounting vs the Newhaven drawing; panel-component positions vs V4.1 (TAC_SHIFT moved)
- [ ] Silk (441 warnings, F-033), paste/mask, courtyards
- **Deliverable:** `PASS6_MECHANICAL.md`

## Final — Synthesis
**Status: NOT STARTED**
- [ ] Verification sweep of all `plausible` R5 findings; close every carry-forward row
- [ ] Ranked report + questions for Trey
- **Deliverable:** `FINAL_REPORT.md`
