# WavetableController Rev5 — Final Review Report
**Date:** 2026-12-08 · **Board:** Rev5 = the V5 Gerbers (one truth, R5-001), the design for the next build · **Built boards:** V4.1, used as a reference column throughout (SOURCE_OF_TRUTH §8.1) · **Scope:** Passes 0–6 (`HIGH_LEVEL_PLAN.md`), 38 ledger entries R5-001 to R5-038 (`FINDINGS.md`), 27 carry-forward rows covering all 35 rev-1 findings.

**Updated 2026-12-08** with the user's answers on the encoder (datasheet supplied), the LEDs (hand-soldered; about 1/4 brightness in use), the V4.1 order (not known) and the adapter (not measured).

**Verification state:** all 38 entries confirmed; none plausible, none refuted. Every carry-forward row is closed. Every threshold is cited to a maker's document, a specification or JLCPCB's capabilities page, archived in `rev5/datasheets/` with page numbers in the ledger (IPC-2221 current capacity is a computed formula).

---

## Read this first

V5 is a sound design. The two independent methods agree on every pass:
- the schematic matches the board pin for pin (365 pins);
- the BOM, schematic, board and position file agree on all 93 BOM designators and every value;
- every interface sits on the right pins with its maker's values;
- the power chain follows the Seed3's and TI's reference circuits;
- the outline and edge parts match the makers' drawings.

V5 also fixes most of what the rev-1 review found (list below).

**Three things should change before the next order** (Tier 1). Each is a broken rule with a real effect, and each fix is small:
1. **C4 has no ground** (new in V5): a GND via fixes it.
2. **The MIDI IN sleeve is tied to ground** (on every build so far): lift it.
3. **The jack and encoder slots break JLCPCB's slot rules**: enlarging the slots fixes them.

**Update 2026-12-08:** Trey's new Gerbers (`rev5/ManifoldGerbs_V5_2026-12-08/`, Gerbers only) fix items 1 and 2, and change nothing else. This was checked from the Gerbers (`v5_update/`). Item 3 is still open. His KiCad files for this update haven't been received, so the 2026-12-04 pcb and schematic in `rev5/` no longer match the latest fab files, and neither does `v6/`.

**The adapter voltage, plainly** (R5-021, item 8):
- **As the LEDs are actually run (about 1/4 brightness when on, user), the LED resistors are well inside their rating at 9 V and at 12 V:** at most 24 mW at 9 V and 50 mW at 12 V, against 100 mW.
- **Only full brightness held on for a long stretch would go over,** from about 9.8 V at the plug, and no mode does that (user). Brief full-brightness flashes are fine.
- So at the brightness used today, the board's adapter limit is the barrel jack's 12 V rating, not the resistors.

Everything else is margin, robustness or tidiness (Tiers 2–4), and the V6 change list at the end collects it all by where the change is made. "V6" is the pass reports' name for the next revision.

---

## Tier 1 — Fix before the next order (VIOLATION)

**1. C4, the headphone amp's midrail capacitor, has no ground on V5.** (R5-003; new in V5, grounded on V4.1)
C4.2 sits on a 4.6 mm² island of the B.Cu GND pour, boxed in by the reworked AUDIO_OUT_L/R tracks. It is KiCad DRC's one unconnected item. TI: BYPASS needs 0.1–1 µF to ground; it sets the start-up rate that keeps the turn-on pop inaudible and keeps supply noise off the outputs (SLOS314B p2, p15). Expect a pop at power-on and more /+3V3_A noise on the headphones.
*Fix:* a GND via inside the island (a 0.6 mm via fits at (212.83, 155.36), over the F.Cu GND pour), or reroute AUDIO_OUT_L/R so the pour reaches C4.2. DRC should then report 0 unconnected items.
*Status 2026-12-08: fixed in Trey's Gerbers.* C4 is rotated 180° in place so C4.2 faces the pour, BYPASS is rerouted at 0.3 mm, and one C2-net via moved 0.25 mm. C4.2 is on the main GND pour, and connectivity from the Gerbers shows 0 opens and 0 shorts. Checked from the Gerbers only.

