# Pass 2 — Power Distribution Report (Rev5)
**Date:** 2026-12-07 · **Checked:** topology from the Rev5 schematic netlist, copper from the Rev5 pcb = V5 Gerbers (one truth, R5-001), with the built V4.1 Gerbers alongside (SOURCE_OF_TRUTH §8.1) · **Thresholds:** the datasheets in `rev5/datasheets/` (list, sources and sha256 in its README), IPC-2221 computed. Page numbers are PDF pages of those copies.

Classes and status follow SOURCE_OF_TRUTH §4. Findings are in `FINDINGS.md` (R5-019 to R5-023 are new).

**LED part.** The schematic and pcb call LED1/LED2 `CLS6B-FKW`. The user confirmed on 2026-12-07 that the boards use **Würth 150505M173300** (WL-SFTW, 5050 PLCC6, DigiKey 732-12000-ND) and supplied its datasheet. Every LED verdict below is for the Würth part; R5-019 covers the naming mismatch. The user also supplied a Cree CLQ6A-FKW datasheet; it isn't the fitted part and isn't used here.

## Method: two independent measurements

| # | Method | Reads | Script |
|---|---|---|---|
| A | Schematic netlist (kicad-cli) for topology; pcbnew for every track, via, pad and the GND zone fill. Copper graph per net, lowest-resistance path from each rail's source pad to every pad on the rail | `rev5/WavetableController.kicad_sch`, `.kicad_pcb` | `pass2/pass2_power.py` |
| B | Gerber X2 + drill only: nets and pad names from the `%TO` attributes, no pcbnew and no schematic. Same paths, pad centres, pour spokes and LED-chain nets. Run on V5 **and on the built V4.1 set** | `rev5/ManifoldGerbs_V5/`, `rev5/prior_V4.1/ManifoldGerbs_V4.1/` | `pass2/pass2_gerber.py` (reader shared with Pass 1, moved to `gerber_x2.py`; Pass 1 output re-checked identical) |

`pass2/pass2_crosscheck.py` compares A, B-V5 and B-V4.1 (`pass2/results/crosscheck.md`). There were **21 rows and 0 disagreements**:
- 16 nets: copper length per layer, narrowest width and via count.
- 62 copper paths, agreeing within 0.01 mΩ.
- 22 cap-to-pin distances (max difference 0.0009 mm).
- 115 pad-to-pour connections with identical spoke counts.
- 6 of 6 LED chains re-derived from Gerber pad nets.

`pass2/run_pass2.sh` rebuilds `pass2/results/` in about 5 s.

**Copper model:** 35 µm (1 oz, job file), ρ = 1.72 × 10⁻⁸ Ω·m (0.491 mΩ/□), via barrel 25 µm. Pads and the GND pour count as zero resistance. Current capacity is IPC-2221 external, ΔT = 10 °C (0.10 mm → 0.45 A, 0.20 mm → 0.74 A, 0.30 mm → 1.00 A, 0.50 mm → 1.45 A).

## Rail map (schematic netlist; pcb pad membership identical on all 16 power nets and 24 LED-drive nets)

```
J1 barrel ─ SW1 ─┐
                 D2–D5 1N5817W bridge ─ C14 100n ─ FB3 ─ FB4 ─ FB5 ─ C15 100µ/C16 100n ─ FB6 ─ /+9V_FLAG (C25 10µ)
                                                                                                 │
   /+9V_FLAG ─┬─ R29 3R3 ─ C17 100µ ─ R30 3R3 ─ /DSY_VIN (C18 100µ) ─ A1.39 Daisy Seed3 VIN
              ├─ U6 TPS62172 VIN+EN ─ SW ─ L1 2.2µH ─ /+3V3_OLED (C26 22µ, C23 100n, C24 100µ; VOS, PG pull-up R33) ─ J8.2 NHD VDD
              └─ R21/R25/R26/R28 390R, R24/R27 510R ─ LED1/LED2 anodes (pads 2/4/6) ; cathodes (1/3/5) ─ Q1–Q6 C, E = GND
A1.38 3V3_D ─ /+3V3_D: P1 SD VDD (C27 100n, C28 10µ), U1 H11L1 VCC (C1 100n), SD pull-ups R7–R11 47K, R31/R32/R34/R41 10k, R4, R6
A1.21 3V3_A ─ /+3V3_A: U3 TPA6110A2 VDD (C5 100n, C29 100µ), U4.10 GAIN; FB2 ─ Net-(U4-VDD): U4 VDD + ~SHDN (C13 2.2µ)
P2 VBUS ─ /+5V_USB ─ U2 only (USB is data-only by design, §8.4)
```

