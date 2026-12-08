# Pass 1 — Fab Constraints Report (Rev5)
**Date:** 2026-12-07 · **Checked:** Rev5 pcb = V5 Gerbers/drills (one truth, R5-001); built-board column from the V4.1 Gerbers/drills (SOURCE_OF_TRUTH §8.1) · **Thresholds:** JLCPCB capabilities page, fetched 2026-12-07 (2-layer, 1 oz, the same fetch as Pass 0, so no re-fetch was needed). The job file gives 2 layers, 1.6 mm FR4, 35 µm copper (1 oz). Mask colour isn't in the files; green is assumed, and black or white changes one row (17).

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md` (R5-xxx).

## Method: three independent measurements

| # | Method | What it reads | Script |
|---|---|---|---|
| A | KiCad DRC with JLCPCB limits, on a scratch copy (rule 4). Two runs: hard limits, and a **margin probe** at the recommended value or limit + 0.001 mm, which lists everything at zero margin | Rev5 `.kicad_pcb` | `pass1/run_jlc_drc.sh`, `pass1/jlcpcb_2layer_1oz.kicad_dru`, `pass1/jlcpcb_margin_probe.kicad_dru` |
| B | Whole-board extraction with pcbnew + shapely: every track, via, pad, pour, hole, mask opening | Rev5 `.kicad_pcb` | `pass1/pass1_extract.py` |
| C | Re-measurement from the fab files only (Gerber X2 net/pad attributes + Excellon), sharing no code with B. Run on V5 **and on the built V4.1 set** | `rev5/ManifoldGerbs_V5/`, `rev5/prior_V4.1/ManifoldGerbs_V4.1/` | `pass1/pass1_gerber_verify.py` |

`pass1/pass1_crosscheck.py` compares B, C-V5 and C-V4.1 item by item (`pass1/results/crosscheck.md`). There were **38 rows and 0 disagreements** between B and C-V5 (tolerance 0.002 mm). `pass1/run_pass1.sh` rebuilds everything in `pass1/results/` in about 30 s.

Precision: pcbnew polygons are within 0.001 mm (inside the true shape). Gerber circles use 128 segments. Drill-file coordinates are rounded to 0.001 mm, so hole-based distances carry ±0.001 mm (for example, the via ring is 0.1494 from the drill file and 0.1500 from pcbnew).

## Limits table

| # | Parameter | Rev5 measured (pcb = V5) | JLCPCB limit (page wording) | Margin | Class | Built V4.1 |
|---|---|---|---|---|---|---|
| 1 | Track width | **0.10 mm**: 68 segments, 74.87 mm on 13 nets (all short necks at fine-pitch parts). All other tracks ≥ 0.20 | Min track/space 1 oz 0.10/0.10; width tolerance ±20% | **0.000** | **ZERO-MARGIN** (R5-002) | Same 68 segments, same nets, 74.87 mm |
| 2 | Copper spacing, different nets (all kinds except SMD pad pairs) | 0.200 min (Trey's netclass clearance) | Track spacing 0.10; pad to track 0.10 | 0.100 | OK | Same |
| 3 | SMD pad to pad, different nets | **0.150**: U3 ×5 pairs, U4 ×12 pairs; next 0.20 | "SMD pad to pad clearance (different nets) 0.15mm" | **0.000** | **ZERO-MARGIN** (R5-015, rev-1 F-009) | Same 17 pairs |
| 4 | Via hole / pad | 0.30 / 0.60 mm, all 249 vias; ring 0.15 | 0.15 / 0.25; pad ≥ hole + 0.10 (0.15 preferred) | 0.15 / 0.35 | OK | 253 vias, same size |
| 5 | PTH annular ring | **0.175** MK1.1, MK1.2 (0.65 hole, 1.0 pad). **0.175** U6.9 thermal holes ×2 (0.25 hole, 0.6 pad on F.Cu; on B.Cu they sit in the exposed pad). Next: P2.S1 slots 0.20, ENCL1/ENCR1 MP 0.20, ENC S1/S2 0.25; the rest ≥ 0.25 | "2-layer 1 oz: Recommended 0.25 mm or above; absolute minimum 0.18 mm" | **−0.005** | MK1: **VIOLATION (marginal)** (R5-016, F-016). U6: **JUDGMENT** (R5-005) | Same values, same pads |
| 6 | PTH drill range | 0.25–1.85 mm round; slots below | 0.15–6.3 mm. "To avoid soldermask or tin stuck in the hole, recommended PTH size ≥ 0.5mm" | ample | OK (U6 0.25 mm: see R5-005) | Same |
| 7 | **Plated slot width** | **0.40 mm × 12**: J3, J4, J5, J6 tip/ring/sleeve slots, 0.4 × 1.4 mm | "Min. Plated Slots Width 2-layer: 0.5mm" (multilayer 0.35) | **−0.10** | **VIOLATION** (R5-013) | **15** (J3–J7) |
| 8 | **Plated slot length ≥ 2 × width** | **L/W 1.87 × 12**: J3–J6 TN/RN 0.8 × 1.5 mm (×8), ENCL1/ENCR1 MP 1.5 × 2.8 mm (×4). P2.S1 0.6 × 1.4/1.7 (2.33/2.83) OK | "The length of the slot should be at least 2 times of the width" | ratio −0.13 | **VIOLATION (marginal)** (R5-014) | 14 (adds J7 TN/RN) |
| 9 | NPTH size | Round 0.65 (P2 ×2), 1.2 (J3–J6 pegs ×20), 2.0 (J1), 2.2 (M2 hole `REF**`); J1 slot 1.5 × 2.0 | NPTH ≥ 0.50; non-plated slot ≥ 1.0 | 0.15; slot 0.5 | OK | No 2.2 mm hole (new in V5); 25 pegs (J7) |
| 10 | NPTH to copper | **0.1946**: P2's two 0.65 mm pegs to its merged GND pads A1/B12 and A12/B1 (B.Cu); /+5V_USB pads 0.259; GND pour 0.2505 at every NPTH | "NPTH to Track 0.2mm" (applied to any copper, as rev-1 did) | **−0.005** | **VIOLATION (marginal)** (R5-017, F-008) | Same 0.1944 |
| 11 | Via hole to track | 0.350 | "Via hole to Track 0.2mm" | 0.150 | OK | Same |
| 12 | PTH hole to track | 0.649 | "PTH to Track 0.28mm, 0.35mm is recommended" | 0.369 | OK | Same |
| 13 | Hole to hole | via–via 0.50; PTH–PTH 0.75 (U6 thermal pair); PTH–via 1.10; NPTH–PTH 0.805 | Via 0.2; pad 0.45 | ≥ 0.30 | OK | Same |
| 14 | Copper to routed edge | 0.41 (SW1 anchor pads), 0.451 (three /+3V3_D F.Cu tracks), pour 0.50, vias 1.87 | "Copper clearance from routed board edges: ≥ 0.2 mm" | 0.21 | OK vs JLCPCB; **JUDGMENT** vs Trey's own 0.5 mm rule (R5-006) | Same (SW1 was already 0.41 on V4.1) |
| 15 | Copper to routed slot (J1 NPTH slot and hole) | 0.2505 (GND pour) | "Copper clearance from routed slots: ≥ 0.2 mm" | 0.05 | OK | Same |
| 16 | Mask expansion | 0 on all 525 pad openings matched to copper (1:1) | "Soldermask Expansion 1:1" (LDI since June 2025) | — | OK | Same |
| 17 | Mask bridge between openings | 0.150 min (U3/U4 pads); no separate openings closer. 4 overlapping openings are P2 same-net merges | 1 oz green 0.10 (black/white 0.13) | 0.05 (0.02 if black/white) | OK | Same |
| 18 | Mask opening to other-net track | 0.200 (P2.A5) | "Keep at least 0.09 mm clearance between soldermask openings and neighboring traces" | 0.11 | OK | Same |
| 19 | Board | 165.10 × 101.60 mm, 1.6 mm, 2 layers, 1 oz | Standard options | — | OK | Same outline |

The DRC also reports items that are not fab limits; they belong to later passes:
- **2 dangling vias**, /LED_2_R at (167.750, 145.900) and /LED_2_B at (168.534, 145.743), connected on B.Cu only. The Gerber check (C) reproduces them on V5 and on V4.1, so they are on the built boards (Pass 3, F-023).
- **10 starved thermals** (Pass 2, R5-004).
- **1 GND island** (Pass 3, R5-003).

## Notes

**R5-002, the 0.10 mm necks.** Every 0.10 mm segment is a short escape at a fine-pitch part, not long routing as in rev-1 (3.85 m):
- U4 MAX9814 (DFN-14, 0.4 mm pitch) fanout: 8 nets, 45.5 mm.
- GND stubs at U4 and U6 (WSON-8, 2 × 2 mm): 14.4 mm.
- /USART1_TX squeezing past LED2's pads: 5.9 mm.
- /+3V3_A feeding U4.10: 4.8 mm.
- /USB_IN_N at P2 (3.1 mm) and /USB_IN_MCU_N at U2 USBLC6 (1.1 mm).

At ±20%, a neck can come out at 0.08 mm. Widen where the neighbours allow (JUDGMENT): the 4.55 mm /USART1_TX run and the 3.32 mm /+3V3_A run are the longest. Pass 2 owns whether /+3V3_A can carry its current; Pass 5 owns the USB pair.

**R5-013 / R5-014, the slots.** These were on every board built so far: rev-1 LedFix had 15 × 0.4 mm, 4 × 0.6 mm, 10 × 0.8 mm and 4 × 1.5 mm route-mode slots, and V4.1 has the same counts. So the fab has accepted and drilled them before. Per §8.1, that shows the geometry was fabricated. It doesn't show the 0.4 mm slots came out at size or plated well, and nobody has stated that the boards work. The jack footprint is Trey's private `Jack_3.5mm_CUI_RetroactiveCustom`, and the jacks aren't in the BOM (hand-fitted). Whether a 0.5 mm slot still holds the jack tabs needs the jack's datasheet (Pass 6). Q-R5-4 asks whether JLCPCB flagged or changed anything on the V4.1 order.

**Rev-1 record correction (rev-1 ledger not edited, §8.3).** Rev-1 `PASS1_FAB_CONSTRAINTS.md` says the 0.4, 0.6, 0.8 and 1.5 mm drill tools were "unused … at 0 hits". They are the slot tools: the slots are route-mode (`G00`/`M15`/`G01`) entries, which `gerber_analyze.parse_drill` collects apart from holes. Rev-1 therefore missed R5-013 and R5-014, and both were also on the rev-1 boards.

**R5-005, U6 thermal holes.** The drill file marks them `ComponentDrill`, so the fab's CAM sees 0.25 mm component holes:
- Against the via rules they pass: hole ≥ 0.15; pad 0.6 ≥ hole + 0.15.
- Against the PTH ring minimum they are 0.005 mm short.
- They are below JLCPCB's ≥ 0.5 mm recommendation "to avoid soldermask or tin stuck in the hole", which bears on solder wicking out of U6's exposed pad during reflow (Pass 6).
- Trey's own 0.30 mm minimum hole is what flags them in his DRC.
- The same holes are on V4.1.

**Detection limits found this pass.**
- KiCad DRC has no constraint for slot length, and the base rules have none for slot width. `jlc_plated_slot` (width) was added; it fires on exactly the 12 jack slots and nothing else. Length/width comes from B and C only.
- The `hole_clearance` rules did not report P2's 0.1946 mm NPTH-to-pad gap, so hole-to-copper results rest on B and C, which agree.
- DRC reports one of the two U6.9 thermal holes; B and C measure both at 0.175.

**Handoff to Pass 6: the M2 hole.** The new M2 mounting hole (`REF**`, 2.2 mm NPTH, R5-008) has the GND pour 0.25 mm from its edge ~~on both layers~~ on B only *(corrected in Pass 6: on F the nearest copper is 2.25 mm from the hole edge, R5-038)*. That meets JLCPCB's limits, but a screw head or standoff will bear on solder mask over GND copper. Pass 6 decides whether that is intended (chassis ground) or wants a keepout.

**F-005 (board rules 0.0).** Still present (R5-018): Rev5's `.kicad_pro` keeps `min_track_width` and `min_clearance` at 0.0, so Trey's DRC can't see fab limits. Fix: use `pass1/jlcpcb_2layer_1oz.kicad_dru` plus the board minimums set in `run_jlc_drc.sh`. On Rev5 that rule set reports exactly these, besides the known silk and library noise:
- MK1 ×2 and U6.9 annular ring;
- the 12 jack slots;
- the DRC-only items above.

It reports no clearance or width errors. The ZERO-MARGIN items show only in the margin probe, by design.

## Carry-forward results (rev-1 → Rev5)

| Rev-1 | Rev5 after Pass 1 | Evidence |
|---|---|---|
| F-004 / F-012 0.10 mm traces | Reduced to 74.87 mm of necks → R5-002 (ZERO-MARGIN) | B + C, identical |
| F-005 rules 0.0 | Still present → R5-018 | `.kicad_pro` rules section |
| F-008 P2 NPTH to GND pads | Still present, same geometry → R5-017 | B + C: 0.1946 / 0.1944 |
| F-009 U3/U4 0.15 mm | Still present; re-measured against JLCPCB's SMD pad-to-pad rule (not on the page rev-1 used): 0 margin → R5-015 | B + C + probe DRC |
| F-010 SW1 at outline | Not present at 0.0: now 0.41 mm (≥ JLCPCB 0.2), the same on V4.1 → R5-006 | B + C |
| F-016 MK1 ring 0.175 | Still present → R5-016 | B + C + DRC |