**2. The MIDI IN jack's sleeve is tied to ground.** (R5-028; also on V4.1 and rev-1)
J6.S (DIN pin 2 and the cable shield) is on GND. MIDI CA-033 p3: "Do not connect any pins of the MIDI IN jack directly to ground". Joining the sender's ground to this board's ground through the shield defeats the opto-isolator and makes a ground loop when both devices are grounded. No hum has been reported on V4.1 (Q-R5-9a). That means no grounded sender so far, not compliance.
*Fix:* no DC path from J6.S to GND; 100 nF from J6.S to GND is optional (CA-033 p3; Seed3 p35 Fig. 7.3). There is room: J6.S is 3.57 mm from other copper on F.
*Status 2026-12-08: fixed in Trey's Gerbers.* J6.S has no net and keeps 0.5 mm from GND copper on both layers; the optional 100 nF wasn't added. **Fix it in the schematic too.** The pad's net reads `N/C`, which in these files means a net cleared in the PCB editor; an unconnected schematic pin would read `unconnected-(…)`. If the schematic still ties the sleeve to GND, the next "Update PCB from Schematic" puts it back.

**3. The jack and encoder slots are below JLCPCB's slot rules.** (R5-013 VIOLATION, R5-014 marginal; also on V4.1 and rev-1)
- **Too narrow.** J3–J6 tip/ring/sleeve slots are 0.40 × 1.40 mm; JLCPCB's 2-layer minimum plated slot is 0.5 mm wide.
- **Too short.** The TN/RN slots (0.80 × 1.50) and the encoder tabs (1.5 × 2.8) are shorter than JLCPCB's "at least 2 times of the width".

Both earlier builds were drilled, and the V4.1 boards worked. Whether JLCPCB adjusted the slots isn't known (Q-R5-4, user: "i dont know if JLPCB adjusted anything but the boards worked").