The input chain follows the Seed3's own +9 V reference circuit (Seed3 p11 Fig. 1.1): ferrite chain, 100 µF + 100 nF, a series diode (here a bridge), then two 3R3/100 µF stages to DSY_VIN.

## Datasheet checks

| Check | Board (measured) | Datasheet | Verdict |
|---|---|---|---|
| Daisy VIN range | DSY_VIN ≥ 4.52 V even at 0.5 A Daisy draw (budget below) | VIN 4–17 V (Seed3 p4 Table 1, p7) | OK |
| AGND ↔ DGND | A1.20 and A1.40 both on GND | "AGND must be connected to DGND" (Seed3 p12) | OK (F-021) |
| SD pull-ups | 47K on CMD, D0–D3; none on CLK | "47K pullup resistors necessary, except" CLK (Seed3 p33 Fig. 5.1) | OK (F-021) |
| R29/R30 | 3.3 Ω, 2512, 1 W (BOM C2960677); 0.13 W each at 0.2 A | 3.3 Ω "of suitable power rating (1/4 W)" (Seed3 p12) | OK; 1 W up to 0.55 A |
| Bridge D2–D5 | ≤ 0.77 A total in the worst case below | 1N5817W: VRRM 20 V, IF(AV) 1 A, VF ≤ 0.45 V at 1 A (p1) | OK |
| Ferrites FB3–FB6 (in series) | same current | BLM18PG121SN1: 2000 mA, 0.05 Ω (Murata catalogue p5, p15) | OK |
| U6 input range | /+9V_FLAG 7.9–9.0 V | 3–17 V (TPS6217x p1, p5) | OK |
| U6 load | NHD-2.7-12864WDW3 IDD 345 typ / **375 max mA** at 3.3 V, 100 % on (NHD p7, default jumpers, p6) | 500 mA continuous (TPS6217x p1, p7) | OK, 75 % of rating |
| L1 | Inductor peak at full load 0.57 A (ripple 0.39 A at 8 V in, 2.25 MHz); at current limit ≤ 1.35 A | DFE201610P-2R2M: 2.2 µH, 168 mΩ, rated 2.0 A (−30 % L) / 1.4 A (temperature rise) (Murata p2); TPS ILIMF 0.85–1.35 A (p5) | OK: saturation rating above the switch's current limit |
| Output filter | 2.2 µH with C26 22 µF X5R 25 V 0805 (+ C24 100 µF electrolytic, C23 100 nF at the display) | Table 2: 2.2 µH + 22 µF is "the standard value", combinations up to 200 µF proven (p13) | OK. The electrolytic is outside the ceramic-only table; its ESR isolates it at 2.25 MHz, so the 22 µF ceramic sets the loop (JUDGMENT) |
| Input cap | C25 10 µF X5R 25 V 0805 | TI's own BOM: 10 µF, 25 V, ceramic, 0805 (p16) | OK (same part class) |
| FB, EN, PG | FB → GND; EN → VIN; PG → R33 100k → VOS | "connect FB to AGND on fixed output voltage versions" (p3, p13); EN rated to VIN + 0.3 V (p4); PG pull-up to any voltage below 7 V, sinks 2 mA (p9) | OK |
| Exposed pad | U6.9 on GND | "Must be connected to AGND" (p3) | OK; thermally relieved, see R5-022 |
| Start-up | 25 mV/µs into 122 µF asks 3.05 A | Soft start 25 mV/µs (p10); current limit is cycle-by-cycle, no hiccup (p8 §8.3.2) | OK: start-up is current-limited (≈0.4 ms instead of 0.13 ms), not a fault (JUDGMENT) |
| U6 layout | See R5-022 | §11.1 (p25) | **JUDGMENT, R5-022** |
| Display supply at J8 | L1 → J8.2: 41.3 mm, 43 mΩ, narrowest 0.20 mm → 16 mV drop at 375 mA; 0.20 mm carries 0.74 A | VDD 3.0–3.5 V (NHD p7) | OK |
| J8 unconnected pins | 3, 9, 15, 18 open | 3, 15: "No Connect by default"; 9: "No Connect"; 18: /SHDN "internally pulled HIGH" (NHD p5) | OK, closes the J8 part of R5-007 |
| Daisy 3V3 outputs | Loads above | "+3V3 (output only)", no current rating published (Seed3 p7) | Unverifiable, as in rev-1 F-021 |

