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
**Status: COMPLETE** (2026-12-07). Report: `PASS1_FAB_CONSTRAINTS.md`; evidence and scripts: `pass1/` (rebuild with `pass1/run_pass1.sh`)
- [x] Full extraction, three methods: KiCad DRC with JLCPCB limits (hard + margin probe), pcbnew whole-board tables, Gerber/drill re-measure (no shared code); 38 cross-check rows, 0 disagreements
- [x] Same Gerber checks on the built V4.1 set: every Pass 1 item is also on V4.1
- [x] R5-002 nets listed (necks at U4, U6, U2/P2, LED2); R5-005, R5-006 classified (JUDGMENT)
- [x] Carry-forwards: F-004 → R5-002, F-005 → R5-018, F-008 → R5-017, F-009 → R5-015, F-010 → R5-006, F-016 → R5-016
- [x] New: R5-013 (0.4 mm plated slots), R5-014 (slot length < 2 × width); rev-1 Pass 1 missed both (record correction in FINDINGS)
- [x] JLCPCB page fetched 2026-12-07, same day as the pass; no re-fetch needed
- **Deliverable:** ✅ `PASS1_FAB_CONSTRAINTS.md` + R5-013…R5-018 + Q-R5-4
- **Headline:** no clearance or width violations. Two ZERO-MARGIN items: 75 mm of 0.10 mm necks, and 17 U3/U4 pad pairs at 0.15 mm. Three marginal ring/hole items carried from rev-1 (MK1 ring, P2 NPTH, U6 thermal holes). One new real violation: 12 jack slots 0.4 mm wide vs 0.5 mm minimum. All of these were also on the built V4.1 boards
- **Handoffs:** /+3V3_A neck current → Pass 2; USB neck → Pass 5; dangling vias → Pass 3; U6 solder wicking, jack slot vs tab, SW1 notch, M2 screw head over the GND pour → Pass 6

## Pass 2 — Power distribution (check against: KiCad files)
**Status: COMPLETE (2026-12-07)** — `PASS2_POWER.md`; evidence in `pass2/results/` (rebuild: `pass2/run_pass2.sh`); datasheets in `rev5/datasheets/`
- [x] Fetch datasheets: TPS62172, Murata DFE201610P-2R2M, NHD-2.7-12864WDW3 (supply section), MMBT3904, CLS6B-FKW; also 1N5817W, BLM18PG121SN1, STM32H750 (GPIO limits) and the user-supplied Würth 150505M173300 (the fitted LED)
- [x] Rail map: barrel → D2–D5 → `/+9V_FLAG` / `/DSY_VIN` (R29/R30) → Daisy VIN; U6 → `/+3V3_OLED`; Daisy 3v3D/3v3A loads (sch = pcb membership on all power nets)
- [x] U6 buck vs TPS62172 datasheet (input/output caps, inductor, PG, layout guidance) → parts and straps OK; layout R5-022
- [x] New LED drive (Q1–Q6) vs Seed3 GPIO ratings and LED Vf (F-001/F-018 carry-forward) → R5-019, R5-020, R5-021
- [x] R5-004 starved thermals (closed, acceptable); F-019, F-020, F-021 against Seed3 datasheet (R5-010): all ✅
- [x] Pass 1 handoff: /+3V3_A 0.10 mm neck reaches only U4.10 GAIN (no supply current); input path narrowest copper → R5-023
- **Deliverable:** `PASS2_POWER.md`
- **Handoffs:** MAX9814 datasheet (GAIN input, supply current; analog.com refused the fetch), TPA6110A2 SHDN-to-GND polarity, NHD R/W, E, BS0/BS1 straps → Pass 5. LED land pattern vs Würth's recommendation, LED pin-1/cathode mark, U6 exposed-pad thermal relief → Pass 6. LED BOM line must name the Würth part → Pass 4. Q-R5-6 (V4.1 display noise) and Q-R5-7 (adapter) were answered on 2026-12-07 and recorded in Pass 3