**Jacks.** The footprint is KiCad's stock SJ1-3525N, and CUI's own drawing asks for 0.8 × 1.5 slots, so the 0.4 mm width is a library choice. The fitted jack is unknown (Q-R5-10a), so the fix only enlarges slots.
- *Fix:* S/T/R 0.5 × 1.5; TN/RN 0.8 × 1.7. Both fit inside the existing pads (ring ≥ 0.30 mm vs JLCPCB's recommended 0.25), so only the drill sizes change and no clearance changes.

**Encoders.** The encoder is the Alpha RE111F (Tayda A-6331, datasheet supplied by the user). ENCL1/ENCR1 are KiCad's stock EC11E footprint. The pins match Alpha's RE111F-41 mounting detail exactly (p4).
- Alpha's tab holes are 1.8 × 2.1 at 11.6 mm centres; the board's slots are 1.5 × 2.8 at 11.2. Alpha's own hole is even further from the 2 × rule.
- This is the encoder in use (user), and the V4.1 boards, which have the same slots, worked. So the tab fits the 1.5 mm width.
- *Fix:* slot 1.5 × 3.0 in a 2.0 × 3.6 pad (was 2.0 × 3.2): L/W 2.0, ring 0.25 side and 0.30 end.
- Clearance stays ≥ 0.80 mm to all other copper, and the tabs have no net.

---

## Tier 2 — Datasheet-cited margins and robustness (JUDGMENT)

V5 works without these changes, but each one leaves a cited margin thin.

**4. The headphone amp clips 1.8 dB below the Seed's full scale, and its pop margin is small.** (R5-029; same circuit on V4.1)
- **Clipping.** U3 swings 2.3 Vpp at 3.3 V (SLOS314B p15). At gain −1 the Seed's 2.83 Vpp full scale clips above −1.8 dBFS. The V4.1 output distorts near full volume (Q-R5-9c). C29 cures supply sag, not this.
- **Pop margin.** The start-up ratio is 1.47 against TI's example 9.2 (eq. 8).
- *Fix:* firmware ≤ −2 dBFS now. On a respin, R12 = R13 = 30 kΩ (gain −0.73, 0.9 dB headroom) and a larger C4 (≤ 1 µF) and Ci.

**5. The exposed pads get less paste than TI's examples, and U6's thermal holes sit under the paste.** (R5-035, with R5-005; same on V4.1)
- **U3 pad 9:** 61.6 % of the copper (TI: 100 % at 0.125 mm, 72 % even at 0.175 mm; SLOS314B p27).
- **U6 pad 9:** 67.7 % (TI 87 %; SLVSAT8E p36).
- **U6's two Ø0.25 holes:** fully under the paste and open on B, against TI's "vias under paste be filled, plugged or tented" (p35). Their ring is also 0.175 mm, 0.005 under JLCPCB's absolute minimum (R5-005).
- *Fix:* paste per TI; plug or tent the holes on B, or move them out of the paste windows.

**6. U6's layout departs from TI's guidance.** (R5-022; same on V4.1)
- **What departs:** C25 is 4.85 mm from VIN; PGND, AGND and FB reach GND through spokes, not at the exposed pad; the exposed pad is thermally relieved; the SW node runs 4.9 mm of 0.20 mm track (SLVSAT8E p25).
- **What matches:** part, LC values, caps and pin straps all match TI. The load is 75 % of the rating, and the V4.1 display shows no noise (Q-R5-6). Ripple has not been measured.
- *Fix (V6):* C25 against VIN/PGND; GND pins joined at the pad; solid pad; wider VIN/SW/VOUT.

**7. MIDI OUT leaves short-circuit protection to the Seed's pin.** (R5-030)
- **The loop:** values match CA-033's 3.3 V circuit.
- **The faults:** RC is driven straight from USART1_TX. A tip–ring short with TX low puts 85 mA into the pin; a tip–sleeve short with TX high, up to 365 mA. The STM32 limit is 20 mA (DS12556 p94; CA-033 p5).
- *Fix if wanted:* an open-drain buffer or transistor ahead of RC.

**8. The LED resistors are inside their rating at the brightness the LEDs run at: no change needed.** (R5-021; only full brightness held on above about 9.8 V at the plug would exceed it, and no mode does that)
R21 and R24–R28 are UNI-ROYAL 0603 parts rated 1/10 W (100 mW) up to 70 °C ambient. The LED transistors are switched fully on or off, so a dimmed LED is one that is on for part of the time. During each "on" moment the resistor carries the colour's full current, and its rating applies to the average.

**As run (user, 2026-12-08):** "the LEDs never run at full brightness nonstop. They are typically running at 1/4 brightness when constantly on". Taking that as on 25 % of the time:

| Adapter at the plug | Red 510 Ω (R24, R27) | Blue/green 390 Ω (R21, R25, R26, R28) |
|---|---|---|
| 9.0 V | 19.5 mW (worst case 24) | 16.7 mW (22) |
| 12.0 V | 42 mW (49) | 42 mW (50) |
| Reaches 100 mW at | about 17 V (16.3) | about 16.4 V (15.7) |

At 1/4 brightness both are under half their rating even at 12 V. The resistors' own limit moves to about 16 V, past J1's 12 V rating, so J1 becomes the board's adapter limit. Up to **half brightness held on** (50 %), the resistors stay inside their rating at 12 V even in the worst case (98–99 mW). Figures use a typical 0.7 V across the input bridge; the worst-case bound, in brackets, assumes no bridge drop.

**Full brightness held on** (100 %, for reference):

| Adapter at the plug | Red 510 Ω | Blue/green 390 Ω |
|---|---|---|
| 9.0 V | 78 mW, inside (96) | 67 mW, inside (86) |
| 9.84 V | 100 mW: at the rating | 91 mW |
| 10.14 V | 109 mW | 100 mW: at the rating |
| 12.0 V | 170 mW, 1.7× (2.0×) | 168 mW, 1.7× (2.0×) |

- **What "over the rating" means:** the part runs hotter, drifts more and wears out sooner, by an amount nobody publishes. It doesn't burn up on the spot. UNI-ROYAL's own 5-second overload test runs the part at 6.25× its rated power and allows only about 1 % change (p7). The same test is why brief full-brightness flashes (≤ 2× for a moment) are no concern.
- **If someone plugs in a 12 V adapter:** no part on the board is over a voltage rating, and J1 is exactly at its 12 V rating. The LEDs stay under their current and power limits (≤ 23 mA vs 30 mA), and the LED transistors are rated 40 V. At the brightness used today the LED resistors are inside their rating too. They would go over only if a colour were held above about half brightness for a long stretch. An adapter that reads above 12 V is past J1's rating.
- **No mode holds full brightness for minutes** (user, 2026-12-08). So the 100 % table never applies for long, and R5-021 needs no change whatever the adapter reads, up to J1's 12 V.

*Fix (not needed as the LEDs are run; listed in case a future mode holds full brightness with an adapter above about 9.8 V):*
- keep sustained brightness at or below 50 % in firmware: that covers 12 V with no hardware change;
- or the same values in 1206, rated 1/4 W: good at full brightness to about 13.8 V (room on the board not checked);
- or 680 Ω red and 470 Ω blue/green in 0603: good at full brightness to about 10.8 V, a BOM-only change, with 17–25 % less LED current.

**9. The narrowest input copper is 0.20 mm.** (R5-023)
It is 5.7 mm of track that carries the whole board's current, and it reaches its IPC-2221 ΔT 10 °C capacity at a Daisy VIN draw of 0.48 A. The Seed3 publishes no VIN current.
*Fix:* widen it and the FB6 → R29 link to 0.5 mm.

**10. The line input: ring on GND, and no protection.** (R5-031)
A stereo plug shorts the source's right channel. J4.T goes straight to a Seed input rated ±1.8 V absolute maximum (Seed3 p4).
*Fix:* leave the ring unconnected; add a series resistor and clamp, or Seed3 p19's buffered input.

**11. The headphone signal crosses the board.** (R5-032)
V5 moved the headphone output to J5: 175.6 / 179.2 mm of B.Cu (V4.1: 12 mm). The level is fine; the concern is a low-impedance signal and its return current running the board's width.
*Fix:* put U3, C6/C7 and R22/R23 next to J5. There is room by area: 452 mm² free vs 136 mm² needed. Routing was not attempted.

---

## Tier 3 — Fab margins (all also on the built V4.1)

- **ZERO-MARGIN, 0.10 mm tracks (R5-002):** 68 segments (74.87 mm) at exactly JLCPCB's 0.10 mm minimum. They are short necks at fine-pitch parts. Rev-1 had about 3.85 m. Widen where neighbours allow.
- **ZERO-MARGIN, SMD gaps (R5-015):** 17 U3/U4 pad pairs at exactly the 0.150 mm SMD pad-to-pad minimum.
- **VIOLATION (marginal), MK1 ring (R5-016):** 0.175 mm vs the 0.18 mm absolute minimum. On the 0.65 mm hole, a 1.01 mm pad meets the minimum and 1.15 mm the recommended 0.25, clearance permitting (not checked).
- **VIOLATION (marginal), P2 pegs (R5-017):** P2's NPTH pegs are 0.1946 mm from its GND pads vs 0.2 mm. This is footprint geometry: a footprint edit or a fab note.
- **JUDGMENT, edge copper (R5-006):** copper sits 0.41–0.45 mm from the edge against Trey's own 0.5 mm rule. That is twice JLCPCB's 0.20 mm. There is no SW1 notch (rev-1 correction below).
- **JUDGMENT, DRC settings (R5-018):** the project's DRC minimums are still 0.0. Use `analysis/rev5/pass1/jlcpcb_2layer_1oz.kicad_dru` with the board minimums in `run_jlc_drc.sh`. On V5 it reports exactly the items above and nothing else.

## Tier 4 — Land patterns, files and hygiene (JUDGMENT unless marked)

- **VIOLATION, LED part name (R5-019; same on V4.1):** the schematic and board call LED1/LED2 `CLS6B-FKW`. The fitted part is the Würth 150505M173300 (Q-R5-5). The Cree part can't sit on the 5050-6 footprint, and its pinout is the reverse of the Würth's. Trey hand-solders the LEDs (Q-R5-3), so no assembler orders from these files. But anything generated from them names a part that doesn't fit. The drive circuit is right for the Würth part (R5-020). *Fix:* value, MPN and datasheet → Würth 150505M173300; pin names 1 KB, 2 AB, 3 KR, 4 AR, 5 KG, 6 AG.
- **LEDs not in the BOM (R5-009, now JUDGMENT):** this is intended, because Trey solders them himself (Q-R5-3). They belong on the hand-assembly list.
- **U1 land pattern (R5-025):** far from onsemi's. The pads are at 2.29–2.31 mm pitch, not 2.54, and only 0.29 mm apart vs onsemi's 0.76, which risks solder bridges on the MIDI input. onsemi's maximum body just reaches R6's pad. *Fix:* onsemi's pattern or stock `SMDIP-6_W9.53mm`.
- **LED land pattern (R5-033):** KiCad's 5050-6, not Würth's. 89 % of each outer terminal lands on its pad; the pin-1 mark is correct.
- **L1 land pattern (R5-026):** smaller than Murata's (low).
- **Part names (R5-024):** P2's schematic value names a third connector, and J1's footprint name names an earlier jack. The copper fits the BOM parts. Add MPN/LCSC fields.
- **P2 position row (R5-027):** 1.14 mm off its pad centre. Check it in JLCPCB's placement review.
- **Bottom silk (R5-036, low):** the artwork prints into 109 parts' pad openings. One plot setting fixes it: "Subtract soldermask from silkscreen". The V4.1 boards, with the same artwork, worked (Q-R5-10d).
- **ERC hygiene (R5-007):** PWR_FLAGs, no-connect flags on P2/J8, delete the stray SWA/SWB labels. ERC errors then go to 0, so new ones show.
- **Schematic parity (R5-008):** the stock 16-pin USB-C symbol for P2, and a MountingHole symbol for `REF**`.
- **Leftover vias (F-006):** two harmless vias on /LED_2_R and /LED_2_B; delete them.
- **Hand-assembly list (F-026):** none yet. A second BOM sheet should name 18 parts: the 16 through-hole parts plus LED1/LED2 (Würth 150505M173300).
- **SD card detect (F-022):** can't be read; all 40 Seed pins are in use. USB pair skew (F-028) is harmless at Full Speed.

## Decisions already made (user, 2026-12-08)

- **LEDs (R5-009):** Trey hand-solders LED1/LED2; JLCPCB doesn't fit them.
- **Display mounting (R5-034):** the display stays held by its header (Trey's choice). The enclosure can hold the module instead, at its four Ø2.5 holes or by the panel bearing on its frame. Trim the C23, C24 and SW1 pin 3 leads under the module below the header stand-off.
- **Enclosure (R5-037):** it is being drawn to V5. Only TAC_SHIFT_L1/R1 moved since V4.1 (±6.25 mm); the encoders and every other edge part didn't. Coordinates are in `pass6/results/pcbnew/edge_parts.csv` and `centres.csv`.
- **Shift buttons 5 mm further out (user, 2026-12-08):** done in `v6/` (see `v6/README.md`). Stem centres are x 101.25 and 243.50 (V5: 106.25 and 238.50), y unchanged. Use these for the enclosure's shift-button openings; every other edge part is still at its V5 position.
- **M2 hole (R5-038):** it fastens a 3D-printed brace. With the screw put in from the front, nothing metal touches the B GND pour, so no board change is needed. A brace boss up to about Ø14 mm clears every part. The hole is 43–49 mm from the front tact switches, so ribs on part-free areas of the back help under them.

---

## What V5 fixed from rev-1 (carry-forwards re-checked by two methods)

- **LEDs:** the drive is forward-biased through Q1–Q6, and no 3.3 V-only pin sees more than VBE (F-001/F-018 → R5-020).
- **Encoder click switches:** both are routed, one copper piece each (F-007).
- **Duplicate R21:** gone (F-013/F-025).
- **LED2 pin swap:** gone (F-014).
- **BOM S1/S2:** gone (F-003).
- **10 Ω OLED damper:** the board-only part is gone (F-020).
- **GND pour:** the pcb has it and matches the Gerbers (F-006).
- **I2C bus:** gone (F-027).
- **+3V3_D:** the SD card now has 10 µF + 100 nF within 7 mm (F-019).
- **Headphone amp bulk cap:** C29 is added (F-031; still missing on V4.1).
- **0.10 mm track:** cut from ≈ 3.85 m to 75 mm (F-004).

## What passed (two methods, cited)

- **Power:**
  - the input chain follows Seed3 Fig. 1.1, and DSY_VIN stays ≥ 4.5 V at 0.5 A;
  - U6's part, LC filter, caps and straps match TI, at 75 % load;
  - the bridge, ferrites and R29/R30 are inside their ratings;
  - the display rail drops 16 mV.
- **Connectivity:** the schematic and board are identical pin for pin. Apart from C4 (R5-003), there are no copper opens, no shorts and no dangling tracks.
- **BOM:** 38 lines and 93 designators agree with the schematic, board and position file, and every part number exists in the catalogue. Placement rotation is consistent on all 99 rows.
- **Signals:** every interface matches its maker's circuit:
  - display SPI on SPI1, with the straps for 4-wire SPI;
  - SD with the Seed's pull-ups;
  - USB with ESD protection and Rd 5.1 kΩ;
  - the H11L1 operating point, with 4.3–5.9 mA LED current vs ≥ 1.8 mA needed;
  - the MAX9814 per Maxim's circuit.
- **Mechanical:**
  - the outline is identical to V4.1 and rev-1;
  - 0 courtyard overlaps;
  - every paste aperture sits on a pad;
  - the mask is complete;
  - all text is ≥ 1.0 mm;
  - the display outline is fully on the board.

## Firmware list (V5, and the V4.1 boards in use)

- Display SCLK ≤ 3.33 MHz (NHD p14).
- Internal pull-ups (30–50 kΩ) and software debounce on the six switch inputs: encoder clicks on Seed pins 22 and 29, tact switches on pins 10, 23, 34 and 35.
- Audio output ≤ −2 dBFS (R5-029).
- LED brightness held on for long stretches ≤ 50 %: the LED resistors then stay inside their rating up to 12 V. Today's 1/4 brightness is well inside; brief full-brightness flashes are fine (R5-021).
- USB with VBUS sensing off: /+5V_USB doesn't reach the Seed.
- The SD card-detect switch can't be read (F-022).

---

## How this was verified

| Pass | Method A | Method B (also run on the built V4.1) | Agreement |
|---|---|---|---|
| 1 Fab limits | JLCPCB rule set in KiCad DRC + pcbnew extraction | Gerber + drill re-measure | 0 disagreements |
| 2 Power | Schematic netlist + pcbnew copper | Gerber X2 + drill | 21 rows, 0 disagreements |
| 3 Connectivity | pcbnew + netlist + DRC | Merged Gerber copper | 365 pins, 0 disagreements |
| 4 BOM | BOM ↔ schematic ↔ pcb ↔ position-file join | LCSC catalogue + Gerber placement | 0 disagreements |
| 5 Signals | Schematic + pcbnew | Gerber X2 + BOM/catalogue | 46 rows, 58 nets, 0 disagreements |
| 6 Mechanical | pcbnew + DRC | Gerber X2 + Excellon | 107 metrics, 111 part centres, 0 disagreements |

**Final sweep (2026-12-08):**
- **No `plausible` findings remained.** Where a finding rests on one extraction, the ledger says so (R5-018 a settings read, R5-021 a computation, R5-032's room check pcbnew only).
- **The last open carry-forward row is closed.** F-015/F-017: the Rev5 input hashes match, and the via count is 249 by pcbnew, by the drill file and by the Gerber via pads.
- **The evidence reproduces.** All six `run_passN.sh` scripts were re-run from the committed inputs. Results matched the committed evidence; only KiCad's DRC timestamp differs.
- **The thresholds are current.** Every JLCPCB limit cited from the 2026-12-07 fetch is unchanged in the 2026-12-08 capture (`rev5/datasheets/JLCPCB_capabilities_2026-12-08.txt`).
- **Update (2026-12-08, after the user's answers):** two documents were archived: the Alpha RE111F datasheet (supplied) and the UNI-ROYAL chip resistor datasheet (fetched). Two scripts were added and both run scripts re-run:
  - `pass6/encoder_tabs.py`: encoder footprint vs Alpha's drawing, and the tab fix's clearance. Pass 6 still shows 0 disagreements.
  - `pass2/adapter_sweep.py`: LED resistor power against the adapter voltage. Pass 2 still shows 0 disagreements.
  - Nothing else in the committed evidence changed.

**Not covered:**
- SW1's actuator against the edge (E-Switch's drawing host unreachable);
- anything measured on hardware: ripple, the adapter voltage, the turn-on pop, audio distortion;
- EMC, ESD and thermal behaviour;
- rerouting for R5-032;
- the firmware itself.

The MAX9814 datasheet came from a mirror (analog.com refused automated fetches). MIDI RP-054 is members-only; the midi.org TRS article was used instead.

## Corrections to the rev-1 record (rev-1 ledger not edited)

- **Rev-1 Pass 1 missed the plated slots:** it read the slot tools as unused. R5-013 and R5-014 were on rev-1 too.
- **Rev-1 F-029 said MIDI passes:** the rev-1 copper has J6's sleeve on GND, as Rev5 does (R5-028).
- **Rev-1 F-010's SW1 "notch" doesn't exist:** SW1 has always been 0.41 mm from the edge, a self-rule deviation, not a fab violation.

---

## V6 change list (by where the change is made)

`v6/` is built on the 2026-12-04 pcb, so it does not have Trey's 2026-12-08 C4 and J6.S fixes (Gerbers only). Rebuild it on his updated KiCad files when they arrive. It holds Rev5 with the changes made so far, built by `tools/v6_build.sh` and checked by `tools/v6_verify.sh` (see `v6/README.md`). Done so far: the shift buttons moved 5 mm outward (user request, not a finding). None of the items below is in it yet.

**Schematic**
- [x] J6.S off GND, optional 100 nF to GND (R5-028): in Trey's 2026-12-08 Gerbers. Still needs doing in the schematic (see Tier 1 item 2)
- [ ] LED1/LED2 → Würth 150505M173300 with its pin names (R5-019)
- [ ] P2 on the 16-pin USB2.0 symbol; MPN/LCSC fields on P2 and J1 (R5-008a, R5-024)
- [ ] MountingHole symbol for `REF**` (R5-008b)
- [ ] PWR_FLAGs, no-connect flags, delete SWA/SWB (R5-007)
- [ ] Optional:
  - LED resistors: 1206 at the same values, or 680/470 Ω in 0603, only if full brightness may be held on with an adapter above about 9.8 V (R5-021)
  - R12 = R13 = 30 kΩ, and a larger C4/Ci (R5-029)
  - J4 ring open and input protection (R5-031)
  - a MIDI OUT buffer (R5-030)

**Footprints**
- [ ] Jack slots: S/T/R 0.5 × 1.5, TN/RN 0.8 × 1.7, drill only (R5-013/014)
- [ ] Encoder tabs (ENCL1/ENCR1): slot 1.5 × 3.0, pad 2.0 × 3.6 (R5-014)
- [ ] U1 → onsemi's pattern or `SMDIP-6_W9.53mm` (R5-025)
- [ ] LED → Würth's land pattern (R5-033); L1 → Murata's (optional, R5-026)
- [ ] U3/U6 paste per TI (R5-035)
- [ ] MK1 pad ≥ 1.01 mm, 1.15 mm for the recommended ring, clearance permitting (R5-016); P2 peg clearance (R5-017)

**Layout**
- [x] GND via in C4's island; DRC 0 unconnected (R5-003): done another way in Trey's 2026-12-08 Gerbers (C4 rotated); confirm DRC 0 unconnected in his pcb
- [ ] U6:
  - C25 at VIN/PGND;
  - GND pins at the exposed pad;
  - solid pad;
  - plug, tent or move its two holes (R5-022, R5-005, R5-035)
- [ ] Widen the 0.20 mm input neck to 0.5 mm (R5-023); widen 0.10 mm necks where room allows (R5-002)
- [ ] U3, C6/C7, R22/R23 next to J5 (R5-032)
- [ ] Delete the two leftover vias on /LED_2_R and /LED_2_B (F-006)

**Board setup and plotting**
- [ ] JLCPCB DRC rule file and board minimums (R5-018)
- [ ] "Subtract soldermask from silkscreen" on (R5-036)

**Build pack**
- [ ] Hand-assembly list: the 16 through-hole parts plus LED1/LED2, Würth 150505M173300 (F-026, R5-009)
- [ ] Check P2's placement in JLCPCB's review (R5-027)

## Questions still open (for Trey, or anyone with a V4.1 board)

1. **Which 3.5 mm jacks are fitted?** (Q-R5-10a) Is it the SJ1-3525N the footprint names? The enlarge-only slot fix works either way; the part number belongs on the hand-assembly list.

Answered on 2026-12-08:
- Q-R5-3: the LEDs are hand-soldered by Trey.
- Q-R5-4 and Q-R5-8: not known whether JLCPCB adjusted anything, "but the boards worked".
- The encoder is the Alpha RE111F, Tayda A-6331.
- The LEDs typically run at 1/4 brightness when on, and no mode holds full brightness for minutes (R5-021 closed; Q-R5-7 no longer needed).
