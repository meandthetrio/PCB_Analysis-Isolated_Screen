# Source of Truth — PCB Analysis Methodology
**Project:** WavetableController (Electrosmith Daisy Seed wavetable synth controller, 2-layer 165×102mm, KiCad 9)
**Established:** 2026-08-12
**Status:** Governing document. Every analysis pass must follow these rules. Re-read before starting each pass.
**Rev5 review (started 2026-12-07):** §1–§7 describe the rev-1 review and its files; **§8 overrides them for Rev5** (inputs in `rev5/`, outputs in `analysis/rev5/`).

---

## 1. Ground truth hierarchy

| Rank | Source | Role |
|------|--------|------|
| 1 | `WavetableController.kicad_pcb` | Authoritative layout (s-expression, fully parseable) |
| 1 | `WavetableController.kicad_sch` | Authoritative connectivity intent |
| 2 | `Manifold_Gerb_LedFix/*.gbr, *.drl` | What was actually sent to fab — cross-check against #1 |
| 3 | `ManifoldRe_BOM_NEW - Excel Format.xls` | Procurement — third independent source |

**Discrepancies between sources are themselves red flags** (e.g., BOM designators that don't exist in the schematic).

**Dual-truth rule (established 2026-08-12, see FINDINGS F-006/F-013/F-014/F-015):** the sources are ~97% aligned but NOT identical. Gerbers (plotted 2026-07-22) describe the physical boards that exist and work; the .kicad_sch/.kicad_pcb (saved 2026-08-12) are the current working intent, which diverges at: GND pour (Gerber-only), LED2 wiring (sch vs pcb disagree), duplicate R21 (pcb), reroutes near TAC_SWITCH_1/2 and the power entry. Every pass must state which truth it checks against: fab-related passes (1, 6) → Gerbers; intent-related passes (2, 3, 4, 5) → KiCad files, with Gerber cross-check where they diverge.

## 2. Core rules — how every finding is produced

1. **Every red flag = measured fact + cited threshold.** The measurement comes from a script; the threshold comes from a fetched authoritative source, never from model memory.
2. **Extract numbers with scripts, never by "reading and noticing."** Write parsers that emit complete tables (all trace widths, all clearances below X, full footprint↔BOM mapping). Judgment operates only on those tables. A script over the whole file can't fatigue halfway through.
3. **Don't hand-roll what a real tool does better.** Use `kicad-cli` ERC/DRC as the completeness anchor. Custom scripts fill only the gaps DRC doesn't cover (BOM cross-checks, current capacity, fab-specific rules).
4. **Never modify the design files.** DRC runs that need adjusted settings (e.g., the zeroed min_track_width) use a *copy* of the project in the scratchpad.
5. **Validate parsers before trusting them.** Every custom extraction gets a known-answer check (e.g., prior session validated Gerber-to-net matching 6/6 on LED nets before use).

## 3. Threshold sources (fetch live, per claim class)

| Claim class | Authoritative source |
|---|---|
| Fab rules (min trace/space/via/annular ring) | JLCPCB capabilities page — fetched 2026-08-12: 2-layer 1oz min 0.10mm/4mil, ±20% width tolerance; 2oz raises min to 0.16mm |
| Trace current capacity | IPC-2221 external-trace formula, computed per trace |
| Part behavior (pinouts, Vf, ratings) | The actual datasheet (Daisy Seed, CLS6B-FKW LED, etc.) |
| Interface rules | The relevant spec (USB 2.0 FS pair, I2C bus capacitance) |

## 4. Finding classification

Every finding is labeled exactly one of:

- **VIOLATION** — measured fact breaks a cited rule
- **ZERO-MARGIN** — at a limit but not past it (e.g., 0.1mm traces exactly at JLCPCB's minimum)
- **JUDGMENT** — recommendation; explicitly opinion, no rule citation claimed

And carries a status: `plausible` → `confirmed` / `refuted`. Nothing is reported as real until independently verified. Findings live in `analysis/FINDINGS.md` and never silently evaporate between passes.

## 5. Lessons already paid for (do not repeat)

1. **The 0.1mm trace error:** first flagged as *below* JLCPCB minimum from memory; fetching the actual capabilities page showed it's exactly *at* the 0.10mm minimum — a zero-margin finding, not a violation. → Rule 1 exists because of this.
2. **The "all DRC minimums are zero" overstatement:** a closer read showed only `min_track_width` and one clearance are zeroed; via/hole minimums are set. → Partial reads produce overstatements; run complete extractions.
3. **Evidence kept in a scratchpad is evidence lost:** the rev-1 baselines (`drc_copy/`), helper scripts (`pcb_parse.py`, `pcb_audit.py`) and the archived Daisy v1.0.5 datasheet lived in a session scratchpad and never reached the repo, so those citations can't be re-read. → Commit baseline reports, the scripts that produced a finding, and every datasheet a finding cites (Rev5: `analysis/rev5/baseline/`, `analysis/rev5/*.py`, `rev5/datasheets/`).

## 6. Process

- One pass per domain (see `HIGH_LEVEL_PLAN.md`), reviewed between passes.
- After each pass: update FINDINGS.md, mark the pass complete in HIGH_LEVEL_PLAN.md, re-read this document before the next pass.
- Verification of `plausible` findings is a distinct step, done with independent method/source from the original detection.

## 7. Known project context (from prior sessions, 2026-08-12)

- Board is on its 2nd JLCPCB proto round; **boards physically work**.
- USB-C is data-only by design (9V barrel via Schottky bridge) — a deliberate choice after OLED/SSD1309 I2C noise debugging. Don't flag as an oversight.
- Known prior findings to re-verify against the now-available `.kicad_pcb`: LED 9V-drive bug (LED1/LED2 resistors to +9V_FILT vs 3.3V GPIOs), LEDs missing from BOM, phantom BOM designators S1/S2, 0.1mm traces on +3V3_D (~254mm run), SD, I2C, USB, MIDI, pot/encoder, LED nets.

## 8. Rev5 review (from 2026-12-07)

This section overrides §1, §3 and §7 for Rev5. §2, §4, §5 and §6 apply unchanged.

### 8.1 Ground truth hierarchy (Rev5)

| Rank | Source | Role |
|------|--------|------|
| 1 | `rev5/WavetableController.kicad_pcb` = `rev5/ManifoldGerbs_V5/` | Layout **and** fab truth. Verified geometrically identical on 2026-12-07 (R5-001), so there is one truth for copper, not two |
| 1 | `rev5/WavetableController.kicad_sch` | Connectivity intent |
| 2 | `rev5/Manifold_BOM_Rev5.xls` + `rev5/WavetableController-bottom-posV5.csv` | Procurement and placement: the independent third source |
| — | `rev5/prior_V4.1/` | Fab truth for the **built** boards (V4.1, see below). Used to say whether a V5 condition was also on the built boards; not the subject of Rev5 findings |
| — | Top-level rev-1 files, `Manifold_Gerb_LedFix/`, `analysis/*.md` | The rev-1 record. Read-only for the Rev5 review; cite as "rev-1" |

**Dual-truth rule retired for Rev5.** It existed because the rev-1 pcb lacked the GND pour the Gerbers had (F-006). If a later Rev5 pcb or Gerber set arrives, re-run the equivalence check (`analysis/rev5/gerber_geom_diff.py` against a `--board-plot-params` re-plot) before trusting it as rank 1.

**Built vs next build (Q-R5-1, answered by the user 2026-12-07).** The physical boards were built from **V4.1**; V5 has not been built. So:
- `rev5/prior_V4.1/ManifoldGerbs_V4.1/` is the fab truth for the boards that exist. There is no V4.1 pcb, so V4.1 evidence is Gerber/drill-level only.
- V5 (= the Rev5 pcb) is the design for the next build, and the subject of the Rev5 findings.
- A Rev5 finding may say "also on the built V4.1 boards" (or "fabbed once") only if a Gerber-level measurement of V4.1 shows the same geometry. Whether the V4.1 boards work hasn't been stated, so nothing may be called "proven working"; rev-1's "boards physically work" (§7) does not transfer. *Update 2026-12-08: the user reports "the boards worked" (Q-R5-10 d), with the headphone output distorting near full volume (Q-R5-9 c). That is a report, not a test, so findings still say "no symptom reported", never "proven working".*

### 8.2 Threshold sources (Rev5)

| Claim class | Source | Status |
|---|---|---|
| Fab rules | JLCPCB capabilities page | Fetched 2026-12-07 (values in `analysis/rev5/PASS0_BASELINE.md` §8). Re-fetch for any pass run more than a few days later |
| Daisy pins, VIN, GPIO tolerance | Daisy Seed3 datasheet v2.1, `rev5/datasheets/` (supplied by the user) | Archived. Replaces the unarchived v1.0.5 for Rev5 claims (R5-010). A Seed3 is fitted (user, 2026-12-07; Q-R5-2); the schematic symbol's "Seed Rev4" name is a label only |
| New Rev5 parts | TPS62172, NHD-2.7-12864WDW3, MMBT3904, Murata DFE201610P-2R2M | Fetch in the pass that first cites them; archive the PDF in `rev5/datasheets/` |
| Carried parts | TPA6110A2 (SLOS314B), MAX9814, CLS6B-FKW, H11L1, USBLC6-2P6 | As above |
| Current capacity, interfaces | IPC-2221 formula; USB 2.0 FS; MIDI 3.3 V practice | Unchanged from §3 |

### 8.3 Where Rev5 work goes

- Plan: `analysis/rev5/HIGH_LEVEL_PLAN.md`. Ledger: `analysis/rev5/FINDINGS.md`, IDs `R5-001`…; pass reports `analysis/rev5/PASSn_*.md`.
- Rev-1 findings are never edited for Rev5. Their Rev5 status lives in the carry-forward table in `analysis/rev5/FINDINGS.md`. A carry-forward is "not present" only after its assigned pass re-checks it with an independent method.
- Baselines and the scripts behind findings are committed (lesson 3): `analysis/rev5/baseline/`, `analysis/rev5/*.py`. DRC runs with adjusted rules still use a scratch copy (rule 4). Rev5 baseline method: only `min_track_width` and `min_clearance` set to the fetched JLCPCB 0.10 mm.

### 8.4 Known Rev5 context (2026-12-07)

- Received from Trey via the user on 2026-12-07 (provenance in `rev5/README.md`). Trey plots with KiCad 9.0.4; the container has 9.0.9; file formats are the same.
- Rev5 reworks the display (SPI Newhaven NHD-2.7-12864WDW3 on its own TPS62172 buck rail, replacing the I2C module), LED drive (Q1–Q6), audio output jack (J7 removed; headphone out on J5) and power-entry nets. Treat rev-1 power and signal conclusions as hypotheses for these areas (R5-011).
- §7's design intent still applies unless Rev5 contradicts it: USB-C is data-only by design (9V barrel power); don't flag as an oversight.
