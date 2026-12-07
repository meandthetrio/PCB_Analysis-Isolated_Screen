| Item | pcbnew + schematic (Rev5) | V5 Gerbers | V4.1 Gerbers (built) | agree? | Note |
|---|---|---|---|---|---|
| Copper on `Net-(SW1-A)` | F 18.957 / B 7.154 mm, min 0.5, vias 2 | F 18.957 / B 7.154 mm, min 0.5, vias 2 | F 18.957 / B 7.154 mm, min 0.5, vias 2 | yes | same on V4.1 |
| Copper on `Net-(D3-A)` | F 0.0 / B 10.765 mm, min 0.3, vias 0 | F 0.0 / B 10.765 mm, min 0.3, vias 0 | F 0.0 / B 10.765 mm, min 0.3, vias 0 | yes | same on V4.1 |
| Copper on `Net-(D2-A)` | F 0.0 / B 14.366 mm, min 0.5, vias 0 | F 0.0 / B 14.366 mm, min 0.5, vias 0 | F 0.0 / B 14.366 mm, min 0.5, vias 0 | yes | same on V4.1 |
| Copper on `Net-(D2-K)` | F 0.0 / B 9.835 mm, min 0.5, vias 0 | F 0.0 / B 9.835 mm, min 0.5, vias 0 | F 0.0 / B 9.835 mm, min 0.5, vias 0 | yes | same on V4.1 |
| Copper on `Net-(FB3-Pad2)` | F 0.0 / B 1.675 mm, min 0.5, vias 0 | F 0.0 / B 1.675 mm, min 0.5, vias 0 | F 0.0 / B 1.675 mm, min 0.5, vias 0 | yes | same on V4.1 |
| Copper on `Net-(FB4-Pad2)` | F 0.0 / B 1.675 mm, min 0.5, vias 0 | F 0.0 / B 1.675 mm, min 0.5, vias 0 | F 0.0 / B 1.675 mm, min 0.5, vias 0 | yes | same on V4.1 |
| Copper on `Net-(C15-Pad1)` | F 0.0 / B 15.754 mm, min 0.2, vias 0 | F 0.0 / B 15.754 mm, min 0.2, vias 0 | F 0.0 / B 15.754 mm, min 0.2, vias 0 | yes | same on V4.1 |
| Copper on `/+9V_FLAG` | F 57.5 / B 60.164 mm, min 0.2, vias 4 | F 57.5 / B 60.164 mm, min 0.2, vias 4 | F 57.5 / B 60.164 mm, min 0.2, vias 4 | yes | same on V4.1 |
| Copper on `Net-(C17-Pad1)` | F 0.0 / B 23.28 mm, min 0.5, vias 0 | F 0.0 / B 23.28 mm, min 0.5, vias 0 | F 0.0 / B 23.28 mm, min 0.5, vias 0 | yes | same on V4.1 |
| Copper on `/DSY_VIN` | F 52.645 / B 24.533 mm, min 0.5, vias 3 | F 52.645 / B 24.533 mm, min 0.5, vias 3 | F 52.645 / B 24.533 mm, min 0.5, vias 3 | yes | same on V4.1 |
| Copper on `Net-(U6-SW)` | F 0.0 / B 4.936 mm, min 0.2, vias 0 | F 0.0 / B 4.936 mm, min 0.2, vias 0 | F 0.0 / B 4.936 mm, min 0.2, vias 0 | yes | same on V4.1 |
| Copper on `/+3V3_OLED` | F 4.0 / B 50.93 mm, min 0.2, vias 0 | F 4.0 / B 50.93 mm, min 0.2, vias 0 | F 4.0 / B 50.93 mm, min 0.2, vias 0 | yes | same on V4.1 |
| Copper on `/+3V3_D` | F 212.553 / B 109.972 mm, min 0.2, vias 13 | F 212.553 / B 109.972 mm, min 0.2, vias 13 | F 212.586 / B 114.944 mm, min 0.2, vias 13 | yes | V4.1 differs |
| Copper on `/+3V3_A` | F 49.388 / B 23.444 mm, min 0.1, vias 4 | F 49.388 / B 23.444 mm, min 0.1, vias 4 | F 34.724 / B 16.122 mm, min 0.1, vias 2 | yes | V4.1 differs |
| Copper on `Net-(U4-VDD)` | F 1.75 / B 10.152 mm, min 0.1, vias 2 | F 1.75 / B 10.152 mm, min 0.1, vias 2 | F 1.75 / B 10.152 mm, min 0.1, vias 2 | yes | same on V4.1 |
| Copper on `/+5V_USB` | F 0.0 / B 20.142 mm, min 0.3, vias 0 | F 0.0 / B 20.142 mm, min 0.3, vias 0 | F 0.0 / B 20.142 mm, min 0.3, vias 0 | yes | same on V4.1 |
| Copper paths (length, resistance, narrowest width, vias) from each rail's source pad | 62 paths | 62 agree within 0.01 mohm / 0.002 mm | 60 identical; differ: R41.1 (433.766 mohm), C29.1 (UNREACHED) | yes |  |
| Power pin → nearest same-net capacitor (centre distance) | U6.2 C25.1 4.85; U6.6 C26.1 5.89; J8.2 C23.2 5.33; P1.4 C28.2 5.24; U1.6 C1.1 8.57; U3.6 C5.1 5.65; U4.5 C13.2 5.67; A1.39 C18.1 45.42; A1.38 C28.2 27.89; A1.21 C5.1 38.16 | 22 pairs re-measured from pad flashes; max difference 0.0009 mm |  | yes |  |
| GND pad connections to the pour: spoke count per pad and layer | 115 pad-layers, 16 with < 2 spokes | 115 pad-layers, 16 with < 2 spokes | 15 with < 2 spokes; not on V4.1: [('TAC_SHIFT_R1.1', 'B.Cu')] | yes | every count identical |
| KiCad DRC `starved_thermal` (Pass 1) vs geometric < 2 spokes | DRC: 10 | geometric: 16 |  | yes | extra in geometric list, each with a GND track: U2.2 (0.3mm->pour), U3.2 (0.3mm->U3.9 0.3mm->U3.3), U4.7 (0.1mm->pour), U6.1 (0.1mm->pour), U6.4 (0.1mm->pour), U6.5 (0.1mm->pour) |
| LED chain per die: GPIO → 1 k → Q base; Q E = GND; Q C → LED odd pad; LED even pad → R → /+9V_FLAG | 6 dies (schematic netlist) | 6 of 6 re-derived from pad nets | 6 of 6 | yes |  |
