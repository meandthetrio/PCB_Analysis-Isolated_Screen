# Pass 6 — Mechanical & Assembly Review (Rev5)
**Date:** 2026-12-08 · **Checked:** the Rev5 pcb (= V5 Gerbers, R5-001), the built V4.1 Gerbers, and for the outline also the rev-1 pcb and its fab set `Manifold_Gerb_LedFix` · **Thresholds:** the documents archived in `rev5/datasheets/`:
- JLCPCB capabilities page (fetched 2026-12-08)
- Same Sky (CUI) SJ1-352XN
- Alps SKHH catalogue
- Newhaven NHD-2.7-12864WDW3
- Würth 150505M173300
- onsemi H11L1M
- TI SLOS314B and SLVSAT8E
- SOFNG DC-050-T20
- Shouhan TYPE-C16PIN
- the KiCad 9.0.9 stock footprints used as references (`KiCad_9.0.9_stock_footprints.pretty/`)

Page numbers are PDF pages of the archived copies.

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md`.
- **Adds:** R5-033 to R5-038.
- **Updates:** R5-005, R5-006, R5-008, R5-009, R5-012, R5-013, R5-014, R5-022, R5-025, R5-026, R5-028 and R5-032.
- **Closes these carry-forwards:**
  - F-010: refuted; record correction.
  - F-032: changed.
  - F-033 / F-035: re-measured.
  - F-034: with F-002.

## Headline: the board fits and builds; nothing mechanical blocks V5, five things want a decision

- **The two methods agree on every value they can both measure.** That is 107 metrics plus the centres of all 111 parts (worst difference 0.0005 mm). Method A is pcbnew; method B is the Gerbers alone. The outline is identical on rev-1, V4.1 and V5: 165.10 × 101.60 mm, rounded corners, no concave vertex.
- **Rev-1 F-010 was wrong; this is a record correction.** There is no notch at SW1, on rev-1 or since. SW1's anchor pads are 0.41 mm from the edge on all three boards. The figure comes from three sources: pcbnew 0.4110; the Gerbers 0.4105, including rev-1's own fab set; and today's KiCad DRC of the rev-1 pcb, "actual 0.4105 mm". The 0.41 mm passes JLCPCB's 0.20 mm. It fails only Trey's own 0.5 mm board rule (R5-006).
- **The jack slots can be fixed without upsetting the jack.** The footprint is KiCad's stock SJ1-3525N, pad for pad; its 0.4 mm slots come from KiCad, not from CUI. CUI's terminals are 0.20 mm thick (T/R/S) and 0.40 mm (TN/RN) (p2).
  - **Fix for R5-013:** 0.5 × 1.5 mm T/R/S slots. These meet JLCPCB's two slot rules and leave 0.30 mm of play on the terminal.
  - **Fix for R5-014:** 0.8 × 1.7 mm TN/RN slots (longer only). *Revised after Q-R5-10 a: the fitted jack is unknown, so the fix only enlarges slots; it was 0.6 × 1.5, which narrows them.*
- **New, all JUDGMENT:**
  - **R5-033:** the LED land pattern is KiCad's 5050-6, not Würth's. Its rows are 1.7 mm apart instead of 1.5 mm, so 89 % of each outer terminal lands on its pad.
  - **R5-034:** the display module hangs on its 20-pin header alone. The board has no holes at the module's four Ø2.5 mounting holes.
  - **R5-035:** the exposed-pad paste is below TI's stencil examples: U3 62 % vs 100 %, U6 68 % vs 87 %. U6's two thermal holes sit under the paste, open on the paste side.
  - **R5-036:** the bottom-side artwork reaches into the solder-mask openings. That is 400 mm² over the pads of 109 parts, because KiCad's "subtract soldermask from silkscreen" plot option is off. It accounts for 419 of the 441 silk warnings (F-033).
  - **R5-037:** the TAC_SHIFT switches moved 6.25 mm sideways from V4.1. A panel or button caps made for the built boards will not fit V5.
  - **R5-038:** an M2 screw head or standoff on the B side bears on solder mask over the GND pour. That is fine if chassis ground is intended.
- **Clean:**
  - 0 courtyard overlaps.
  - Every footprint has a courtyard.
  - Every paste aperture sits on a pad.
  - Every pad has its mask opening, except U6's tented F-side thermal copy, which is tented on purpose.
  - All silk text is ≥ 1.0 mm tall.
  - The display outline is fully on the board, with no top-side SMD part under it.
  - U1's real body clears its neighbours except R6, which it can just touch at maximum size (added to R5-025).

## Method: two independent routes, one set of rules

| # | Method | Reads | Script |
|---|---|---|---|
| A | **pcbnew.** Outline from the board polygon. Every pad's copper, paste and mask shape, each grown by its own margin. Holes (slots as drilled). Copper per net: pads, tracks, vias and zone fills. Silk: shapes, texts as strokes, visible fields. Courtyards. Plus the Pass 0 DRC silk/courtyard items, split by owner. A only: the stock-footprint comparison (pad for pad against the archived KiCad 9.0.9 files), the J5 room indicator, text heights, and the rev-1 pcb's outline and SW1 rows | `rev5/WavetableController.kicad_pcb`, `analysis/rev5/baseline/drc_baseline.json`, rev-1 top-level pcb | `pass6/pass6_pcb.py` |
| B | **Gerber X2 + Excellon only.** Outline: Edge_Cuts lines and arcs polygonized. Pads: every copper flash or region with a `%TO.P` attribute. A plated component hole joins the smallest F and B pads around it into one through-hole pad. NPTH holes are owned by the `%TO.C` of the mask opening around them. Paste, mask and silk come from their layers, with an arc-aware reader (`pass6/gerber_arcs.py`), because KiCad 9 writes arcs on silk. No pcbnew, no `.kicad_pcb`. Run on V5, on the built V4.1, and, for the outline rows only, on rev-1's `Manifold_Gerb_LedFix` | Gerber sets | `pass6/pass6_gerber.py` |

Both methods feed the same rules (`pass6/pass6_rules.py`). That file holds every threshold with its page reference.

Each rule places the maker's drawing on the board from the copper. Examples:
- the NHD module rectangle from header pins 1 and 20;
- the CUI body front from the sleeve slot;
- the Alps stem from the switch pins;
- onsemi's maximum body from U1's pad centroid;
- Würth's terminals from the LED pad centroid.

Then it measures. The cross-check (`pass6/pass6_crosscheck.py`) compares every value in the two `metrics.json` files:
- lengths agree within 0.002 mm;
- ratios within 0.002;
- areas within 1 %;
- everything else exactly.

It also lists, without counting them, the values that only one method has or that the two measure differently by design:
- **Silk stroke counts:** A counts drawn objects, B counts plotted strokes. The set of widths below 0.15 mm is compared instead.
- **"Board artwork" area:** KiCad 9 plots footprint reference and value text without `%TO.C`, so B can't tell it from board artwork. Total, inside, outside and over-mask areas are compared.

`pass6/run_pass6.sh` rebuilds everything into `pass6/results/` and also runs KiCad DRC on a scratch copy of the rev-1 pcb for F-010. Two runs gave byte-identical results.

**Accuracy.**
- The first A run used each text's bounding box (`TransformShapeToPolygon`), which roughly doubles text area. A now uses the strokes (`TransformTextToPolySet`), and the per-owner silk areas then agree with B.
- The first DRC split counted Edge.Cuts segments as artwork. Fixed: 24 of the 43 edge warnings involve the artwork, not 43.
- Arcs are chorded at 2°. SW1's edge distance is 0.4110 (A, 0.0005 mm chord error) vs 0.4105 (B, and KiCad's DRC).

## Results

### Outline, SW1, holes

| | V5 | V4.1 | rev-1 | Source |
|---|---|---|---|---|
| Outline | 165.10 × 101.60 mm, 16,704.3 mm², corner r 8.55, 0 concave vertices | same | same | A + B; rev-1: A (pcb) + B (LedFix) |
| SW1 anchor pads to edge | 0.4110 (A) / 0.4105 (B) | 0.4105 | 0.4110 / 0.4105; DRC "actual 0.4105 mm" | JLCPCB ≥ 0.20 (`JLCPCB_capabilities_2026-12-08.txt`, Outline) |
| NPTH (J1's 1.5 × 2.0 slot counted) | 25: 2 × Ø0.65 P2, 20 × Ø1.2 J3–J6, J1 Ø2.0 + slot, 1 × Ø2.2 `REF**` | 29: 25 × Ø1.2 (J7 too), no M2 | — | A + B |

SW1 sits at x 133.50/137.95 on V4.1 and V5 and at 124.55/129.00 on rev-1: it moved +8.95 mm between rev-1 and V4.1, with the same gap to the edge.

### M2 mounting hole (`REF**`, R5-008 b)

The footprint is KiCad's stock `MountingHole_2.2mm_M2`, pad for pad (A): plain Ø2.2 NPTH, no copper.
- **Position:** (175.75, 153.50); hole edge 8.10 mm from the board edge. The nearest other pad is R20.1, 7.53 mm from the centre; the nearest courtyard is R20's, at 7.28 mm. Nothing falls inside the stock courtyard (r 2.45).
- **Copper on B:** the GND pour comes to **0.250 mm** from the hole edge (1.35 mm from the centre). So it lies under every head in the stock footprints: ISO 7380 r 1.75, ISO 14580 / DIN 965 r 1.90, plain r 2.20, courtyard r 2.45.
- **Copper on F:** none within r 2.45. The nearest is an /ENCR_CLICK track 2.25 mm from the hole edge.

**Correction to Pass 1's handoff.** Pass 1 said the GND pour is 0.25 mm from the hole "on both layers". That is true on B only; A and B agree.

→ **R5-038:** a screw head or metal standoff on the B side sits on solder mask (≥ 10 µm, JLCPCB) over GND. If the chassis is meant to be grounded through the screw, that's a design choice, and the `_Pad` variant would make the bond reliable. If not, a B.Cu keepout of r ≥ 2.45 mm around the hole removes the question.

### Parts at the top edge

The board's top edge is y = 61.100. Each front was placed from the maker's drawing, measured from the part's own holes:

| Part | Front | V5 vs edge | V4.1 | Basis |
|---|---|---|---|---|
| J3, J4, J6 (J5) | CUI body front, 3.5 ahead of the sleeve slot | −0.65 (−0.70) | same | SJ1-352XN p2; the Ø6 bushing reaches **+2.65 (+2.60)** (3.30 ahead of the body) |
| J1 | SOFNG body front | **+0.40** | same | DC-050-T20 p1 (9.5 ahead of the Ø2.0 peg; the Ø1.6 peg gives the same) |
| P2 | Shouhan shell face | **+0.70** | same | TYPE-C16PIN p1 (2.60 ahead of the front tabs) |
| TAC_SHIFT_L1, _R1 | Alps stem front, 5.85 ± 0.25 ahead of the pins | **+0.28** | **+0.78 / +1.03** | SKHH catalogue p8, Drawing No.15. The footprint's holes match that drawing exactly (Ø1.0 pins 4.5 apart, Ø1.3 pegs 7.0 apart, rows 2.5 apart); the fitted part isn't named in any file (value `SW_Push`) |
| SW1 | silk actuator outline | +1.94 | same | no maker drawing: E-Switch's spec host does not resolve |

J1, P2 and the jacks are unchanged since V4.1, so the openings of an existing enclosure still fit them. J1's body is 0.40 mm past the edge, so its opening must be in the panel (Pass 4 handoff).

The TAC_SHIFT switches are the one change (R5-012):
- **L1** moved −6.25 mm in x and +0.50 mm in y.
- **R1** moved +6.25 mm in x and +0.75 mm in y.

That puts both stems at the same height and 12.5 mm further apart. → **R5-037.**

### Jacks J3–J6: slots vs the CUI terminals (R5-013, R5-014)

A: all four jacks are KiCad 9.0.9 `Jack_3.5mm_CUI_SJ1-3525N_Horizontal`, pad for pad. That covers 10 pads each, copper and holes, with 0.0000 mm² difference. The private name `Jack_3.5mm_CUI_RetroactiveCustom` is a renamed copy.

CUI's own recommended layout is five 0.8 × 1.5 mm slots plus five Ø1.2 holes (p2). The stock footprint narrows T, R and S to 0.4 × 1.4.

| Pads | Slot (A = B = V4.1) | CUI terminal (p2) | Play | JLCPCB width ≥ 0.5 | L/W ≥ 2 |
|---|---|---|---|---|---|
| S, T, R (12) | 0.40 × 1.40 | 1 sleeve, 2 tip, 3 ring: t = 0.20 | 0.20 | **no** (R5-013) | 3.50 |
| TN, RN (8) | 0.80 × 1.50 | 10 tip switch, 11 ring switch: t = 0.40 | 0.40 | yes | **1.88** (R5-014) |

So the narrow slots are a library choice, not a need of the part.

**Candidates that satisfy CUI's terminals and both JLCPCB rules:**
- **S/T/R: 0.5 × 1.5.** Play 0.30, and still 0.22 at JLCPCB's −0.08 slot tolerance; L/W 3.0.
- **TN/RN: 0.6 × 1.5.** Play 0.20; L/W 2.5. The alternative is 0.8 × 1.6 (L/W 2.0).
- *Revised after Q-R5-10 a (below): use **TN/RN 0.8 × 1.7** (L/W 2.1), not 0.6 × 1.5.*

CUI's own 0.8 × 1.5 is itself 1.88 (L/W).

The jacks are hand-fitted and not in the BOM, so this assumes the SJ1-3525N the footprint names (Q-R5-10 a).

~~The encoder tabs in R5-014 (1.5 × 2.8, ENCL1/ENCR1) need the Alps encoder's drawing, which is not archived. Pass 6 doesn't cover them.~~ *Covered after the pass: see "Encoder tabs" at the end.*

### J8 display module (Newhaven p3) → R5-034

The module rectangle is 82 × 47.5 mm, built from header pins 1 and 20 (48.260 mm apart, as NHD's 19 × 2.54). The pin row is 2.5 mm from the module edge, and the module hangs to the side with more board.

The module covers x 131.13–213.13, y 78.80–126.30:
- **On the board:** 100 % of it, 17.7 mm from the nearest board edge.
- **Under it:**
  - no top-side SMD pad, and no F courtyard;
  - the nearest courtyards are TAC_SWITCH_1/2 at 3.95 mm and MK1 at 7.45 mm;
  - the leads of three bottom-side through-hole parts come up under the module: C23, C24, and SW1's pin 3 at y 80.54. They must be cut below the header's standoff height.
- **The module's 4 × Ø2.5 mounting holes** (77 × 43, at (133.63, 81.05), (210.63, 81.05), (133.63, 124.05), (210.63, 124.05)) have **no board hole within 1.5 mm**.

Everything above is the same on V4.1 (B).

### LED1/LED2 land pattern (Würth p1) → R5-033

A: the footprint is KiCad's `LED_RGB_5050-6` geometry, with pins renumbered (board = stock: 2=6, 3=2, 4=5, 5=3, 6=4).

| | Board (A = B = V4.1) | Würth recommended (p1) |
|---|---|---|
| Pads | 2.00 × 1.10 | 2.8 × 1.0 |
| Column centres | x ±2.40 (pads span 1.40–3.40 from the centre) | x ±2.2 (0.8–3.6) |
| Rows | 1.70 apart | 1.5 apart |
| Terminal area on its pad | middle row 100 %, outer rows **89 %** | — |
| Pin-1 / cathode mark | silk mark next to pad 1 | polarity mark at pin 1 (cathode) ✓ |

The body's terminals span 1.65–2.70 mm from the centre (0.9 wide, p1), so they land inside the pads in x. In y, the outer pads sit 0.2 mm outboard of the terminals. The part solders, but surface tension pulls toward the pad centres, and the toe and heel fillets are not Würth's.

Paste is 1:1: 12 F apertures of 2.2 mm², one per pad (F-034, R5-009).

### U1 real body (onsemi p10), added to R5-025

onsemi's maximum body is 6.60 × 8.89 mm. Centred on U1's pads, its edge reaches R6 pad 1: distance 0.000 mm, overlap 0.002 mm², and it overlaps R6's courtyard by 0.12 mm². At the 8.13 mm minimum length it clears R6 by 0.26 mm. Every other pad and courtyard is clear (A = B; same on V4.1).

So a long-tolerance part's body lands over the edge of R6's pad. Whether it touches depends on the body's stand-off vs R6's height and fillet, which the drawing doesn't settle. KiCad's DRC can't see it, because the footprint's F.Fab body is 3.87 × 6.30 mm (R5-025).

U1's paste is 1:1 on its 3.00 × 2.00 pads (5.78 mm² each); onsemi's land is about 2.7 mm². Adopting onsemi's pattern or `SMDIP-6_W9.53mm` (R5-025) fixes both.

### Paste and mask → R5-035

- **Paste, F:** 12 apertures, all on LED pads.
- **Paste, B:** 266 apertures (V4.1: 264; C29 adds 2).
- **Pad matching:** 0 apertures over no pad. Every SMD pad has paste except U6.9's F-side copy, which is the thermal copy.
- **P2's shell tabs (S1):** pasted, which is pin-in-paste on a through-hole pad.
- **L1 (R5-026):** 1:1 on both pads (0.864 mm² each). Its land pattern is as Pass 4 found; nothing new here.

**Exposed pads (B):**

| Part | Pad | Paste / copper | Maker's stencil example |
|---|---|---|---|
| U3 TPA6110A2 | 9 | **61.6 %** (1.829 of 2.967 mm², 4 windows) | SLOS314B p27: "100% printed solder coverage by area" at a 0.125 mm stencil (opening 1.57 × 1.89, U3's whole pad). Even TI's thickest option, 0.175 mm, opens 1.33 × 1.60 = 72 % |
| U6 TPS62172 | 9 | **67.7 %** (0.975 of 1.440 mm², 2 windows) | SLVSAT8E p36: "87% printed solder coverage by area under package" |
| U4 MAX9814 | 15 | 64.9 % (2.716 of 4.183 mm², 4 windows) | none archived (Maxim rev 3 has no stencil) |

**U6's two Ø0.25 thermal holes (R5-005):**
- 100 % of their area is under the B paste windows;
- open on B (inside the mask opening), tented on F.

TI's land-pattern note: "It is recommended that vias under paste be filled, plugged or tented" (SLVSAT8E p35, note 5). Solder can run into the barrels during reflow, and the pad gets less solder than even the 67.7 % suggests.

The A and B paste figures agree to 0.001 mm². Everything is the same on V4.1.

**Mask.** Every copper pad has its opening except U6.9's F-side copy, which is tented on purpose. 0 openings sit over no pad or NPTH.

### Silk → R5-036 (F-033)

| | F | B (V5) | B (V4.1) |
|---|---|---|---|
| Silk area inside / outside the outline (mm²) | 50.0 / 0 | 9,763 / 696 | 9,776 / 699 |
| Inside solder-mask openings (would print on copper) | 0 | **399.7 mm², on the pads of 109 parts** | 412.2 mm², 110 parts |
| Within 0.15 mm of an opening (JLCPCB pad-to-silk) | 0 | 166.3 mm² more | 171.4 |
| Strokes below 0.15 mm | 50 objects at 0.12 | 524 at 0.12, 1 at 0.10 | same widths |
| Text shorter than 1.0 mm | 0 | 0 | — |

**Who owns the silk.**
- The B silk is mostly one piece of board artwork: 10,343 mm² of polygons covering most of the back.
- The board's plot settings have `subtractmaskfromsilk no`, so the Gerber keeps the artwork where it crosses pads.
- All the thin strokes are footprint outlines at 0.12 mm (KiCad's library convention), none of them artwork.

**KiCad DRC (Pass 0) silk warnings: 441.**
- 199 silk_over_copper: all artwork.
- 199 silk_overlap: 196 involve the artwork; 3 are footprint text only.
- 43 silk_edge_clearance: 24 involve the artwork; 19 are the outlines of the edge parts J1, J3–J6 and SW1 crossing the edge, which is expected.

So 419 of the 441 come from the artwork (rev-1 F-033: 143, also artwork).

### Courtyards

- 0 overlaps between same-side courtyards as drawn (A; DRC also 0).
- Every footprint has a courtyard.
- U1's drawn courtyard is too small (above).
- The M2 courtyard holds no other part.

### Pass 5 handoffs

**J6 sleeve fix (R5-028).** The nearest non-GND copper to J6.S is:
- B: 0.75 mm (HEADPHONE_OUT_R);
- F: 3.57 mm (no-net copper).

The nearest other part's pad is 8.30 mm away (J3). Cutting J6.S from GND and adding the 100 nF to GND fits. Put the capacitor on F, or route its GND side around the HEADPHONE_OUT_R track on B.

On V4.1 the picture is mirrored: F 0.50 mm to AUDIO_OUT_R; B 3.57 mm.

**U3, C6/C7, R22/R23 next to J5 (R5-032).** Within 20 mm of J5's pads, 451.9 mm² of B-side board is free of courtyards and holes, in one piece. The five parts' courtyards total 136.4 mm². So there is room by area. Routing was not attempted (A only).

## V4.1 → V5

Of 107 compared metrics, 11 differ on V4.1:
- **No M2 hole.**
- **J7's five Ø1.2 NPTH:** J7 was removed in V5.
- **TAC_SHIFT protrusion:** +0.78 / +1.03 vs +0.28.
- **Mask openings:** 177 / 418 vs 162 / 405.
- **B paste:** 264 vs 266.
- **B silk on pads:** 412.2 mm² / 110 parts vs 399.7 mm² / 109.
- **J6.S neighbours:** see above.

Part moves (B, centres of the pads):
- **Removed:** Headphones1 and J7.
- **Added:** C29.
- **Moved:** R22/R23 −12.75 mm in y; TAC_SHIFT_L1 −6.25, +0.50; TAC_SHIFT_R1 +6.25, +0.75.
- The other 106 parts are within 0.01 mm.

This matches Pass 0's position-file diff (R5-012) from independent data.

## Carry-forward checks

- **F-010:** refuted. It is a record correction, below.
- **F-032:** changed. One M2 hole now exists (R5-038), but the display has no holes (R5-034). Apart from that one hole, the board relies on panel hardware such as jack and encoder nuts, as rev-1 noted.
- **F-033 / F-035:**
  - silk is re-measured → R5-036;
  - courtyards are clean;
  - the outline is identical;
  - the panel parts sit as tabulated above.
- **F-034 (with F-002, R5-009):** the F paste is exactly the 12 LED pads, 1:1.

**Rev-1 record correction (§8.3; the rev-1 ledger is not edited).** Rev-1 F-010 and rev-1 PASS6 say SW1 "sits in a deliberate Edge.Cuts notch" with its anchor pads at 0.000 mm.
- **No notch exists.** The rev-1 pcb's outline (A) and `Manifold_Gerb_LedFix` (B) both have 0 concave vertices.
- **The anchor pads are 0.41 mm from the edge.** pcbnew gives 0.4110 and the Gerbers 0.4105; KiCad 9.0.9 DRC of the rev-1 pcb reports "actual 0.4105 mm" against the board's 0.5 mm rule.
- **Where the 0.000 came from** isn't recoverable from the rev-1 record. Rev-1 Pass 1 row 9 counted SW1 as a VIOLATION at 0.000; it was a self-rule deviation (0.41 < 0.5) all along, which is what R5-006 says for Rev5.

## Handoffs

- **Final report:**
  - V6 fixes: jack slots (S/T/R 0.5 × 1.5, TN/RN 0.8 × 1.7, revised after Q-R5-10 a); Würth LED pattern; display standoff holes; U3/U6 paste per TI and U6's vias plugged or moved out of the paste; the "subtract soldermask from silkscreen" plot option; U1 land (R5-025). M2: no change needed with a plastic brace and the screw from F (answer below); a B.Cu keepout only if metal will sit on B.
  - Firmware list unchanged.
- **Not covered:** ~~ENCL1/ENCR1 tab slots (R5-014) need the encoder drawing.~~ (covered below, 2026-12-08) SW1's actuator vs the edge needs E-Switch's drawing (host unreachable).

## Questions

- **Q-R5-10 (Pass 6):**
  - (a) Which 3.5 mm jacks are fitted: CUI/Same Sky SJ1-3525N, as the footprint says, or another part? The slot fix depends on the terminal thickness.
  - (b) Is there an enclosure, front panel or set of button caps made for the built V4.1 boards? On V5 the TAC_SHIFT switches sit 6.25 mm further out each side (R5-037).
  - (c) How is the display held: only by its header, or by a bracket or panel (R5-034)? And is the M2 hole meant to ground the board to a metal chassis (R5-038)?
  - (d) On the built V4.1 boards, did the bottom artwork print onto any pads, or did JLCPCB clip it (R5-036)?

### Answers (user, 2026-12-08)

- **(a) "i dont know".** The built V4.1 boards used this same jack footprint and worked, so the fitted jack already goes into 0.40 × 1.40 and 0.80 × 1.50 slots. With the part unknown, the slot fix must only enlarge:
  - **S/T/R 0.5 × 1.5**, which is wider and longer;
  - **TN/RN 0.8 × 1.7**, which is longer only (L/W 2.1; 0.8 × 1.6 meets the rule exactly). This replaces 0.6 × 1.5, which narrows the slot.
  - Both fit inside the existing pads, so only the drill sizes change. Ring all round: S/T/R 0.35; RN 0.40 side, 0.30 end; TN 0.40 end. That is above JLCPCB's 0.25 mm recommended ring.
- **(b) "yes, we are making the enclosure. I'll have to adjust the button caps for the encoders later".**
  - Nothing made for V4.1 is lost: draw the enclosure from V5 (`pass6/results/pcbnew/edge_parts.csv`, `centres.csv`).
  - Only TAC_SHIFT_L1/R1 moved since V4.1 (±6.25 mm in x).
  - ENCL1/ENCR1 are within 0.01 mm of V4.1 (two methods), so encoder knobs or caps made for V4.1 fit V5 → R5-037 dispositioned.
- **(c) "header only, which i dont like but i cant convince trey otherwise".**
  - R5-034 stays as a recommendation.
  - The enclosure can hold the module with no board change: bosses or screws at its four Ø2.5 holes, or the panel bearing on its frame.
  - **M2, answered afterwards:** "The M2 hole was meant to print a brace on a 3d printer to hold th PCB up so it doesnt push back when you press front buttons". So it is not a chassis ground, and R5-038 is dispositioned.
    - With a plastic brace on B and the screw from F, nothing metal bears on the B GND pour. No board change is needed.
    - F is copper-free to r 3.35 mm from the hole centre, so any M2 head fits there.
    - No courtyard is within r 7.275 mm on either side, so a brace boss up to about Ø14 mm is clear of every part.
    - The hole is 42.7 mm from TAC_SWITCH_2 and 49.0 mm from TAC_SWITCH_1, and 84–89 mm from the encoders. One brace here supports the board between the tact switches, not under them. Ribs pressing on part-free B areas need no holes.
- **(d) "i dont know but the boards worked".**
  - V4.1 has the same artwork, and it did not stop assembly or function there. That is a report, not an inspection.
  - R5-036 is lowered to JUDGMENT (low). The plot-setting fix still costs nothing.

## Encoder tabs (added 2026-12-08) → R5-014

The user supplied the encoder: "This is the encoder we are using". It is Tayda A-6331, "ROTARY ENCODER 11mm 20 Detents D shaft With Switch Vertical", ALPHA, 6.00 mm D shaft. With it came the Taiwan Alpha RE111F datasheet, archived as `rev5/datasheets/Alpha_RE111F_encoder_Tayda_A-6328.pdf`. Script: `pass6/encoder_tabs.py`, method A, run by `run_pass6.sh`. Results: `pass6/results/pcbnew/encoder_footprint.csv`, `encoder_vs_datasheet.csv` and `encoder_tab_fix.csv`. The slots themselves were measured by two methods in Pass 1.

- **Footprint.** ENCL1/ENCR1 are KiCad 9.0.9's stock `RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm` pad for pad. Two things differ: S1/S2 are numbered the other way round, and the switch pads are 1.5 mm instead of 2.0.
- **Against RE111F-41's P.C.B. mounting detail (p4):**

| Item | Board | RE111F-41 |
|---|---|---|
| A-C-B pitch / hole | 2.5 / Ø1.0 | 2.5 / Ø1 +0.2/−0 |
| Switch pins | 5 apart, 14.5 from A-C-B | 5 apart, 7.5 + 7 |
| Tab line from A-C-B | 7.5 | 7.5 |
| Tab centres | 11.2 | 11.6 (13.4 − 1.8) |
| Tab hole (along × across the tab line) | 1.5 × 2.8, L/W 1.87 | 1.8 × 2.1, L/W 1.17 |
| Hole span from the shaft axis | 4.85–6.35 | 4.90–6.70 |

- **Fit.** The pins match exactly; the tab holes don't. This is the encoder in use, and the V4.1 boards, which have the same slots, worked (Q-R5-10 d), so the tab goes into the board's 1.5 mm width. -41 is the closer of Alpha's two vertical-with-switch drawings: -D1's tab holes are 1.8 × 2.6 at 9.3 mm centres (p5). Alpha's own hole is further from JLCPCB's 2 × rule than the board's, so copying Alpha doesn't help.
- **Enlarge-only fix:**
  - Slot 1.5 × 3.0 (L/W 2.0). The tab is 2.0 wide in the side view (p4), so that leaves 1.0 mm of play along the slot.
  - Pad 2.0 × 3.6, up from 2.0 × 3.2: ring 0.25 at the sides and 0.30 at the ends. In the 3.2 mm pad, a 3.0 slot would leave only 0.10.
  - With the larger pad, clearance to every track, via and pad on both layers is ≥ 0.80 mm; the nearest is /+3V3_D on B at ENCR1.
  - From the 3.0 slot to the nearest track it is ≥ 1.10 mm. The tabs have no net, so the GND pour refills around them.