## LED drive (R5-019, R5-020, R5-021)

Würth 150505M173300 (p1): pin 1 B−, 2 B+, 3 R−, 4 R+, 5 G−, 6 G+ (− cathode, + anode); IF 30 mA, VREV 5 V, PDiss R 72 / G 102 / B 102 mW. VF at 20 mA, typ/max (p2): R 2.0/2.4 V, G 3.2/3.4 V, B 3.2/3.4 V.

Each die's chain, from both the schematic netlist and the Gerber pad nets (V5 and V4.1 identical):

/+9V_FLAG → anode resistor → LED even pad (anode) → die → LED odd pad (cathode) → MMBT3904 collector, emitter to GND. Base: GPIO → 1 kΩ.

| Die | Anode R | Q | GPIO net → Daisy pin (STM32) | Polarity | IF (mA) | R dissipation (mW, rating 100) | LED (mW) | IB (mA) |
|---|---|---|---|---|---|---|---|---|
| LED1 B | R21 390 | Q1 | /LED_1_B → 25 (PA7, 3.3 V-only) | forward | 11.3–14.9 | 50–86 | ≤ 51 / 102 | 1.95–3.3 |
| LED1 R | R24 510 | Q2 | /LED_1_R → 27 (PC1) | forward | 10.6–13.7 | 57–**96** | ≤ 33 / 72 | 1.95–3.3 |
| LED1 G | R25 390 | Q3 | /LED_1_G → 26 (PA6) | forward | 11.3–14.9 | 50–86 | ≤ 51 / 102 | 1.95–3.3 |
| LED2 B | R26 390 | Q4 | /LED_2_B → 30 (PA4, 3.3 V-only) | forward | 11.3–14.9 | 50–86 | ≤ 51 / 102 | 1.95–3.3 |
| LED2 R | R27 510 | Q5 | /LED_2_R → 24 (PB1, 3.3 V-only) | forward | 10.6–13.7 | 57–**96** | ≤ 33 / 72 | 1.95–3.3 |
| LED2 G | R28 390 | Q6 | /LED_2_G → 31 (PA1) | forward | 11.3–14.9 | 50–86 | ≤ 51 / 102 | 1.95–3.3 |

Bounds used for the IF range:

| Bound | /+9V_FLAG | VF | VCE |
|---|---|---|---|
| Low | 8.1 V (9.0 V in, bridge 0.9 V) | max | 0.3 V |
| High | 9.0 V | typ | 0 |

The Würth datasheet gives no minimum VF. With VF = 0, IF still stays ≤ 23.1 mA (B/G) and 17.6 mA (R), below 30 mA.

- **Colours and polarity are right** with the Würth part. The resistor values agree: 510 Ω sits on the red anodes, where VF is lowest. The GPIO net names match the Würth colours (R5-020).
- **Transistors:** MMBT3904 VCE(sat) ≤ 0.3 V and VBE(sat) ≤ 0.95 V at 50 mA / 5 mA, hFE ≥ 100 at 10 mA (JSCJ p1). The forced gain is ≤ 7.6, under the datasheet's 10:1 saturation condition, so the transistors saturate.
- **GPIO current** is ≤ 3.3 mA per pin and ≤ 20 mA for all six, against STM32H750 IIO 20 mA per pin and 140 mA total (DS12556 p94 Table 10). VOH is specified at 8 mA (p129).
- **The 3.3 V-only pins (24, 25, 30)** only ever see a base node clamped at VBE. The collector-base junction is reverse-biased whenever +9 V is on the collector, and its leakage is ICBO ≤ 100 nA (JSCJ p1). No path lifts the pin above VDD, which is the condition STM32 Table 10 note 3 sets for injection (PA4 allows none). **F-018's mechanism is gone.**
- **Resistor margin (R5-021).** The 0603 resistors are rated 100 mW (BOM C23151/C23193):
  - The 510 Ω red resistors reach 96 mW at 9.0 V and 100 mW once /+9V_FLAG reaches 9.14 V.
  - The 390 Ω resistors reach 100 mW at 9.45 V.
  - This only matters for a die held fully on; PWM dimming lowers it.

## Input current budget (`pass2/results/pcbnew/input_budget.csv`)

Worst case: display 375 mA at η = 0.85 (TPS Fig. 13 reads ~88 % at 0.5 A, 8–9 V in, p17), all six dies on at IF_high, bridge 0.9 V, ferrites 0.2 Ω, 91 mΩ of input copper. The Seed3 publishes no VIN current, so the Daisy is a parameter.

