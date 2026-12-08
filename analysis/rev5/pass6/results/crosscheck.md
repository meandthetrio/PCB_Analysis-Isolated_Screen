# Pass 6 cross-check

Method A: pcbnew (`pass6_pcb.py`); method B: Gerber X2 + Excellon (`pass6_gerber.py`). Both feed `pass6_rules.evaluate`, so this table tests the two extractions. Tolerances: lengths 0.002 mm, ratios 0.002, areas 1 % (0.005 mm2 floor), everything else exact.

## V5 metrics, with the built V4.1 (method B)

| Metric | A: pcbnew | B: Gerbers V5 | agree? | V4.1 (B) | V4.1 vs V5 |
|---|---|---|---|---|---|
| `edge.J1` | 0.4 | 0.4 | yes | 0.4 | same |
| `edge.J3` | -0.65 | -0.65 | yes | -0.65 | same |
| `edge.J4` | -0.65 | -0.65 | yes | -0.65 | same |
| `edge.J5` | -0.7 | -0.7 | yes | -0.7 | same |
| `edge.J6` | -0.65 | -0.65 | yes | -0.65 | same |
| `edge.P2` | 0.7 | 0.7 | yes | 0.7 | same |
| `edge.SW1` | 1.94 | 1.94 | yes | 1.94 | same |
| `edge.TAC_SHIFT_L1` | 0.275 | 0.275 | yes | 0.775 | **differs** |
| `edge.TAC_SHIFT_R1` | 0.275 | 0.275 | yes | 1.025 | **differs** |
| `ep_U3.cu` | 2.9673 | 2.9673 | yes | 2.9673 | same |
| `ep_U3.paste` | 1.8287 | 1.8299 | yes | 1.8299 | same |
| `ep_U3.ratio` | 0.616 | 0.617 | yes | 0.617 | same |
| `ep_U3.windows` | 4 | 4 | yes | 4 | same |
| `ep_U4.cu` | 4.183 | 4.183 | yes | 4.183 | same |
| `ep_U4.paste` | 2.716 | 2.716 | yes | 2.716 | same |
| `ep_U4.ratio` | 0.649 | 0.649 | yes | 0.649 | same |
| `ep_U4.windows` | 4 | 4 | yes | 4 | same |
| `ep_U6.cu` | 1.44 | 1.44 | yes | 1.44 | same |
| `ep_U6.paste` | 0.975 | 0.975 | yes | 0.975 | same |
| `ep_U6.ratio` | 0.677 | 0.677 | yes | 0.677 | same |
| `ep_U6.windows` | 2 | 2 | yes | 2 | same |
| `j6s.noncu_B` | 0.75 | 0.75 | yes | 3.571 | **differs** |
| `j6s.noncu_F` | 3.57 | 3.571 | yes | 0.5 | **differs** |
| `j6s.pad` | 8.3 | 8.3 | yes | 8.3 | same |
| `j8.edge_margin` | 17.701 | 17.701 | yes | 17.701 | same |
| `j8.f_smd_under` | (none) | (none) | yes | (none) | same |
| `j8.inside` | 1 | 1 | yes | 1 | same |
| `j8.module_holes` | [210.63, 81.05, 0] [210.63, 124.05, 0] [133.63, 81.05, 0] [133.63, 124.05, 0] | [210.63, 81.05, 0] [210.63, 124.05, 0] [133.63, 81.05, 0] [133.63, 124.05, 0] | yes | [210.63, 81.05, 0] [210.63, 124.05, 0] [133.63, 81.05, 0] [133.63, 124.05, 0] | same |
| `j8.rect` | 131.128 78.801 213.128 126.301 | 131.128 78.801 213.128 126.301 | yes | 131.128 78.801 213.128 126.301 | same |
| `j8.span` | 48.26 | 48.26 | yes | 48.26 | same |
| `j8.tht_under` | C23 C24 SW1 | C23 C24 SW1 | yes | C23 C24 SW1 | same |
| `jack_slots.below_ratio` | 8 | 8 | yes | 8 | same |
| `jack_slots.below_width` | 12 | 12 | yes | 12 | same |
| `jack_slots.n` | 20 | 20 | yes | 20 | same |
| `jack_slots.sizes` | R:0.40x1.40 RN:0.80x1.50 S:0.40x1.40 T:0.40x1.40 TN:0.80x1.50 | R:0.40x1.40 RN:0.80x1.50 S:0.40x1.40 T:0.40x1.40 TN:0.80x1.50 | yes | R:0.40x1.40 RN:0.80x1.50 S:0.40x1.40 T:0.40x1.40 TN:0.80x1.50 | same |
| `led_LED1.col_x` | 2.4 | 2.4 | yes | 2.4 | same |
| `led_LED1.cover_min` | 0.889 | 0.889 | yes | 0.889 | same |
| `led_LED1.mark` | 1 | 1 | yes | 1 | same |
| `led_LED1.ph` | 1.1 | 1.1 | yes | 1.1 | same |
| `led_LED1.pitch` | 1.7 | 1.7 | yes | 1.7 | same |
| `led_LED1.pw` | 2 | 2 | yes | 2 | same |
| `led_LED2.col_x` | 2.4 | 2.4 | yes | 2.4 | same |
| `led_LED2.cover_min` | 0.889 | 0.889 | yes | 0.889 | same |
| `led_LED2.mark` | 1 | 1 | yes | 1 | same |
| `led_LED2.ph` | 1.1 | 1.1 | yes | 1.1 | same |
| `led_LED2.pitch` | 1.7 | 1.7 | yes | 1.7 | same |
| `led_LED2.pw` | 2 | 2 | yes | 2 | same |
| `m2.cu_B` | 0.2505 | 0.2505 | yes | — | — |
| `m2.cu_F` | 2.25 | 2.25 | yes | — | — |
| `m2.d` | 2.2 | 2.2 | yes | — | — |
| `m2.edge` | 8.1 | 8.1 | yes | — | — |
| `m2.net_B` | GND | GND | yes | — | — |
| `m2.net_F` | /ENCR_CLICK | /ENCR_CLICK | yes | — | — |
| `m2.pad` | 7.528 | 7.528 | yes | — | — |
| `m2.pad_ref` | R20.1 | R20.1 | yes | — | — |
| `m2.x` | 175.75 | 175.75 | yes | — | — |
| `m2.y` | 153.5 | 153.5 | yes | — | — |
| `mask_B.openings` | 405 | 405 | yes | 418 | **differs** |
| `mask_B.orphans` | 0 | 0 | yes | 0 | same |
| `mask_B.pads_without` | (none) | (none) | yes | (none) | same |
| `mask_F.openings` | 162 | 162 | yes | 177 | **differs** |
| `mask_F.orphans` | 0 | 0 | yes | 0 | same |
| `mask_F.pads_without` | U6.9 | U6.9 | yes | U6.9 | same |
| `outline.area` | 16704.3 | 16704.3 | yes | 16704.3 | same |
| `outline.concave` | 0 | 0 | yes | 0 | same |
| `outline.corner_r` | 8.55 | 8.55 | yes | 8.55 | same |
| `outline.h` | 101.6 | 101.6 | yes | 101.6 | same |
| `outline.vertices` | 132 | 132 | yes | 132 | same |
| `outline.w` | 165.1 | 165.1 | yes | 165.1 | same |
| `outline.x0` | 89.581 | 89.581 | yes | 89.581 | same |
| `outline.y0` | 61.1 | 61.1 | yes | 61.1 | same |
| `paste_B_apertures` | 266 | 266 | yes | 264 | **differs** |
| `paste_B_on_tht` | P2.S1 | P2.S1 | yes | P2.S1 | same |
| `paste_B_orphans` | 0 | 0 | yes | 0 | same |
| `paste_F_apertures` | 12 | 12 | yes | 12 | same |
| `paste_F_on_tht` | (none) | (none) | yes | (none) | same |
| `paste_F_orphans` | 0 | 0 | yes | 0 | same |
| `silk_B.inside_mm2` | 9763.06 | 9762.85 | yes | 9775.77 | same |
| `silk_B.outside_mm2` | 696.04 | 696.04 | yes | 699.09 | same |
| `silk_B.over_mask_openings_mm2` | 399.651 | 399.745 | yes | 412.165 | **differs** |
| `silk_B.refs_with_silk_on_copper` | 109 | 109 | yes | 110 | **differs** |
| `silk_B.side` | B | B | yes | B | same |
| `silk_B.silk_mm2` | 10459.1 | 10458.89 | yes | 10474.86 | same |
| `silk_B.within_0p15_of_openings_mm2` | 166.306 | 166.345 | yes | 171.384 | **differs** |
| `silk_B_refs_on_copper` | A1 C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C25 C26 C27 C28 C29 D1 D2 D3 D4 D5 ENCL1 ENCR1 FB2 FB3 FB4 FB5 FB6 J1 J3 J4 J5 J6 J8 L1 MK1 P1 P2 Q1 Q2 Q3 Q4 Q5 Q6 R1 R2 R3 R4 R5 R6 R7 R8 R9 R10 R11 R12 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R37 R38 R39 R40 R41 SW1 TAC_SHIFT_L1 TAC_SHIFT_R1 TAC_SWITCH_1 TAC_SWITCH_2 U1 U2 U3 U4 U6 | A1 C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C25 C26 C27 C28 C29 D1 D2 D3 D4 D5 ENCL1 ENCR1 FB2 FB3 FB4 FB5 FB6 J1 J3 J4 J5 J6 J8 L1 MK1 P1 P2 Q1 Q2 Q3 Q4 Q5 Q6 R1 R2 R3 R4 R5 R6 R7 R8 R9 R10 R11 R12 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R37 R38 R39 R40 R41 SW1 TAC_SHIFT_L1 TAC_SHIFT_R1 TAC_SWITCH_1 TAC_SWITCH_2 U1 U2 U3 U4 U6 | yes | A1 C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24 C25 C26 C27 C28 D1 D2 D3 D4 D5 ENCL1 ENCR1 FB2 FB3 FB4 FB5 FB6 Headphones1 J1 J3 J4 J5 J6 J7 J8 L1 MK1 P1 P2 Q1 Q2 Q3 Q4 Q5 Q6 R1 R2 R3 R4 R5 R6 R7 R8 R9 R10 R11 R12 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R37 R38 R39 R40 R41 SW1 TAC_SHIFT_L1 TAC_SHIFT_R1 TAC_SWITCH_1 TAC_SWITCH_2 U1 U2 U3 U4 U6 | **differs** |
| `silk_B_thin_widths` | 0.100 0.120 | 0.100 0.120 | yes | 0.100 0.120 | same |
| `silk_F.inside_mm2` | 50.02 | 50.05 | yes | 50.05 | same |
| `silk_F.outside_mm2` | 0 | 0 | yes | 0 | same |
| `silk_F.over_mask_openings_mm2` | 0 | 0 | yes | 0 | same |
| `silk_F.refs_with_silk_on_copper` | 0 | 0 | yes | 0 | same |
| `silk_F.side` | F | F | yes | F | same |
| `silk_F.silk_mm2` | 50.02 | 50.05 | yes | 50.05 | same |
| `silk_F.within_0p15_of_openings_mm2` | 0 | 0 | yes | 0 | same |
| `silk_F_refs_on_copper` | (none) | (none) | yes | (none) | same |
| `silk_F_thin_widths` | 0.120 | 0.120 | yes | 0.120 | same |
| `smd_without_paste` | U6.9 | U6.9 | yes | U6.9 | same |
| `sw1_edge` | 0.411 | 0.4105 | yes | 0.4105 | same |
| `u1_body.nearest` | 0 | 0 | yes | 0 | same |
| `u1_body.nearest_at_min_length` | 0.262 | 0.261 | yes | 0.261 | same |
| `u1_body.nearest_pad` | R6.1 | R6.1 | yes | R6.1 | same |
| `u1_body.pad_overlap_mm2` | 0.0016 | 0.0017 | yes | 0.0017 | same |
| `u1_body.under` | R6 | R6 | yes | R6 | same |
| `u6_holes.d` | 0.25 | 0.25 | yes | 0.25 | same |
| `u6_holes.n` | 2 | 2 | yes | 2 | same |
| `u6_holes.open_B` | True | True | yes | True | same |
| `u6_holes.tented_F` | True | True | yes | True | same |
| `u6_holes.under_paste` | 1 | 1 | yes | 1 | same |

