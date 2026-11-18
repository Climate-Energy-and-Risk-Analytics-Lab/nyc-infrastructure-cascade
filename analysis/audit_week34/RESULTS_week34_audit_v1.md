# Week 34 audit: confirmation runs

Repository HEAD recorded by the runs: 1b876d6. Static forcing, looks at 0/6/24/48/96 h, production draws (generators 42 / 43) unless stated.

## 1. Toy checks

- Chain A->B->C->D with 2-h buffers on the production looks: committed engine {'B': 6.0, 'C': 24.0, 'D': 48.0}, earliest-time rule {'B': 2.0, 'C': 4.0, 'D': 6.0} (continuous time B=2, C=4, D=6).
- Converging paths, 20/13/1/1 on the production grid: order ABCD: first-patch {'B': 20.0, 'C': 13.0, 'D': 21.0}, earliest-time {'B': 14.0, 'C': 13.0, 'D': 15.0}; order ACBD: first-patch {'B': 14.0, 'C': 13.0, 'D': 15.0}, earliest-time {'B': 14.0, 'C': 13.0, 'D': 15.0}
- Converging paths, 10/1/1/1 on looks [0, 24]: order ABCD: first-patch {'B': 10.0, 'C': 1.0, 'D': 11.0}, earliest-time {'B': 2.0, 'C': 1.0, 'D': 3.0}; order ACBD: first-patch {'B': 2.0, 'C': 1.0, 'D': 3.0}, earliest-time {'B': 2.0, 'C': 1.0, 'D': 3.0}
- Split-half vs perfect model, probabilities uniform on 0.05-0.95: perfect 0.00050 above target entropy, split-half 0.00151 (ratio 3.0).
- Split-half vs perfect model, rare events included (1e-4 to 0.5, log-uniform): perfect 0.00049 above target entropy, split-half 0.00307 (ratio 6.2).

## 2. Graph facts

- Hospital water links: 60; from wastewater / pollution-control / sludge sites: 53; by subtype {'WASTEWATER TREATMENT PLANT': 6, 'PUMPING STATION': 7, 'SLUDGE DE-WATERING FACILITY': 1, 'WASTEWATER PUMPING STATION': 35, 'POLLUTION CONTROL FACILITY': 7, 'WATER POLLUTION CONTROL PLANT': 4}.
- External sites by system: {'power': 91, 'water': 2, 'fuel': 6}; wet external sites per storm over 71 depth columns: min 1, median 6, max 9.

| Terminal | Stations | Feeding substation | External | Substation depth m | SCADA source (id, depth m, P(seed)) |
|---|---|---|---|---|---|
| Bayonne Terminal Complex | 150 | New Brighton Substation | True | 0.00 | none |
| Tremley Point Terminal (Linden, NJ) | 41 | Unknown133139 | True | 0.00 | none |
| Perth Amboy Terminal | 13 | Sewaren | True | 0.00 | none |
| Bronx Terminal (Hunts Point) | 525 | Mott Haven | False | 0.00 | telecom_cluster_01185, 0.00, 0.00 |
| Brooklyn Terminal (Gowanus) | 362 | Unknown124209 | False | 0.00 | telecom_cluster_02128, 0.33, 0.57 |
| Staten Island Terminal (Howland Hook) | 90 | Howland Hook | True | 0.98 | none |

## 3. Checks from tracked result files

- Run-index correlation of per-run 96-h counts between held-out storms: median 0.057, max 0.885; shuffled 99th percentile of |r| 0.085. Top pairs: 0.885 (syn_ts_258_9_3p0022 vs syn2_t33w13_wl3p458); 0.829 (syn_ts_808_27_3p7885 vs syn2_t857w1_wl3p800); 0.545 (syn2_t857w1_wl3p800 vs syn2_t116w1_wl4p130).

| Cell | Mean test loss, start 1 / 2 | Lookup at or below split-half (of 12 GISSR storms) | Model at or below split-half (of 13) |
|---|---|---|---|
| static_plain | 0.0692 / 0.0687 | 6 | 0 |
| static_timing | 0.0710 / 0.0694 | 6 | 0 |
| arrival_plain | 0.1157 / 0.1155 | 0 | 0 |
| arrival_timing | 0.1032 / 0.1040 | 0 | 0 |

Two-group check, static labels (1,000 simulator runs per storm, non-seed failures at 96 h):

