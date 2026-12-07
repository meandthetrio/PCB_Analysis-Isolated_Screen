| Item | pcbnew (Rev5 pcb) | V5 Gerbers | V4.1 Gerbers (built) | pcb = V5? | Note |
|---|---|---|---|---|---|
| 0.10 mm track: net/layer groups, total length | 15 groups, 74.87 mm | 15 groups, 74.87 mm | 15 groups, 74.87 mm (same groups) | yes |  |
| SMD pad-pad (different nets) pairs within 0.5 mm; pairs at 0.150 mm | 84; 17 (U3/U4) | 84; 17 | 84; 17 | yes | same pairs |
| PTH ring U6.9 (hole 0.25×0.25) | 0.1741 ×2 | 0.1746 ×2 | 0.1746 ×2 | yes |  |
| PTH ring MK1.2 (hole 0.65×0.65) | 0.1742 ×1 | 0.1749 ×1 | 0.1749 ×1 | yes |  |
| PTH ring MK1.1 (hole 0.65×0.65) | 0.1750 ×1 | 0.1749 ×1 | 0.1749 ×1 | yes |  |
| PTH ring P2.S1 (hole 0.6×1.4) | 0.1992 ×2 | 0.1999 ×2 | 0.1999 ×2 | yes |  |
| PTH ring P2.S1 (hole 0.6×1.7) | 0.1992 ×2 | 0.1999 ×2 | 0.1999 ×2 | yes |  |
| PTH ring ENCL1.MP (hole 1.5×2.8) | 0.2000 ×2 | 0.2000 ×2 | 0.2000 ×2 | yes |  |
| PTH ring ENCR1.MP (hole 1.5×2.8) | 0.2000 ×2 | 0.2000 ×2 | 0.2000 ×2 | yes |  |
| PTH ring ENCL1.S1 (hole 1.0×1.0) | 0.2491 ×1 | 0.2499 ×1 | 0.2499 ×1 | yes |  |
| PTH ring ENCL1.S2 (hole 1.0×1.0) | 0.2491 ×1 | 0.2499 ×1 | 0.2499 ×1 | yes |  |
| PTH ring ENCR1.S1 (hole 1.0×1.0) | 0.2491 ×1 | 0.2499 ×1 | 0.2499 ×1 | yes |  |
| PTH ring ENCR1.S2 (hole 1.0×1.0) | 0.2491 ×1 | 0.2499 ×1 | 0.2499 ×1 | yes |  |
| Via ring min | 0.1500 | 0.1494 | 0.1494 | yes | drill-file coordinates are rounded to 0.001 mm |
| Plated slots narrower than 0.5 mm | 12 | 12 | 15 | yes | all 0.4 × 1.4 mm jack T/R/S; V4.1 adds J7 |
| Plated slots with length < 2 × width | 12 | 12 | 14 | yes | 0.8 × 1.5 jack TN/RN and 1.5 × 2.8 ENC MP |
| All slots (kind, pad, width, length) identical | 29 slots | same set | 34 slots | yes |  |
| Hole-to-hole min, npth-pth | 0.8050 | 0.8050 | 0.8050 | yes |  |
| Hole-to-hole min, pth-pth | 0.7500 | 0.7500 | 0.7500 | yes |  |
| Hole-to-hole min, pth-via | 1.1028 | 1.1028 | 1.1028 | yes |  |
| Hole-to-hole min, via-via | 0.5000 | 0.4993 | 0.4993 | yes |  |
| Hole→other-net copper min, npth→pad | 0.1946 (P2.→P2.A1) | 0.1944 (P2→P2.A1) | 0.1944 | yes |  |
| Hole→other-net copper min, npth→zone | 0.2505 (P2.→zone GND F.Cu) | 0.2505 (P2→zone GND F.Cu) | 0.2505 | yes |  |
| Hole→other-net copper min, via→via | 0.3500 (via AUDIO_OUT_L→via @(192.000,147.500)) | 0.3496 (via /LED_1_R→via @(156.713,151.597)) | 0.3496 | yes |  |
| Hole→other-net copper min, via→track | 0.3500 (via AUDIO_IN_L→track 0.30mm F.Cu) | 0.3500 (via /CS_SPI→track 0.30mm F.Cu) | 0.3500 | yes |  |
| Hole→other-net copper min, via→pad | 0.4400 (via /SD_D3→P1.1) | 0.4400 (via /SD_D3→P1.1) | 0.4400 | yes |  |
| Hole→other-net copper min, pth→pad | 0.5977 (U6.9→U6.6) | 0.5974 (U6.9→U6.3) | 0.5974 | yes |  |
| Hole→other-net copper min, pth→track | 0.6490 (A1.39→track 0.30mm F.Cu) | 0.6490 (A1.40→track 0.30mm F.Cu) | 0.6490 | yes |  |
| Hole→other-net copper min, via→zone | 0.6505 (via /USART1_TX→zone GND F.Cu) | 0.6501 (via /+3V3_D→zone GND F.Cu) | 0.6503 | yes |  |
| Hole→other-net copper min, pth→zone | 0.6755 (MK1.2→zone GND F.Cu) | 0.6754 (MK1.2→zone GND F.Cu) | 0.6754 | yes |  |
| Hole→other-net copper min, pth→via | 0.9528 (TAC_SWITCH_1.4→via @(135.500,132.750)) | 0.9528 (TAC_SWITCH_1.4→via @(135.500,132.750)) | 0.9528 | yes |  |
| Hole→other-net copper min, npth→track | 2.9926 (REF**.→track 0.30mm F.Cu) | 2.9926 (REF**→track 0.30mm F.Cu) | — | yes |  |
| Copper→board edge min, pad | 0.4114 | 0.4105 | 0.4105 | yes | Edge.Cuts arcs are chords in the Gerber |
| Copper→board edge min, track | 0.4510 | 0.4510 | 0.4510 | yes |  |
| Copper→board edge min, zone | 0.5005 | 0.5005 | 0.5005 | yes |  |
| Copper→board edge min, via | 1.8694 | 1.8694 | 1.8694 | yes |  |
| Mask web min between separate openings | 0.1500 | 0.1500 | 0.1500 | yes | 1:1 mask, expansion 0 on every pad |
| Mask opening → other-net track min | 0.2000 | 0.2000 | 0.2000 | yes |  |
