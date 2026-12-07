# Pass 3 — Connectivity Report (Rev5)
**Date:** 2026-12-07 · **Checked:** intent from the Rev5 schematic netlist; pad nets and copper from the Rev5 pcb = V5 Gerbers (one truth, R5-001); the built V4.1 Gerbers alongside (SOURCE_OF_TRUTH §8.1) · **Thresholds:** connectivity is pass/fail against the schematic; TI TPA6110A2 SLOS314B (`rev5/datasheets/`) for what C4 does. Page numbers are PDF pages of the archived copies.

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md`. This pass settles R5-003, R5-007 and R5-008, and closes the carry-forwards F-006/F-023, F-007, F-011/F-024, F-014 and F-022.

## Headline: C4 has no ground on V5 (R5-003, VIOLATION)

C4 is U3's (TPA6110A2) midrail BYPASS capacitor, 100 nF. Its GND pad, C4.2, sits on a 4.6 mm² B.Cu pour island that touches nothing else. This is the "missing connection between two islands of the GND zone" that DRC has reported since Pass 0. The island is boxed in by three tracks:
- the reworked AUDIO_OUT_L track (0.20 mm, from C2.1);
- the reworked AUDIO_OUT_R track (0.30 mm, from C3.1);
- C4.1's own BYPASS track.

On the **built V4.1 boards** the same spot is part of the main pour and C4.2 is grounded. So this is new in V5, a side effect of the audio-output rework.

![C4 area, B.Cu, V5 beside V4.1](pass3/results/figure/c4_island_V5_vs_V41.svg)

*Drawn from the Gerbers by `pass3/pass3_c4_figure.py`. Grey = GND pour, red = the island that holds only C4.2.*

**What it does.** TI: BYPASS is the "tap to voltage divider for internal mid-supply bias … connect to a 0.1 µF to 1 µF low ESR capacitor" (p2). C(B) "determines the rate at which the amplifier starts up", which keeps the start-up pop "in the subaudible range". It also "reduce[s] noise produced by the power supply caused by coupling into the output drive signal", and it is fed from a 230 kΩ source inside the amp (p15). With C4 floating, U3's midrail has no capacitor. Expect:
- an audible pop at power-on;
- more `/+3V3_A` noise on the headphone outputs (U3 VDD = `/+3V3_A`).

The amp still works.

**Not a stale fill.** I refilled every zone in memory with pcbnew's ZONE_FILLER, and KiCad's DRC on the refilled scratch copy gives the same islands and the same single unconnected item.

**Fix.** Either of these works. Afterwards DRC should report 0 unconnected items.
- Add a GND via inside the island. F.Cu above it is GND pour, and a 0.6 mm via fits with 0.38 mm² of room, e.g. at (212.83, 155.36).
- Reroute AUDIO_OUT_L/R so the pour reaches C4.2 again.

## Method: two independent measurements

| # | Method | Reads | Script |
|---|---|---|---|
| A | Schematic netlist (kicad-cli) vs pcbnew pad nets, pin by pin and as pin sets. Copper groups per net: pads (effective polygons), tracks, vias and each zone-fill island; same-layer shapes that touch join, and vias and PTH pads join the layers. Run on the stored fill and again after refilling every zone (pcbnew ZONE_FILLER, in memory; the refilled board is saved only to scratch), with KiCad's DRC on both | `rev5/WavetableController.kicad_sch`, `.kicad_pcb` | `pass3/pass3_pcb.py` |
| B | Gerber + drill only. All copper on each layer is merged **with net names ignored**; plated holes join F to B where they pass through copper on both. The X2 pad flashes (`%TO.P`, `%TO.N`) are then placed in the resulting pieces and compared with two intents: the schematic netlist and the Gerber's own pad nets. A net in two pieces is an open; a piece with two nets is a short. Run on V5 **and on the built V4.1 set** | `rev5/ManifoldGerbs_V5/`, `rev5/prior_V4.1/ManifoldGerbs_V4.1/` | `pass3/pass3_gerber.py` (reader `gerber_x2.py`) |

`pass3/pass3_crosscheck.py` compares A, B-V5 and B-V4.1 (`pass3/results/crosscheck.md`): **12 rows, 0 disagreements**. `pass3/run_pass3.sh` rebuilds `pass3/results/` in about 45 s, and two runs give identical output.

Method B can't see net names at all, so a short, an open or floating copper shows up in it whatever the pcb's net labels say. It is the independent check on KiCad's connectivity engine.

## Results

| Check | Result (both methods; V4.1 from method B) |
|---|---|
| Symbols ↔ footprints | 111 symbols, 112 footprints; the extra one is `REF**`, the M2 mounting hole (R5-008b) |
| Pad net = schematic net, pin by pin | **365 pins the same, 0 different** (pcbnew, and Gerber X2 pad nets) |
| Schematic-only pins | 8: P2's SuperSpeed pins A2, A3, A10, A11, B2, B3, B10, B11. The GCT USB4105 is a 16-pin USB2 footprint drawn with the 24-pin symbol (R5-008a) |
| Pads with no pin (no net) | 12 numbered (ENCL1/ENCR1 MP, J1.3, J3–J6 TN/RN normal contacts, SW1.3) and 6 unnumbered anchors (SW1, TAC_SHIFT_L1/R1). In method B none of them shares copper with any net |
| Nets split or merged (pin sets, names ignored) | 0 / 0 |
| Opens (a net's pads in two pieces of copper) | **1: GND, 85 pads + C4.2 alone** (A stored, A refilled, B with schematic intent, B with X2 intent; DRC 1 unconnected item). V4.1: 0 |
| Shorts (one piece holding two nets) | 0 (DRC `shorting_items` 0; B 0); V4.1: 0 |
| Copper with no pad (floating islands, orphan tracks) | 0; V4.1: 0 |
| GND pour | 17 islands (12 F.Cu, 5 B.Cu). All but one reach the main ground; the lone one holds only C4.2 (4.60 mm², the same in A and B and after a refill). V4.1: 20 pour regions, one piece |
| Vias touching copper on one layer only | 2 of 249: `/LED_2_R` at (167.75, 145.90) and `/LED_2_B` at (168.53, 145.74), B.Cu only (DRC `via_dangling` 2). Same 2 on V4.1 |
| Single-pin nets | 16 in the schematic: P2 × 10 (8 have no pad), J8 pins 3, 9, 15, 18, U1.3 (H11L1 pin 3, marked no-connect), and `/SWA`. All 40 Daisy Seed pins are on multi-pin nets |

The V4.1 Gerbers differ from the Rev5 schematic on 13 pads (C2, C3, `Headphones1`, J5 and J7), and C29 isn't on them. V4.1 predates the audio-output rework (Pass 0 change map), and against its own pad nets it has 0 opens and 0 shorts.

## Carry-forward checks

| Rev-1 | Rev5 result (two methods each) |
|---|---|
| **F-007** encoder clicks have no copper | **Not present.** `/ENCL_CLICK` (A1.22 ↔ ENCL1.S1: 22 tracks, 6 vias) and `/ENCR_CLICK` (A1.29 ↔ ENCR1.S1: 24 tracks, 10 vias) are each one copper piece, on V5 and on the built V4.1. There are no external pull-ups, so firmware must enable the internal ones. A1.29 is a 3.3 V-only pin, which is fine for a switch to GND |
| **F-014** LED2 sch ↔ pcb pin swap | **Not present.** All six LED2 pads carry the schematic's nets (pcbnew and X2), on V4.1 too. Pass 2 re-derived the LED chains from the pad nets |
| **F-022** SD card-detect half-wired | **Still present** (JUDGMENT, as rev-1). P1.10 DET_A (`/SWA`) reaches no other pad (A; B on V5 and V4.1), and P1.9 DET_B is on GND, so firmware can't read card presence. All 40 Seed pins are assigned, so wiring it would need a GPIO freed |
| **F-006 / F-023** dangling stubs | **Not present as rev-1 had it** (the pcb has its pour). 0 dangling tracks. The 2 single-layer vias above are leftovers: both LED nets are complete without them. Harmless; delete in V6 |
| **F-011 / F-024** ERC hygiene | Dispositioned below (R5-007) |

## ERC dispositions (R5-007): 49 items, 19 errors, no wiring defect

| ERC item | Count | Disposition |
|---|---|---|
| `pin_not_connected` P2 TX1±, RX1±, TX2±, RX2± | 8 | USB2-only by design (§7). The footprint has no pads for these pins (R5-008a) |
| `pin_not_connected` P2 SBU1, SBU2 | 2 | Unused in USB2; the pads exist and are unconnected. Add no-connect flags |
| `pin_not_connected` J8 pins 3, 9, 15, 18 | 4 | Correct per the NHD datasheet p5 (Pass 2): 3 and 15 "No Connect by default", 9 "No Connect", 18 /SHDN "internally pulled HIGH". Add no-connect flags |
| `power_pin_not_driven` A1.39 VIN | 1 | `/DSY_VIN` is fed from J1 through D2–D5, FB3–FB6, R29 and R30, all passives, so ERC sees no driver. False positive; the schematic has **no PWR_FLAG anywhere** (`+9V_FLAG` is a net label, not a flag) |
| `power_pin_not_driven` U6.2 VIN | 1 | `/+9V_FLAG`, same chain. False positive |
| `power_pin_not_driven` U4.5 VDD | 1 | `Net-(U4-VDD)` is fed from `/+3V3_A` (A1.21) through FB2. False positive (as rev-1 F-024) |
| `power_pin_not_driven` #PWR01 (GND) | 1 | No power-output pin on GND. Add a PWR_FLAG |
| `label_dangling` `SWA` | 1 | A stray `SWA` label attached to nothing (F-022) |
| `multiple_net_names` GND / `SWB` (warning) | 1 | P1.9 DET_B's `SWB` label sits on GND, and GND wins. Harmless naming (F-022) |
| `footprint_link_issues` (warning) | 17 | Trey's private libraries (`Retroactive_Custom_Parts` × 12, `Jack_3.5mm_CUI_RetroactiveCustom` × 4, `SOP-6_…(RetroactiveCustom)` × 1). Noise per CLAUDE.md; the footprints are embedded in the board |
| `lib_symbol_mismatch` (warning) | 12 | Checked pin by pin against the stock libraries (`pass3/pass3_symbols.py`): **22 of 26 symbol kinds have pins identical to stock** (MAX9814, Barrel_Jack and MMBT3904 differ only in graphics or fields). Two kinds differ: the CLS6B-FKW copies (LED1/LED2; colours relabelled; part of R5-019) and the SW_MEC_5E copies (TAC_SWITCH_1/2; below) |

**TAC_SWITCH_1/2 (SW_MEC_5E edited).** The embedded symbol swaps pins 2 and 4 relative to stock. The board wires pads 1 and 4 to `/TAC_SWITCH_x` and pads 2 and 3 to GND. On the custom `Retroactive_THT_TACTSW_6mm_H9.5mm` footprint those pads sit at (0, 0), (6.5, 0), (0, 4.5) and (6.5, 4.5). KiCad's stock `SW_PUSH_6mm_H9.5mm` gives the same four positions as two internally joined pairs: (0, 0) + (6.5, 0), and (0, 4.5) + (6.5, 4.5). So each pair is on one net and a press joins `/TAC_SWITCH_x` to GND. Connectivity is correct; the A/K pin names are leftovers from the LED variant of the MEC 5E.

**Hygiene for V6 (not defects).** Each item below brings ERC errors to zero, so a new error stands out:
- PWR_FLAGs on the barrel net (or `/+9V_FLAG`), `/DSY_VIN`, `Net-(U4-VDD)` and GND;
- no-connect flags on P2 and J8;
- delete the stray SWA/SWB labels;
- the stock `USB_C_Receptacle_USB2.0_16P` symbol for P2;
- a MountingHole symbol for `REF**`;
- delete the 2 leftover vias.

## Closed early: TPA6110A2 SHUTDOWN polarity (Pass 2 handoff)

The datasheet was fetched for C4, so this Pass 2 handoff is closed here. SLOS314B p2 says SHUTDOWN "puts the device in a low quiescent current mode when held high". U3.3 is on GND, so the amp is always on, as intended.

## Handoffs

- **Pass 4:** P2's value/BOM part `USB_C31-S-RA-CS2-SMT-BK-T/R` vs its GCT USB4105 16-pin footprint; R5-019's LED BOM line (unchanged).
- **Pass 5:** the TPA6110A2 start-up rule C(B)·230 kΩ ≥ Ci·Ri (SLOS314B eq. 6), with C4 grounded; F-031 bulk cap; encoder clicks need internal pull-ups; still MAX9814 (GAIN pin, supply current) and the NHD straps.
- **Pass 6:** `REF**` M2 hole mechanics (R5-008b), unchanged.

## Questions

No new questions. Q-R5-6 and Q-R5-7 were answered on 2026-12-07 and recorded against R5-022 and R5-021. Still open from Q-R5-7: what the One Spot actually reads at the plug, unloaded and with the board running.
