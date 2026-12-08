# v6/: Rev5 plus the V6 changes made here

`v6/` is Trey's Rev5 project (`rev5/`, never edited) with the changes listed below
applied by script. **Don't hand-edit these files:** change `tools/v6_build.sh` (or a script
it runs), rebuild, and run `tools/v6_verify.sh`.

```bash
tools/v6_build.sh
```

```bash
tools/v6_verify.sh
```

The build is byte-for-byte reproducible: the new tracks get fixed UUIDs, because KiCad
sorts tracks by UUID when it saves.

**Not ready to order.** So far only change 1 is in. The Tier 1 fixes in
`analysis/rev5/FINAL_REPORT.md` are not applied yet: C4's GND via (R5-003), the MIDI
sleeve (R5-028), and the jack and encoder slots (R5-013/014). Neither is the rest of
its V6 change list. Trey's own KiCad project also needs each change, or he can take
these files. The board silkscreen still says "v5.0".

**Built on the 2026-12-04 Rev5 pcb.** Trey's 2026-12-08 Gerbers
(`rev5/ManifoldGerbs_V5_2026-12-08/`) fix C4 (R5-003) and the MIDI sleeve (R5-028), but
he sent no KiCad files, so those two fixes are **not** in v6. When his updated
`.kicad_pcb`/`.kicad_sch` arrive, add them to `rev5/` as a new input and rebuild v6 on them.

| File | sha256 | from |
|---|---|---|
| `WavetableController.kicad_pro` | b2ede00d1a71af01f98730569b473ae917ea50fc9d2a78021a8f1b9353a087e2 | `rev5/` unchanged |
| `WavetableController.kicad_sch` | f897612ded0f88d4359b82c49b54951e1e3bd4e0642912ba53666b3b51135992 | `rev5/` unchanged |
| `WavetableController.kicad_pcb` | 9e5b0a58ef081188ff0b04640bada4ee0955d49ab55b66b3da0736d5c07966b4 | `rev5/` (c4189650…2dc7) + change 1 |

## Change 1 (2026-12-08): shift buttons 5 mm outward

The user asked: "i want to move the shift buttons out another 5mm, both left and right-
outward". Script: `tools/v6_move_shift_buttons.py`.

| | V4.1 (built) | V5 (Rev5) | V6 |
|---|---|---|---|
| TAC_SHIFT_L1 pin 1 (GND) | 114.75, 66.175 | 108.50, 66.675 | **103.50, 66.675** |
| TAC_SHIFT_R1 pin 1 (GND) | 234.50, 65.925 | 240.75, 66.675 | **245.75, 66.675** |
| L1 stem centre x | 112.50 | 106.25 | **101.25** |
| R1 stem centre x | 232.25 | 238.50 | **243.50** |
| Stem centres apart | 119.75 | 132.25 | **142.25** |

Board coordinates in mm (pcbnew frame, y down). The stem is centred between the two pins.
Only x changed. Rotation, side and y are as in V5, so the stems stay at the V5 height
and still reach 0.275 mm past the top edge. That matches Pass 6 (`edge_parts.csv`;
Alps SKHH catalogue p8, Drawing No.15: Ø3.5 stem, front 5.85 ± 0.25 ahead of the pins).
Both Ø3.5 stems sit on the straight part of the top edge, which runs from x 98.60 to
245.66:

- L1 stem: x 99.50–103.00.
- R1 stem: x 241.75–245.25, 0.41 mm before the corner arc begins.

**Rewiring.** Each switch's signal pin is reached by one F.Cu stub. Those stubs were
replaced; nothing else was moved. Track width is 0.3 mm, the same as the stubs.

- **/TAC_SHIFT_L:**
  - Removed (106.25, 70.25) → (106.25, 68.925) → (104.00, 66.675).
  - New: via (106.25, 70.25) → (107.25, 69.25) → (107.25, 64.00) → (101.675, 64.00) → pin 2 at (99.00, 66.675). The via and the B.Cu track to it are unchanged.
  - The track crosses above pin 1 (GND) at y 64.0. Any lower and the GND pour cannot fill between them. A first trial at y 65.25 left pin 1 one thermal spoke on F.Cu, which V5 does not have, so it was rejected.
  - The jog to x 107.25 keeps the track 1.25 mm from the moved peg instead of 0.25 mm.
- **/TAC_SHIFT_R:**
  - Removed (242.50, 72.925) → (236.25, 66.675).
  - New: (242.50, 72.925) → (242.50, 67.925) → pin 2 at (241.25, 66.675).
- **Pin 1 (GND):** both still join the pour after the refill.
  - L1.1 has at least 2 spokes on each layer, as in V5.
  - R1.1 keeps the single B.Cu spoke it already had in V5. That is R5-004, closed as acceptable.

![V5 beside V6](../analysis/v6/v6_shift_buttons.png)

### Checks (`tools/v6_verify.sh`; results in `analysis/v6/results/`)

| Check | Method | Result |
|---|---|---|
| Baseline: Rev5 plotted here vs Trey's V5 Gerbers | B | identical: 0 differing flashes, draws, holes or copper area |
| v6 vs Rev5 Gerbers and drill | B | 8 pad flashes on each copper and mask layer (2 switches × 4 pads); F.Cu draws 3 removed, 6 added; 8 PTH holes moved. Paste, outline and NPTH unchanged |
| Where the copper differs, pour included | B | every difference on every copper, mask and paste layer, and every hole, is inside the two switch windows |
| Smallest gap from the moved or new copper to other-net copper | B | 0.425 mm (R1's pins to the B.Cu HEADPHONE_OUT_L track, the same as V5). The new tracks are 0.500 mm from the pour; the L1 peg is 0.446 mm from the unchanged via. Net-class clearance is 0.2 mm |
| Connectivity from the Gerbers alone vs the schematic netlist | B | same as V5: no new open or short; the two known items remain (C4's GND island R5-003, and the two LED_2 vias F-006) |
| KiCad DRC with the JLCPCB rules | A | the same counts in every category as V5 (560 items); 1 unconnected item, C4's island (R5-003), as V5. Grouped by type and part, identical to Rev5 re-saved without the move |
| Schematic parity | A | 9 items, the same as V5 |
| Silkscreen of the moved switches | A | no overlap with other parts' silk, before or after. Overlap with the back-side artwork is 12.75 → 12.63 mm² (L1) and 8.59 → 3.22 mm² (R1); see R5-036 |

KiCad's DRC stops listing `silk_overlap` and `silk_over_copper` at 199 items each, and
Rev5 hits that limit. Which 199 it lists depends on the order of objects in the file,
and a pcbnew re-save changes that order. So the like-for-like DRC baseline is Rev5
re-saved and refilled without the move, and the silkscreen of the moved parts is checked
by geometry.

### What this changes outside the board

- **Enclosure and button caps:** the shift-button openings move 5 mm outward on each
  side, to the stem positions above. They are now 11.25 mm further out than on the built
  V4.1 boards (R5-037). No other edge part moved.
- **Position file:** TAC_SHIFT_L1/R1 rows change when re-exported. They are
  through-hole parts that the BOM does not place (F-026), so assembly is unaffected.
