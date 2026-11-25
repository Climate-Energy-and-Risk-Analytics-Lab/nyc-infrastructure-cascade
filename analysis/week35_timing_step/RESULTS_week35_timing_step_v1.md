# Week 35: flood timing against surge timing, by evaluation step

Arms share random draws run by run. Change = arm minus baseline, mean over runs with a 95 % bootstrap interval. Ratio = (surge clock 6 h later) / (flood 6 h earlier).
Step 'campaign' = 6-h steps before the peak and looks at peak + 0/6/24/48/96/144/240/360 h; a numbered step is uniform to peak + 96 h.

## geoclaw_2050: sites failed by peak + 360 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 3881 | +22 [-23, +69] | +37 [-9, +96] | 166% (denominator not different from 0) | n/a | n/a | 96% | not run |
| 3 h | 100 | 3971 | +24 [+7, +55] | +40 [+8, +89] | 171% [96%, 660%] | n/a | n/a | 98% | not run |
| 1 h | 100 | 3986 | +23 [+6, +55] | +24 [+8, +57] | 107% [102%, 131%] | n/a | n/a | 99% | not run |

## geoclaw_2050: sites failed by peak + 96 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 3437 | +54 [+12, +98] | -281 [-317, -234] | -525% [-1793%, -257%] | n/a | n/a | 96% | not run |
| 3 h | 100 | 3923 | +25 [+8, +57] | +13 [-22, +63] | 49% [-236%, 317%] | n/a | n/a | 98% | not run |
| 1 h | 100 | 3951 | +25 [+7, +58] | +2 [-18, +38] | 7% [-237%, 64%] | n/a | n/a | 99% | not run |

Seconds per run, baseline arm: campaign: 1.2, 3: 5.2, 1: 6.0. Depth source: jesse22_node_depths_v1.csv:flood_geoclaw_2050_depth_m.

Telecom overload failures per run (cause count at the last look): campaign: U 891, W 917, Pplus 894; 3: U 1015, W 1040, Pplus 1035; 1: U 1096, W 1112, Pplus 1106

## syn_ts_258_9_3p0022: sites failed by peak + 360 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 3377 | +284 [+182, +399] | +70 [+1, +142] | 25% [-0%, 53%] | n/a | n/a | 61% | not run |
| 3 h | 100 | 3604 | +238 [+135, +353] | +255 [+151, +360] | 107% [100%, 128%] | n/a | n/a | 74% | not run |
| 1 h | 100 | 3791 | +79 [+18, +154] | +80 [+19, +154] | 101% [100%, 105%] | n/a | n/a | 87% | not run |

## syn_ts_258_9_3p0022: sites failed by peak + 96 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 3052 | +188 [+126, +257] | -141 [-198, -83] | -75% [-143%, -35%] | n/a | n/a | 61% | not run |
| 3 h | 100 | 3554 | +240 [+142, +354] | +226 [+127, +344] | 94% [82%, 109%] | n/a | n/a | 74% | not run |
| 1 h | 100 | 3748 | +89 [+29, +153] | +67 [+7, +131] | 75% [24%, 87%] | n/a | n/a | 87% | not run |

Seconds per run, baseline arm: campaign: 1.9, 3: 3.8, 1: 10.2. Depth source: jesse22_node_depths_v1.csv:flood_syn_ts_258_9_3p0022_depth_m.

Telecom overload failures per run (cause count at the last look): campaign: U 773, W 831, Pplus 772; 3: U 923, W 979, Pplus 981; 1: U 1037, W 1054, Pplus 1052

## syn_ts_880_9_2p6632: sites failed by peak + 360 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 2389 | +315 [+200, +442] | +75 [+16, +136] | 24% [6%, 48%] | -47 [-102, -4] | -82 [-136, -39] | 3% | 100 of 100 runs |
| 6 h | 100 | 2467 | +270 [+150, +400] | +271 [+152, +406] | 101% [70%, 151%] | -77 [-150, -18] | -113 [-186, -54] | 8% | not run |
| 3 h | 100 | 2691 | +242 [+136, +348] | +228 [+124, +333] | 94% [79%, 101%] | -242 [-361, -136] | -242 [-363, -125] | 23% | 100 of 100 runs |
| 2 h | 100 | 2765 | +185 [+93, +290] | +187 [+95, +294] | 101% [79%, 131%] | -224 [-341, -120] | -242 [-360, -124] | 28% | not run |
| 1 h | 100 | 2851 | +127 [+50, +218] | +128 [+49, +221] | 100% [100%, 101%] | -269 [-388, -163] | -272 [-391, -166] | 34% | not run |

## syn_ts_880_9_2p6632: sites failed by peak + 96 h

| Step | Runs | Baseline mean | Flood 6 h earlier | Surge 6 h later | Ratio | Flood 6 h later | Surge 6 h earlier | Runs above 3,000 (baseline) | Translated reference = baseline at 96 h and 360 h |
|---|---|---|---|---|---|---|---|---|---|
| campaign | 100 | 2217 | +218 [+147, +289] | +51 [+18, +89] | 23% [10%, 43%] | -93 [-123, -69] | -70 [-101, -46] | 3% | 100 of 100 runs |
| 6 h | 100 | 2417 | +259 [+143, +385] | +246 [+147, +355] | 95% [67%, 140%] | -82 [-147, -27] | -109 [-166, -54] | 8% | not run |
| 3 h | 100 | 2639 | +254 [+151, +360] | +220 [+123, +333] | 86% [72%, 94%] | -240 [-352, -138] | -233 [-347, -131] | 23% | 100 of 100 runs |
| 2 h | 100 | 2714 | +201 [+110, +302] | +185 [+96, +290] | 92% [69%, 117%] | -226 [-336, -125] | -232 [-346, -130] | 28% | not run |
| 1 h | 100 | 2807 | +143 [+65, +234] | +130 [+53, +218] | 91% [82%, 94%] | -273 [-389, -165] | -266 [-383, -163] | 34% | not run |

Seconds per run, baseline arm: campaign: 2.4, 6: 3.5, 3: 4.7, 2: 4.7, 1: 53.3. Depth source: jesse22_node_depths_v1.csv:flood_syn_ts_880_9_2p6632_depth_m.

Telecom overload failures per run (cause count at the last look): campaign: U 574, W 642, V 567, R 574, Pplus 576, Pminus 554; 6: U 631, W 687, V 614, Pplus 692, Pminus 584; 3: U 706, W 772, V 654, R 706, Pplus 767, Pminus 640; 2: U 745, W 800, V 695, Pplus 799, Pminus 684; 1: U 791, W 833, V 726, Pplus 833, Pminus 721