## Pass 3 — Connectivity (check against: KiCad files; copper re-checked from the V5 and built V4.1 Gerbers)
**Status: COMPLETE (2026-12-07)** — `PASS3_CONNECTIVITY.md`; evidence in `pass3/results/` (rebuild: `pass3/run_pass3.sh`)
- [x] Full sch ↔ pcb netlist diff (independent of DRC parity): 365 pins same, 0 different, 0 nets split or merged (pcbnew and Gerber X2 pad nets); F-014 LED2 ✅ not present
- [x] Copper connectivity, two methods: pcbnew copper groups (stored and refilled fill) + KiCad DRC, and the Gerber copper merged with nets ignored (V5 and V4.1); 12 cross-check rows, 0 disagreements
- [x] R5-003 GND pour islands → VIOLATION: C4 (U3 BYPASS cap) has no ground on V5; grounded on V4.1. R5-007 ERC dispositions (none a defect); R5-008 parity items (harmless)
- [x] F-007 encoder clicks ✅ routed (V5 and V4.1); F-022 SWA still half-wired; F-023 2 leftover single-layer vias (harmless)
- [x] Embedded symbols vs stock libraries: 22 of 26 identical pins; CLS6B (R5-019) and SW_MEC_5E (correct for the custom 6 mm footprint) differ
- [x] Q-R5-6 and Q-R5-7 answers recorded (R5-022, R5-021)
- **Deliverable:** `PASS3_CONNECTIVITY.md`
- **Handoffs:** TPA6110A2 SHDN polarity closed here (SLOS314B p2, U3.3 = GND → always on). P2's BOM/value `USB_C31-S-RA-CS2-SMT-BK-T/R` vs its GCT USB4105 footprint → Pass 4. C(B)·230 kΩ vs Ci·Ri start-up rule (SLOS314B eq. 6) and encoder-click pull-ups in firmware → Pass 5. C4 island fix check and the 2 leftover vias → any V6 re-review

