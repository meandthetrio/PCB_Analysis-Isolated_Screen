# Pass 5 — Signal Review (Rev5)
**Date:** 2026-12-07 · **Checked:** every signal interface of the Rev5 schematic and pcb (= V5 Gerbers, R5-001), and the same circuits on the built V4.1 Gerbers · **Thresholds:** the documents archived in `rev5/datasheets/`: MIDI CA-033 (2014) and the midi.org TRS article, onsemi H11L1M, TI TPA6110A2 SLOS314B, Maxim MAX9814 rev 3, Newhaven NHD-2.7-12864WDW3, Electrosmith Daisy Seed3 v2.1, ST DS12556 (the Seed3's STM32H750), YTL USBLC6-2P6, USB Type-C R2.0 Table 4-25, ST AN4879, Hirose DM3. Page numbers are PDF pages of the archived copies.

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md`. This pass adds R5-028 to R5-032. It also closes these carry-forwards: F-022 (still present), F-027 (gone), F-028 (still present), F-029 (corrected), F-030 (reduced) and F-031 (gone on V5).

## Headline: the circuits are right; one MIDI rule is broken

- **Every interface lands on the right pins with the right parts.** The two methods agree on every circuit row they can both measure (44 of 46; the other 2 are power ratings, which only the catalogue carries) and on the copper of all 58 signal nets. That covers the display (SPI, straps, interface select), the SD card, USB, MIDI OUT and IN, the headphone amplifier, the line input, the microphone and the control inputs. Every value matches its maker's reference circuit or table.
- **R5-028 (VIOLATION): the MIDI IN jack's sleeve is tied to ground.** MIDI CA-033 says that pin 2 of a MIDI input "shall not have any DC path to the receiver's ground" (p3). This joins the sending instrument's ground to this board's ground through the cable shield, which defeats the opto-isolator. The rev-1 board and the built V4.1 boards have the same wiring; the rev-1 review (F-029) missed it.
- **New, all JUDGMENT:**
  - R5-029: the headphone amplifier clips 1.8 dB below the Seed's full scale, and its start-up pop margin is small.
  - R5-030: MIDI OUT leaves short-circuit protection to the Seed's GPIO pin.
  - R5-031: the line input's ring is grounded and the input has no protection.
  - R5-032: the headphone signal now runs about 176 mm across the board.
- **Carry-forwards:**
  - F-027 (I2C pull-ups) is gone with the I2C bus.
  - F-031 (no ≥ 10 µF bulk capacitor at the amplifier) is fixed on V5 by C29, but still applies to the built V4.1 boards.
  - F-022 (SD card-detect) still stands. Hirose's drawing confirms that the switch is real.
  - F-028 (USB pair asymmetry) still stands and is harmless at Full Speed.
  - F-030 (long line-level runs) is reduced, but has moved to the headphone side (R5-032).

## Method: two independent routes, one set of rules

| # | Method | Reads | Script |
|---|---|---|---|
| A | **Schematic netlist + pcbnew.** Pin nets and pin functions come from the schematic. Values come from the schematic's value fields, which carry no power rating or tolerance. Pad centres, tracks and vias per net come from pcbnew | schematic netlist, `.kicad_pcb` | `pass5/pass5_pcb.py` |
| B | **Gerber X2 + BOM part numbers.** Pin nets, pin functions and pad centres come from the copper layers' X2 pad attributes. Tracks and vias come from the copper draws and via flashes. Values, power ratings and tolerances come from the BOM's LCSC number via the Pass 4 catalogue. Nothing comes from the schematic or the `.kicad_pcb`. Run on V5, and on the built V4.1 (no V4.1 BOM was supplied, so its value rows are n/a) | V5 and V4.1 Gerbers, BOM `.xls`, `pass4/catalogue/lcsc_parts.json` | `pass5/pass5_gerber.py` |

Both methods feed the same rules (`pass5/pass5_rules.py`). That file holds every threshold, with its page reference. Each rule walks the circuit from pad nets: for example, "J6.R → R2 → R5 → the net that holds U1.1 and D1.1". It then computes currents, corners and levels from the part values. The cross-check therefore tests the inputs: two independent extractions have to produce the same text.

`pass5/pass5_crosscheck.py` writes `pass5/results/crosscheck.md`: **0 disagreements.**
- 46 rows: 44 agree, and 2 are "B only" (power ratings, which the schematic doesn't carry; tolerances are shown on the B side but not compared).
- 58 of 58 signal nets have identical copper: length per layer within ±0.002 mm, plus vias and widths.
- 6 of 6 signal chains have identical lengths and via counts.

`pass5/run_pass5.sh` rebuilds `pass5/results/` in about 2 s, and two runs give identical output.

## Results by interface

### Display: J8 NHD-2.7-12864WDW3 on 4-wire SPI

| Check | Measured (A = B; same on V4.1) | Reference |
|---|---|---|
| Signals | /CS J8.17 ↔ Seed pin 8 (PG10, SPI1_NSS); D/C J8.4 ↔ pin 28 (PC4); /RES J8.16 ↔ pin 1 (PB12); SCLK J8.7 ↔ pin 9 (PG11, **SPI1_SCK**); SDIN J8.8 ↔ pin 11 (PB5, **SPI1_MOSI**). Each net holds those two pads only | NHD p5 serial pin table; Seed3 p6 |
| Straps | GND on 1, 5, 6, 10–14, 19, 20; open 3, 9, 15, 18; VDD pin 2 on /+3V3_OLED | NHD p5: VSS 1, 5–6, 10–14; NC 3, 9, 15; /SHDN 18 internally pulled high. p6: BS1 = BS0 = 0 selects 4-wire SPI |
| Levels | Seed GPIO VOH ≥ VDD − 0.4 V = 2.9 V at 8 mA vs NHD VIH 0.8·VDD = 2.64 V; VOL ≤ 0.4 V vs VIL 0.66 V | DS12556 p129; NHD p7 |

SCLK and SDIN are on SPI1's own pins, so hardware SPI works. Pin 28 is one of the Seed's 3.3 V-only pins and drives only the display's D/C input, which is a 3.3 V input. This closes the Pass 2 handoff on R/W, E and BS0/BS1. **Firmware:** the 4-wire timing on NHD p14 limits SCLK to 3.33 MHz (tcycle ≥ 300 ns).

### MIDI OUT: J3 (TRS type A)

- **Wiring.** The tip (DIN pin 5) goes through R1 (10 Ω) to Seed pin 14 (PB6, USART1_TX). The ring (DIN pin 4) goes through R4 (33 Ω) to /+3V3_D. The sleeve (DIN pin 2) is on GND. This is CA-033 Fig. 1 with the 3.3 V values (p2: RA 33 Ω, RC 10 Ω), with TRS type A (tip = pin 5, ring = pin 4; midi.org TRS article).
- **Loop current.** Into a CA-033 receiver it is 7.22 mA nominal and 4.472 mA worst case, exactly CA-033's own figure (p5).
- **R4 under a ring-to-ground short.** It carries 111 mA and 0.383 W (CA-033 p5); the BOM part is 0.5 W (C2907549) ✓. A mono plug in J3 causes this short, and R4 survives it.
- **R5-030 (JUDGMENT).** R1 is driven straight from the GPIO pin. CA-033 assumes an open-collector or open-drain buffer there, and warns not to exceed "the buffer's maximum short-circuit current" (p5).
  - Tip shorted to ring with TX low: 85 mA into the pin.
  - Tip shorted to sleeve with TX high: up to 365 mA, limited only by the pin.
  - The STM32 pin limit is 20 mA (DS12556 p94).
  - R1 is 0.1 W where CA-033 lists 0.25 W (p2). With the pin as the current limit, R1's rating is the smaller point.
  - The Seed3's own MIDI OUT circuit drives the pin directly too (p36, 10 Ω/10 Ω).

### MIDI IN: J6 → U1 H11L1

| Check | Measured (A = B; same on V4.1) | Reference |
|---|---|---|
| Loop | ring (DIN 4) → R2 0 Ω → R5 220 Ω → U1.1 anode; tip (DIN 5) → R3 0 Ω → U1.2 cathode; D1 cathode on the anode net, anode on the cathode net (reverse protection) | CA-033 Fig. 2 (p3) |
| **Sleeve** | **J6.S = GND** | **CA-033 p3: "Do not connect any pins of the MIDI IN jack directly to ground"; pin 2 and the shield "shall not have any DC path to the receiver's ground" (a 0.1 µF capacitor is optional) → R5-028** |
| LED current | worst case 4.33 mA from a 5 V sender (220 Ω + 220 Ω), 5.92 mA from a 3.3 V sender (33 Ω + 10 Ω); needs ≥ 1.76 mA; 22.7 mA worst case at 5.5 V with no sender resistance (limit 30 mA) | onsemi p5: IF(on) ≤ 1.6 mA, note 2 asks a 10 % guard band and 30 mA maximum drive; CA-033 p2 tables |
| Supply | U1.6 on /+3V3_D, U1.5 GND, U1.3 open. 3.3 V is 0.3 V above the 3.0 V minimum. The turn-on threshold falls with VCC (about 0.75× the 5 V value at 3 V, Fig. 4), which helps | onsemi p5 VCC 3–15 V; p6 Fig. 4 |
| Output | U1.4 → Seed pin 15 (PB7, USART1_RX), R6 270 Ω to /+3V3_D: 12.2 mA when low | onsemi p4 IO 50 mA; p5 VOL 0.4 V at RL 270 Ω; Seed3 Fig. 7.1 |
| Speed | tr, tf 0.1 µs typical; ton, toff ≤ 4 µs against a 32 µs bit | CA-033 p2 (< 2 µs edges); onsemi p5 |
| Decoupling | nearest capacitor C1 100 nF, 8.57 mm (Pass 2) | onsemi p7 Fig. 9, Seed3 Fig. 7.1 |

This settles the Pass 4 handoff: the H11L1 runs within its 3–15 V supply range, and the input current is inside its window from every CA-033 sender.

**R5-028 consequence.** Plugging a MIDI cable into J6 joins the sending instrument's ground to this board's ground through the cable shield. That is the ground loop the current loop and the opto-isolator exist to prevent. Hum and noise can reach the audio path when both devices are grounded through mains or a shared audio connection.

**Fix:** take J6.S off GND, optionally with 100 nF from J6.S to GND (CA-033 p3; Seed3 Fig. 7.3 does this).

### Headphone output: Seed → U3 TPA6110A2 → J5

**Path.** Seed pin 18 → C2 470 nF → R12 22 kΩ → U3 IN1− (pin 8), with R14 22 kΩ from IN1− to VO1 (pin 7). VO1 → C6 220 µF → J5 tip, with R22 10 kΩ to GND. The right channel is the same through C3, R13, R15, C7, R23 and the J5 ring. U3 BYPASS (pin 1) → C4 to GND by net name; R5-003 covers C4's missing copper.

**Polarity.** C6 and C7 have pad 1 (+) on the amplifier output, which sits at VDD/2. The jack side is at 0 V ✓.

| Quantity | Value | Reference |
|---|---|---|
| Gain | −1 (R14/R12) | SLOS314B p14 |
| Input corner | 15.4 Hz | SLOS314B p14 eq. 4 |
| Output corner | 45.2 Hz (16 Ω), 22.6 Hz (32 Ω) | SLOS314B p15 eq. 7 |
| Start-up rule | C4·230 kΩ = 23.0 ms ≥ Ci·Ri = 10.34 ms ✓, once C4 is grounded (R5-003) | SLOS314B p15 eq. 6 |
| Pop margin | Ci·Ri / (RL·C(C)) = 1.47 at 32 Ω, 2.94 at 16 Ω; TI's example values (Ci 1 µF, Ri 20 kΩ, C(C) 68 µF, 32 Ω) give 9.2 | SLOS314B p15 eq. 8: Ci·Ri ≫ RL·C(C) |
| Swing | Seed full scale 2.83 Vpp × 1 = 2.83 Vpp vs 2.3 Vpp: **clips above −1.8 dBFS** | Seed3 p7 (0 dBFS = 1 Vrms); SLOS314B p15 (VO(PP) = 2.3 V at 3.3 V) |
| Supply (F-031) | C5 100 nF at 5.65 mm; **C29 100 µF** (35 V aluminium, RVT1V101M0607) at 13.02 mm | SLOS314B p14: 0.1 µF close, ≥ 10 µF electrolytic near the amp |

**R5-029 (JUDGMENT, datasheet-cited)** has two parts:
- **(a) Clipping.** The amplifier clips 1.8 dB below the Seed's full scale. Firmware can keep the output at or below −2 dBFS. On a respin, R12 = R13 = 30 kΩ gives a gain of −0.73: full scale becomes 2.07 Vpp, 0.9 dB below clipping, and Ci·Ri = 14.1 ms still meets eq. 6.
- **(b) Pop margin.** The start-up ratio is 1.47 at 32 Ω, where TI's example values give 9.2. A larger C4 (TI allows up to 1 µF, p15) and a larger Ci would raise it.

**F-031 is fixed on V5:** C29 is new in V5. The built V4.1 boards have only C5 on U3's supply, so F-031 still applies to them.

**R5-032 (JUDGMENT, low).** On V4.1, U3 fed its own jack J7, 30 mm away, through 12.1 mm nets. V5 removed J7 and its switch (Headphones1) and sends U3's output to J5 at the old line-out position, 99.8 mm away.
- HEADPHONE_OUT_L/R are now 175.6/179.2 mm, all on B.Cu.
- At 35 µm copper that is about 0.29 Ω, under 0.2 dB of loss into 16 Ω, so the level is not the issue.
- The concern is a low-impedance signal, and its return current in the ground pour, crossing the whole board.
- On a respin, place U3, C6/C7 and R22/R23 next to J5.
- Meanwhile the line-level run from the Seed to U3 got shorter: 70.9/72.4 mm, against 205/228 mm on V4.1.

### Line input: J4

- **Wiring.** J4.T goes straight to Seed pin 16. J4.R and J4.S are on GND; V4.1 is the same, while rev-1 left the ring unconnected.
- **R5-031 (JUDGMENT, low): the grounded ring.** A stereo plug from a stereo source has its right channel shorted to ground.
- **R5-031: no protection.** There is no series resistor, clamp or attenuator ahead of an input rated ±1.8 V absolute maximum (Seed3 p4). A hot line or Eurorack-level source can exceed that. The Seed3 datasheet shows a buffered line input (p19).

### Microphone: MK1 → U4 MAX9814 → Seed pin 17

Every part matches Maxim's typical application circuit (p11), on both methods and on V4.1.

| Check | Measured | Reference |
|---|---|---|
| Path | MK1.2 → C11 100 nF → MICIN; R20 2.2 kΩ from MICBIAS to MK1.2; MK1.1 GND; MICOUT → C12 4.7 µF → pin 17 (nothing else on MICOUT) | p11 |
| Straps | GAIN on /+3V3_A → 40 dB; A/R on GND → 1:500; SHDN on U4's VDD → always on | p7 pin functions |
| Threshold | R19 150 kΩ / R18 100 kΩ from MICBIAS: VTH 0.80 V, so output clamped at 1.60 Vpp, inside the Seed's 3.6 Vpp input | p3 VMICBIAS 2.0 V; p10 clamp at 2·VTH; Seed3 p4 |
| Timing | CT 100 nF: attack 0.24 ms, release 120 ms | p9: 2400·CCT, Table 1 |
| Input corner | 15.9 Hz (ZIN 100 kΩ) | p2 |
| Capacitors | BIAS 470 nF ✓, CG 2.2 µF ✓, VDD 2.2 µF at 5.67 mm (≥ 1 µF) ✓ | p7, p10, p11 |
| Supply | FB2 from /+3V3_A; IDD 3.1 mA typ, 6 mA max | p2 |

This closes the Pass 2 handoff. U4 draws at most 6 mA through FB2. The GAIN pin draws at most 0.5·VDD/50 kΩ = 33 µA (p3 trilevel leakage), so its 0.10 mm neck (R5-002) is irrelevant.

Two small notes, not findings:
- C11 is an X7R ceramic, and Maxim says non-C0G ceramics "can result in increased distortion at low frequencies" (p10).
- The Seed3 datasheet doesn't give its input impedance, so MICOUT's 5 kΩ minimum load (p3) can't be checked on paper.

### USB: P2 → U2 USBLC6-2P6 → Seed pins 36/37

| Check | Measured (A = B; same on V4.1) | Reference |
|---|---|---|
| D+ | P2.A6/B6 → U2.3; U2.4 → Seed pin 37 (PB15, USB_HS_D+) | Seed3 p6 |
| D− | P2.A7/B7 → U2.1; U2.6 → Seed pin 36 (PB14, USB_HS_D−) | Seed3 p6 |
| ESD part | used flow-through: U2 pins 1–6 and 3–4 are joined inside the part. U2.5 is on /+5V_USB (P2's VBUS pins only), U2.2 on GND. P2 pad to U2 pad: 9.54 mm (D+), 8.46 mm (D−) | YTL p1; AN4879 p14–16: ESD part "as close as possible" to the connector |
| CC | R16 and R17 are 5.1 kΩ ±1 % to GND: a sink | Type-C R2.0 Table 4-25: 5.1 kΩ ±20 % |
| Pair (F-028) | D+ 146.07 mm, 11 vias; D− 144.61 mm, 11 vias. Skew 1.77 mm on the P2–U2 segment and 0.31 mm on the U2–Seed segment, 1.46 mm overall. Widths 0.2–0.3 mm; D− has 0.10 mm necks of 3.11 mm at P2 and 1.13 mm at U2 | rev-1: 127.6/134.8 mm, 3/5 vias |

**F-028 (JUDGMENT, low).** At 12 Mb/s, 1.46 mm of skew is about 10 ps against an 83 ns bit, so the asymmetry doesn't matter. AN4879 rev 13 has no Full-Speed routing rules. This closes the Pass 1 handoff on the USB necks: data-line currents are a few mA, and a 3 mm neck is electrically invisible at Full-Speed edge rates. V4.1 has the same P2–U2 copper; its U2–Seed segments differ (130.6/130.2 mm, 11/9 vias).

**Firmware.** /+5V_USB reaches only U2, so the Seed can't see whether a host is attached. USB has to run with VBUS sensing off.

### SD card: P1 DM3AT-SF-PEJM5

- **Wiring.** D0–D3, CMD and CLK reach Seed pins 5, 4, 3, 2, 6 and 7, which are SDMMC1 (Seed3 p6). D0–D3 and CMD have 47 kΩ pull-ups to /+3V3_D; CLK has none (Seed3 p33). VDD is on /+3V3_D.
- **F-022 (JUDGMENT, as rev-1).** DET_A (P1.10) is open and DET_B (P1.9) is on GND, so firmware can't see the card-detect switch.
- **The switch exists.** Hirose's drawing shows a normally open switch between (A) and (B) that closes when a card is inserted (p1, p3). The Pass 4 catalogue summary, "Card Detection: No", was wrong.
- **Wiring it needs a free pin.** All 40 Seed pins are assigned (Pass 3).

### Control inputs, I2C, 3.3 V-only pins

- **Encoders.** ENCL_A/B and ENCR_A/B each have a 10 kΩ pull-up to /+3V3_D and 10 nF to GND: τ = 100 µs.
- **Switch inputs with no external pull-up.** The encoder clicks (Seed pins 22, 29) and the four tact switches (pins 10, 23, 34, 35). Firmware must enable the internal pull-ups, 30–50 kΩ (DS12556 p127), and debounce in software. This closes the Pass 3 handoff.
- **F-027 is gone.** No net is named I2C, SDA or SCL. Seed pins 12/13 (I2C1) now carry ENCR_A/B.
- **3.3 V-only pins (Seed3 p4).** Pins 24, 25 and 30 drive LED base resistors (R5-020). Pin 28 drives the display's D/C input. Pin 29 is the right encoder's click switch to GND. None can see more than 3.3 V.

## V4.1 → V5

Method B on both boards finds 17 pad nets changed, all in the headphone path:
- V5 removed J7 and the Headphones1 switch.
- J5 moved from the Seed's direct line out to U3's output.
- C2/C3 now take the Seed outputs directly.
- C29 is new.

Everything else is identical pad for pad: the MIDI sleeve, the J4 ring, USB, the display, the SD card and the mic. So R5-028, R5-030, R5-031 and F-022 also apply to the built boards. On the copper, only the headphone and line-out nets, the two TAC_SHIFT nets and the USB U2–Seed segment changed (`pass5/results/crosscheck.md`).

## Carry-forward checks

| Rev-1 | Rev5 (both methods) |
|---|---|
| F-022 SD card-detect half-wired | **Still present (JUDGMENT).** Hirose's drawing confirms the switch (p1, p3); DET_A is open. Same on V4.1 |
| F-027 I2C has no pull-ups | **Not present:** no I2C nets; the I2C1 pins carry encoder signals with 10 kΩ pull-ups |
| F-028 USB pair asymmetry | **Still present (JUDGMENT, low):** 146.07/144.61 mm, 11/11 vias, 1.46 mm skew, 0.1–0.3 mm widths. Harmless at Full Speed. Unlike rev-1's review, this one doesn't say it works on the built boards: Q-R5-9 |
| F-029 MIDI passes | **Corrected.** The resistor values, the loop, the TRS mapping, D1 and the H11L1 operating point all pass. But **J6's sleeve is on GND (R5-028, VIOLATION)**, on rev-1 (`Manifold_Gerb_LedFix`) too, so F-029's "passes" was wrong. MIDI OUT's fault current is R5-030 |
| F-030 long, thin line-level runs | **Reduced; the long run moved to the headphone side.** AUDIO_OUT 70.9/72.4 mm (rev-1: 285/277 mm); AUDIO_IN 140.7 mm (213); the whole mic chain 93.0 mm, of which 53.0 mm is U4's output to the Seed (rev-1's "mic return": 171 mm); all 0.2–0.3 mm wide, apart from U4's 0.10 mm fanout (R5-002). Headphone level 175.6/179.2 mm → R5-032 |
| F-031 TPA6110A2 without ≥ 10 µF bulk | **Not present on V5:** C29 100 µF aluminium at 13.0 mm, plus C5 100 nF at 5.65 mm. **Still present on the built V4.1**, which has only C5 |

## Handoffs

- **Firmware (final report):**
  - Display SCLK ≤ 3.33 MHz.
  - Internal pull-ups and debouncing on the six switch inputs.
  - Audio output ≤ −2 dBFS (R5-029).
  - USB with VBUS sensing off.
  - Card detect can't be read (F-022).
- **Pass 6:**
  - Room at J6 for the sleeve fix (R5-028).
  - Placing U3, C6/C7 and R22/R23 next to J5 (R5-032): what the outline and the jack row allow.
- **Any V6 re-review:** the R5-028 fix, and C4's ground (R5-003). The eq. 6 start-up rule passes only once C4 is grounded.

## Questions

- **Q-R5-9 (new): on the built V4.1 boards:**
  - (a) Has MIDI IN been used with mains-powered or audio-connected gear? Is there hum or noise when the MIDI cable is plugged in?
  - (b) Has P2's USB-C port been used for data, so that it enumerates on a computer?
  - (c) Does the headphone output (J7 on V4.1) distort near full volume?

  The answers turn R5-028, F-028 and R5-029 from paper findings into build history.
