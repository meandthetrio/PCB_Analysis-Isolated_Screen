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
| `ManifoldGerbs_V5_2026-12-08/` | **Trey's update, Gerbers + drills only** (KiCad 9.0.4), received 2026-12-08 as `Manifold_Gerbs_V5.zip` (sha256 80c43d85e9be7d3f8d09bd56fcdf90da30596bde987dcbe0b80ab242b539cb76). Trey's note, via the user: "flipped C4 position to connect to the closest ground place. Removed MIDI DIN TRS sleeve from ground." No KiCad files, BOM or position file came with it, so **no file here matches it**. The zip's `__MACOSX/` AppleDouble files (Finder metadata, 255 bytes each) are left out | plotted 2026-12-08 12:24 |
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

**Checked on receipt (2026-12-08):** `ManifoldGerbs_V5_2026-12-08/` differs from
`ManifoldGerbs_V5/` only at C4/U3 and at J6's sleeve pad: copper, pour, mask, paste,
drill and silkscreen, everything else identical (`analysis/rev5/v5_update/`). The
2026-12-04 pcb above therefore no longer matches the latest fab files at those two places.

```
sha256  ManifoldGerbs_V5_2026-12-08/
ae4dbc7718be5e75cc99544f0cdb92abfa54b728615aae06235c54137ca094d5  WavetableController-B_Cu.gbr
fb87583ec46916568f2f72d923e92d2b2e282f35399ed90b283137bc6d51a0ac  WavetableController-B_Mask.gbr
18c92a4caf1942fd268381f1adcdbec9aeed317403a0172facfda8ab77204e5c  WavetableController-B_Paste.gbr
90964e4bc7e4d03317e0485ef78760963c7737627e8b311183afab26242862f6  WavetableController-B_Silkscreen.gbr
726ddef9911ba30af2d6db3524ab9d0d31d51ad62709ba03cf725f704783807b  WavetableController-Edge_Cuts.gbr
11e5ba6b46d823e5ce71f85e11900b2ed016227f8d406e24ed3fb07b9f68f868  WavetableController-F_Cu.gbr
193e02571d7f289a8cd969824cbfb76521a0680621f424e539cb2472d431b032  WavetableController-F_Mask.gbr
0822b5faad5e54189797d8899366c3a5a4f0b960f893264bdcc5f9890e5b423a  WavetableController-F_Paste.gbr
1583b3005b18d2ef236fe07d5e8514fd5691a7f42aaf1e42179720b3861ded2b  WavetableController-F_Silkscreen.gbr
e901298fb2d9c5148303275c6b4d7bd0e6e276d24ead6dce922b87324bad3e98  WavetableController-NPTH.drl
791b106e889fdb266ac8927fd6839e58c471c38a6f2a0517b4120ec64c00762e  WavetableController-PTH.drl
c3c2cf6f03cdd528bd5e830374e270b7aff54ad0d24e5b0883eff6a57dea53b4  WavetableController-job.gbrjob
```

```
sha256
c41896502799c332b9d860f2dc1341e352128fac0bef2f8c1457006cd2512dc7  WavetableController.kicad_pcb
f897612ded0f88d4359b82c49b54951e1e3bd4e0642912ba53666b3b51135992  WavetableController.kicad_sch
b2ede00d1a71af01f98730569b473ae917ea50fc9d2a78021a8f1b9353a087e2  WavetableController.kicad_pro
8b056ba226ccba44870c681252b8015a6580a545d1ced5d67a028e2e18b0a7ec  Manifold_BOM_Rev5.xls
69d8c774eb1ac904507be71ccbff08ba98f2fa49ecccf04375e849ece7037108  WavetableController-bottom-posV5.csv
c4c13c15713f8c32432917afb79a75c09c0d4f69d9cb48ee02cadcfb82fb2ede  datasheets/Daisy_Seed3_datasheet_v2.1.0.pdf
```