| Storm | Mean | Separated | Empty interval | Low group (mean, share) | High group (mean, share) | Dip p |
|---|---|---|---|---|---|---|
| syn2_t449w6_wl2p103 | 187 | False | 240-250 | 180, 92% | 267, 8% | n/a |
| syn_ts_914_6_1p2955 | 222 | False | 133-142 | 111, 8% | 231, 92% | n/a |
| syn2_t580w24_wl2p439 | 1026 | True | 455-1417 | 326, 42% | 1534, 58% | n/a |
| syn2_t934c34_wl2p777 | 1487 | True | 567-1459 | 469, 9% | 1593, 91% | n/a |
| syn2_t270w17_wl3p116 | 1712 | True | 1070-1466 | 765, 2% | 1733, 98% | n/a |
| syn_ts_258_9_3p0022 | 1824 | False | 1658-1665 | 1552, 10% | 1854, 90% | n/a |
| syn2_t33w13_wl3p458 | 1850 | False | 1697-1708 | 1558, 8% | 1876, 92% | n/a |
| geoclaw_2050 | 1890 | False | 1763-1770 | 1708, 2% | 1895, 98% | n/a |
| syn_ts_808_27_3p7885 | 1919 | False | 1761-1772 | 1598, 2% | 1926, 98% | n/a |
| syn_ts_605_5_3p7563 | 1941 | False | 2024-2027 | 1929, 98% | 2515, 2% | n/a |
| syn2_t857w1_wl3p800 | 1949 | False | 1830-1838 | 1733, 3% | 1956, 97% | n/a |
| syn2_t116w1_wl4p130 | 1966 | False | 1866-1871 | 1825, 3% | 1970, 97% | n/a |
| syn2_t198w16_wl4p722 | 1999 | True | 2107-2567 | 1961, 94% | 2660, 6% | n/a |

Two-group check, arrival labels (1,000 simulator runs per storm, non-seed failures at 96 h):

| Storm | Mean | Separated | Empty interval | Low group (mean, share) | High group (mean, share) | Dip p |
|---|---|---|---|---|---|---|
| syn_ts_914_6_1p2955 | 231 | False | 141-146 | 117, 7% | 239, 93% | n/a |
| syn2_t449w6_wl2p103 | 271 | False | 152-161 | 112, 10% | 288, 90% | n/a |
| syn2_t580w24_wl2p439 | 1084 | True | 614-1439 | 397, 42% | 1582, 58% | n/a |
| syn2_t934c34_wl2p777 | 1649 | True | 983-1533 | 661, 9% | 1752, 91% | n/a |
| syn2_t270w17_wl3p116 | 1977 | False | 2147-2747 | 1919, 94% | 2907, 6% | n/a |
| syn_ts_258_9_3p0022 | 2672 | False | 2406-2720 | 2019, 41% | 3128, 59% | n/a |
| syn2_t33w13_wl3p458 | 2932 | False | 2447-2740 | 2024, 16% | 3103, 84% | n/a |
| syn2_t857w1_wl3p800 | 2984 | False | 2177-2471 | 2099, 11% | 3094, 89% | n/a |
| syn2_t198w16_wl4p722 | 3089 | False | 2910-3016 | 2796, 4% | 3101, 96% | n/a |
| syn2_t116w1_wl4p130 | 3102 | False | 2926-3020 | 2810, 12% | 3143, 88% | n/a |
| syn_ts_605_5_3p7563 | 3145 | False | 3199-3203 | 3121, 84% | 3267, 16% | n/a |
| geoclaw_2050 | 3156 | True | 2393-2763 | 2032, 3% | 3190, 97% | n/a |
| syn_ts_808_27_3p7885 | 3171 | False | 2940-3052 | 2756, 5% | 3193, 95% | n/a |

## 4. Paired pilot of single simulator changes

Change in mean failed sites against the committed engine (REF), same draws and buffers in every variant.

