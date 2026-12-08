# CLAUDE.md

Design review + rev-2 planning for Trey's WavetableController board (KiCad 9,
2-layer, Daisy Seed synth controller). Read `README.md` first, then
`analysis/FINAL_REPORT.md`. Do not re-derive findings that are already in
`analysis/FINDINGS.md`.

**Rev5 review complete (2026-12-07 to 2026-12-08):** read
`analysis/rev5/FINAL_REPORT.md` first. Inputs in `rev5/`, work in
`analysis/rev5/` (`HIGH_LEVEL_PLAN.md` for status, `FINDINGS.md` for R5-xxx
and the rev-1 carry-forward table). `analysis/SOURCE_OF_TRUTH.md` §8 governs
Rev5.

## Tooling (already installed in Claude Code on the web sessions)

The SessionStart hook runs `tools/kicad_env_setup.sh`, which provides:

- `kicad-cli` 9.0.9 and the `pcbnew` Python module (`python3 -c "import pcbnew"`)
- stock KiCad symbol/footprint libraries and user lib tables
- `freerouting` (headless autorouter, Java 25)

Useful commands:

```
tools/kicad_check.sh                         # ERC, DRC, netlist, Gerber, SVG, PDF -> kicad_out/
tools/kicad_check.sh rev5                    # same for Rev5 -> kicad_out/rev5/
python3 analysis/gerber_analyze.py rev5/ManifoldGerbs_V5   # Gerber parser (default: rev-1 LedFix)
python3 analysis/rev5/gerber_geom_diff.py DIR_A DIR_B      # geometric Gerber/drill diff
analysis/rev5/pass1/run_pass1.sh                           # Rev5 Pass 1: JLCPCB DRC + pcbnew + Gerber cross-check
analysis/rev5/pass2/run_pass2.sh                           # Rev5 Pass 2: power copper, decoupling, thermals, LED drive (pcbnew vs Gerber)
analysis/rev5/pass3/run_pass3.sh                           # Rev5 Pass 3: sch vs pcb pin nets, copper opens/shorts (pcbnew + DRC vs merged Gerber copper)
analysis/rev5/pass4/run_pass4.sh                           # Rev5 Pass 4: BOM <-> sch <-> pcb <-> position file; catalogue + maker drawings + Gerber placement
analysis/rev5/pass5/run_pass5.sh                           # Rev5 Pass 5: signal circuits (sch + pcbnew vs Gerber X2 + BOM/catalogue, V5 and V4.1), copper per signal net
analysis/rev5/pass6/run_pass6.sh                           # Rev5 Pass 6: outline, holes, edge parts, jacks, display, paste/mask/silk/courtyards (pcbnew vs Gerbers; V5, V4.1, rev-1 outline)
kicad-cli sch erc --format json -o erc.json WavetableController.kicad_sch
kicad-cli pcb drc --format json -o drc.json WavetableController.kicad_pcb
tools/autoroute.py IN.kicad_pcb OUT.kicad_pcb --passes 20
```

Expected noise: ~40 ERC/DRC library warnings naming Trey's private libs
(`Retroactive_Custom_Parts`, `Jack_3.5mm_CUI_RetroactiveCustom`,
`SOP-6_...(RetroactiveCustom)`). Footprints are embedded in the board file, so
these are harmless. Everything else ERC/DRC reports is a real finding.

## Rules

- The top-level (rev-1) `.kicad_pcb` is a stale copy with no GND pour. Never
  regenerate Gerbers from it and never treat routing on it as a design
  candidate. `Manifold_Gerb_LedFix/` is fab truth for rev-1 copper.
- `rev5/` holds Trey's files exactly as received (sha256 in `rev5/README.md`);
  never edit them. The Rev5 pcb is geometrically identical to
  `rev5/ManifoldGerbs_V5/`, so for Rev5 the pcb is fab truth too.
- Exception: `rev5/ManifoldGerbs_V5_2026-12-08/` is Trey's later Gerber-only update
  (C4 rotated, J6.S off GND; `analysis/rev5/v5_update/`). No KiCad file matches it;
  it is fab truth for those two spots until his updated pcb/sch arrive.
- Commit baseline reports, the scripts behind findings, and every cited
  datasheet (SOURCE_OF_TRUTH lesson 3); the scratchpad is not durable.
- Write scratch output to `kicad_out/` (git-ignored) or the session
  scratchpad, never next to the design files.
- Don't modify the design files unless asked. Rev-2 work should go on a
  branch with a clear commit message per change.
- `v6/` is generated: `tools/v6_build.sh` copies `rev5/` and applies each V6 change by
  script; `tools/v6_verify.sh` checks it against Rev5/V5. Never hand-edit `v6/`; add a
  change script, list it in `v6_build.sh` and `v6/README.md`, rebuild, re-verify.
- The rev-1 board has a duplicate refdes R21 (a known finding). Tools that
  require unique refs (Specctra export) need the temporary rename in
  `tools/autoroute.py`. Rev5 has no duplicate refs.