## Not compared (one method only, or measured differently by design)

| Metric | A | B (V5) | why |
|---|---|---|---|
| `courtyard_missing` | (none) | — | pcbnew only |
| `courtyard_overlaps` | 0 | — | pcbnew only |
| `drc_courtyards_overlap` | 0 | — | pcbnew only |
| `drc_silk.silk_edge_clearance / footprint silk only` | 19 | — | pcbnew only |
| `drc_silk.silk_edge_clearance / involves board artwork` | 24 | — | pcbnew only |
| `drc_silk.silk_over_copper / involves board artwork` | 199 | — | pcbnew only |
| `drc_silk.silk_overlap / footprint silk only` | 3 | — | pcbnew only |
| `drc_silk.silk_overlap / involves board artwork` | 196 | — | pcbnew only |
| `drc_silk_total` | 441 | — | pcbnew only |
| `edge_segments` | — | 132 | Gerber only |
| `j5_room.centre` | 165.4 69.3 | — | pcbnew only |
| `j5_room.free_mm2` | 451.9 | — | pcbnew only |
| `j5_room.largest_piece_mm2` | 451.9 | — | pcbnew only |
| `j5_room.need_mm2` | 136.4 | — | pcbnew only |
| `j5_room.radius` | 20 | — | pcbnew only |
| `j8.f_courtyards` | (none) | — | pcbnew only |
| `m2.courtyard` | 7.275 | — | pcbnew only |
| `n_vias` | — | 249 | Gerber only |
| `pads_total` | — | 420 | Gerber only |
| `rev1_pcb.outline.area` | 16704.3 | — | pcbnew only |
| `rev1_pcb.outline.concave` | 0 | — | pcbnew only |
| `rev1_pcb.outline.corner_r` | 8.55 | — | pcbnew only |
| `rev1_pcb.outline.h` | 101.6 | — | pcbnew only |
| `rev1_pcb.outline.vertices` | 132 | — | pcbnew only |
| `rev1_pcb.outline.w` | 165.1 | — | pcbnew only |
| `rev1_pcb.outline.x0` | 89.581 | — | pcbnew only |
| `rev1_pcb.outline.y0` | 61.1 | — | pcbnew only |
| `rev1_pcb.sw1_at` | (124.55,62.76), (129.00,62.76) | — | pcbnew only |
| `rev1_pcb.sw1_edge` | 0.411 | — | pcbnew only |
| `silk_B.board_art_mm2` | 10343.16 | 10394.69 | B: footprint text fields carry no %TO.C, so they count as artwork |
| `silk_B_small_text` | 0 | — | pcbnew only |
| `silk_B_widths.0.100` | 1 | 4 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `silk_B_widths.0.120` | 524 | 561 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `silk_B_widths.0.150` | 107 | 3404 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `silk_B_widths.0.300` | 3 | 272 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `silk_F.board_art_mm2` | 0 | 15.15 | B: footprint text fields carry no %TO.C, so they count as artwork |
| `silk_F_small_text` | 0 | — | pcbnew only |
| `silk_F_widths.0.120` | 50 | 59 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `silk_F_widths.0.150` | 8 | 313 | A counts objects, B counts strokes (thin-width sets compared instead) |
| `u1_body.courtyards` | R6:0.12 | — | pcbnew only |