| Storm | Runs | Mean seeds | REF failed by 6 / 24 / 48 / 96 h | EXACT at 96 h | FUEL_OFF at 96 h | WATER_OFF at 96 h | SCADA_OFF at 96 h | EXT_ON at 96 h |
|---|---|---|---|---|---|---|---|---|
| geoclaw_2050 | 200 | 295.9 | 678 / 1266 / 1537 / 2187 | +16.1 % | -30.8 % | -1.1 % | -65.2 % | +14.3 % |
| syn2_t580w24_wl2p439 | 200 | 140.3 | 283 / 573 / 659 / 1169 | +10.9 % | -47.8 % | -1.2 % | -71.1 % | +22.9 % |
| syn_ts_605_5_3p7563 | 200 | 611.9 | 1365 / 1794 / 2129 / 2554 | +11.7 % | -22.2 % | -0.9 % | -20.5 % | +13.6 % |
| syn_ts_880_9_2p6632 | 200 | 276.5 | 586 / 1082 / 1233 / 1989 | +9.6 % | -39.6 % | -1.2 % | -65.1 % | +16.1 % |
| syn_ts_914_6_1p2955 | 200 | 91.5 | 190 / 257 / 289 / 312 | +5.6 % | -8.8 % | -3.3 % | -36.9 % | +69.3 % |

All horizons (change against REF at 6 / 24 / 48 / 96 h):

| Storm | Runs | Variant | 6 h | 24 h | 48 h | 96 h |
|---|---|---|---|---|---|---|
| geoclaw_2050 | 200 | EXACT | +26.2 % | +21.5 % | +20.2 % | +16.1 % |
| geoclaw_2050 | 200 | FUEL_OFF | -0.0 % | -0.5 % | -5.6 % | -30.8 % |
| geoclaw_2050 | 200 | WATER_OFF | -0.0 % | -1.0 % | -1.8 % | -1.1 % |
| geoclaw_2050 | 200 | SCADA_OFF | -13.1 % | -47.4 % | -53.5 % | -65.2 % |
| geoclaw_2050 | 200 | EXT_ON | +13.0 % | +9.2 % | +10.2 % | +14.3 % |
| syn2_t580w24_wl2p439 | 200 | EXACT | +38.4 % | +3.3 % | +20.3 % | +10.9 % |
| syn2_t580w24_wl2p439 | 200 | FUEL_OFF | -0.0 % | -0.7 % | -9.6 % | -47.8 % |
| syn2_t580w24_wl2p439 | 200 | WATER_OFF | -0.0 % | -0.9 % | -2.1 % | -1.2 % |
| syn2_t580w24_wl2p439 | 200 | SCADA_OFF | -12.7 % | -53.3 % | -54.4 % | -71.1 % |
| syn2_t580w24_wl2p439 | 200 | EXT_ON | +23.7 % | +15.9 % | +19.4 % | +22.9 % |
| syn_ts_605_5_3p7563 | 200 | EXACT | +4.5 % | +14.4 % | +9.2 % | +11.7 % |
| syn_ts_605_5_3p7563 | 200 | FUEL_OFF | -0.0 % | -1.0 % | -8.0 % | -22.2 % |
| syn_ts_605_5_3p7563 | 200 | WATER_OFF | -0.0 % | -0.9 % | -1.5 % | -0.9 % |
| syn_ts_605_5_3p7563 | 200 | SCADA_OFF | -6.3 % | -19.9 % | -23.3 % | -20.5 % |
| syn_ts_605_5_3p7563 | 200 | EXT_ON | +9.8 % | +7.6 % | +9.2 % | +13.6 % |
| syn_ts_880_9_2p6632 | 200 | EXACT | +29.3 % | +5.1 % | +19.9 % | +9.6 % |
| syn_ts_880_9_2p6632 | 200 | FUEL_OFF | -0.0 % | -0.7 % | -8.0 % | -39.6 % |
| syn_ts_880_9_2p6632 | 200 | WATER_OFF | -0.0 % | -0.9 % | -1.9 % | -1.2 % |
| syn_ts_880_9_2p6632 | 200 | SCADA_OFF | -9.2 % | -44.9 % | -48.0 % | -65.1 % |
| syn_ts_880_9_2p6632 | 200 | EXT_ON | +14.9 % | +11.0 % | +13.2 % | +16.1 % |
| syn_ts_914_6_1p2955 | 200 | EXACT | +6.8 % | +3.9 % | +3.3 % | +5.6 % |
| syn_ts_914_6_1p2955 | 200 | FUEL_OFF | -0.0 % | -0.6 % | -4.0 % | -8.8 % |
| syn_ts_914_6_1p2955 | 200 | WATER_OFF | -0.0 % | -1.5 % | -3.9 % | -3.3 % |
| syn_ts_914_6_1p2955 | 200 | SCADA_OFF | -18.3 % | -36.6 % | -37.2 % | -36.9 % |
| syn_ts_914_6_1p2955 | 200 | EXT_ON | +28.8 % | +28.5 % | +35.7 % | +69.3 % |

