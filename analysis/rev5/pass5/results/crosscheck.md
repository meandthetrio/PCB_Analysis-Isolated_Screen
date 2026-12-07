## Circuit rows

| Item | Method A: schematic + pcbnew | Method B: Gerber X2 + BOM/catalogue (V5) | agree? | Built V4.1 (method B, no values) |
|---|---|---|---|---|
| J8.4 D/C | ok: /DC_SPI: A1.28, J8.4; Seed pin = PC4 GPIO (3.3 V-only) | ok: /DC_SPI: A1.28, J8.4; Seed pin = PC4 GPIO (3.3 V-only) | yes | same as V5 |
| J8.7 SCLK | ok: /SCLK_SPI: A1.9, J8.7; Seed pin = PG11 SPI1_SCK | ok: /SCLK_SPI: A1.9, J8.7; Seed pin = PG11 SPI1_SCK | yes | same as V5 |
| J8.8 SDIN | ok: /SD_IN_SPI: A1.11, J8.8; Seed pin = PB5 SPI1_MOSI | ok: /SD_IN_SPI: A1.11, J8.8; Seed pin = PB5 SPI1_MOSI | yes | same as V5 |
| J8.16 /RES | ok: /RES_SPI: A1.1, J8.16; Seed pin = PB12 GPIO | ok: /RES_SPI: A1.1, J8.16; Seed pin = PB12 GPIO | yes | same as V5 |
| J8.17 /CS | ok: /CS_SPI: A1.8, J8.17; Seed pin = PG10 SPI1_NSS | ok: /CS_SPI: A1.8, J8.17; Seed pin = PG10 SPI1_NSS | yes | same as V5 |
| J8 straps vs the NHD serial pin table | ok: GND: 1,5,6,10,11,12,13,14,19,20; open: 3,9,15,18; pin 2: /+3V3_OLED | ok: GND: 1,5,6,10,11,12,13,14,19,20; open: 3,9,15,18; pin 2: /+3V3_OLED | yes | same as V5 |
| MIDI OUT J3 (TRS type A: T = DIN 5, R = DIN 4, S = DIN 2) | ok: J3.T → [Net-(J3-PadT)] R1 → [/USART1_TX] A1.14; J3.R → [Net-(J3-PadR)] R4 → [/+3V3_D] 16 pads; J3.S = GND | ok: J3.T → [Net-(J3-PadT)] R1 → [/USART1_TX] A1.14; J3.R → [Net-(J3-PadR)] R4 → [/+3V3_D] 16 pads; J3.S = GND | yes | same as V5 |
| MIDI OUT resistors (RA = R4, RC = R1) and loop current | ok: RA 33 Ω, RC 10 Ω; into a CA-033 receiver 7.22 mA nominal (VF 1.4 V), 4.472 mA worst case | ok: RA 33 Ω, RC 10 Ω; into a CA-033 receiver 7.22 mA nominal (VF 1.4 V), 4.472 mA worst case | yes | n/a: values not known |
| R4 (RA) with DIN 4 shorted to ground | n/a: 111 mA, 0.383 W in R4 | ok: 111 mA, 0.383 W in R4 *(R4 rated 0.5 W)* | B only (no rating in the schematic) | row not produced (values unknown) |
| R1 (RC) power rating | n/a: RC = R1 10 Ω | JUDGMENT: RC = R1 10 Ω *(R1 rated 0.1 W)* | B only (no rating in the schematic) | row not produced (values unknown) |
| Seed pin 14 (TX) under a cable fault, RC driven straight from the pin | JUDGMENT: tip-ring short, TX low: 85 mA into the pin; tip-sleeve short, TX high: up to 365 mA (limited only by the pin driver); pin limit 20 mA | JUDGMENT: tip-ring short, TX low: 85 mA into the pin; tip-sleeve short, TX high: up to 365 mA (limited only by the pin driver); pin limit 20 mA | yes | row not produced (values unknown) |
| MIDI IN J6 → U1 LED (pin 1 anode, pin 2 cathode) | ok: J6.R → [/MIDI_IN_RING] R2 → [Net-(R2-Pad2)] R5 → [Net-(D1-K)] D1.1, U1.1; J6.T → [/MIDI_IN_TIP] R3 → [Net-(D1-A)] D1.2, U1.2 | ok: J6.R → [/MIDI_IN_RING] R2 → [Net-(R2-Pad2)] R5 → [Net-(D1-K)] D1.1, U1.1; J6.T → [/MIDI_IN_TIP] R3 → [Net-(D1-A)] D1.2, U1.2 | yes | same as V5 |
| D1 across the opto LED | ok: D1.1 (K) on Net-(D1-K) with U1.1; D1.2 (A) on Net-(D1-A) with U1.2 | ok: D1.1 (K) on Net-(D1-K) with U1.1; D1.2 (A) on Net-(D1-A) with U1.2 | yes | same as V5 |
| J6 sleeve (DIN pin 2) on the receiver | VIOLATION: J6.S = GND | VIOLATION: J6.S = GND | yes | same as V5 |
| U1 VCC (pin 6), GND (pin 5), pin 3 | ok: U1.6 = /+3V3_D; U1.5 = GND; U1.3 = open | ok: U1.6 = /+3V3_D; U1.5 = GND; U1.3 = open | yes | same as V5 |
| U1 output (pin 4) | ok: /USART1_RX: A1.15, R6.1, U1.4; pull-up R6 to /+3V3_D | ok: /USART1_RX: A1.15, R6.1, U1.4; pull-up R6 to /+3V3_D | yes | same as V5 |
| U1 LED current from CA-033 senders | ok: receiver series 220 Ω; worst case 4.33 mA (5 V sender), 5.92 mA (3.3 V sender); need 1.76 mA; 5.5 V with no sender resistance 22.7 mA (limit 30 mA) | ok: receiver series 220 Ω; worst case 4.33 mA (5 V sender), 5.92 mA (3.3 V sender); need 1.76 mA; 5.5 V with no sender resistance 22.7 mA (limit 30 mA) | yes | row not produced (values unknown) |
| U1 output current through R6 | ok: R6 270 Ω: 12.2 mA when low | ok: R6 270 Ω: 12.2 mA when low | yes | row not produced (values unknown) |
| Nearest capacitor on U1 VCC's net to U1.6 | info: C1 100 nF at 8.57 mm (pad centres) | info: C1 100 nF at 8.57 mm (pad centres) | yes | info: C1 ? at 8.57 mm (pad centres) |
| Audio out L: Seed → C2 → R12 → U3 → C6 → jack | ok: A1.18 → [AUDIO_OUT_L] C2 → [Net-(C2-Pad2)] R12 → [Net-(U3-IN1-)] R14.1, U3.8; R14 between Net-(U3-IN1-) and Net-(U3-VO1); U3.7 → [Net-(U3-VO1) +R14.2] C6 → [HEADPHONE_OUT_L] J5.T, R22.1 | ok: A1.18 → [AUDIO_OUT_L] C2 → [Net-(C2-Pad2)] R12 → [Net-(U3-IN1-)] R14.1, U3.8; R14 between Net-(U3-IN1-) and Net-(U3-VO1); U3.7 → [Net-(U3-VO1) +R14.2] C6 → [HEADPHONE_OUT_L] J5.T, R22.1 | yes | NO: A1.18 → [AUDIO_OUT_L: C2 NOT FOUND]; R14 between Net-(U3-IN1-) and Net-(U3-VO1); U3.7 → [Net-(U3-VO1) +R14.2] C6 → [HEADPHONE_OUT_L] J7.T, R22.1 |
| C6 polarity | ok: C6 pad 1 on Net-(U3-VO1) (U3 output, DC at VDD/2); other pad to the jack at 0 V | ok: C6 pad 1 on Net-(U3-VO1) (U3 output, DC at VDD/2); other pad to the jack at 0 V | yes | same as V5 |
| Audio out L: gain, corners, start-up rule | ok: gain −1; input corner 15.4 Hz; output corner 45.2 Hz (16 Ω), 22.6 Hz (32 Ω); C4·230 kΩ = 23.0 ms vs Ci·Ri = 10.34 ms; Ci·Ri / (RL·C(C)) = 2.94 (16 Ω), 1.47 (32 Ω) | ok: gain −1; input corner 15.4 Hz; output corner 45.2 Hz (16 Ω), 22.6 Hz (32 Ω); C4·230 kΩ = 23.0 ms vs Ci·Ri = 10.34 ms; Ci·Ri / (RL·C(C)) = 2.94 (16 Ω), 1.47 (32 Ω) | yes | row not produced (values unknown) |
| Audio out L: U3 swing at full scale | JUDGMENT: Seed full scale 2.83 Vpp × 1 = 2.83 Vpp vs 2.3 Vpp: clips above -1.8 dBFS | JUDGMENT: Seed full scale 2.83 Vpp × 1 = 2.83 Vpp vs 2.3 Vpp: clips above -1.8 dBFS | yes | row not produced (values unknown) |
| Audio out R: Seed → C3 → R13 → U3 → C7 → jack | ok: A1.19 → [AUDIO_OUT_R] C3 → [Net-(C3-Pad2)] R13 → [Net-(U3-IN2-)] R15.1, U3.4; R15 between Net-(U3-IN2-) and Net-(U3-VO2); U3.5 → [Net-(U3-VO2) +R15.2] C7 → [HEADPHONE_OUT_R] J5.R, R23.2 | ok: A1.19 → [AUDIO_OUT_R] C3 → [Net-(C3-Pad2)] R13 → [Net-(U3-IN2-)] R15.1, U3.4; R15 between Net-(U3-IN2-) and Net-(U3-VO2); U3.5 → [Net-(U3-VO2) +R15.2] C7 → [HEADPHONE_OUT_R] J5.R, R23.2 | yes | NO: A1.19 → [AUDIO_OUT_R: C3 NOT FOUND]; R15 between Net-(U3-IN2-) and Net-(U3-VO2); U3.5 → [Net-(U3-VO2) +R15.2] C7 → [HEADPHONE_OUT_R] J7.R, R23.2 |
| C7 polarity | ok: C7 pad 1 on Net-(U3-VO2) (U3 output, DC at VDD/2); other pad to the jack at 0 V | ok: C7 pad 1 on Net-(U3-VO2) (U3 output, DC at VDD/2); other pad to the jack at 0 V | yes | same as V5 |
| Audio out R: gain, corners, start-up rule | ok: gain −1; input corner 15.4 Hz; output corner 45.2 Hz (16 Ω), 22.6 Hz (32 Ω); C4·230 kΩ = 23.0 ms vs Ci·Ri = 10.34 ms; Ci·Ri / (RL·C(C)) = 2.94 (16 Ω), 1.47 (32 Ω) | ok: gain −1; input corner 15.4 Hz; output corner 45.2 Hz (16 Ω), 22.6 Hz (32 Ω); C4·230 kΩ = 23.0 ms vs Ci·Ri = 10.34 ms; Ci·Ri / (RL·C(C)) = 2.94 (16 Ω), 1.47 (32 Ω) | yes | row not produced (values unknown) |
| Audio out R: U3 swing at full scale | JUDGMENT: Seed full scale 2.83 Vpp × 1 = 2.83 Vpp vs 2.3 Vpp: clips above -1.8 dBFS | JUDGMENT: Seed full scale 2.83 Vpp × 1 = 2.83 Vpp vs 2.3 Vpp: clips above -1.8 dBFS | yes | row not produced (values unknown) |
| U3 BYPASS (pin 1) | ok: Net-(U3-BYPASS): C4.1, U3.1; C4 between Net-(U3-BYPASS) and GND | ok: Net-(U3-BYPASS): C4.1, U3.1; C4 between Net-(U3-BYPASS) and GND | yes | same as V5 |
| Capacitors on U3 VDD (/+3V3_A) to GND (F-031) | ok: C5 100 nF at 5.65 mm; C29 100 µF at 13.02 mm | ok: C5 100 nF at 5.65 mm; C29 100 µF at 13.02 mm | yes | n/a: C5 ? at 5.65 mm |
| Audio in J4 | ok: J4.T AUDIO_IN_L: A1.16, J4.T; J4.R = GND; J4.S = GND | ok: J4.T AUDIO_IN_L: A1.16, J4.T; J4.R = GND; J4.S = GND | yes | same as V5 |
| J4 ring | JUDGMENT: J4.R = GND | JUDGMENT: J4.R = GND | yes | same as V5 |
| Mic capsule → U4 → Seed pin 17 | ok: MK1.2 → [/MIC_HOT +R20.1] C11 → [Net-(U4-MICIN)] U4.8; U4.13 → [Net-(U4-MICBIAS) +R19.1] R20 → [/MIC_HOT] C11.1, MK1.2; U4.6 → [Net-(U4-MICOUT)] C12 → [AUDIO_MIC_IN_R] A1.17; MK1.1 = GND | ok: MK1.2 → [/MIC_HOT +R20.1] C11 → [Net-(U4-MICIN)] U4.8; U4.13 → [Net-(U4-MICBIAS) +R19.1] R20 → [/MIC_HOT] C11.1, MK1.2; U4.6 → [Net-(U4-MICOUT)] C12 → [AUDIO_MIC_IN_R] A1.17; MK1.1 = GND | yes | same as V5 |
| U4 A/R, GAIN, SHDN | ok: A/R (9) = GND; GAIN (10) = /+3V3_A; SHDN (2) = Net-(U4-VDD); VDD (5) = Net-(U4-VDD) → A/R 1:500, gain 40 dB, enabled | ok: A/R (9) = GND; GAIN (10) = /+3V3_A; SHDN (2) = Net-(U4-VDD); VDD (5) = Net-(U4-VDD) → A/R 1:500, gain 40 dB, enabled | yes | same as V5 |
| U4 TH divider and CT, CG, BIAS, VDD capacitors | ok: R19 Net-(U4-MICBIAS) – Net-(U4-TH); R18 GND – Net-(U4-TH); C8 Net-(U4-CT)–GND; C9 Net-(U4-CG)–GND; C10 Net-(U4-BIAS)–GND; C13 Net-(U4-VDD)–GND | ok: R19 Net-(U4-MICBIAS) – Net-(U4-TH); R18 GND – Net-(U4-TH); C8 Net-(U4-CT)–GND; C9 Net-(U4-CG)–GND; C10 Net-(U4-BIAS)–GND; C13 Net-(U4-VDD)–GND | yes | same as V5 |
| U4 threshold, timing, input corner | ok: VTH 0.80 V → output clamp 1.60 Vpp (Seed input 3.6 Vpp); attack 0.24 ms, release 120 ms; input corner 15.9 Hz; BIAS cap 470 nF, VDD cap 2.2 µF, CG 2.2 µF, output cap 4.7 µF, R20 2.2 kΩ | ok: VTH 0.80 V → output clamp 1.60 Vpp (Seed input 3.6 Vpp); attack 0.24 ms, release 120 ms; input corner 15.9 Hz; BIAS cap 470 nF, VDD cap 2.2 µF, CG 2.2 µF, output cap 4.7 µF, R20 2.2 kΩ | yes | row not produced (values unknown) |
| U4 supply | ok: FB2 between /+3V3_A and Net-(U4-VDD); C13 2.2 µF at 5.67 mm | ok: FB2 between /+3V3_A and Net-(U4-VDD); C13 2.2 µF at 5.67 mm | yes | ok: FB2 between /+3V3_A and Net-(U4-VDD); C13 ? at 5.67 mm |
| USB D+: P2 → U2 → Seed | ok: /USB_IN_P: P2.A6, P2.B6, U2.3; /USB_IN_MCU_P: A1.37, U2.4; U2 pins 3/4 = I/O2/I/O2; Seed pin = PB15 USB_HS_D+; P2 pad → U2 pad 9.54 mm | ok: /USB_IN_P: P2.A6, P2.B6, U2.3; /USB_IN_MCU_P: A1.37, U2.4; U2 pins 3/4 = I/O2/I/O2; Seed pin = PB15 USB_HS_D+; P2 pad → U2 pad 9.54 mm | yes | same as V5 |
| USB D−: P2 → U2 → Seed | ok: /USB_IN_N: P2.A7, P2.B7, U2.1; /USB_IN_MCU_N: A1.36, U2.6; U2 pins 1/6 = I/O1/I/O1; Seed pin = PB14 USB_HS_D-; P2 pad → U2 pad 8.46 mm | ok: /USB_IN_N: P2.A7, P2.B7, U2.1; /USB_IN_MCU_N: A1.36, U2.6; U2 pins 1/6 = I/O1/I/O1; Seed pin = PB14 USB_HS_D-; P2 pad → U2 pad 8.46 mm | yes | same as V5 |
| U2 VBUS (pin 5), GND (pin 2) | ok: /+5V_USB: P2.A4, P2.A9, P2.B4, P2.B9, U2.5; U2.2 = GND | ok: /+5V_USB: P2.A4, P2.A9, P2.B4, P2.B9, U2.5; U2.2 = GND | yes | same as V5 |
| CC1/CC2 Rd | ok: R16 5.1 kΩ P2.A5→GND; R17 5.1 kΩ P2.B5→GND | ok: R16 5.1 kΩ P2.A5→GND; R17 5.1 kΩ P2.B5→GND *(tolerance R16 ±1%, R17 ±1%)* | yes | n/a: R16 ? P2.A5→GND; R17 ? P2.B5→GND |
| microSD P1 → Seed SDMMC1 | ok: D0 P1.7→A1.5 +R8 47 kΩ→/+3V3_D; D1 P1.8→A1.4 +R7 47 kΩ→/+3V3_D; D2 P1.1→A1.3 +R11 47 kΩ→/+3V3_D; D3 P1.2→A1.2 +R10 47 kΩ→/+3V3_D; CMD P1.3→A1.6 +R9 47 kΩ→/+3V3_D; CLK P1.5→A1.7; VDD P1.4 = /+3V3_D | ok: D0 P1.7→A1.5 +R8 47 kΩ→/+3V3_D; D1 P1.8→A1.4 +R7 47 kΩ→/+3V3_D; D2 P1.1→A1.3 +R11 47 kΩ→/+3V3_D; D3 P1.2→A1.2 +R10 47 kΩ→/+3V3_D; CMD P1.3→A1.6 +R9 47 kΩ→/+3V3_D; CLK P1.5→A1.7; VDD P1.4 = /+3V3_D | yes | ok: D0 P1.7→A1.5 +R8 ?→/+3V3_D; D1 P1.8→A1.4 +R7 ?→/+3V3_D; D2 P1.1→A1.3 +R11 ?→/+3V3_D; D3 P1.2→A1.2 +R10 ?→/+3V3_D; CMD P1.3→A1.6 +R9 ?→/+3V3_D; CLK P1.5→A1.7; VDD P1.4 = /+3V3_D |
| Card-detect switch (F-022) | JUDGMENT: P1.10 DET_A = open; P1.9 DET_B = GND | JUDGMENT: P1.10 DET_A = open; P1.9 DET_B = GND | yes | same as V5 |
| Encoder and switch inputs with external pull-ups | info: /ENCR_A R34 10 kΩ C21 10 nF τ 100 µs; /ENCR_B R41 10 kΩ C22 10 nF τ 100 µs; /ENCL_B R32 10 kΩ C20 10 nF τ 100 µs; /ENCL_A R31 10 kΩ C19 10 nF τ 100 µs | info: /ENCR_A R34 10 kΩ C21 10 nF τ 100 µs; /ENCR_B R41 10 kΩ C22 10 nF τ 100 µs; /ENCL_B R32 10 kΩ C20 10 nF τ 100 µs; /ENCL_A R31 10 kΩ C19 10 nF τ 100 µs | yes | info: /ENCR_A R34 ?; /ENCR_B R41 ?; /ENCL_B R32 ?; /ENCL_A R31 ? |
| Switch inputs with no external pull-up (firmware must enable one) | info: /TAC_SHIFT_R (A1.10); /ENCL_CLICK (A1.22); /TAC_SHIFT_L (A1.23); /ENCR_CLICK (A1.29); /TAC_SWITCH_1 (A1.34); /TAC_SWITCH_2 (A1.35) | info: /TAC_SHIFT_R (A1.10); /ENCL_CLICK (A1.22); /TAC_SHIFT_L (A1.23); /ENCR_CLICK (A1.29); /TAC_SWITCH_1 (A1.34); /TAC_SWITCH_2 (A1.35) | yes | same as V5 |
| I2C nets (F-027) | ok: 0 nets: none; Seed pins 12/13 (I2C1) carry /ENCR_A, /ENCR_B | ok: 0 nets: none; Seed pins 12/13 (I2C1) carry /ENCR_A, /ENCR_B | yes | same as V5 |
| Seed 3.3 V-only pins (24, 25, 28, 29, 30) | info: A1.24 /LED_2_R: R39.1; A1.25 /LED_1_B: R37.1; A1.28 /DC_SPI: J8.4; A1.29 /ENCR_CLICK: ENCR1.S1; A1.30 /LED_2_B: R40.1 | info: A1.24 /LED_2_R: R39.1; A1.25 /LED_1_B: R37.1; A1.28 /DC_SPI: J8.4; A1.29 /ENCR_CLICK: ENCR1.S1; A1.30 /LED_2_B: R40.1 | yes | same as V5 |

