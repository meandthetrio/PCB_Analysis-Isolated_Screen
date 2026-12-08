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
| `Maxim_MAX9814_rev3.pdf` | Maxim MAX9814, 19-0764 rev. 3 (8/16) | fetched 2026-12-07, https://www.artekit.eu/resources/doc/ak-max9814/max9814-datasheet.pdf (analog.com refused automated fetches; LCSC served a placeholder) | 2016-08 | U4: supply current, input limits, gain (p2), MICOUT load, trilevel input leakage (p3), pin functions (p7), attack/release (p9), TH, MICBIAS, BIAS, CIN (p10), typical application circuit (p11) (Pass 5) |
| `YTL_USBLC6-2P6_LCSC-C53059594.pdf` | YTL USBLC6-2P6 | fetched 2026-12-07, LCSC C53059594 (the BOM part for U2), https://datasheet.lcsc.com/datasheet/pdf/ef20ca9f687753579fb1144bbc6989a2.pdf?productCode=C53059594 | — | U2: pinout and pin functions (p1) (Pass 5) |
| `Hirose_DM3_series_LCSC-C114218.pdf` | Hirose DM3 series microSD connector catalogue (2017.1) | fetched 2026-12-07, LCSC C114218 (the BOM part for P1), https://datasheet.lcsc.com/datasheet/pdf/ed7c38214cbd45158a701879217600e9.pdf?productCode=C114218 | 2017-01 | P1: card detection switch, normally open, closed with a card in, between terminals (A) and (B) (p1, p3) (F-022, Pass 5) |
| `MIDI_CA-033_Electrical_Spec_Update_2014.pdf` | MIDI Manufacturers Association CA-033, MIDI 1.0 Electrical Specification Update (2014) | fetched 2026-12-07, https://midi.org/wp-content/uploads/wpforo/default_attachments/1709416667-ca33-MIDI-10-Electrical-Specification-Update.pdf | 2014 | J3/J6: 3.3 V transmitter resistor table (p2), receiver turn-on current and edge times (p2), no DC path from MIDI IN to ground (p3), transmitter current and short-circuit derivation, buffer short-circuit current (p4–p5) (Pass 5) |
| `MIDI_org_TRS_Type_A_B_article.html` | midi.org, "Updated: How to make your own 3.5 mm mini stereo TRS-to-MIDI 5-pin DIN cables" | fetched 2026-12-07, https://midi.org/updated-how-to-make-your-own-3-5mm-mini-stereo-trs-to-midi-5-pin-din-cables (RP-054 itself is members-only and was not read) | — | J3/J6: TRS Type A mapping, tip = DIN pin 5, ring = pin 4, sleeve = pin 2 (Pass 5) |
| `ST_AN4879_rev13.pdf` | ST AN4879 "Introduction to USB hardware and PCB guidelines using STM32 MCUs", rev. 13 | fetched 2026-12-07, https://www.st.com/resource/en/application_note/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.pdf | — | U2/P2: ESD protection placed as close as possible to the USB connector (p14–p16). This revision has no FS trace-routing rules (Pass 5) |
| `USB_Type-C_Spec_R2.0_excerpt_p1_p236.pdf` | USB Type-C Cable and Connector Specification R2.0 (August 2019), pages 1 and 236 only | fetched 2026-12-07, https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf (full file 373 pages, sha256 87d15160bf8bd25129b27e0b7c5e261ed0b1806b3b0d3a7b5d8b1eb783dc9981; excerpted to keep the repository small) | 2019-08 | R16/R17: sink Rd = 5.1 kΩ ±20 % (±10 % when used to detect source current), Table 4-25 (spec p236 = excerpt p2) (Pass 5) |
| `SameSky_CUI_SJ1-352XN.pdf` | Same Sky (formerly CUI Devices) SJ1-352XN series 3.5 mm jack, 4 pp | fetched 2026-12-08, https://www.cuidevices.com/product/resource/pdf/sj1-352xn.pdf | dated 09/12/2024 | J3–J6: terminal thickness (sleeve/tip/ring 0.20, switches 0.40) and recommended 0.8 × 1.5 slots (p2) (R5-013, R5-014, Pass 6) |
| `Alps_SKHH_catalogue_TA01.pdf` | Alps Alpine SKHH series tact switch catalogue (TA01), 8 pp | fetched 2026-12-08, https://tech.alpsalpine.com/cms.media/product_catalog_ta_01_skhh_en_bf15276fa8.pdf (linked from https://tech.alpsalpine.com/e/products/detail/SKHHLUA010/) | — | TAC_SHIFT_L1/R1: Drawing No.15, pin and peg holes, stem 5.85 ± 0.25 ahead of the pins (p8) (R5-037, Pass 6) |
| `JLCPCB_capabilities_2026-12-08.html`, `.txt` | JLCPCB rigid PCB capabilities page, as served and as text | fetched 2026-12-08, https://jlcpcb.com/capabilities/pcb-capabilities | 2026-12-08 | Plated slot ≥ 0.5 mm wide and ≥ 2 × its width long, slot tolerance +0.13/−0.08; legend line ≥ 0.15 mm, text ≥ 1.0 mm, pad to silk 0.15 mm; copper to routed edge ≥ 0.2 mm; solder mask ink ≥ 10 µm (Pass 6) |
| `Alpha_RE111F_encoder_Tayda_A-6328.pdf` | Taiwan Alpha "11mm Metal Shaft Rotary Encoder" RE111F series, 6 pp (the PDF's own name: A-6328-3.pdf) | supplied by the user, 2026-12-08 ("This is the encoder we are using"), with a Tayda listing screenshot: SKU A-6331, "ROTARY ENCODER 11mm 20 Detents D shaft With Switch Vertical", ALPHA, 6.00 mm D shaft, 15 mm (7+8) | PDF created 2020-02-21 | ENCL1/ENCR1: RE111F-41 P.C.B. mounting detail, 5 × Ø1 holes, tab holes 1.8 × 2.1 at 11.6 centres (p4); RE111F-D1 tab holes (p5); ratings (p1) (R5-014) |
| `UniRoyal_ThickFilm_Chip_SMD-SP-001_V11.pdf` | UNI-ROYAL "Thick Film Chip Resistors, Chip Series", File No. SMD-SP-001, V.11, 12 pp | fetched 2026-12-08, https://www.uni-royal.cn/images/userfile/file/1787191733c56505e6d9ab55c7.pdf | Mar. 17, 2026 | R21, R24–R28 (BOM C23151 0603WAF3900T5E, C23193 0603WAF5100T5E): part code WA = 1/10 W (p2); power rating 0603 1/10 W, 0805 1/8 W, 1206 1/4 W, max working voltage 75 V (p5); full rating to 70 °C ambient, derated to zero at 155 °C (p6); short-time overload 2.5 × RCWV for 5 s, ΔR ±(1.0 % + 0.05 Ω) (p7) (R5-021) |
| `KiCad_9.0.9_stock_footprints.pretty/` | Seven KiCad 9.0.9 stock footprints: `Jack_3.5mm_CUI_SJ1-3525N_Horizontal`, `LED_RGB_5050-6`, `MountingHole_2.2mm_M2` and its `_DIN965`, `_ISO14580`, `_ISO7380` variants, and `RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm` (added later on 2026-12-08) | copied 2026-12-08 from the Ubuntu package kicad-footprints 9.0.9~ubuntu24.04.1 (`/usr/share/kicad/footprints`, installed by `tools/kicad_env_setup.sh`); KiCad library licence, CC-BY-SA 4.0 with the KiCad library exception (kicad.org/libraries/license) | — | Reference geometry: the board's J3–J6, LED1/LED2 and `REF**` footprints compared pad for pad; M2 screw-head radii; ENCL1/ENCR1 = the stock EC11E footprint except the switch pads (R5-013, R5-014, R5-033, R5-038, Pass 6) |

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
37bfc500223dd49d411280dcbf9569d15fb3d0bdcb92e2e73cbd24092b5defb9  Maxim_MAX9814_rev3.pdf
8c21a68749af230d0772c0045cd2ebe40d1e6b8ee05c9af696cc70279305dbaa  YTL_USBLC6-2P6_LCSC-C53059594.pdf
b74bee24f5e7f9bc68b403a21b2c5ff94ca4230072b10a41ca62664ea95a5951  Hirose_DM3_series_LCSC-C114218.pdf
a1670586320e88a60723145e4833723157dfa29ce3fb807954d0b4c0df3fbd0a  MIDI_CA-033_Electrical_Spec_Update_2014.pdf
35cc289ebbf9f53ed176bcb16e7bb73da2daf58c81ba046ff9d828c156d9cdca  MIDI_org_TRS_Type_A_B_article.html
a5fd13b823bcc1d60c118f5320aef16bc332fccdd9b8bc3f898c6096d2251959  ST_AN4879_rev13.pdf
fcea358359c5692f42a94ace70fdece87d52404afbcb608e1707bdd7c85e73dc  USB_Type-C_Spec_R2.0_excerpt_p1_p236.pdf
2da3b72add7e70922b71c10c82c07aee9adb6f09b22d3838e1fabe22f142134f  SameSky_CUI_SJ1-352XN.pdf
12ea2b53b77baefa45a6a542f2ceb8841bb2d482acc4ce47f96288babdaa49b1  Alps_SKHH_catalogue_TA01.pdf
4c5de5bffa6e8d454b1699669fdc4c87b8ae7c31b0a530c022cba69d23e08469  JLCPCB_capabilities_2026-12-08.html
935dab7f84c905a66026d680df096f413ba900e11ce38e00fca8a930b8ec1305  JLCPCB_capabilities_2026-12-08.txt
e8c0037b1c051c52d4001bc32161147bce27fd0b426b570e7a432ef9ac33fc32  KiCad_9.0.9_stock_footprints.pretty/Jack_3.5mm_CUI_SJ1-3525N_Horizontal.kicad_mod
743ec966fd5674b29a1c740bfe750cbc60334e6efd935203f1eeb3219872a8c4  KiCad_9.0.9_stock_footprints.pretty/LED_RGB_5050-6.kicad_mod
3ac1576b6ab02080ac7c2c716030f13550ab602a7a0f61ae0c461ead5263ecc7  KiCad_9.0.9_stock_footprints.pretty/MountingHole_2.2mm_M2.kicad_mod
c5fc32998f47b970155eb6a727af36f88acb673be756f0823fb4212a1673fe60  KiCad_9.0.9_stock_footprints.pretty/MountingHole_2.2mm_M2_DIN965.kicad_mod
91f1819455534ccb30e140f459842e455426f8654868fa63b5ecd9b47b05c4b4  KiCad_9.0.9_stock_footprints.pretty/MountingHole_2.2mm_M2_ISO14580.kicad_mod
4206aa4daf97685f16590d7ba6e2acfd46780ad149a5b6d6c354079db832c6d2  KiCad_9.0.9_stock_footprints.pretty/MountingHole_2.2mm_M2_ISO7380.kicad_mod
fab10ece972ab6e4057288288d683516490ba0a74e60d1e1b0578837c6de991a  KiCad_9.0.9_stock_footprints.pretty/RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm.kicad_mod
6a663a4a7b5ced8bc203e132f2f69e6d7a63d94b26adf2ce5a2698c080216c79  Alpha_RE111F_encoder_Tayda_A-6328.pdf
d27e4cdcdf8fdb4c066ff6030cfc1f46b99efe2a38fe5673fa18a2ee4c7220d3  UniRoyal_ThickFilm_Chip_SMD-SP-001_V11.pdf
```