Against the review's pilot values (20-30 runs) at 96 h:

| Storm | Runs now | Variant | Review pilot | Now | Difference (points) |
|---|---|---|---|---|---|
| syn_ts_605_5_3p7563 | 200 | EXACT | +3.8 % | +11.7 % | +7.9 |
| syn_ts_605_5_3p7563 | 200 | FUEL_OFF | -21.9 % | -22.2 % | -0.3 |
| syn_ts_605_5_3p7563 | 200 | EXT_ON | +14.1 % | +13.6 % | -0.5 |
| syn_ts_880_9_2p6632 | 200 | EXACT | +8.4 % | +9.6 % | +1.2 |
| syn_ts_880_9_2p6632 | 200 | FUEL_OFF | -40.8 % | -39.6 % | +1.2 |
| syn_ts_880_9_2p6632 | 200 | EXT_ON | +16.5 % | +16.1 % | -0.4 |
| syn_ts_914_6_1p2955 | 200 | EXACT | +6.7 % | +5.6 % | -1.1 |
| syn_ts_914_6_1p2955 | 200 | FUEL_OFF | -7.0 % | -8.8 % | -1.8 |
| syn_ts_914_6_1p2955 | 200 | EXT_ON | +84.5 % | +69.3 % | -15.2 |

Failed by 96 h by system (mean per run):

| Storm | Runs | Variant | power | telecom | hospital | subway | water | fuel |
|---|---|---|---|---|---|---|---|---|
| geoclaw_2050 | 200 | REF | 33.6 | 1423.2 | 41.2 | 199.6 | 76.3 | 413.0 |
| geoclaw_2050 | 200 | EXACT | 39.7 | 1576.5 | 45.0 | 293.0 | 85.6 | 499.7 |
| geoclaw_2050 | 200 | FUEL_OFF | 31.5 | 807.8 | 38.6 | 172.9 | 51.2 | 412.2 |
| geoclaw_2050 | 200 | WATER_OFF | 33.6 | 1423.2 | 17.4 | 199.6 | 76.3 | 413.0 |
| geoclaw_2050 | 200 | SCADA_OFF | 11.1 | 520.3 | 32.9 | 94.6 | 42.5 | 59.5 |
| geoclaw_2050 | 200 | EXT_ON | 38.1 | 1636.8 | 41.2 | 202.2 | 81.2 | 501.0 |
| syn2_t580w24_wl2p439 | 200 | REF | 9.6 | 767.1 | 22.2 | 94.4 | 45.0 | 230.7 |
| syn2_t580w24_wl2p439 | 200 | EXACT | 14.2 | 810.1 | 27.2 | 163.4 | 47.8 | 233.8 |
| syn2_t580w24_wl2p439 | 200 | FUEL_OFF | 8.5 | 252.9 | 16.9 | 76.6 | 24.4 | 230.7 |
| syn2_t580w24_wl2p439 | 200 | WATER_OFF | 9.6 | 767.1 | 8.7 | 94.4 | 45.0 | 230.7 |
| syn2_t580w24_wl2p439 | 200 | SCADA_OFF | 0.9 | 225.8 | 16.7 | 61.1 | 19.7 | 13.1 |
| syn2_t580w24_wl2p439 | 200 | EXT_ON | 10.8 | 952.2 | 22.6 | 94.5 | 49.0 | 307.9 |
| syn_ts_605_5_3p7563 | 200 | REF | 48.9 | 1623.0 | 48.8 | 267.5 | 83.8 | 482.4 |
| syn_ts_605_5_3p7563 | 200 | EXACT | 53.3 | 1760.9 | 50.6 | 329.8 | 92.3 | 566.0 |
| syn_ts_605_5_3p7563 | 200 | FUEL_OFF | 46.0 | 1125.8 | 47.6 | 216.5 | 70.2 | 482.1 |
| syn_ts_605_5_3p7563 | 200 | WATER_OFF | 48.9 | 1623.0 | 27.1 | 267.5 | 83.8 | 482.4 |
| syn_ts_605_5_3p7563 | 200 | SCADA_OFF | 16.7 | 1417.1 | 43.4 | 109.0 | 77.5 | 367.3 |
| syn_ts_605_5_3p7563 | 200 | EXT_ON | 56.1 | 1851.8 | 49.7 | 275.6 | 90.7 | 578.4 |
| syn_ts_880_9_2p6632 | 200 | REF | 20.9 | 1324.9 | 38.6 | 149.5 | 67.6 | 387.5 |
| syn_ts_880_9_2p6632 | 200 | EXACT | 28.9 | 1383.5 | 42.5 | 252.0 | 72.0 | 400.2 |
| syn_ts_880_9_2p6632 | 200 | FUEL_OFF | 18.6 | 607.1 | 30.3 | 120.5 | 37.3 | 387.5 |
| syn_ts_880_9_2p6632 | 200 | WATER_OFF | 20.9 | 1324.9 | 15.5 | 149.5 | 67.6 | 387.5 |
| syn_ts_880_9_2p6632 | 200 | SCADA_OFF | 5.6 | 497.9 | 30.2 | 86.8 | 33.5 | 40.5 |
| syn_ts_880_9_2p6632 | 200 | EXT_ON | 24.4 | 1544.8 | 40.2 | 150.9 | 72.8 | 475.9 |
| syn_ts_914_6_1p2955 | 200 | REF | 5.1 | 180.4 | 14.7 | 62.0 | 18.8 | 31.0 |
| syn_ts_914_6_1p2955 | 200 | EXACT | 5.4 | 188.0 | 15.3 | 66.2 | 20.3 | 34.1 |
| syn_ts_914_6_1p2955 | 200 | FUEL_OFF | 5.0 | 155.0 | 14.0 | 61.5 | 18.4 | 30.7 |
| syn_ts_914_6_1p2955 | 200 | WATER_OFF | 5.1 | 180.4 | 4.4 | 62.0 | 18.8 | 31.0 |
| syn_ts_914_6_1p2955 | 200 | SCADA_OFF | 0.2 | 113.6 | 13.0 | 46.6 | 16.7 | 6.7 |
| syn_ts_914_6_1p2955 | 200 | EXT_ON | 5.8 | 330.2 | 14.9 | 62.0 | 22.0 | 93.3 |