## Copper per signal net

- Method A vs method B on V5: 58 of 58 nets identical in length per layer (±0.002 mm), vias and widths; nets only in one: none
- V4.1 vs V5 (method B): nets only on V5 none; only on V4.1 ['Net-(C2-Pad1)', 'Net-(C3-Pad1)']; changed copper: /TAC_SHIFT_L 188.248 → 190.337 mm, vias 6 → 8, /TAC_SHIFT_R 190.734 → 187.395 mm, vias 6 → 6, /USB_IN_MCU_N 130.618 → 130.411 mm, vias 11 → 9, /USB_IN_MCU_P 130.204 → 130.098 mm, vias 9 → 7, AUDIO_OUT_L 205.458 → 70.889 mm, vias 3 → 3, AUDIO_OUT_R 227.509 → 72.369 mm, vias 3 → 3, HEADPHONE_OUT_L 12.112 → 175.619 mm, vias 0 → 0, HEADPHONE_OUT_R 12.112 → 179.228 mm, vias 0 → 0

| Chain (F-030 / F-028) | A length mm | A vias | B length mm | B vias | agree? |
|---|---|---|---|---|---|
| audio out L (Seed → U3 → jack) | 317.569 | 7 | 317.569 | 7 | yes |
| audio out R (Seed → U3 → jack) | 321.585 | 3 | 321.585 | 3 | yes |
| audio in (J4 → Seed) | 140.723 | 8 | 140.723 | 8 | yes |
| mic (MK1 → U4 → Seed) | 92.980 | 5 | 92.980 | 5 | yes |
| USB D+ (P2 → U2 → Seed) | 146.073 | 11 | 146.073 | 11 | yes |
| USB D− (P2 → U2 → Seed) | 144.612 | 11 | 144.612 | 11 | yes |