## Pass 4 — Three-way BOM cross-check (check against: LCSC/JLCPCB catalogue and the BOM parts' own drawings; copper from the V5 and built V4.1 Gerbers)
**Status: COMPLETE (2026-12-07)** — `PASS4_BOM.md`; evidence in `pass4/results/` (rebuild: `pass4/run_pass4.sh`)
- [x] Full join: 38 BOM lines / 93 designators ↔ 111 sch ↔ 112 pcb ↔ 99 position rows (= KiCad export, 0 differences); no duplicate references anywhere; all 26 R/C/L values match two ways (BOM text, catalogue); 38/38 LCSC numbers found (C22369937 on JLCPCB's page)
- [x] Two methods: A (BOM text ↔ schematic ↔ pcbnew ↔ KiCad pos export) and B (catalogue + makers' drawings + measured copper; position rows vs Gerber pads, V5 and V4.1); 15 cross-check rows, 0 disagreements
- [x] R5-009 confirmed by both methods (LED1/LED2 the only paste-bearing parts with no BOM line; F paste 12 = 6 + 6); intent still Q-R5-3. F-003 ✅ not present, F-013/F-025 ✅ not present, F-026 ✅ still present (16 THT, 6 with position rows)
- [x] From Pass 3: P2's value names neither the BOM part nor the footprint's; the land pattern matches the Shouhan drawing 9/9 → R5-024 (with J1's `_CLIFF` footprint, which fits the SOFNG jack)
- [x] Packages measured from the copper: 34 fit; U1 land pattern far from onsemi's → R5-025; L1 smaller than Murata's → R5-026; P2 position row 1.14 mm off its pad centre → R5-027. Capacitor ratings ≥ 2.08 × net bound
- [x] Datasheets archived: Shouhan TYPE-C16PIN, onsemi H11L1M, SOFNG DC-050-T20; catalogue record in `pass4/catalogue/`
- **Deliverable:** `PASS4_BOM.md` · rebuild: `pass4/run_pass4.sh`
- **Handoffs:** H11L1 VCC 3–15 V on /+3V3_D (MIDI input) and the DM3AT card-detect question (catalogue "Card Detection: No" vs DET pads, with F-022) → Pass 5. U1's real body (6.6 × 8.9 mm) vs neighbours' courtyards, U1/L1 land patterns and U1 paste reduction, J1 opening vs the board edge → Pass 6. Q-R5-8 (how V4.1 was assembled) asked

## Pass 5 — Signal-specific
**Status: COMPLETE (2026-12-07)** → `PASS5_SIGNALS.md`; scripts and results in `pass5/` (`run_pass5.sh`; method A schematic + pcbnew vs method B Gerber X2 + BOM/catalogue, also on V4.1: 46 circuit rows, 58 nets, 0 disagreements)
- [x] Display SPI bus (CS/DC/RES/SCLK/SD_IN) vs NHD-2.7-12864WDW3 interface requirements and Seed3 pin tolerance: all on the right pins (SCLK/SDIN on SPI1_SCK/MOSI), straps select 4-wire SPI, pin 28 (3.3 V-only) drives a 3.3 V input
- [x] Audio: new output path (U3 → C6/C7 → J5) right, but clips above −1.8 dBFS and has a small pop margin (R5-029) and now runs 176–179 mm (R5-032); F-031 fixed on V5 by C29 (still on V4.1); MAX9814 path matches Maxim's circuit; run lengths (F-030) reduced; line input ring grounded, unprotected (R5-031)
- [x] USB FS pair (F-028, still present, low), MIDI (F-029 corrected: **J6 sleeve on GND, R5-028 VIOLATION**; MIDI OUT fault current R5-030), SD (F-022 still present, switch confirmed); no I2C remains (F-027 gone)
- [x] From Pass 2: MAX9814 GAIN (40 dB, ≤ 33 µA leakage through the 0.10 mm neck) and supply current (≤ 6 mA); NHD R/W, E, BS0/BS1 straps correct
- [x] From Pass 3: TPA6110A2 eq. 6 passes (23.0 ≥ 10.34 ms) once C4 is grounded (R5-003); encoder clicks and tact switches need internal pull-ups (firmware)
- [x] From Pass 4: H11L1 at 3.3 V inside 3–15 V, LED current 4.33–5.92 mA worst case vs ≥ 1.76 mA; P1 card-detect switch real (Hirose p1, p3), F-022 unchanged
- **Deliverable:** `PASS5_SIGNALS.md`
- **Handoffs:** firmware list (SCLK ≤ 3.33 MHz, internal pull-ups, audio ≤ −2 dBFS, USB VBUS sensing off, no card detect) → final report. Room at J6 for the sleeve fix, U3/C6/C7/R22/R23 next to J5 → Pass 6. R5-028 fix and C4 ground → any V6 re-review. Q-R5-9 (V4.1: MIDI hum, USB enumeration, headphone distortion) asked

## Pass 6 — Mechanical & assembly (check against: Gerbers)
**Status: COMPLETE (2026-12-08)** → `PASS6_MECHANICAL.md`; scripts and results in `pass6/` (`run_pass6.sh`; method A pcbnew + DRC vs method B Gerber X2 + Excellon, on V5, on the built V4.1, and for the outline on rev-1 too: 107 metrics and 111 part centres, 0 disagreements)
- [x] Outline identical on rev-1, V4.1 and V5 (165.10 × 101.60, 0 concave vertices): **no SW1 notch**, SW1 0.41 mm from the edge on all three → F-010 refuted, record correction (R5-006). M2 hole: B GND under the screw head → R5-038 (F-032 changed)
- [x] J8 display fully on the board, no F SMD part under it, but no holes at its four mounting holes → R5-034. Edge parts against the makers' drawings; only TAC_SHIFT moved since V4.1 (±6.25 mm) → R5-037. J1 +0.40 mm beyond the edge
- [x] Silk: B artwork in 109 parts' mask openings (`subtractmaskfromsilk no`), 419 of the 441 warnings → R5-036 (F-033). Paste: every aperture on a pad; exposed pads below TI's examples, U6 holes under paste → R5-035. Mask: complete. Courtyards: 0 overlaps, none missing
- [x] From Pass 2: LED land pattern is KiCad's 5050-6, not Würth's (89 % of the outer terminals on pad); pin-1 mark correct → R5-033. U6 exposed pad → R5-035 (with R5-022)
- [x] From Pass 4: U1 maximum body reaches R6 pad 1 (0.000 mm), clear at minimum size; paste 1:1 (R5-025). L1 paste 1:1, land as Pass 4 (R5-026). J1 checked (+0.40 mm)
- [x] Jack slots: stock KiCad SJ1-3525N; CUI terminals t 0.20 / 0.40 (p2) → fix sizes in R5-013/R5-014. Room for the R5-028 fix at J6 and for the R5-032 move at J5
- **Deliverable:** ✅ `PASS6_MECHANICAL.md`, R5-033…R5-038, 12 updated rows, carry-forward F-010/F-032/F-033/F-035/F-034 closed
- **Handoffs:** V6 fix list (slots, drill-only: S/T/R 0.5 × 1.5, TN/RN 0.8 × 1.7; LED pattern, display standoffs, U3/U6 paste and U6 vias, the silk plot option, U1 land; M2 needs no change with a plastic brace and the screw from F) → final report. Not covered: ENCL1/ENCR1 tab slots (no Alps encoder drawing), SW1 actuator vs the edge (E-Switch drawing unreachable). Q-R5-10 (jack part, V4.1 enclosure, display mounting and chassis ground, silk on V4.1 pads) asked; answered 2026-12-08 (jack part unknown, so the slot fix only enlarges: S/T/R 0.5 × 1.5, TN/RN 0.8 × 1.7; enclosure being made to V5; display header-only by the designer's choice; V4.1 boards worked; M2 holds a 3D-printed brace, not a chassis ground)

## Final — Synthesis
**Status: COMPLETE (2026-12-08)** → `FINAL_REPORT.md`
- [x] Verification sweep: 0 `plausible` findings (all 38 confirmed); the last open carry-forward row (F-015/F-017) closed with an independent check (input sha256 6/6; vias 249 by pcbnew, drill file and Gerber via pads); all six `run_passN.sh` re-run and reproduce the committed evidence (only KiCad's DRC timestamp differs); every cited JLCPCB limit unchanged in the 2026-12-08 capture
- [x] Ranked report (Tier 1: R5-003, R5-028, R5-019/R5-009, R5-013/R5-014), firmware list, V6 change list by where the change is made, and the four open questions (Q-R5-3, Q-R5-4/8, Q-R5-10a, Q-R5-7)
- **Deliverable:** ✅ `FINAL_REPORT.md`
- **Update 2026-12-08 (user answers):**
  - Encoder supplied (Alpha RE111F, Tayda A-6331): R5-014's encoder tabs are now covered (`pass6/encoder_tabs.py`); fix is slot 1.5 × 3.0 in a 2.0 × 3.6 pad.
  - LEDs are hand-soldered by Trey (Q-R5-3): R5-009 → JUDGMENT, and R5-019 moves out of Tier 1.
  - V4.1 order history is not known (Q-R5-4/8).
  - The adapter reading is still unknown (Q-R5-7): R5-021 is now stated against the plug voltage (`pass2/adapter_sweep.py`; UNI-ROYAL datasheet archived).
  - Pass 2 and Pass 6 were re-run with 0 disagreements.
  - LEDs run at about 1/4 brightness and no mode holds full brightness for minutes: R5-021 closed, no change; Q-R5-7 no longer needed. The only open question is Q-R5-10 a (which jacks).
  - A designer-facing version of FINAL_REPORT for Trey was written as a shared Claude doc (same findings, no process detail).

## V6 — changes (started 2026-12-08)
**Status: change 1 done** → `v6/README.md`; build `tools/v6_build.sh`, checks `tools/v6_verify.sh` (results in `analysis/v6/results/`)
- [x] Change 1: TAC_SHIFT_L1/R1 5 mm outward (user request), two F.Cu stubs rerouted. Gerbers differ from V5 only at the two switches (pour included); DRC, schematic parity and Gerber-only connectivity as V5; smallest gap to other-net copper 0.425 mm (as V5)
- [ ] The FINAL_REPORT V6 change list (Tier 1 first): not started

## Trey's 2026-12-08 Gerber-only update
**Status: checked (2026-12-08)** → `v5_update/` (`run_v5_update.sh`, method B only: no KiCad files came with it)
- [x] Differs from V5 only at C4/U3 and J6.S (copper, pour, mask, paste, drill, silk); R5-003 and R5-028 fixed in the fab files; 0 opens and 0 shorts vs X2 nets; no new Pass 1 fab-limit items
- [ ] Get Trey's matching `.kicad_pcb`/`.kicad_sch` (J6.S reads `N/C`, so the schematic likely still ties it to GND); then rebuild `v6/` on them