REF: cause of failure by 96 h (mean sites per run, share of all 96-h failures):

| Storm | Runs | Cause | Mean sites | Share |
|---|---|---|---|---|
| geoclaw_2050 | 200 | link:power_dependency | 733.9 | 33.6% |
| geoclaw_2050 | 200 | intra_telecom | 469.1 | 21.4% |
| geoclaw_2050 | 200 | link:fuel_supplies | 336.4 | 15.4% |
| geoclaw_2050 | 200 | flood | 295.9 | 13.5% |
| geoclaw_2050 | 200 | intra_fuel | 242.1 | 11.1% |
| geoclaw_2050 | 200 | link:water_supplies | 36.1 | 1.7% |
| geoclaw_2050 | 200 | intra_water | 29.4 | 1.3% |
| geoclaw_2050 | 200 | link:scada_monitoring | 22.5 | 1.0% |
| geoclaw_2050 | 200 | intra_subway | 21.5 | 1.0% |
| syn2_t580w24_wl2p439 | 200 | intra_telecom | 294.6 | 25.2% |
| syn2_t580w24_wl2p439 | 200 | link:fuel_supplies | 281.9 | 24.1% |
| syn2_t580w24_wl2p439 | 200 | intra_fuel | 186.9 | 16.0% |
| syn2_t580w24_wl2p439 | 200 | link:power_dependency | 171.0 | 14.6% |
| syn2_t580w24_wl2p439 | 200 | flood | 140.3 | 12.0% |
| syn2_t580w24_wl2p439 | 200 | intra_subway | 43.1 | 3.7% |
| syn2_t580w24_wl2p439 | 200 | intra_water | 24.4 | 2.1% |
| syn2_t580w24_wl2p439 | 200 | link:water_supplies | 18.1 | 1.5% |
| syn2_t580w24_wl2p439 | 200 | link:scada_monitoring | 8.7 | 0.7% |
| syn_ts_605_5_3p7563 | 200 | link:power_dependency | 804.3 | 31.5% |
| syn_ts_605_5_3p7563 | 200 | flood | 611.9 | 24.0% |
| syn_ts_605_5_3p7563 | 200 | intra_telecom | 513.5 | 20.1% |
| syn_ts_605_5_3p7563 | 200 | link:fuel_supplies | 273.2 | 10.7% |
| syn_ts_605_5_3p7563 | 200 | intra_fuel | 247.3 | 9.7% |
| syn_ts_605_5_3p7563 | 200 | link:water_supplies | 38.9 | 1.5% |
| syn_ts_605_5_3p7563 | 200 | link:scada_monitoring | 32.2 | 1.3% |
| syn_ts_605_5_3p7563 | 200 | intra_water | 22.5 | 0.9% |
| syn_ts_605_5_3p7563 | 200 | intra_subway | 10.7 | 0.4% |
| syn_ts_880_9_2p6632 | 200 | intra_telecom | 480.8 | 24.2% |
| syn_ts_880_9_2p6632 | 200 | link:power_dependency | 428.6 | 21.5% |
| syn_ts_880_9_2p6632 | 200 | link:fuel_supplies | 406.6 | 20.4% |
| syn_ts_880_9_2p6632 | 200 | intra_fuel | 290.5 | 14.6% |
| syn_ts_880_9_2p6632 | 200 | flood | 276.5 | 13.9% |
| syn_ts_880_9_2p6632 | 200 | link:water_supplies | 32.2 | 1.6% |
| syn_ts_880_9_2p6632 | 200 | intra_subway | 30.2 | 1.5% |
| syn_ts_880_9_2p6632 | 200 | intra_water | 28.4 | 1.4% |
| syn_ts_880_9_2p6632 | 200 | link:scada_monitoring | 15.3 | 0.8% |
| syn_ts_914_6_1p2955 | 200 | link:power_dependency | 99.7 | 32.0% |
| syn_ts_914_6_1p2955 | 200 | flood | 91.5 | 29.3% |
| syn_ts_914_6_1p2955 | 200 | intra_subway | 41.0 | 13.2% |
| syn_ts_914_6_1p2955 | 200 | intra_telecom | 32.3 | 10.4% |
| syn_ts_914_6_1p2955 | 200 | link:fuel_supplies | 17.0 | 5.4% |
| syn_ts_914_6_1p2955 | 200 | link:water_supplies | 12.9 | 4.1% |
| syn_ts_914_6_1p2955 | 200 | intra_water | 12.6 | 4.0% |
| syn_ts_914_6_1p2955 | 200 | link:scada_monitoring | 4.9 | 1.6% |