| Daisy VIN draw | U6 input | LEDs | Total input | /+9V_FLAG ≥ | DSY_VIN ≥ | R29/R30 each |
|---|---|---|---|---|---|---|
| 0.1 A | 0.18 A | 0.087 A | 0.37 A | 7.99 V | 7.32 V | 0.03 W |
| 0.2 A | 0.18 A | 0.087 A | 0.47 A | 7.96 V | 6.62 V | 0.13 W |
| 0.3 A | 0.18 A | 0.087 A | 0.57 A | 7.93 V | 5.92 V | 0.30 W |
| 0.5 A | 0.19 A | 0.087 A | 0.77 A | 7.88 V | 4.52 V | 0.83 W |

These are the limits as the Daisy's draw rises:

| Limit | Reached at a Daisy draw of |
|---|---|
| Narrowest input copper reaches its ΔT 10 °C capacity (0.74 A) | **0.48 A** (R5-023) |
| R29/R30 reach 1 W | 0.55 A |
| DSY_VIN falls to 4 V | 0.59 A |

The narrowest input copper is 5.72 mm of 0.20 mm track on `Net-(C15-Pad1)`, between FB5/C15 and FB6.

## Copper on each rail (both methods; identical on V4.1 except where noted)

| Rail | Track (F / B mm) | Narrowest | Key path (source → load): length, resistance |
|---|---|---|---|
| Input (`J1` → `FB6`) | 7 nets | 0.20 (FB5 → FB6, 5.72 mm) | 91 mΩ copper round trip |
| /+9V_FLAG | 57.5 / 60.2 | 0.20 (FB6 → R29, 5.4 mm; into U6.2, 4.1 mm) | FB6 → U6.2 104.9 mm, 114 mΩ, 4 vias; FB6 → R29 5.4 mm, 13 mΩ |
| /DSY_VIN | 52.6 / 24.5 | 0.50 | R30 → A1.39 75.9 mm, 78 mΩ, 3 vias |
| Net-(U6-SW) | 0 / 4.9 | 0.20 | U6.7 → L1.1 4.9 mm, 12 mΩ |
| /+3V3_OLED | 4.0 / 50.9 | 0.20 | L1.2 → J8.2 41.3 mm, 43 mΩ |
| /+3V3_D | 212.6 / 110.0 | 0.20 (0.12 mm stub); every path ≥ 0.30 | A1.38 → P1.4 (SD) 50.4 mm, 84 mΩ; → U1.6 226 mm, 379 mΩ (V4.1: B.Cu 115.0 mm) |
| /+3V3_A | 49.4 / 23.4 | 0.10 (only to U4.10 GAIN) | A1.21 → U3.6 44.4 mm, 49 mΩ (V4.1: no C29, shorter) |
| Net-(U4-VDD) | 1.8 / 10.2 | 0.10 | FB2 → U4.5 9.3 mm, 48 mΩ |

**Pass 1 handoff (/+3V3_A neck, R5-002):** the 0.10 mm neck (4.83 mm) reaches only U4 pin 10, which the schematic names GAIN. U4's supply (pin 5 VDD, pin 2 ~SHDN) is on `Net-(U4-VDD)` behind FB2. So no supply current crosses the /+3V3_A neck. `Net-(U4-VDD)` itself has 0.10 mm segments (0.45 A capacity) carrying only U4's supply current. Confirming the GAIN pin's input current and U4's supply current needs the MAX9814 datasheet; analog.com refused the fetch on 2026-12-07, so that moves to Pass 5.

## Decoupling (power pin → nearest capacitor on the same net, centre to centre; both methods)