## Part centres (mean of distinct copper-pad positions): A vs B on V5

- parts in A: 111, in B: 111; in one only: none
- largest centre difference: 0.0005 mm (C26)
- side differs: none; B could not tell the side of: none

## Part moves, built V4.1 → V5 (method B on both Gerber sets)

- parts on both: 110; moved more than 0.01 mm or changed side: 4
- only on V4.1: Headphones1 J7; only on V5: C29

| Part | dx (mm) | dy (mm) | side V4.1 → V5 |
|---|---|---|---|
| R22 | +0.000 | -12.750 | B → B |
| R23 | +0.000 | -12.750 | B → B |
| TAC_SHIFT_R1 | +6.250 | +0.750 | B → B |
| TAC_SHIFT_L1 | -6.250 | +0.500 | B → B |

## Rev-1 outline (F-010): top-level rev-1 pcb (A) vs Manifold_Gerb_LedFix (B)

| Metric | A: rev-1 pcb | B: LedFix Gerbers | agree? |
|---|---|---|---|
| `outline.w` | 165.1 | 165.1 | yes |
| `outline.h` | 101.6 | 101.6 | yes |
| `outline.concave` | 0 | 0 | yes |
| `sw1_edge` | 0.411 | 0.4105 | yes |

KiCad 9.0.9 DRC of the rev-1 top-level pcb (scratch copy), SW1 edge rows: 2

- copper_edge_clearance: Board edge clearance violation (board setup constraints edge clearance 0.5000 mm; actual 0.4105 mm) — Polygon on Edge.Cuts; PTH pad [<no net>] of SW1
- copper_edge_clearance: Board edge clearance violation (board setup constraints edge clearance 0.5000 mm; actual 0.4105 mm) — Polygon on Edge.Cuts; PTH pad [<no net>] of SW1

Disagreements between method A and method B: 0
