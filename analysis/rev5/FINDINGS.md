# Findings Ledger — WavetableController Rev5
Rules for entries: see `../SOURCE_OF_TRUTH.md` §4 and §8. Never delete a finding; refuted ones stay, marked refuted. Rev-1 findings F-001…F-035 stay in `../FINDINGS.md` as the record of the rev-1 board; their Rev5 status is tracked in the carry-forward table below, not by editing that ledger.

"(provisional)" on a class means Pass 0 logged the measurement and the assigned pass makes the call.

| ID | Pass | Class | Status | Finding | Evidence | Threshold source |
|----|------|-------|--------|---------|----------|------------------|
| R5-001 | 0 | — | confirmed | **Rev5 has one truth.** `rev5/WavetableController.kicad_pcb` re-plotted with its own plot settings is geometrically identical to the V5 fab Gerbers: every flash, draw, region and drill hole on F/B copper, mask, paste and outline; the 12 F_Cu and 5 B_Cu pour polygons are identical. The pcb has a filled GND zone on F.Cu + B.Cu (22,157 mm² fill). Rev-1's F-006 (no pour in pcb) and the dual-truth rule do not apply to Rev5 | `gerber_geom_diff.py` + G36 block compare (Gerber side); pcbnew zone query (pcb side). PASS0_BASELINE §3 | — (internal consistency) |
| R5-002 | 0→1 | ZERO-MARGIN | confirmed (measurement); nets to list in Pass 1 | 68 track segments (5 F.Cu, 63 B.Cu; 75 mm total) are exactly 0.10 mm, JLCPCB's 2-layer 1 oz minimum (±20% → 0.08–0.12 mm finished). Down from ~3.85 m in rev-1 (F-004). DRC with JLCPCB minimums set gives zero track-width and zero sub-minimum spacing violations, identical counts to Trey's 0.0 settings, so they are at the limit, not below it | pcbnew width table = `gerber_analyze.py` width table (two methods); DRC baseline | JLCPCB caps, fetched 2026-12-07 |
| R5-003 | 0→3 | VIOLATION (provisional) | plausible | GND pour is not one connected piece: DRC reports a missing connection between two islands of the GND zone | DRC baseline `unconnected_items` (1) | — (netlist connectivity) |
| R5-004 | 0→2 | JUDGMENT (provisional) | plausible | 10 GND pads connect to the pour with 1 thermal spoke where the zone asks for 2 (`starved_thermal`): TAC_SWITCH_1 p3 (F.Cu); U1 p5, TAC_SHIFT_R1 p1, P2 A12/B1, R18 p1, C9 p1, C28 p1, U3 p3, C10 p1 (B.Cu). Assess per pad (U3 is the headphone amp, P2 the USB-C GND) | DRC baseline | KiCad zone rule (board's own setting) |
| R5-005 | 0→1 | JUDGMENT (provisional) | plausible | U6 (TPS62172) thermal-pad vias have 0.25 mm drills vs the board's own 0.30 mm minimum hole (2 × `drill_out_of_range`). JLCPCB's 2-layer minimum via hole is 0.15 mm, so likely a self-rule issue only; check pad size and annular ring in Pass 1 | DRC baseline | JLCPCB caps, fetched 2026-12-07 |
| R5-006 | 0→1/6 | JUDGMENT (provisional) | plausible | Copper closer to the outline than the board's 0.5 mm rule: three /+3V3_D F.Cu tracks at 0.451 mm, SW1's two anchor pads at 0.4105 mm. All are above JLCPCB's 0.20 mm routed-edge minimum. SW1 differs from rev-1 F-010 (0.0 mm in a notch); confirm in Pass 6 whether the notch changed | DRC baseline | JLCPCB caps, fetched 2026-12-07 |
| R5-007 | 0→3 | JUDGMENT (provisional) | plausible | ERC: 49 total (rev-1: 207), 19 errors to disposition: 10 P2 USB-C SuperSpeed/SBU pins unconnected (USB2-only use, as rev-1 F-024); J8 pins 3, 9, 15, 18 unconnected (check against the NHD-2.7-12864WDW3 datasheet); `power_pin_not_driven` on A1 VIN, U4 VDD, U6 VIN, #PWR01 (PWR_FLAG candidates, as F-024); `SWA` label dangling (F-022) | ERC baseline | — |
| R5-008 | 0→3/6 | JUDGMENT (provisional) | plausible | Schematic parity: (a) P2's footprint has no pads for the symbol's 8 SuperSpeed pins (A2, A3, A10, A11, B2, B3, B10, B11); (b) `REF**`, an M2 mounting hole at (175.75, 153.50), exists only on the board and has no refdes, so it flags on every parity check. It is also the board's first chassis mounting hole (rev-1 F-032 had none) | DRC `--schematic-parity` | — |
| R5-009 | 0→4 | VIOLATION (provisional) | confirmed (measurement); intent pending Q-R5-3 | LED1/LED2 (CLS6B-FKW) are still the only front-side SMD parts, still absent from the Rev5 BOM, and there is no top-side position file, while F_Paste has their 12 apertures. An assembly order from these files returns boards without LEDs, as in rev-1 (F-002/F-034). The position file's 6 rows that aren't in the BOM (A1, SW1, TAC_SHIFT_L1/R1, C23, C24) are all through-hole, consistent with hand-solder (F-026) | xlrd BOM ↔ pos ↔ pcbnew refdes join; pcbnew footprint layers; V5 F_Paste flash count | — |
| R5-010 | 0→2 | — | confirmed | **Daisy threshold source for Rev5:** Seed3 datasheet v2.1 (28 Aug 2026), archived at `rev5/datasheets/`. Table 1: VIN 4–17 V; GPIO 0–5 V; 3.3 V-only pins 24 (PB1), 25 (PA7), 28 (PC4), 29 (PA5), 30 (PA4). Consistent with rev-1's citations of v1.0.5 (24/25/30 in F-018, 29 in F-007), which was never archived and can't be re-read. Pin 28 is 3.3 V-only, which matters for REV2_OLED_PLAN's idea of using pad 28 for VCC_EN. The schematic symbol for A1 is `Electrosmith_Daisy_Seed_Rev4`; the user confirmed a Seed3 is fitted (Q-R5-2), so the symbol name is a label only | Seed3 datasheet p.4 | Daisy Seed3 datasheet v2.1 |
| R5-011 | 0 | — | confirmed | **Rev5 is a redesign of several subsystems** (PASS0_BASELINE §6): J2 I2C OLED module and the I2C bus are gone, replaced by J8 Newhaven NHD-2.7-12864WDW3 on SPI, powered from a new `/+3V3_OLED` rail with U6 TPS62172 buck + L1. LED drive now goes through Q1–Q6 (MMBT3904). J7 headphone jack removed; HEADPHONE_OUT_L/R now on J5. `/+9V_FILT` replaced by `/DSY_VIN` + `/+9V_FLAG` with R29/R30 3.3 Ω. REV2_OLED_PLAN.md's I2C bare-panel plan is not what Rev5 implements; it stays as history | pcbnew footprint and net diff, rev-1 vs Rev5 | — |
| R5-012 | 0 | — | confirmed | V4.1 → V5 fab outputs differ: F_Cu −15 flashes / −19 draws / −3 regions, B_Cu −13 flashes / +10 draws, PTH 358 → 348, NPTH 28 → 24, outline unchanged. Position file: Headphones1 removed, C29 added, R22/R23 +12.75 mm in Y, TAC_SHIFT_L1/R1 ∓6.25 mm in X. The physical boards are V4.1 (Q-R5-1), so these are the differences between what exists and what would be built next | `gerber_geom_diff.py` on prior_V4.1 vs V5; position-file diff by designator | — |

## Carry-forward: rev-1 findings vs Rev5 (status after Pass 0)

"Not present" means Pass 0 measured that the rev-1 condition is absent in Rev5; the named pass re-confirms it with an independent method before the final report calls it resolved.

| Rev-1 | Topic | Rev5 after Pass 0 | Re-verify in |
|---|---|---|---|
| F-001 / F-018 | LEDs reverse-biased, 3.3 V-only pins | LED drive redesigned (Q1–Q6, new anode nets); old mechanism gone, new circuit unchecked | Pass 2 |
| F-002 / F-034 | LEDs missing from BOM; paste expects them | Still present → R5-009 | Pass 4 / 6 |
| F-003 | BOM S1/S2 with no board position | Not present: all 93 BOM designators exist in pcb and sch | Pass 4 |
| F-004 / F-012 | 0.10 mm traces board-wide | Mostly gone: 75 mm left → R5-002 | Pass 1 |
| F-005 | `min_track_width` / `min_clearance` = 0.0 | Still present: Rev5 `.kicad_pro` rules section is identical to rev-1 | Pass 1 |
| F-006 / F-023 | No GND pour in pcb; dangling GND stubs | Not present: pour in pcb, matches Gerbers → R5-001. DRC shows 0 dangling tracks, 2 dangling vias | Pass 3 |
| F-007 | Encoder clicks have no copper | `/ENCL_CLICK` exists on A1; routing not yet checked | Pass 3 |
| F-008 | P2 GND pads 0.194 mm from NPTH | Not yet measured | Pass 1 |
| F-009 | U3/U4 0.15 mm pads vs 0.2 mm netclass | Still present: same 17 clearance errors | Pass 1 |
| F-010 | SW1 copper at the outline (notch) | Changed: SW1 pads now 0.4105 mm from the edge → R5-006 | Pass 1 / 6 |
| F-011 / F-024 | ERC hygiene | → R5-007 | Pass 3 |
| F-013 / F-025 | Duplicate R21; assembly trap | Not present: no duplicate refdes; R21 = 390 Ω in pcb and BOM | Pass 4 |
| F-014 | LED2 sch ↔ pcb pin swap | Likely resolved: schematic-parity check reports no LED2 conflict | Pass 3 (net-membership diff) |
| F-015 / F-017 | Version timeline; via count off by one | Not present: provenance in `rev5/README.md`; 249 vias in pcb, Gerber and drill | — |
| F-016 | MK1 annular ring 0.175 mm | Likely still present: MK1 unchanged in the pcb (same footprint, 1.0 mm pads, 0.65 mm drills → 0.175 mm ring) | Pass 1 (against the V5 drill file) |
| F-019 | +3V3_D architecture / OLED noise | Changed: OLED now on its own rail; new caps C18–C29 | Pass 2 |
| F-020 | 10 Ω OLED damper only in pcb | Not present: `/OLED_HOT` gone, no duplicate refs | Pass 2 |
| F-021 | Power passes (VIN, AGND tie, SD pull-ups) | Re-check against Seed3 datasheet (R5-010) | Pass 2 |
| F-022 | SD card-detect half-wired | Likely still present: ERC flags dangling `SWA` | Pass 3 |
| F-026 | No hand-assembly list | Re-check: position file now lists some through-hole parts | Pass 4 |
| F-027 | I2C has no pull-ups | Likely moot: I2C nets gone in Rev5 | Pass 5 |
| F-028 / F-029 / F-030 | USB pair, MIDI, audio run lengths | Not yet measured; audio output path changed (R5-011) | Pass 5 |
| F-031 | TPA6110A2 missing ≥10 µF bulk | Not yet measured; new caps exist | Pass 5 |
| F-032 | No chassis mounting holes | Changed: one M2 hole added (R5-008) | Pass 6 |
| F-033 / F-035 | Silk warnings; mechanical passes | Silk warnings now 441 (rev-1: 143) | Pass 6 |

## Open questions (Rev5)

- **Q-R5-1 — answered 2026-12-07 (user):** the physical boards were built from **V4.1**; V5 has not been built. The V4.1 Gerbers in `rev5/prior_V4.1/` are the fab truth for the existing boards (no V4.1 pcb exists here). Whether the V4.1 boards work wasn't stated, so nothing may be called "proven working". See SOURCE_OF_TRUTH §8.1.
- **Q-R5-2 — answered 2026-12-07 (user):** a **Seed3** is fitted. The Seed3 datasheet v2.1 is the authority for Daisy claims; the symbol name `Electrosmith_Daisy_Seed_Rev4` is a label only (pin-compatible per the Seed3 datasheet).
- **Q-R5-3:** Should JLCPCB assemble LED1/LED2? If yes, they need a BOM line and a top-side position file (R5-009).