## Pad nets V4.1 → V5 (method B)

17 pads differ:

- C2.1: V4.1 Net-(C2-Pad1) → V5 AUDIO_OUT_L
- C29.1: V4.1 (no pad) → V5 /+3V3_A
- C29.2: V4.1 (no pad) → V5 GND
- C3.1: V4.1 Net-(C3-Pad1) → V5 AUDIO_OUT_R
- Headphones1.1: V4.1 AUDIO_OUT_L → V5 (no pad)
- Headphones1.2: V4.1 Net-(C2-Pad1) → V5 (no pad)
- Headphones1.3: V4.1 GND → V5 (no pad)
- Headphones1.4: V4.1 AUDIO_OUT_R → V5 (no pad)
- Headphones1.5: V4.1 Net-(C3-Pad1) → V5 (no pad)
- Headphones1.6: V4.1 GND → V5 (no pad)
- J5.R: V4.1 AUDIO_OUT_R → V5 HEADPHONE_OUT_R
- J5.T: V4.1 AUDIO_OUT_L → V5 HEADPHONE_OUT_L
- J7.R: V4.1 HEADPHONE_OUT_R → V5 (no pad)
- J7.RN: V4.1 N/C → V5 (no pad)
- J7.S: V4.1 GND → V5 (no pad)
- J7.T: V4.1 HEADPHONE_OUT_L → V5 (no pad)
- J7.TN: V4.1 N/C → V5 (no pad)

Disagreements between method A and method B: 0
