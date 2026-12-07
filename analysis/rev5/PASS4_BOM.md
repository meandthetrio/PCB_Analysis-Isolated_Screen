# Pass 4 — BOM Cross-check Report (Rev5)
**Date:** 2026-12-07 · **Checked:** Trey's JLCPCB BOM (`rev5/Manifold_BOM_Rev5.xls`) and position file (`rev5/WavetableController-bottom-posV5.csv`) against the Rev5 schematic, the Rev5 pcb = V5 Gerbers (one truth, R5-001), and the built V4.1 Gerbers and position file · **Thresholds:** the LCSC/JLCPCB catalogue entry of each BOM part number (read 2026-12-07, `pass4/catalogue/`), and the makers' drawings archived in `rev5/datasheets/`. Page numbers are PDF pages of the archived copies.

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md`. This pass settles R5-009, adds R5-024 to R5-027, and closes the carry-forwards F-002/F-034, F-003, F-013/F-025 and F-026.

## Headline: the four files agree; the LEDs are still the only gap

- **Every BOM line is right for its designators.** The BOM's 38 lines (93 designators) all name real parts on the board. No reference is duplicated anywhere. All 26 resistor, capacitor and inductor values match the schematic, both by the BOM's own text and by what the catalogue says each part number is. All 38 part numbers exist in the catalogue.
- **Every bottom SMD part will be placed.** 93 parts are in the BOM, the position file and the bottom paste layer, with no exceptions. The position file is exactly KiCad's export. Its rows agree with the Gerber copper on side and rotation.
- **R5-009 stands (VIOLATION).** LED1/LED2 have top paste (12 apertures) but no BOM line and no top position file. An order from these files returns boards without LEDs, as in rev-1. Whether that is intended is still Q-R5-3.
- **New, all JUDGMENT:**
  - R5-024: P2's schematic value names a third connector.
  - R5-025: U1's land pattern is far from onsemi's.
  - R5-026: L1's land pattern is smaller than Murata's.
  - R5-027: P2's position row is 1.14 mm off its pad centre.

  None stops a build. All four parts have the same copper on the built V4.1 boards, so V4.1's assembly history (new Q-R5-8) will show whether any of them matters in practice.

## Method: two independent routes

| # | Method | Reads | Script |
|---|---|---|---|
| A | **BOM text ↔ schematic ↔ pcbnew ↔ position file**, joined by reference. Values are parsed from the BOM comment; packages from the BOM Footprint column vs the footprint name; pcbnew gives each footprint's side and SMD/THT attribute. Trey's position file is compared row by row with a fresh `kicad-cli pcb export pos` | BOM `.xls`, schematic netlist, `.kicad_pcb`, both position files | `pass4/pass4_join.py` |
| B1 | **Catalogue and makers' drawings.** Each BOM part number is looked up in the catalogue: manufacturer, part number, value, package, ratings. Values are compared with the schematic. Packages are compared with the copper itself: pad count, pitch, exposed pad and chip span measured in pcbnew, not the footprint's name. Capacitor ratings are compared with the highest voltage their nets can carry. Four land patterns (P2, J1, U1, L1) are checked against the BOM part's own drawing | `pass4/catalogue/lcsc_parts.json`, `rev5/datasheets/`, schematic netlist, `.kicad_pcb` | `pass4/pass4_parts.py` |
| B2 | **Position rows vs Gerber copper**, with no pcbnew. For each row: the side, from where the part's SMD pads are; the offset from the centre of its pads; and the pin-1 direction. Run on V5 and on the built V4.1, and across V4.1 → V5 | V5 and V4.1 Gerbers, both position files | `pass4/pass4_placement.py` |

`pass4/pass4_crosscheck.py` compares A with B1/B2 (`pass4/results/crosscheck.md`): **15 rows, 0 disagreements**. `pass4/run_pass4.sh` rebuilds `pass4/results/` in about 3 s, and two runs give identical output.

**Catalogue data.** LCSC's product pages were read on 2026-12-07 (C22369937 from JLCPCB's page, see below). Each page's title line was read verbatim: LCSC number, manufacturer and part number. The package and attribute values come from the fetch tool's summary of the rest of each page, because the pages are longer than its verbatim window.

As a spot check, C1590 matches LCSC's own JSON record, fetched once directly (`lcsc_api_C1590.json`). That API then refused further requests (HTTP 403), so it was not used again.

No finding here rests on a catalogue summary alone. The four land-pattern findings and the J1/P2 fit use the archived makers' drawings.

## Results: the join

| Check | Result |
|---|---|
| BOM | 38 lines, 93 designators, 93 unique; no designator or LCSC number on two lines. 16 comments carry mojibake (℃ → `‚ÑÉ`, Ω → `Œ©`), decoded here. Two lines use `_` for ℃: the 10 kΩ line and J1's |
| Schematic ↔ pcb | 111 symbols, 112 footprints (+ `REF**`, the M2 hole, R5-008b); no duplicate references; values and footprints identical on all 111 |
| BOM designators not on the board (F-003) | **none**. All 93 are in the schematic, on the pcb and in the V5 copper |
| Duplicate references (F-013/F-025) | **none** in schematic, pcb, BOM or position file; R21 is one 390 Ω part everywhere (BOM line 28) |
| Bottom SMD | 93 footprints = 93 BOM designators = 93 position rows = 93 parts under bottom paste |
| SMD with no BOM line | **LED1, LED2**: the only top-side SMD parts; F_Paste has their 12 apertures, nothing else. No top position file → R5-009 |
| Through-hole (F-026) | **16**, none in the SMT BOM: A1, C23, C24, ENCL1, ENCR1, J3, J4, J5, J6, J8, MK1, SW1, TAC_SHIFT_L1, TAC_SHIFT_R1, TAC_SWITCH_1, TAC_SWITCH_2. Six of them have position rows (A1, C23, C24, SW1, TAC_SHIFT_L1/R1); JLCPCB matches rows to BOM lines, so a row with no BOM line places nothing. No hand-assembly list exists in the Rev5 files |
| Position file ↔ KiCad export | 99 rows, 0 differences (coordinates, rotation, side); only the column names differ |

## Results: each BOM line against its catalogue entry

**Values.** R, C and L values match the schematic on all 26 lines. Two routes give this: the BOM text (A) and the catalogue's value field (B1). Parts named by part number:
- Six are the same part: U1 H11L1 → onsemi H11L1SR2M; U2 USBLC6-2P6 → YTL USBLC6-2P6 (a second source of ST's part); U3 TPA6110A2DGN → TI TPA6110A2DGNR; U4 MAX9814 → Maxim MAX9814ETD+T; U6 TPS62172DSG → TI TPS62172DSGR; Q1–Q6 MMBT3904 → JSCJ MMBT3904.
- L1's schematic value carries the exact Murata part number of its BOM line, DFE201610P-2R2M=P2.
- Four use generic symbols that the BOM part fits: D1 (onsemi NSR1020MW2T3G), D2–D5 (1N5817W), J1 (SOFNG DC-050-T20) and P1 (Hirose DM3AT-SF-PEJM5).
- **P2 is the exception** (R5-024).

**Packages, from the copper.** 34 lines fit by measurement. Chip parts' pads span the body. IC pad count, pitch and exposed pad match the catalogue package; SOT-666 pads are at 0.54 mm, KiCad's stock pattern for a 0.5 mm pitch. U1 does not fit by pitch (R5-025). The three connectors whose catalogue package is only "SMD" are checked against drawings below.

**The 10 kΩ line, C22369937** (R22, R23, R31, R32, R34, R41). LCSC's product page answers "Page Not Found", and an LCSC search finds nothing. JLCPCB's part page lists it as HKR RCA0310KJLF: 0603, 10 kΩ ±5 %, 100 mW, 75 V. Its description is word for word the BOM comment. JLCPCB, not LCSC, assembles the board, so the number is valid. It is not a finding.

**Capacitor voltage ratings.** The BOM text and the catalogue agree on all 9 capacitor lines. The lowest rating over net bound is **2.08×**: 25 V parts on the input nets. Those nets are bounded at 12 V, the J1 jack's own rating; the adapter in use is 9 V (Q-R5-7). The 10 V parts C9, C12 and C13 sit on 3.3 V-domain nets (U4 is fed from /+3V3_A through FB2): 2.78×. All rows are in `pass4/results/parts/cap_voltage.csv`.

| Line | LCSC | Designators | Catalogue part | Value | Package (copper) |
|---|---|---|---|---|---|
| 1 | C385198 | D1 | onsemi NSR1020MW2T3G | Schottky, fits generic symbol | SOD-323 fits |
| 2 | C169541 | D2–D5 | Jingdao 1N5817W | Schottky, fits generic symbol | SOD-123FL fits |
| 3 | C21189 | R2, R3 | UNI-ROYAL 0603WAF0000T5E | 0 Ω = 0R | 0603 fits |
| 4 | C1226 | R5 | UNI-ROYAL 0603WAJ0221T5E | 220 Ω = 220R | 0603 fits |
| 5 | C20082 | U1 | onsemi H11L1SR2M | same part | **pitch 2.30 vs 2.54 (R5-025)** |
| 6 | C22966 | R6 | UNI-ROYAL 0603WAF2700T5E | 270 Ω | 0603 fits |
| 7 | C1590 | C1, C4, C5, C8, C11, C14, C16, C27 | Samsung CL10B104KA8NNNC | 100 nF 25 V | 0603 fits |
| 8 | C114218 | P1 | Hirose DM3AT-SF-PEJM5 | fits generic symbol | KiCad stock footprint for this part |
| 9 | C25600 | R7–R11 | UNI-ROYAL 0603WAJ0473T5E | 47 kΩ | 0603 fits |
| 10 | C130212 | U3 | TI TPA6110A2DGNR | same part | MSOP-8-EP fits |
| 11 | C23344 | R12–R15 | UNI-ROYAL 0603WAJ0223T5E | 22 kΩ | 0603 fits |
| 12 | C1623 | C2, C3, C10 | Samsung CL10B474KA8NNNC | 470 nF 25 V | 0603 fits |
| 13 | C3339 | C15, C17, C18, C29 | Honor RVT1V101M0607 | 100 µF 35 V | 6.3 × 7.7 can fits |
| 14 | C53059594 | U2 | YTL USBLC6-2P6 | same part | SOT-666 fits |
| 15 | C393939 | P2 | Shouhan TYPE-C16PIN | **schematic names another part (R5-024)** | matches the Shouhan drawing |
| 16 | C23186 | R16, R17 | UNI-ROYAL 0603WAF5101T5E | 5.1 kΩ | 0603 fits |
| 17 | C41714 | U4 | Maxim MAX9814ETD+T | same part | TDFN-14-EP fits |
| 18 | C14709 | FB2–FB6 | Murata BLM18PG121SN1D | 120 Ω @ 100 MHz (no schematic value) | 0603 fits (diode-style footprint `D_0603`) |
| 19 | C1607 | C9, C13 | Samsung CL10A225KP8NNNC | 2.2 µF 10 V | 0603 fits |
| 20 | C14675 | R18, R33 | Yageo RC0603FR-07100KL | 100 kΩ | 0603 fits |
| 21 | C22807 | R19 | UNI-ROYAL 0603WAF1503T5E | 150 kΩ | 0603 fits |
| 22 | C4190 | R20 | UNI-ROYAL 0603WAF2201T5E | 2.2 kΩ | 0603 fits |
| 23 | C1705 | C12 | Samsung CL10A475KP8NNNC | 4.7 µF 10 V | 0603 fits |
| 24 | C114916 | J1 | SOFNG DC-050-T20 | fits generic symbol | matches the SOFNG drawing |
| 25 | C22369937 | R22, R23, R31, R32, R34, R41 | HKR RCA0310KJLF (JLCPCB page) | 10 kΩ | 0603 fits |
| 26 | C22859 | R1 | UNI-ROYAL 0603WAF100JT5E | 10 Ω | 0603 fits |
| 27 | C2907549 | R4 | Fojan FRC1210J330 | 33 Ω 500 mW | 1210 fits |
| 28 | C23151 | R21, R25, R26, R28 | UNI-ROYAL 0603WAF3900T5E | 390 Ω | 0603 fits |
| 29 | C2960677 | R29, R30 | Fojan FRC2512J3R3 | 3.3 Ω 1 W | 2512 fits |
| 30 | C59873 | U6 | TI TPS62172DSGR | same part | WSON-8-EP fits |
| 31 | C237554 | L1 | Murata DFE201610P-2R2M=P2 | 2.2 µH, same part number | 0806 fits; **smaller than Murata's pattern (R5-026)** |
| 32 | C15850 | C25, C28 | Samsung CL21A106KAYNNNE | 10 µF 25 V | 0805 fits |
| 33 | C45783 | C26 | Samsung CL21A226MAQNNNE | 22 µF 25 V | 0805 fits |
| 34 | C14676 | R35–R40 | Yageo RC0603JR-071KL | 1 kΩ | 0603 fits |
| 35 | C20526 | Q1–Q6 | JSCJ MMBT3904 | same part | SOT-23 fits |
| 36 | C23193 | R24, R27 | UNI-ROYAL 0603WAF5100T5E | 510 Ω | 0603 fits |
| 37 | C57112 | C19–C22 | FH 0603B103K500NT | 10 nF 50 V | 0603 fits |
| 38 | C881921 | C6, C7 | Lelon OVZ221M1CTR-0608 | 220 µF 16 V polymer | 6.3 × 7.7 can fits |

## Land patterns vs the BOM part's own drawing

**P2: the land pattern is the Shouhan part's (R5-024).** The board uses KiCad's stock GCT USB4105 footprint, pad for pad. Every dimension of the Shouhan TYPE-C16PIN "Recommended PCB layout (top view)" (`ShouHan_TYPE-C16PIN_LCSC-C393939.pdf` p1) matches it:
- slot columns 8.64 mm apart;
- front slots 0.60 × 1.40 mm in 1.80 mm copper, rear slots 0.60 × 1.70 in 2.10, 4.18 mm apart;
- Ø0.65 locating holes 5.78 apart, 3.68 from the front slots;
- signal pads at ±0.25/0.75/1.25/1.75 (0.30 wide) and ±2.40/3.20 (0.60 wide), from 4.18 to 5.33 mm (drawing 4.17–5.32, tolerance ±0.05);
- the same pin order.

Shouhan rates it 3.0 A, 20 V. **The fit is fine. Only the names disagree.** The schematic value `USB_C31-S-RA-CS2-SMT-BK-T/R` names neither this part nor the GCT part.

**J1: the custom footprint fits the SOFNG DC-050-T20.** Compared with the "P.C.B LAYOUT" in `SOFNG_DC-050-T20_LCSC-C114916.pdf` (one page), with the front edge at the F.Fab end that fits:

| Dimension | SOFNG drawing (mm) | Footprint (mm) |
|---|---|---|
| Pad columns, distance from the front edge | 5.0, 11.2 | 5.05, 11.05 |
| Locating holes, distance from the front edge | 5.0, 9.5 | 5.15, 9.55 |
| Pad rows apart | 10.8 | 11.0 |
| Body | 14.8 × 8.9 | 14.80 × 9.00 |
| Pads | 2.0 × 2.4 | 3.0 × 2.0 (1 mm longer along the axis, 0.4 mm narrower across) |

The jack's pegs (Ø1.1 at the front, Ø1.5 at the rear; the drawing's holes for them are Ø1.6 and Ø2.0) go into a 2.0 × 1.5 mm slot and a Ø2.0 mm hole here, so each has 0.4–0.5 mm of clearance. The footprint's name says `_CLIFF`, an earlier jack.

The drawing does not number the terminals. Its circuit shows 1 = centre pin, 2 = sleeve spring, 3 = switch. The board puts pin 1 on both pads of one row, pin 2 (to SW1) and pin 3 (no net) on the other. If the physical sleeve and switch terminals were the other way round, the board would get no power with a plug in. Trey runs V4.1 from a 9 V adapter through this jack (Q-R5-7), and J1's copper is the same on V4.1. So the mapping works on V4.1, if V4.1 has this same jack (Q-R5-8).

**U1: the H11L1SR2M's leads land, but the pattern is far from onsemi's (R5-025).** The H11L1SR2M is the DIP-6 with a surface-mount lead bend (`onsemi_H11L1M_LCSC-C20082.pdf` p8). LCSC calls its package "SOP-6-2.54mm". Trey's custom footprint `SOP-6_3.8x4.1mm_P2.54mm(RetroactiveCustom)` compares with onsemi's land pattern (p10) as follows:

| | onsemi (p10) | Footprint |
|---|---|---|
| Pitch | 2.54 | 2.29–2.31 |
| Pads (across × along the row) | 1.52 × 1.78 | 3.00 × 2.00 |
| Row centres | 9.01 | 7.19 |
| Copper gap between neighbours | 0.76 | **0.29** |
| Paste and mask | — | full pad, so 0.29 mm apart too |
| Body outline (F.Fab) | 6.10–6.60 × 8.13–8.89 | 3.87 × 6.30 |

Against the package dimensions:
- The lead tips are 4.22–4.95 mm from the centre (span 8.43–9.90) and the pads reach 2.09–5.09 mm.
- Each 0.41–0.50 mm lead at 2.54 pitch lies inside its 2.00 mm pad, even with the pads at 2.30.

So the part solders. The risks:
- **Solder bridges between neighbouring pins.** Each pad gets 6.0 mm² of paste against onsemi's 2.7 mm², and the pads are only 0.29 mm apart.
- **A body outline half the real size.** Pass 6's courtyard check must use the real 6.6 × 8.9 mm body.

KiCad's stock `Package_DIP:SMDIP-6_W9.53mm` is close to onsemi's pattern: 2.54 mm pitch, 2.00 × 1.78 mm pads, rows 9.53 mm apart, 0.76 mm gaps. It is the simplest fix for V6.

The copper is the same on V4.1.

**L1: KiCad's stock pattern, smaller than Murata's (R5-026).** Murata's recommended pattern for the DFE201610P (`Murata_DFE201610P-2R2M_LCSC-C237554.pdf` p5) is two pads 1.8 mm tall, 0.8 mm apart and 2.4 mm overall. KiCad's `L_Murata_DFE201610P`, used here pad for pad, has 1.6 mm pads, 0.9 mm apart and 2.0 mm overall: the pads stop at the body ends. It solders; there is less fillet and a little less margin for placement error. The copper is the same on V4.1.

**P1** is KiCad's stock footprint for the BOM's exact Hirose part number, pad for pad. Hirose's drawing was not fetched.

## Results: the position file against the copper (B2)

| Check | V5 | V4.1 (built) |
|---|---|---|
| Rows with no copper for their reference | 0 of 99 | 0 of 99 |
| Row side ≠ side of the part's SMD pads | 0 | 0 |
| Row more than 0.25 mm from the part's pad centre | **P2 1.14 mm** (R5-027); through-hole only otherwise: A1 25.3, SW1 8.9, C23 3.8, TAC_SHIFT_L1/R1 2.6, C24 1.3 | the same, plus Headphones1 2.8 |
| Rotation vs pin 1, by pad pattern | 24 patterns, 7 with more than one rotation in use (80 parts). Bottom side: pin-1 angle = constant + rotation, which **0 rows break**. The mirrored relation breaks 26, so the test tells the two apart | — |
| V4.1 → V5 rows | 94 the same; changed: R22, R23 (+12.75 mm in the file's Y), TAC_SHIFT_L1/R1 (∓6.25 mm X); C29 new, Headphones1 gone (as R5-012). Each changed row moved exactly as its copper moved, with no rotation change | |
| Parts whose copper pattern changed since V4.1 | TAC_SHIFT_R1 only. **U1, J1, P2, L1 and the LEDs are unchanged** | |

A placement machine puts the part's centre at the row's coordinates; KiCad exports the footprint origin. For every SMD part here the two coincide within 0.25 mm except P2. That makes P2 the one part whose placement the assembler would have to correct by hand in its placement review.

## Carry-forward checks

| Rev-1 | Rev5 (both methods) |
|---|---|
| F-002 / F-034 LEDs missing from BOM; paste expects them | **Still present → R5-009.** LED1/LED2 are the only parts with paste and no BOM line (A: pcbnew; B: paste apertures assigned to the copper under them, 6 + 6). Rev-1's CLS6B line would now be wrong anyway: the BOM line must name the Würth 150505M173300 (R5-019) |
| F-003 BOM S1/S2 with no board position | **Not present:** 0 BOM designators off the board (A: schematic and pcbnew; B: V5 copper) |
| F-013 / F-025 duplicate R21; assembly trap | **Not present:** no duplicate reference in any of the four files; R21 = 390 Ω in schematic, pcb and BOM |
| F-026 no hand-assembly list | **Still present (JUDGMENT, as rev-1).** 16 through-hole parts (A: pcbnew attribute; B: copper all plated through-hole), none in the BOM; 6 of them have position rows, which place nothing. A second BOM sheet listing them, with part numbers, would complete the build pack |

## Handoffs

- **Pass 5:**
  - MIDI input: the H11L1 is rated 3–15 V supply (catalogue; onsemi p5, "Operating Voltage Range"). U1 VCC is `/+3V3_D`.
  - SD card-detect: the catalogue summary lists the DM3AT-SF-PEJM5 with "Card Detection: No", while the footprint has DET pads. Settle it from Hirose's drawing, together with F-022.
- **Pass 6:**
  - U1's real body (6.6 × 8.9 mm) against its neighbours' courtyards (R5-025).
  - U1 and L1 land patterns: paste reduction for U1.
  - J1's opening against the board edge.
  - The LED land pattern (unchanged from Pass 2).

## Questions

- **Q-R5-8 (new):** How was V4.1 assembled? If JLCPCB built it from a BOM and position file like these:
  - Were U1 (H11L1SR2M), J1 (SOFNG DC-050-T20, C114916) and P2 (Shouhan, C393939) the parts fitted?
  - Did any part come back shifted or rotated (P2's 1.14 mm offset), bridged (U1), or need rework?
  - Did the DFM review mention any of them?

  An answer turns R5-024 to R5-027 from "fits on paper" into build history.
- **Q-R5-3** stays open: should JLCPCB fit LED1/LED2?
