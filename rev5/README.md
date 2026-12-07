# Rev5 design inputs — provenance

Received 2026-12-07 as two uploads: `Manifold_MasterHeadphone_Rev5.zip` and
`Manifold_BOM_Rev5.xls`; the Daisy Seed3 datasheet followed the same day.
Files are byte-identical copies of what was received (sha256 below). Nothing
here has been edited. The review rules are in
[../analysis/SOURCE_OF_TRUTH.md](../analysis/SOURCE_OF_TRUTH.md); Rev5 review
status is in [../analysis/rev5/](../analysis/rev5/).

| Path | What it is | Saved / plotted (Trey's clock, CST) |
|---|---|---|
| `WavetableController.kicad_pcb` | Layout, KiCad 9 format (version 20241229) | saved 2026-12-04 09:06 |
| `WavetableController.kicad_sch` | Schematic, KiCad 9 format (version 20250114) | saved 2026-12-03 11:06 |
| `WavetableController.kicad_pro` | Project settings | saved 2026-10-09 12:40 |
| `ManifoldGerbs_V5/` | Gerbers + drills, plotted by KiCad 9.0.4 (unzipped from `ManifoldGerbs/ManifoldGerbs_V5.zip`) | plotted 2026-12-04 08:59 |
| `WavetableController-bottom-posV5.csv` | JLCPCB pick-and-place, bottom side only | 2026-12-04 09:04 |
| `Manifold_BOM_Rev5.xls` | JLCPCB-format BOM (Excel 97 .xls) | last saved 2026-12-03 |
| `prior_V4.1/` | The previous fab outputs that were in the same zip: V4.1 Gerbers (unzipped from `ManifoldGerbs_V4.1.zip`) and `bottom-posv4_1.csv`. Kept for provenance: which version the physical boards were built from is still to be confirmed. | 2026-10-13 |
| `datasheets/Daisy_Seed3_datasheet_v2.1.0.pdf` | Daisy Seed3 datasheet v2.1 (dated 28 Aug 2026), supplied by the user | — |
| `datasheets/` (other files) | Datasheets the review cites, fetched or supplied during the review; not design inputs. Provenance and sha256 in [datasheets/README.md](datasheets/README.md) | — |

**Left out of the zip on purpose:** `WavetableController-backups/` (KiCad
autosave zips, plus a 2026-08-03 snapshot of the rev-1 project),
`.DS_Store`, `*.kicad_prl` and `_autosave-*.kicad_prl` (per-user view
state), `fp-info-cache` (footprint cache) and `~$vetableController-top.pos`
(an Excel lock file, not a position file).

**Verified on receipt (2026-12-07):** the V5 Gerbers are geometrically
identical to `WavetableController.kicad_pcb` re-plotted with its own plot
settings: every flash, draw, pour polygon and drill hole on F/B copper, mask,
paste and the board outline. So for Rev5 the pcb and the fab files describe
the same board.

```
sha256
c41896502799c332b9d860f2dc1341e352128fac0bef2f8c1457006cd2512dc7  WavetableController.kicad_pcb
f897612ded0f88d4359b82c49b54951e1e3bd4e0642912ba53666b3b51135992  WavetableController.kicad_sch
b2ede00d1a71af01f98730569b473ae917ea50fc9d2a78021a8f1b9353a087e2  WavetableController.kicad_pro
8b056ba226ccba44870c681252b8015a6580a545d1ced5d67a028e2e18b0a7ec  Manifold_BOM_Rev5.xls
69d8c774eb1ac904507be71ccbff08ba98f2fa49ecccf04375e849ece7037108  WavetableController-bottom-posV5.csv
c4c13c15713f8c32432917afb79a75c09c0d4f69d9cb48ee02cadcfb82fb2ede  datasheets/Daisy_Seed3_datasheet_v2.1.0.pdf
```
