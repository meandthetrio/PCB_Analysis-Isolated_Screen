# Rev5 datasheets

Every datasheet a Rev5 finding cites, archived so the citation can be re-read
(SOURCE_OF_TRUTH lesson 3 and §8.2). Page numbers in findings are PDF page
numbers of these copies. "Fetched" files were downloaded by Claude on the date
shown; "supplied" files came from the user. None of these files is a design
input: `rev5/`'s design files are listed in `../README.md`.

| File | Part / document | Source | Date | Cited for |
|---|---|---|---|---|
| `Daisy_Seed3_datasheet_v2.1.0.pdf` | Electrosmith Daisy Seed3, v2.1 (28 Aug 2026) | supplied by the user, 2026-12-07 | — | VIN range, 3.3 V-only pins, pinout, power filtering, AGND/DGND, SD pull-ups (R5-010, Pass 2) |
| `TI_TPS6217x_SLVSAT8E.pdf` | TI TPS62170/1/2/3, SLVSAT8E (rev. May 2017) | fetched 2026-12-07, https://www.ti.com/lit/ds/symlink/tps62172.pdf | 2017-05 | U6: ratings, pin functions, LC table, current limit, soft start, layout (Pass 2) |
| `Newhaven_NHD-2.7-12864WDW3.pdf` | Newhaven NHD-2.7-12864WDW3, rev. 6 | fetched 2026-12-07, https://newhavendisplay.com/content/specs/NHD-2.7-12864WDW3.pdf | 2024-07-31 | J8: pin table, supply voltage and current (Pass 2) |
| `Murata_DFE201610P-2R2M_LCSC-C237554.pdf` | Murata DFE201610P series reference spec J(E)TE243A-0025-01 | fetched 2026-12-07, LCSC C237554 (the BOM part), https://datasheet.lcsc.com/datasheet/pdf/f153b2d0504e73e7675c7088c2ceb908.pdf?productCode=C237554 | — | L1: inductance, DCR, rated currents (Pass 2) |
| `Murata_BLM18_series_LCSC-C14709.pdf` | Murata chip ferrite bead catalogue (2004), BLM18PG121SN1 row on p5/p15 | fetched 2026-12-07, LCSC C14709 (the BOM part), https://datasheet.lcsc.com/datasheet/pdf/fa365b03943947af82e802e86ce28761.pdf?productCode=C14709 | 2004 | FB2–FB6: 2000 mA, 0.05 Ω (Pass 2) |
| `Jingdao_1N5817W_LCSC-C169541.pdf` | Jingdao 1N5817W–1N5819W (2016.01) | fetched 2026-12-07, LCSC C169541 (the BOM part), https://datasheet.lcsc.com/datasheet/pdf/665971483f8c9c354535996f6590035e.pdf?productCode=C169541 | 2016-01 | D2–D5: VRRM, IF(AV), VF (Pass 2) |
| `JSCJ_MMBT3904_LCSC-C20526.pdf` | JSCJ MMBT3904, rev. 2.1 | fetched 2026-12-07, LCSC C20526 (the BOM part), https://datasheet.lcsc.com/datasheet/pdf/9335632bcfa83df8351353eab379720e.pdf?productCode=C20526 | — | Q1–Q6: VCE(sat), VBE(sat), hFE, leakage (Pass 2) |
| `Cree_CLS6B-FKW_CLD-CT1475-Rev5.pdf` | Cree CLS6B-FKW, CLD-CT1475 rev. 5 | fetched 2026-12-07, https://downloads.cree-led.com/files/ds/h/HB-CLS6B-FKW.pdf | — | The part the schematic names for LED1/LED2, not the fitted part (R5-019) |
| `Wurth_150505M173300_WL-SFTW.pdf` | Würth Elektronik 150505M173300 WL-SFTW, rev. 003.000 | supplied by the user, 2026-12-07 ("we are using wurth LEDs"; DigiKey 732-12000-ND) | 2022-10-25 | LED1/LED2 as fitted: pinout, ratings, land pattern (R5-019, R5-020, R5-021) |
| `ST_STM32H750xB_DS12556-Rev8.pdf` | ST STM32H750xB, DS12556 rev. 8 (the Seed3's MCU) | fetched 2026-12-07, https://www.st.com/resource/en/datasheet/stm32h750vb.pdf | 2026-01 | GPIO output current and injection limits (R5-020) |
| `TI_TPA6110A2_SLOS314B.pdf` | TI TPA6110A2, SLOS314B (rev. March 2011) | fetched 2026-12-07, https://www.ti.com/lit/ds/symlink/tpa6110a2.pdf | 2011-03 | U3: BYPASS pin and C(B) role (R5-003), SHUTDOWN polarity (Pass 3) |
| `ShouHan_TYPE-C16PIN_LCSC-C393939.pdf` | Shenzhen Shouhan TYPE-C 16PIN receptacle specification (drawing rev. A) | fetched 2026-12-07, LCSC C393939 (the BOM part for P2), https://datasheet.lcsc.com/datasheet/pdf/f886749313cb521b2d277b2ec9b06308.pdf?productCode=C393939 | — | P2: recommended PCB layout (p1) vs the GCT USB4105 footprint, ratings (Pass 4) |
| `onsemi_H11L1M_LCSC-C20082.pdf` | Fairchild/onsemi H11L1M, H11L2M, H11L3M rev. 1.0.7 | fetched 2026-12-07, LCSC C20082 (the BOM part, H11L1SR2M), https://datasheet.lcsc.com/datasheet/pdf/6f270c3e3f0f436ca0e73311bc5e85dc.pdf?productCode=C20082 | 2014-09 | U1: ordering code (p8), surface-mount lead-bend package and land pattern (p10) (Pass 4) |
| `SOFNG_DC-050-T20_LCSC-C114916.pdf` | SOFNG DC-050-T20 SMT DC power jack | fetched 2026-12-07, LCSC C114916 (the BOM part for J1), https://datasheet.lcsc.com/datasheet/pdf/f0f1eea3fa89096762bac386a27d6616.pdf?productCode=C114916 | — | J1: PCB layout, body size, 3 A / 12 V DC rating (Pass 4) |

The user also supplied a Cree CLQ6A-FKW datasheet and STEP model on
2026-12-07. It is not the fitted part and no finding cites it, so it is not
archived here.

```
sha256
c4c13c15713f8c32432917afb79a75c09c0d4f69d9cb48ee02cadcfb82fb2ede  Daisy_Seed3_datasheet_v2.1.0.pdf
8cb209c1347d758a96b072e260e6005607f12743be7735a1d1d8b58733fac6c6  TI_TPS6217x_SLVSAT8E.pdf
55d3601d1ce22777cc621ba4446b177f77f6c457d3f7c2e067e8a3453c858374  Newhaven_NHD-2.7-12864WDW3.pdf
51c7fb6d00ab029266b9eb696324cadadcf3b3563c5f5ed7b5b925231c2f7f48  Murata_DFE201610P-2R2M_LCSC-C237554.pdf
a27b3aa8822c9df2f05298b36226bf8d76e1a7a5eb1af0b0a5476a37a51d6196  Murata_BLM18_series_LCSC-C14709.pdf
18995d20806f8c908f5d06e4d1ac2846ce60807754cfebd595b0c53b276a8bc0  Jingdao_1N5817W_LCSC-C169541.pdf
6c2034cb0bd0d85be51c9c4f82aad838a688aa70c20de1a71681be8ec02b659b  JSCJ_MMBT3904_LCSC-C20526.pdf
11b4734231c52e3daca92f814a1b5fadc5bf0d67b789daf436bfbda078817a4f  Cree_CLS6B-FKW_CLD-CT1475-Rev5.pdf
5077c5000992ca3e76143950c1a1356413e499bd00d1b3755dea39acf09cb939  Wurth_150505M173300_WL-SFTW.pdf
40d31484a7c50adc849c455f7b80f29d6a99dc11e3913f2fd92ef346ece7bb53  ST_STM32H750xB_DS12556-Rev8.pdf
5d3b999270b0e205ba28f5eb3034a15f960139bf15e82a29c469f82c96612eba  TI_TPA6110A2_SLOS314B.pdf
5cc6b14f300e1a2df12239804e46340a3a9c07169bcfd225ee0c977ff33fac14  ShouHan_TYPE-C16PIN_LCSC-C393939.pdf
62d483cf817f6ed577a22906747a6c16962be5dd1d54fcc5d9ea3de294721d91  onsemi_H11L1M_LCSC-C20082.pdf
bcd03e46a254310cdb9eba830ba361a12776f42da6eb06601fe9c574e4e0cc87  SOFNG_DC-050-T20_LCSC-C114916.pdf
```