| Pin | Nearest | Distance (copper path) | Rev-1 |
|---|---|---|---|
| U6.2 VIN | C25 10 µF | 4.85 mm (6.7 mm, 0.20 mm wide) | new |
| U6.6 VOS / L1.2 | C26 22 µF | 5.89 / 4.99 mm | new |
| J8.2 display VDD | C23 100 nF; C24 100 µF | 5.33 mm; 9.16 mm | new |
| P1.4 SD VDD | **C28 10 µF; C27 100 nF** | **5.24 mm; 6.92 mm** | none within 109.5 mm (F-019) |
| U1.6 H11L1 | C1 100 nF | 8.57 mm | the rail's only cap in rev-1 |
| U3.6 TPA6110A2 VDD | C5 100 nF; C29 100 µF | 5.65 mm; 13.03 mm | C29 new in V5 (Pass 5, F-031) |
| U4.5 MAX9814 VDD | C13 2.2 µF | 5.67 mm | — |
| A1.39 Daisy VIN | C18 100 µF | 45.4 mm (the filter's output cap, at R30; the Seed3 has its own input caps, p10) | — |

## GND thermals (R5-004)

Zone settings: thermal gap 0.5 mm, spoke 0.5 mm (1.45 A each by IPC-2221).

**Spoke counts.** Spokes were counted geometrically from KiCad's fill (method A) and from the Gerber pour polygons (method B). Both give the same count on every one of the 115 pad-layer connections. 16 pads have one spoke:
- **The 10 KiCad DRC flagged:** C9.1, C10.1, C28.1, P2.A12, P2.B1, R18.1, TAC_SHIFT_R1.1, TAC_SWITCH_1.3, U1.5, U3.3.
- **6 more that DRC accepts** because a GND track also leaves the pad (into the pour, or to U3's exposed pad):
  - U2.2, U3.2, U4.7
  - U6.1 PGND, U6.4 AGND, U6.5 FB, each with a 0.10 mm stub.

The same pads are on V4.1, except TAC_SHIFT_R1.1, which moved in V5.

**Per pad, the current is small**:
- Decoupler returns: C9, C10, C28.
- Logic and switch returns: R18, the TAC switches, U3.3 (SHDN tied low; polarity → Pass 5).
- The opto output: U1.5.
- USB-C GND, which is data-only.

Every one is far below one spoke's capacity, so one spoke is electrically adequate for all of them. **The exception is U6.1 PGND**, which carries the buck's switching return; it is part of R5-022. R5-004 is closed as acceptable.

## Rev-1 carry-forward checks (two methods each)

- **F-001 / F-018 (LEDs reverse-biased; 9 V towards 3.3 V-only pins): not present.** The LEDs are driven forward through NPN low-side switches, and no GPIO sees anything above VBE (R5-020). Same circuit on the built V4.1 boards (pad nets identical).
- **F-019 (+3V3_D: no local cap at the SD card, 0.1 mm trunk): not present.**
  - The SD card has C28 10 µF at 5.24 mm and C27 100 nF at 6.92 mm.
  - Every copper path from A1.38 is ≥ 0.30 mm wide (rev-1 0.10 mm).
  - A1.38 → P1.4 is 84 mΩ (rev-1 ≈ 0.5 Ω).
- **F-020 (10 Ω OLED damper only in the pcb): not present.** There's no `/OLED_HOT` net, the display is on its own U6 rail, and pin membership of all 16 power nets is identical in the schematic and the pcb, so no board-only part sits on a power net.
- **F-021 (power passes): passes again against the Seed3 datasheet:**
  - VIN range.
  - AGND/DGND tie.
  - SD pull-ups.
  - The input filter follows Seed3 Fig. 1.1.
  - The Seed3 still publishes no 3V3 output current, so 3V3 loads stay unverifiable.

## Handoffs

- **Pass 4:** the BOM's LED line, if JLCPCB is to fit the LEDs (Q-R5-3), must name the Würth 150505M173300, not the schematic's CLS6B-FKW (R5-019, R5-009).
- **Pass 5:**
  - The MAX9814 datasheet: GAIN pin input and supply current.
  - TPA6110A2 SHDN tied to GND: polarity.
  - The NHD interface pins: R/W and E on GND, BS0/BS1 (NHD p5, p6).
  - F-031 now that C29 exists.
- **Pass 6:**
  - LED land pattern against Würth's recommended pattern. The board has 2.0 × 1.1 mm pads at 1.7 mm pitch, columns at ±2.4 mm. Würth recommends 2.8 × 1.0 mm at 1.5 mm pitch, columns at ±2.2 mm, for leads at 1.5 mm pitch (p1). The outer leads sit 0.2 mm off their pad centres, with 0.8 of 0.9 mm of lead on the pad.
  - The silk/fab pin-1 mark against Würth's cathode mark at pin 1.
  - U6 exposed-pad thermal relief (R5-022).

## New questions for Trey

- **Q-R5-6:** On the built V4.1 boards, does the display run without visible noise or flicker, and has anyone looked at /+3V3_OLED or /+9V_FLAG ripple? The U6 layout (R5-022) is the same on V4.1, so this is the evidence that settles it.
- **Q-R5-7:** Which barrel adapter is used? Is it regulated 9 V, and what does it read unloaded? The 510 Ω LED resistors pass 100 mW once /+9V_FLAG exceeds 9.14 V (R5-021).