Two-group check on non-seed failures at 96 h, per variant:

| Storm | Runs | Variant | Separated | Empty interval (share of range) | Low group (mean, share) | High group (mean, share) | Dip p |
|---|---|---|---|---|---|---|---|
| geoclaw_2050 | 200 | REF | False | 1758-1772 (5%) | 1743, 2% | 1894, 98% | n/a |
| geoclaw_2050 | 200 | EXACT | True | 2163-3109 (63%) | 2027, 82% | 3230, 18% | n/a |
| geoclaw_2050 | 200 | FUEL_OFF | False | 1016-1038 (5%) | 997, 2% | 1224, 98% | n/a |
| geoclaw_2050 | 200 | WATER_OFF | False | 1733-1748 (5%) | 1720, 2% | 1870, 98% | n/a |
| geoclaw_2050 | 200 | SCADA_OFF | False | 542-554 (5%) | 463, 98% | 568, 2% | n/a |
| geoclaw_2050 | 200 | EXT_ON | False | 1993-2046 (12%) | 1942, 4% | 2211, 96% | n/a |
| syn2_t580w24_wl2p439 | 200 | REF | True | 423-1447 (74%) | 330, 42% | 1534, 58% | n/a |
| syn2_t580w24_wl2p439 | 200 | EXACT | True | 457-1581 (69%) | 367, 42% | 1727, 58% | n/a |
| syn2_t580w24_wl2p439 | 200 | FUEL_OFF | True | 346-524 (33%) | 266, 42% | 617, 58% | n/a |
| syn2_t580w24_wl2p439 | 200 | WATER_OFF | True | 405-1436 (74%) | 318, 42% | 1520, 58% | n/a |
| syn2_t580w24_wl2p439 | 200 | SCADA_OFF | False | 106-116 (5%) | 99, 3% | 200, 97% | n/a |
| syn2_t580w24_wl2p439 | 200 | EXT_ON | True | 741-1485 (44%) | 581, 42% | 1813, 58% | n/a |
| syn_ts_605_5_3p7563 | 200 | REF | True | 2068-2626 (58%) | 1927, 98% | 2680, 2% | n/a |
| syn_ts_605_5_3p7563 | 200 | EXACT | True | 2137-2973 (64%) | 2013, 78% | 3072, 22% | n/a |
| syn_ts_605_5_3p7563 | 200 | FUEL_OFF | True | 1528-1809 (47%) | 1367, 98% | 1835, 2% | n/a |
| syn_ts_605_5_3p7563 | 200 | WATER_OFF | True | 2047-2607 (58%) | 1906, 98% | 2660, 2% | n/a |
| syn_ts_605_5_3p7563 | 200 | SCADA_OFF | True | 699-1474 (76%) | 645, 13% | 1535, 87% | n/a |
| syn_ts_605_5_3p7563 | 200 | EXT_ON | True | 2408-3004 (63%) | 2267, 98% | 3030, 2% | n/a |
| syn_ts_880_9_2p6632 | 200 | REF | False | 1532-1549 (1%) | 1281, 3% | 1726, 97% | n/a |
| syn_ts_880_9_2p6632 | 200 | EXACT | True | 2112-3137 (42%) | 1868, 98% | 3230, 2% | n/a |
| syn_ts_880_9_2p6632 | 200 | FUEL_OFF | False | 1088-1148 (10%) | 897, 91% | 1211, 9% | n/a |
| syn_ts_880_9_2p6632 | 200 | WATER_OFF | False | 1507-1528 (2%) | 1258, 3% | 1703, 97% | n/a |
| syn_ts_880_9_2p6632 | 200 | SCADA_OFF | False | 306-322 (7%) | 295, 2% | 421, 98% | n/a |
| syn_ts_880_9_2p6632 | 200 | EXT_ON | False | 2024-2036 (1%) | 1915, 52% | 2151, 48% | n/a |
| syn_ts_914_6_1p2955 | 200 | REF | False | 128-146 (8%) | 105, 6% | 227, 94% | n/a |
| syn_ts_914_6_1p2955 | 200 | EXACT | False | 124-152 (11%) | 103, 5% | 245, 95% | n/a |
| syn_ts_914_6_1p2955 | 200 | FUEL_OFF | False | 128-144 (8%) | 110, 13% | 206, 87% | n/a |
| syn_ts_914_6_1p2955 | 200 | WATER_OFF | False | 112-143 (13%) | 91, 6% | 217, 94% | n/a |
| syn_ts_914_6_1p2955 | 200 | SCADA_OFF | False | 42-58 (9%) | 37, 2% | 107, 98% | n/a |
| syn_ts_914_6_1p2955 | 200 | EXT_ON | False | 279-396 (22%) | 216, 32% | 537, 68% | n/a |

