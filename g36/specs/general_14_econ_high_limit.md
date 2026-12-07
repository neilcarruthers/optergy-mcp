# g36_econ_high_limit  - Economizer high limits
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.17.1-5.1.17.3 (p.52-53)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_econ_high_limit`), 103 logic blocks, validator errors 0, warnings 0 (0 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Economizer-OFF decision from outdoor conditions, by energy standard, high-limit device and climate zone. The AHU economizer area ORs `hl_off` into its disable conditions.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.17.1 | Economizer disabled when outdoor conditions exceed the high limit for the selected standard, climate zone and device. |
| 5.1.17.2 | ASHRAE 90.1-2019: fixed dry bulb 24 C (zones 1b 2b 3b 3c 4b 4c 5b 5c 6b 7 8), 21 C (5a 6a), 18 C (1a-4a); differential dry bulb TOA > TRA (allowed zones listed in the standard); fixed enthalpy 66 kJ/kg or TOA > 24 C; differential enthalpy hOA > hRA or TOA > 24 C. |
| 5.1.17.3 | Title 24-2019: fixed dry bulb 24/23/22/21 C by CA zone group; differential TOA > TRA - 0/1/2/3 K; fixed enthalpy 66 kJ/kg or 24 C; differential enthalpy is not listed. |
| 5.1.17.1 | Configuration error flag when the device type is not allowed in the zone or the zone is unknown. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-626 | IN | Outdoor air temperature | C | 15 |  |
| AV-627 | IN | Return air temperature | C | 22 |  |
| AV-628 | IN | Outdoor air enthalpy | kJ/kg | 40 |  |
| AV-629 | IN | Return air enthalpy | kJ/kg | 50 |  |
| AV-630 | PAR | Energy standard (1 = ASHRAE 90.1-2019, 2 = Title 24-2019) (Default Value - 1) |  | 1 |  |
| AV-631 | PAR | High-limit device (1 fixed DB, 2 diff DB, 3 fixed enth+DB, 4 diff enth+DB) (Default Value - 1) |  | 1 |  |
| AV-632 | PAR | Climate zone number (ASHRAE 1-8, Title 24 1-16) (Default Value - 5) |  | 5 |  |
| AV-633 | PAR | ASHRAE moisture letter (1 = a, 2 = b, 3 = c, 0 for zones 7-8) (Default Value - 2) |  | 2 |  |
| AV-636 | PAR | Fixed dry-bulb high limit, 90.1 CZ group 24 (Default Value - 24 C) | C | 24 |  |
| AV-637 | PAR | Fixed dry-bulb high limit, 90.1 CZ 5a/6a (Default Value - 21 C) | C | 21 |  |
| AV-638 | PAR | Fixed dry-bulb high limit, 90.1 CZ 1a-4a (Default Value - 18 C) | C | 18 |  |
| AV-639 | PAR | Title 24 high limit, CZ 2/4/10 (Default Value - 23 C) | C | 23 |  |
| AV-640 | PAR | Title 24 high limit, CZ 6/8/9 (Default Value - 22 C) | C | 22 |  |
| AV-641 | PAR | Title 24 high limit, CZ 7 (Default Value - 21 C) | C | 21 |  |
| AV-642 | PAR | Fixed enthalpy high limit (Default Value - 66 kJ/kg) | kJ/kg | 66 |  |
| AV-643 | PAR | Title 24 differential offset, CZ 2/4/10 (Default Value - 1 K) | K | 1 |  |
| AV-644 | PAR | Title 24 differential offset, CZ 6/8/9 (Default Value - 2 K) | K | 2 |  |
| AV-645 | PAR | Title 24 differential offset, CZ 7 (Default Value - 3 K) | K | 3 |  |
| AV-655 | OUT | Fixed dry-bulb limit in effect | C |  |  |
| AV-660 | OUT | Differential dry-bulb offset in effect | K |  |  |
| BV-936 | OUT | Economizer disabled by high limit (5.1.17) |  |  |  |
| BV-948 | OUT | Economizer high-limit configuration error |  |  |  |
| AV-634 | scratch | hl_num x 10 |  |  |  |
| AV-635 | scratch | hl_ASHRAE zone index |  |  |  |
| AV-646 | scratch | Multiplication 570 |  |  |  |
| AV-647 | scratch | Multiplication 580 |  |  |  |
| AV-648 | scratch | Multiplication 590 |  |  |  |
| AV-649 | scratch | hl_90.1 fixed limit |  |  |  |
| AV-650 | scratch | Multiplication 610 |  |  |  |
| AV-651 | scratch | Multiplication 620 |  |  |  |
| AV-652 | scratch | Multiplication 630 |  |  |  |
| AV-653 | scratch | Multiplication 640 |  |  |  |
| AV-654 | scratch | hl_T24 fixed limit |  |  |  |
| AV-656 | scratch | Multiplication 670 |  |  |  |
| AV-657 | scratch | Multiplication 680 |  |  |  |
| AV-658 | scratch | Multiplication 690 |  |  |  |
| AV-659 | scratch | hl_T24 offset |  |  |  |
| AV-661 | scratch | hl_TRA - offset |  |  |  |
| BV-864 | scratch | hl_code = Title 24 |  |  |  |
| BV-865 | scratch | hl_a24==12 |  |  |  |
| BV-866 | scratch | hl_a24==22 |  |  |  |
| BV-867 | scratch | hl_a24==32 |  |  |  |
| BV-868 | scratch | hl_a24==33 |  |  |  |
| BV-869 | scratch | hl_a24==42 |  |  |  |
| BV-870 | scratch | hl_a24==43 |  |  |  |
| BV-871 | scratch | hl_a24==52 |  |  |  |
| BV-872 | scratch | hl_a24==53 |  |  |  |
| BV-873 | scratch | hl_a24==62 |  |  |  |
| BV-874 | scratch | hl_a24==70 |  |  |  |
| BV-875 | scratch | hl_a24==80 |  |  |  |
| BV-876 | scratch | hl_in a24 |  |  |  |
| BV-877 | scratch | hl_a21==51 |  |  |  |
| BV-878 | scratch | hl_a21==61 |  |  |  |
| BV-879 | scratch | hl_in a21 |  |  |  |
| BV-880 | scratch | hl_a18==11 |  |  |  |
| BV-881 | scratch | hl_a18==21 |  |  |  |
| BV-882 | scratch | hl_a18==31 |  |  |  |
| BV-883 | scratch | hl_a18==41 |  |  |  |
| BV-884 | scratch | hl_in a18 |  |  |  |
| BV-885 | scratch | hl_adiff==12 |  |  |  |
| BV-886 | scratch | hl_adiff==22 |  |  |  |
| BV-887 | scratch | hl_adiff==32 |  |  |  |
| BV-888 | scratch | hl_adiff==33 |  |  |  |
| BV-889 | scratch | hl_adiff==42 |  |  |  |
| BV-890 | scratch | hl_adiff==43 |  |  |  |
| BV-891 | scratch | hl_adiff==51 |  |  |  |
| BV-892 | scratch | hl_adiff==52 |  |  |  |
| BV-893 | scratch | hl_adiff==53 |  |  |  |
| BV-894 | scratch | hl_adiff==61 |  |  |  |
| BV-895 | scratch | hl_adiff==62 |  |  |  |
| BV-896 | scratch | hl_adiff==70 |  |  |  |
| BV-897 | scratch | hl_adiff==80 |  |  |  |
| BV-898 | scratch | hl_in adiff |  |  |  |
| BV-899 | scratch | hl_t24_24==1 |  |  |  |
| BV-900 | scratch | hl_t24_24==3 |  |  |  |
| BV-901 | scratch | hl_t24_24==5 |  |  |  |
| BV-902 | scratch | hl_t24_24==11 |  |  |  |
| BV-903 | scratch | hl_t24_24==12 |  |  |  |
| BV-904 | scratch | hl_t24_24==13 |  |  |  |
| BV-905 | scratch | hl_t24_24==14 |  |  |  |
| BV-906 | scratch | hl_t24_24==15 |  |  |  |
| BV-907 | scratch | hl_t24_24==16 |  |  |  |
| BV-908 | scratch | hl_in t24_24 |  |  |  |
| BV-909 | scratch | hl_t24_23==2 |  |  |  |
| BV-910 | scratch | hl_t24_23==4 |  |  |  |
| BV-911 | scratch | hl_t24_23==10 |  |  |  |
| BV-912 | scratch | hl_in t24_23 |  |  |  |
| BV-913 | scratch | hl_t24_22==6 |  |  |  |
| BV-914 | scratch | hl_t24_22==8 |  |  |  |
| BV-915 | scratch | hl_t24_22==9 |  |  |  |
| BV-916 | scratch | hl_in t24_22 |  |  |  |
| BV-917 | scratch | hl_t24_21==7 |  |  |  |
| BV-918 | scratch | hl_dev==1 |  |  |  |
| BV-919 | scratch | hl_dev==2 |  |  |  |
| BV-920 | scratch | hl_dev==3 |  |  |  |
| BV-921 | scratch | hl_dev==4 |  |  |  |
| BV-922 | scratch | x <= y |  |  |  |
| BV-923 | scratch | hl_TOA > fixed limit |  |  |  |
| BV-924 | scratch | x <= y |  |  |  |
| BV-925 | scratch | hl_TOA > TRA - offset |  |  |  |
| BV-926 | scratch | x <= y |  |  |  |
| BV-927 | scratch | hl_hOA > 66 |  |  |  |
| BV-928 | scratch | x <= y |  |  |  |
| BV-929 | scratch | hl_TOA > 24 |  |  |  |
| BV-930 | scratch | hl_enth fixed or DB |  |  |  |
| BV-931 | scratch | x <= y |  |  |  |
| BV-932 | scratch | hl_hOA > hRA |  |  |  |
| BV-933 | scratch | x <= y |  |  |  |
| BV-934 | scratch | hl_TOA > 24 (b) |  |  |  |
| BV-935 | scratch | hl_diff enth or DB |  |  |  |
| BV-937 | scratch | And 910 |  |  |  |
| BV-938 | scratch | And 920 |  |  |  |
| BV-939 | scratch | And 930 |  |  |  |
| BV-940 | scratch | And 940 |  |  |  |
| BV-941 | scratch | hl_known ASHRAE zone |  |  |  |
| BV-942 | scratch | hl_known T24 zone |  |  |  |
| BV-943 | scratch | hl_zone known |  |  |  |
| BV-944 | scratch | hl_T24 device types |  |  |  |
| BV-945 | scratch | And 1000 |  |  |  |
| BV-946 | scratch | hl_90.1 allowed |  |  |  |
| BV-947 | scratch | hl_device allowed |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-1030 | 103 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Outdoor air temperature | Output → AV-626 | | |
| main | — | Input | Return air temperature | Output → AV-627 | | |
| main | — | Input | Outdoor air enthalpy | Output → AV-628 | | |
| main | — | Input | Return air enthalpy | Output → AV-629 | | |
| main | — | Input | Energy standard (1 = ASHRAE 90.1-2019, 2 = Title 24-2019) (Default Value - 1) | Output → AV-630 | | |
| main | — | Input | High-limit device (1 fixed DB, 2 diff DB, 3 fixed enth+DB, 4 diff enth+DB) (Default Value - 1) | Output → AV-631 | | |
| main | — | Input | Climate zone number (ASHRAE 1-8, Title 24 1-16) (Default Value - 5) | Output → AV-632 | | |
| main | — | Input | ASHRAE moisture letter (1 = a, 2 = b, 3 = c, 0 for zones 7-8) (Default Value - 2) | Output → AV-633 | | |
| main | 10 | Within | hl_code = Title 24 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-630 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-864 |  |  |
| main | 20 | Multiplication | hl_num x 10 | Input → AV-632 |  |  |
|  |  |  |  | Multiplier → 10 |  |  |
|  |  |  |  | Output → AV-634 |  |  |
| main | 30 | Addition | hl_ASHRAE zone index | Input 1 → AV-634 |  |  |
|  |  |  |  | Input 2 → AV-633 |  |  |
|  |  |  |  | Output → AV-635 |  |  |
| main | 40 | Within | hl_a24==12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-865 |  |  |
| main | 50 | Within | hl_a24==22 | High Limit → 22 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 22 |  |  |
|  |  |  |  | Output → BV-866 |  |  |
| main | 60 | Within | hl_a24==32 | High Limit → 32 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 32 |  |  |
|  |  |  |  | Output → BV-867 |  |  |
| main | 70 | Within | hl_a24==33 | High Limit → 33 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 33 |  |  |
|  |  |  |  | Output → BV-868 |  |  |
| main | 80 | Within | hl_a24==42 | High Limit → 42 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 42 |  |  |
|  |  |  |  | Output → BV-869 |  |  |
| main | 90 | Within | hl_a24==43 | High Limit → 43 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 43 |  |  |
|  |  |  |  | Output → BV-870 |  |  |
| main | 100 | Within | hl_a24==52 | High Limit → 52 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 52 |  |  |
|  |  |  |  | Output → BV-871 |  |  |
| main | 110 | Within | hl_a24==53 | High Limit → 53 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 53 |  |  |
|  |  |  |  | Output → BV-872 |  |  |
| main | 120 | Within | hl_a24==62 | High Limit → 62 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 62 |  |  |
|  |  |  |  | Output → BV-873 |  |  |
| main | 130 | Within | hl_a24==70 | High Limit → 70 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 70 |  |  |
|  |  |  |  | Output → BV-874 |  |  |
| main | 140 | Within | hl_a24==80 | High Limit → 80 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 80 |  |  |
|  |  |  |  | Output → BV-875 |  |  |
| main | 150 | Or | hl_in a24 | Input 1 → BV-865 |  |  |
|  |  |  |  | Input 2 → BV-866 |  |  |
|  |  |  |  | Input 3 → BV-867 |  |  |
|  |  |  |  | Input 4 → BV-868 |  |  |
|  |  |  |  | Input 5 → BV-869 |  |  |
|  |  |  |  | Input 6 → BV-870 |  |  |
|  |  |  |  | Input 7 → BV-871 |  |  |
|  |  |  |  | Input 8 → BV-872 |  |  |
|  |  |  |  | Input 9 → BV-873 |  |  |
|  |  |  |  | Input 10 → BV-874 |  |  |
|  |  |  |  | Input 11 → BV-875 |  |  |
|  |  |  |  | Output → BV-876 |  |  |
| main | 160 | Within | hl_a21==51 | High Limit → 51 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 51 |  |  |
|  |  |  |  | Output → BV-877 |  |  |
| main | 170 | Within | hl_a21==61 | High Limit → 61 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 61 |  |  |
|  |  |  |  | Output → BV-878 |  |  |
| main | 180 | Or | hl_in a21 | Input 1 → BV-877 |  |  |
|  |  |  |  | Input 2 → BV-878 |  |  |
|  |  |  |  | Output → BV-879 |  |  |
| main | 190 | Within | hl_a18==11 | High Limit → 11 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 11 |  |  |
|  |  |  |  | Output → BV-880 |  |  |
| main | 200 | Within | hl_a18==21 | High Limit → 21 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 21 |  |  |
|  |  |  |  | Output → BV-881 |  |  |
| main | 210 | Within | hl_a18==31 | High Limit → 31 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 31 |  |  |
|  |  |  |  | Output → BV-882 |  |  |
| main | 220 | Within | hl_a18==41 | High Limit → 41 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 41 |  |  |
|  |  |  |  | Output → BV-883 |  |  |
| main | 230 | Or | hl_in a18 | Input 1 → BV-880 |  |  |
|  |  |  |  | Input 2 → BV-881 |  |  |
|  |  |  |  | Input 3 → BV-882 |  |  |
|  |  |  |  | Input 4 → BV-883 |  |  |
|  |  |  |  | Output → BV-884 |  |  |
| main | 240 | Within | hl_adiff==12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-885 |  |  |
| main | 250 | Within | hl_adiff==22 | High Limit → 22 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 22 |  |  |
|  |  |  |  | Output → BV-886 |  |  |
| main | 260 | Within | hl_adiff==32 | High Limit → 32 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 32 |  |  |
|  |  |  |  | Output → BV-887 |  |  |
| main | 270 | Within | hl_adiff==33 | High Limit → 33 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 33 |  |  |
|  |  |  |  | Output → BV-888 |  |  |
| main | 280 | Within | hl_adiff==42 | High Limit → 42 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 42 |  |  |
|  |  |  |  | Output → BV-889 |  |  |
| main | 290 | Within | hl_adiff==43 | High Limit → 43 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 43 |  |  |
|  |  |  |  | Output → BV-890 |  |  |
| main | 300 | Within | hl_adiff==51 | High Limit → 51 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 51 |  |  |
|  |  |  |  | Output → BV-891 |  |  |
| main | 310 | Within | hl_adiff==52 | High Limit → 52 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 52 |  |  |
|  |  |  |  | Output → BV-892 |  |  |
| main | 320 | Within | hl_adiff==53 | High Limit → 53 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 53 |  |  |
|  |  |  |  | Output → BV-893 |  |  |
| main | 330 | Within | hl_adiff==61 | High Limit → 61 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 61 |  |  |
|  |  |  |  | Output → BV-894 |  |  |
| main | 340 | Within | hl_adiff==62 | High Limit → 62 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 62 |  |  |
|  |  |  |  | Output → BV-895 |  |  |
| main | 350 | Within | hl_adiff==70 | High Limit → 70 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 70 |  |  |
|  |  |  |  | Output → BV-896 |  |  |
| main | 360 | Within | hl_adiff==80 | High Limit → 80 |  |  |
|  |  |  |  | Input → AV-635 |  |  |
|  |  |  |  | Low Limit → 80 |  |  |
|  |  |  |  | Output → BV-897 |  |  |
| main | 370 | Or | hl_in adiff | Input 1 → BV-885 |  |  |
|  |  |  |  | Input 2 → BV-886 |  |  |
|  |  |  |  | Input 3 → BV-887 |  |  |
|  |  |  |  | Input 4 → BV-888 |  |  |
|  |  |  |  | Input 5 → BV-889 |  |  |
|  |  |  |  | Input 6 → BV-890 |  |  |
|  |  |  |  | Input 7 → BV-891 |  |  |
|  |  |  |  | Input 8 → BV-892 |  |  |
|  |  |  |  | Input 9 → BV-893 |  |  |
|  |  |  |  | Input 10 → BV-894 |  |  |
|  |  |  |  | Input 11 → BV-895 |  |  |
|  |  |  |  | Input 12 → BV-896 |  |  |
|  |  |  |  | Input 13 → BV-897 |  |  |
|  |  |  |  | Output → BV-898 |  |  |
| main | 380 | Within | hl_t24_24==1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-899 |  |  |
| main | 390 | Within | hl_t24_24==3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-900 |  |  |
| main | 400 | Within | hl_t24_24==5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-901 |  |  |
| main | 410 | Within | hl_t24_24==11 | High Limit → 11 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 11 |  |  |
|  |  |  |  | Output → BV-902 |  |  |
| main | 420 | Within | hl_t24_24==12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-903 |  |  |
| main | 430 | Within | hl_t24_24==13 | High Limit → 13 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 13 |  |  |
|  |  |  |  | Output → BV-904 |  |  |
| main | 440 | Within | hl_t24_24==14 | High Limit → 14 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 14 |  |  |
|  |  |  |  | Output → BV-905 |  |  |
| main | 450 | Within | hl_t24_24==15 | High Limit → 15 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 15 |  |  |
|  |  |  |  | Output → BV-906 |  |  |
| main | 460 | Within | hl_t24_24==16 | High Limit → 16 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 16 |  |  |
|  |  |  |  | Output → BV-907 |  |  |
| main | 470 | Or | hl_in t24_24 | Input 1 → BV-899 |  |  |
|  |  |  |  | Input 2 → BV-900 |  |  |
|  |  |  |  | Input 3 → BV-901 |  |  |
|  |  |  |  | Input 4 → BV-902 |  |  |
|  |  |  |  | Input 5 → BV-903 |  |  |
|  |  |  |  | Input 6 → BV-904 |  |  |
|  |  |  |  | Input 7 → BV-905 |  |  |
|  |  |  |  | Input 8 → BV-906 |  |  |
|  |  |  |  | Input 9 → BV-907 |  |  |
|  |  |  |  | Output → BV-908 |  |  |
| main | 480 | Within | hl_t24_23==2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-909 |  |  |
| main | 490 | Within | hl_t24_23==4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-910 |  |  |
| main | 500 | Within | hl_t24_23==10 | High Limit → 10 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 10 |  |  |
|  |  |  |  | Output → BV-911 |  |  |
| main | 510 | Or | hl_in t24_23 | Input 1 → BV-909 |  |  |
|  |  |  |  | Input 2 → BV-910 |  |  |
|  |  |  |  | Input 3 → BV-911 |  |  |
|  |  |  |  | Output → BV-912 |  |  |
| main | 520 | Within | hl_t24_22==6 | High Limit → 6 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 6 |  |  |
|  |  |  |  | Output → BV-913 |  |  |
| main | 530 | Within | hl_t24_22==8 | High Limit → 8 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 8 |  |  |
|  |  |  |  | Output → BV-914 |  |  |
| main | 540 | Within | hl_t24_22==9 | High Limit → 9 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 9 |  |  |
|  |  |  |  | Output → BV-915 |  |  |
| main | 550 | Or | hl_in t24_22 | Input 1 → BV-913 |  |  |
|  |  |  |  | Input 2 → BV-914 |  |  |
|  |  |  |  | Input 3 → BV-915 |  |  |
|  |  |  |  | Output → BV-916 |  |  |
| main | 560 | Within | hl_t24_21==7 | High Limit → 7 |  |  |
|  |  |  |  | Input → AV-632 |  |  |
|  |  |  |  | Low Limit → 7 |  |  |
|  |  |  |  | Output → BV-917 |  |  |
| main | — | Input | Fixed dry-bulb high limit, 90.1 CZ group 24 (Default Value - 24) | Output → AV-636 | | |
| main | — | Input | Fixed dry-bulb high limit, 90.1 CZ 5a/6a (Default Value - 21) | Output → AV-637 | | |
| main | — | Input | Fixed dry-bulb high limit, 90.1 CZ 1a-4a (Default Value - 18) | Output → AV-638 | | |
| main | — | Input | Title 24 high limit, CZ 2/4/10 (Default Value - 23) | Output → AV-639 | | |
| main | — | Input | Title 24 high limit, CZ 6/8/9 (Default Value - 22) | Output → AV-640 | | |
| main | — | Input | Title 24 high limit, CZ 7 (Default Value - 21) | Output → AV-641 | | |
| main | — | Input | Fixed enthalpy high limit (Default Value - 66) | Output → AV-642 | | |
| main | — | Input | Title 24 differential offset, CZ 2/4/10 (Default Value - 1) | Output → AV-643 | | |
| main | — | Input | Title 24 differential offset, CZ 6/8/9 (Default Value - 2) | Output → AV-644 | | |
| main | — | Input | Title 24 differential offset, CZ 7 (Default Value - 3) | Output → AV-645 | | |
| main | 570 | Multiplication |  | Input → BV-876 |  |  |
|  |  |  |  | Multiplier → AV-636 |  |  |
|  |  |  |  | Output → AV-646 |  |  |
| main | 580 | Multiplication |  | Input → BV-879 |  |  |
|  |  |  |  | Multiplier → AV-637 |  |  |
|  |  |  |  | Output → AV-647 |  |  |
| main | 590 | Multiplication |  | Input → BV-884 |  |  |
|  |  |  |  | Multiplier → AV-638 |  |  |
|  |  |  |  | Output → AV-648 |  |  |
| main | 600 | Addition | hl_90.1 fixed limit | Input 1 → AV-646 |  |  |
|  |  |  |  | Input 2 → AV-647 |  |  |
|  |  |  |  | Input 3 → AV-648 |  |  |
|  |  |  |  | Output → AV-649 |  |  |
| main | 610 | Multiplication |  | Input → BV-908 |  |  |
|  |  |  |  | Multiplier → AV-636 |  |  |
|  |  |  |  | Output → AV-650 |  |  |
| main | 620 | Multiplication |  | Input → BV-912 |  |  |
|  |  |  |  | Multiplier → AV-639 |  |  |
|  |  |  |  | Output → AV-651 |  |  |
| main | 630 | Multiplication |  | Input → BV-916 |  |  |
|  |  |  |  | Multiplier → AV-640 |  |  |
|  |  |  |  | Output → AV-652 |  |  |
| main | 640 | Multiplication |  | Input → BV-917 |  |  |
|  |  |  |  | Multiplier → AV-641 |  |  |
|  |  |  |  | Output → AV-653 |  |  |
| main | 650 | Addition | hl_T24 fixed limit | Input 1 → AV-650 |  |  |
|  |  |  |  | Input 2 → AV-651 |  |  |
|  |  |  |  | Input 3 → AV-652 |  |  |
|  |  |  |  | Input 4 → AV-653 |  |  |
|  |  |  |  | Output → AV-654 |  |  |
| main | — | Output | Fixed dry-bulb limit in effect | In → AV-655 | | |
| main | 660 | Switch | hl_fixed limit | Control → BV-864 |  |  |
|  |  |  |  | ON → AV-654 |  |  |
|  |  |  |  | OFF → AV-649 |  |  |
|  |  |  |  | Output → AV-655 |  |  |
| main | 670 | Multiplication |  | Input → BV-912 |  |  |
|  |  |  |  | Multiplier → AV-643 |  |  |
|  |  |  |  | Output → AV-656 |  |  |
| main | 680 | Multiplication |  | Input → BV-916 |  |  |
|  |  |  |  | Multiplier → AV-644 |  |  |
|  |  |  |  | Output → AV-657 |  |  |
| main | 690 | Multiplication |  | Input → BV-917 |  |  |
|  |  |  |  | Multiplier → AV-645 |  |  |
|  |  |  |  | Output → AV-658 |  |  |
| main | 700 | Addition | hl_T24 offset | Input 1 → AV-656 |  |  |
|  |  |  |  | Input 2 → AV-657 |  |  |
|  |  |  |  | Input 3 → AV-658 |  |  |
|  |  |  |  | Output → AV-659 |  |  |
| main | — | Output | Differential dry-bulb offset in effect | In → AV-660 | | |
| main | 710 | Switch | hl_differential offset | Control → BV-864 |  |  |
|  |  |  |  | ON → AV-659 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-660 |  |  |
| main | 720 | Within | hl_dev==1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-631 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-918 |  |  |
| main | 730 | Within | hl_dev==2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-631 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-919 |  |  |
| main | 740 | Within | hl_dev==3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-631 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-920 |  |  |
| main | 750 | Within | hl_dev==4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-631 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-921 |  |  |
| main | 760 | Within | x <= y | High Limit → AV-655 |  |  |
|  |  |  |  | Input → AV-626 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-922 |  |  |
| main | 770 | Transfer | hl_TOA > fixed limit | Input → BV-922 | ✓ |  |
|  |  |  |  | Output → BV-923 |  |  |
| main | 780 | Subtraction | hl_TRA - offset | Input 1 → AV-627 |  |  |
|  |  |  |  | Input 2 → AV-660 |  |  |
|  |  |  |  | Output → AV-661 |  |  |
| main | 790 | Within | x <= y | High Limit → AV-661 |  |  |
|  |  |  |  | Input → AV-626 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-924 |  |  |
| main | 800 | Transfer | hl_TOA > TRA - offset | Input → BV-924 | ✓ |  |
|  |  |  |  | Output → BV-925 |  |  |
| main | 810 | Within | x <= y | High Limit → AV-642 |  |  |
|  |  |  |  | Input → AV-628 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-926 |  |  |
| main | 820 | Transfer | hl_hOA > 66 | Input → BV-926 | ✓ |  |
|  |  |  |  | Output → BV-927 |  |  |
| main | 830 | Within | x <= y | High Limit → AV-636 |  |  |
|  |  |  |  | Input → AV-626 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-928 |  |  |
| main | 840 | Transfer | hl_TOA > 24 | Input → BV-928 | ✓ |  |
|  |  |  |  | Output → BV-929 |  |  |
| main | 850 | Or | hl_enth fixed or DB | Input 1 → BV-927 |  |  |
|  |  |  |  | Input 2 → BV-929 |  |  |
|  |  |  |  | Output → BV-930 |  |  |
| main | 860 | Within | x <= y | High Limit → AV-629 |  |  |
|  |  |  |  | Input → AV-628 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-931 |  |  |
| main | 870 | Transfer | hl_hOA > hRA | Input → BV-931 | ✓ |  |
|  |  |  |  | Output → BV-932 |  |  |
| main | 880 | Within | x <= y | High Limit → AV-636 |  |  |
|  |  |  |  | Input → AV-626 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-933 |  |  |
| main | 890 | Transfer | hl_TOA > 24 (b) | Input → BV-933 | ✓ |  |
|  |  |  |  | Output → BV-934 |  |  |
| main | 900 | Or | hl_diff enth or DB | Input 1 → BV-932 |  |  |
|  |  |  |  | Input 2 → BV-934 |  |  |
|  |  |  |  | Output → BV-935 |  |  |
| main | — | Output | Economizer disabled by high limit (5.1.17) | In → BV-936 | | |
| main | 910 | And |  | Input 1 → BV-918 |  |  |
|  |  |  |  | Input 2 → BV-923 |  |  |
|  |  |  |  | Output → BV-937 |  |  |
| main | 920 | And |  | Input 1 → BV-919 |  |  |
|  |  |  |  | Input 2 → BV-925 |  |  |
|  |  |  |  | Output → BV-938 |  |  |
| main | 930 | And |  | Input 1 → BV-920 |  |  |
|  |  |  |  | Input 2 → BV-930 |  |  |
|  |  |  |  | Output → BV-939 |  |  |
| main | 940 | And |  | Input 1 → BV-921 |  |  |
|  |  |  |  | Input 2 → BV-935 |  |  |
|  |  |  |  | Output → BV-940 |  |  |
| main | 950 | Or | hl_economizer OFF | Input 1 → BV-937 |  |  |
|  |  |  |  | Input 2 → BV-938 |  |  |
|  |  |  |  | Input 3 → BV-939 |  |  |
|  |  |  |  | Input 4 → BV-940 |  |  |
|  |  |  |  | Output → BV-936 |  |  |
| main | 960 | Or | hl_known ASHRAE zone | Input 1 → BV-876 |  |  |
|  |  |  |  | Input 2 → BV-879 |  |  |
|  |  |  |  | Input 3 → BV-884 |  |  |
|  |  |  |  | Output → BV-941 |  |  |
| main | 970 | Or | hl_known T24 zone | Input 1 → BV-908 |  |  |
|  |  |  |  | Input 2 → BV-912 |  |  |
|  |  |  |  | Input 3 → BV-916 |  |  |
|  |  |  |  | Input 4 → BV-917 |  |  |
|  |  |  |  | Output → BV-942 |  |  |
| main | 980 | Switch | hl_zone known | Control → BV-864 |  |  |
|  |  |  |  | ON → BV-942 |  |  |
|  |  |  |  | OFF → BV-941 |  |  |
|  |  |  |  | Output → BV-943 |  |  |
| main | 990 | Or | hl_T24 device types | Input 1 → BV-918 |  |  |
|  |  |  |  | Input 2 → BV-919 |  |  |
|  |  |  |  | Input 3 → BV-920 |  |  |
|  |  |  |  | Output → BV-944 |  |  |
| main | 1000 | And |  | Input 1 → BV-919 |  |  |
|  |  |  |  | Input 2 → BV-898 |  |  |
|  |  |  |  | Output → BV-945 |  |  |
| main | 1010 | Or | hl_90.1 allowed | Input 1 → BV-918 |  |  |
|  |  |  |  | Input 2 → BV-945 |  |  |
|  |  |  |  | Input 3 → BV-920 |  |  |
|  |  |  |  | Input 4 → BV-921 |  |  |
|  |  |  |  | Output → BV-946 |  |  |
| main | 1020 | Switch | hl_device allowed | Control → BV-864 |  |  |
|  |  |  |  | ON → BV-944 |  |  |
|  |  |  |  | OFF → BV-946 |  |  |
|  |  |  |  | Output → BV-947 |  |  |
| main | — | Output | Economizer high-limit configuration error | In → BV-948 | | |
| main | 1030 | Or | hl_config error | Input 1 → BV-943 | ✓ |  |
|  |  |  |  | Input 2 → BV-947 | ✓ |  |
|  |  |  |  | Output → BV-948 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | code 1, zone 5b, device 1, TOA 24.05 | hl_off = 1 |
| 2 | code 2, zone 7, device 2, TRA 22, TOA 19.05 | hl_off = 1 |
| 3 | code 1, zone 1a, device 2 | hl_cfg_err = 1 |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. hOA / hRA enthalpies are inputs (Enthalpy block not in the generator catalogue).
- 2. No hysteresis: the standard defines none at this clause (the AHU area may add its own re-enable delay per 5.16).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