## 5. Regime anatomy

**syn2_t580w24_wl2p439**, 200 runs: split at 935; low regime 84 runs, high regime 116 runs.

| Cause of failure by 96 h | Low regime | High regime |
|---|---|---|
| link:fuel_supplies | 36.7 | 459.4 |
| intra_telecom | 68.2 | 458.6 |
| intra_fuel | 0.0 | 322.2 |
| link:power_dependency | 137.1 | 195.6 |
| flood | 139.0 | 141.2 |
| intra_subway | 49.7 | 38.3 |
| intra_water | 15.8 | 30.7 |
| link:water_supplies | 15.5 | 19.9 |
| link:scada_monitoring | 7.4 | 9.7 |

| Seed site | Name | System | Depth m | P(seed) | Runs flooded | P(high given flooded) | P(high given not flooded) |
|---|---|---|---|---|---|---|---|
| telecom_cluster_02128 | T-Mobile cluster | telecom | 0.33 | 0.57 | 116 | 1.00 | 0.00 |
| telecom_cluster_03500 | T-Mobile cluster | telecom | 1.15 | 0.99 | 197 | 0.59 | 0.00 |
| telecom_cluster_02225 | T-Mobile cluster | telecom | 1.21 | 0.99 | 198 | 0.59 | 0.00 |
| telecom_cluster_01668 | T-Mobile cluster | telecom | 0.07 | 0.01 | 2 | 0.00 | 0.59 |
| water_mason_avenue_pumping_station | Mason Avenue Pumping Station | water | 0.19 | 0.03 | 4 | 1.00 | 0.57 |
| telecom_cluster_00493 | AT&T cluster | telecom | 1.11 | 0.99 | 196 | 0.57 | 1.00 |

Chain from the best separator: T-Mobile cluster [telecom] feeds [['scada_monitoring', 'power', 1]] -> Unknown124209 [power] feeds [['power_dependency', 'telecom', 36], ['power_dependency', 'subway', 7], ['power_dependency', 'fuel', 7], ['power_dependency', 'water', 1]] -> Brooklyn Terminal (Gowanus) [fuel] feeds [['fuel_distribution', 'fuel', 362]] -> Gulf (Gulf) [fuel] feeds [['fuel_supplies', 'telecom', 11], ['fuel_supplies', 'hospital', 1]]

**syn2_t934c34_wl2p777**, 200 runs: split at 1015; low regime 19 runs, high regime 181 runs.

| Cause of failure by 96 h | Low regime | High regime |
|---|---|---|
| intra_telecom | 120.1 | 471.8 |
| link:fuel_supplies | 51.9 | 440.4 |
| intra_fuel | 0.0 | 309.7 |
| link:power_dependency | 208.0 | 266.5 |
| flood | 204.1 | 205.8 |
| intra_subway | 55.1 | 43.4 |
| intra_water | 15.6 | 29.3 |
| link:water_supplies | 22.3 | 24.7 |
| link:scada_monitoring | 8.8 | 12.3 |

| Seed site | Name | System | Depth m | P(seed) | Runs flooded | P(high given flooded) | P(high given not flooded) |
|---|---|---|---|---|---|---|---|
| telecom_cluster_02128 | T-Mobile cluster | telecom | 0.67 | 0.91 | 181 | 1.00 | 0.00 |
| subway_canal_st_1 | Canal St | subway | 0.24 | 0.99 | 195 | 0.92 | 0.20 |
| fuel_station_bp_0770 | BP (BP) | fuel | 0.18 | 0.04 | 4 | 0.50 | 0.91 |
| telecom_cluster_03214 | T-Mobile cluster | telecom | 1.07 | 0.98 | 198 | 0.91 | 0.50 |
| telecom_cluster_00293 | AT&T cluster | telecom | 1.20 | 0.99 | 198 | 0.91 | 0.50 |
| telecom_cluster_02221 | T-Mobile cluster | telecom | 0.90 | 0.97 | 192 | 0.92 | 0.62 |

Chain from the best separator: T-Mobile cluster [telecom] feeds [['scada_monitoring', 'power', 1]] -> Unknown124209 [power] feeds [['power_dependency', 'telecom', 36], ['power_dependency', 'subway', 7], ['power_dependency', 'fuel', 7], ['power_dependency', 'water', 1]] -> Brooklyn Terminal (Gowanus) [fuel] feeds [['fuel_distribution', 'fuel', 362]] -> Gulf (Gulf) [fuel] feeds [['fuel_supplies', 'telecom', 11], ['fuel_supplies', 'hospital', 1]]


## 6. Telecom rule: visiting order

- syn_ts_605_5_3p7563: 32 dead sets x 6 orders; differs in 0; largest spread 0; settings {'rho': 0.6, 'crash_factor': 3.0, 'surge_peak': 1.5, 'surge_tau_h': 12.0, 'max_spill_hops': 2}.
- syn_ts_880_9_2p6632: 32 dead sets x 6 orders; differs in 0; largest spread 0; settings {'rho': 0.6, 'crash_factor': 3.0, 'surge_peak': 1.5, 'surge_tau_h': 12.0, 'max_spill_hops': 2}.

## 7. Shared seeds and the lookup

Target syn2_t580w24_wl2p439 (600 runs), neighbour syn2_t25w17_wl2p408; target entropy 0.08890.

| Predictor | Loss | Above target entropy |
|---|---|---|
| split-half of the target | 0.08956 | 0.00066 |
| target storm, independent replicate | 0.08968 | 0.00078 |
| lookup neighbour, different seeds | 0.09032 | 0.00142 |
| lookup neighbour, same seeds | 0.09059 | 0.00169 |

Bootstrap, different-seed neighbour minus same-seed neighbour: mean +0.00014, 5-95 % [-0.00092, +0.00135], positive in 56% of resamples.

Target syn_ts_914_6_1p2955 (600 runs), neighbour syn_ts_708_13_1p1567; target entropy 0.02433.

| Predictor | Loss | Above target entropy |
|---|---|---|
| lookup neighbour, same seeds | 0.02448 | 0.00015 |
| split-half of the target | 0.02465 | 0.00032 |
| lookup neighbour, different seeds | 0.02472 | 0.00039 |
| target storm, independent replicate | 0.02503 | 0.00070 |

Bootstrap, different-seed neighbour minus same-seed neighbour: mean +0.00038, 5-95 % [+0.00023, +0.00055], positive in 100% of resamples.

