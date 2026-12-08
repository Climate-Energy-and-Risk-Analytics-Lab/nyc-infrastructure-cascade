# Week 36: the 1,000-run campaign with Jesse's power layer, and the surrogate against it

Built by `scripts/week36_jesse3_campaign_results_v1.py` from `analysis/week36_jesse3/campaign/`, `analysis/week36_jesse3/surrogate/` and the poster surrogate's tracked scores in `data/hpc_results_aug2026/gnn_fragility_numbers_v1/`. Predictions were committed before any of these runs (`week36_predictions_campaign_v1.md`); they are scored at the end.

## In short

1. **The comparison is clean.** 71,000 of 71,000 static runs and 71,000 of 71,000 arrival runs have the same flood seeds outside the 121 joined power nodes in both versions, so every difference below comes from the power layer.
2. **On average: fewer failures early, about the same late.** With arrival timing, failed sites are -7.4 % at the peak, -4.1 % by 6 h, -0.3 % by 96 h (+- 0.4 points) and -0.7 % by 360 h. Static labels give -19.6 % by 6 h (part of that is where the static translation puts his state, see the notes) and +1.4 % by 96 h (+- 0.6).
3. **The distribution changes more than the mean.** In the largest third of storms (static) the median run goes from 2,464 to 2,337 failed sites, the 95th percentile from 2,573 to 3,462; 69 % of runs are milder than their paired run, and 19 % end above the worst of the 1,000 previous-version runs. 31 storms gain a high group of runs that did not exist before.
4. **The small-storm tipping is untouched.** In 21 storms with two outcome groups the share of runs in the high group is the same in both versions to 0.5 points, in both label modes; his layer has at most 0.08 nodes out per run there.
5. **With arrival timing, mid-size storms tip less often.** In 20 storms the high group's share falls; the largest move is `geoclaw_2050`, 97.0 -> 47.9 % of runs.
6. **Who gains and who loses (static, 96 h).** Power -17.7 %, subway -17.5 %, fuel +7.3 %, telecom +2.8 %. Staten Island sites failed: 2,658 -> 3,548, summed over storms.
7. **The surrogate must be retrained and then works.** Error at 96 h, static / arrival: poster surrogate on its own labels 1.02 / 2.79 points; the same checkpoints against the new labels 4.35 / 4.66; retrained with unchanged code 1.74 / 3.16. Two halves of the simulator's own runs differ by 0.56 / 0.59. The retrained error is higher at the joined power nodes (2.73 / 4.24) than at the other sites (1.72 / 3.13).
8. **Predictions.** 12 of 15 held; missed: C6, S5, S7.

Figure: `week36_jesse3_campaign_v1.png` (`scripts/week36_jesse3_campaign_figure_v1.py`).

## 1. What ran

- **static**: 71 storms, 1,000 runs each, previous power layer against Jesse's, same run index in both. Flood seeds outside the 121 joined power nodes are the same set in 71,000 of 71,000 runs; inside the join Jesse's arm has none.
- **arrival**: 71 storms, 1,000 runs each, previous power layer against Jesse's, same run index in both. Flood seeds outside the 121 joined power nodes are the same set in 71,000 of 71,000 runs; inside the join Jesse's arm has none.
- Surrogate targets, static: 70 of 70 storms pass the four checks (recount, seed shares equal to the previous targets outside the join, his state present, shares valid).
- Surrogate targets, arrival: 70 of 70 storms pass the four checks (recount, seed shares equal to the previous targets outside the join, his state present, shares valid).
- Label runs, static: 71 storms; depths from the frozen campaign's depth file for 20, the tracked depth table for 51; 11 min per storm (median), 16 min at most.
- Label runs, arrival: 71 storms; depths from the frozen campaign's depth file for 20, the tracked depth table for 51; 18 min per storm (median), 30 min at most.

## 2. What changes in the simulator at 1,000 runs

### Static labels

Mean failed sites, summed over the storms:

| by (h after the peak) | previous version | Jesse's layer | change |
|---|---|---|---|
| 6 | 45,069 | 36,214 | -19.6 % (+- 0.3 points, run-paired) |
| 24 | 72,242 | 70,321 | -2.7 % |
| 48 | 84,669 | 78,463 | -7.3 % |
| 96 | 118,282 | 119,890 | +1.4 % (+- 0.6 points, run-paired) |

By storm size (thirds by expected flood seeds):

| third | storms | by 6 h | by 96 h | spread of failed-by-96 h across runs (sd), previous -> Jesse's | per-site change at 96 h (points) | two halves of the previous version (points) |
|---|---|---|---|---|---|---|
| small | 23 | -4.6 % (+- 0.3) | -1.0 % (+- 0.1) | 271 -> 272 | 0.10 | 0.24 |
| middle | 24 | -17.4 % (+- 0.3) | -1.0 % (+- 0.3) | 219 -> 294 | 2.27 | 0.46 |
| large | 24 | -23.3 % (+- 0.5) | +3.7 % (+- 1.0) | 85 -> 456 | 6.30 | 0.27 |

By system at 96 h: power -17.7 %, telecom +2.8 %, hospital -1.2 %, subway -17.5 %, water +0.6 %, fuel +7.3 %.
Staten Island sites failed by 96 h: 2,658 -> 3,548; everywhere else 115,624 -> 116,343 (+0.6 %).
Runs grouped by how many project power nodes are out in his run at the peak: 0 nodes, 63.1 % of runs, -46 sites by 96 h; 1-5 nodes, 26.9 % of runs, -22 sites by 96 h; 6-19 nodes, 6.6 % of runs, +390 sites by 96 h; 20+ nodes, 3.4 % of runs, +926 sites by 96 h.
Storm by storm, the change is separable from zero (95 %) in: by 6 h, 64 down, 0 up, 7 neither; by 96 h, 36 down, 26 up, 9 neither.

### Arrival labels

Mean failed sites, summed over the storms:

| by (h after the peak) | previous version | Jesse's layer | change |
|---|---|---|---|
| 0 | 62,635 | 57,993 | -7.4 % |
| 6 | 77,559 | 74,367 | -4.1 % (+- 0.4 points, run-paired) |
| 24 | 105,296 | 102,275 | -2.9 % |
| 48 | 122,339 | 119,851 | -2.0 % |
| 96 | 154,535 | 154,019 | -0.3 % (+- 0.4 points, run-paired) |
| 144 | 164,171 | 163,392 | -0.5 % |
| 240 | 170,771 | 169,704 | -0.6 % |
| 360 | 171,988 | 170,762 | -0.7 % |

By storm size (thirds by expected flood seeds):

| third | storms | by 6 h | by 96 h | spread of failed-by-96 h across runs (sd), previous -> Jesse's | per-site change at 96 h (points) | two halves of the previous version (points) |
|---|---|---|---|---|---|---|
| small | 23 | -3.2 % (+- 0.2) | -1.3 % (+- 0.1) | 277 -> 279 | 0.13 | 0.25 |
| middle | 24 | -7.0 % (+- 0.3) | -4.1 % (+- 0.3) | 384 -> 420 | 3.37 | 0.69 |
| large | 24 | -2.5 % (+- 0.5) | +2.4 % (+- 0.5) | 258 -> 462 | 3.94 | 0.41 |

By system at 96 h: power -5.1 %, telecom +0.8 %, hospital -0.7 %, subway -4.7 %, water -1.7 %, fuel -0.8 %.
Staten Island sites failed by 96 h: 2,973 -> 3,829; everywhere else 151,562 -> 150,190 (-0.9 %).
Runs grouped by how many project power nodes are out in his run at the peak: 0 nodes, 63.1 % of runs, -62 sites by 96 h; 1-5 nodes, 26.9 % of runs, -54 sites by 96 h; 6-19 nodes, 6.6 % of runs, +248 sites by 96 h; 20+ nodes, 3.4 % of runs, +870 sites by 96 h.
Storm by storm, the change is separable from zero (95 %) in: by 6 h, 56 down, 1 up, 14 neither; by 96 h, 42 down, 17 up, 12 neither.

### The pilot against the campaign, the eight storms run at 150 runs (change in failed sites by 96 h)

| storm | pilot, 150 runs | campaign, 1,000 runs | inside the pilot's interval |
|---|---|---|---|
| geoclaw_2026 | -56 +- 7 | -52 +- 3 | yes |
| syn_ts_880_9_2p6632 | -37 +- 16 | -46 +- 6 | yes |
| geoclaw_2050 | -32 +- 43 | -27 +- 17 | yes |
| syn_ts_258_9_3p0022 | +24 +- 49 | -26 +- 16 | no |
| syn2_t580w24_wl2p439 | -10 +- 3 | -11 +- 1 | yes |
| syn_ts_914_6_1p2955 | -4 +- 2 | -4 +- 1 | yes |
| syn_ts_605_5_3p7563 | +163 +- 80 | +182 +- 29 | yes |
| syn2_t198w16_wl4p722 | +172 +- 76 | +191 +- 31 | yes |

## 3. The surrogate against the new labels

Arm `a1a_lognormal_l1`, 50 training / 7 validation / 13 test storms, two seeds; all numbers are means over the 13 test storms and the two seeds. Error = mean |p - simulator share| in points. "As it is" = the poster checkpoints, not retrained. "Retrained" = same code and command line, new targets.

### Static labels

| | error at 96 h, all sites | at the 121 joined power nodes | at the other sites | two halves of the simulator | flood rule alone | rank correlation at 96 h | count error at 96 h |
|---|---|---|---|---|---|---|---|
| poster surrogate against the previous labels | 1.02 (1.06, 0.98) | n/a | n/a | 0.32 | 24.7 | 0.857 | 0.7 % |
| as it is, against the new labels | 4.35 (4.40, 4.29) | 8.81 | 4.26 | 0.56 | 25.3 | 0.771 | 2.6 % |
| retrained, against the new labels | 1.74 (1.72, 1.77) | 2.73 | 1.72 | 0.56 | 25.3 | 0.882 | 1.7 % |

Error at 96 h by system, as it is: power 5.28, telecom 3.55, hospital 3.78, subway 9.27, water 4.34, fuel 4.96.
Error at 96 h by system, retrained: power 1.68, telecom 1.70, hospital 3.05, subway 2.87, water 2.74, fuel 1.27.
Learned flood curves (median in m, seed 1 / seed 2; poster values in brackets): power 5.79 / 9.57 (0.60 / 0.60), telecom 0.30 / 0.30 (0.30 / 0.30), hospital 0.60 / 0.61 (0.60 / 0.61), subway 0.10 / 0.10 (0.10 / 0.10), water 0.50 / 0.50 (0.50 / 0.50), fuel 0.50 / 0.50 (0.50 / 0.50).

| test storm | level (m) | as it is | retrained | at joined power nodes, retrained | two halves of the simulator |
|---|---|---|---|---|---|
| syn2_t449w6_wl2p103 | 2.10 | 0.45 | 0.54 | 0.43 | 0.12 |
| syn_ts_914_6_1p2955 | 2.17 | 0.64 | 0.82 | 0.55 | 0.13 |
| syn2_t580w24_wl2p439 | 2.44 | 1.44 | 1.72 | 1.02 | 0.63 |
| syn2_t934c34_wl2p777 | 2.78 | 1.79 | 1.35 | 1.02 | 0.62 |
| syn2_t270w17_wl3p116 | 3.12 | 2.57 | 1.42 | 1.58 | 0.47 |
| syn_ts_258_9_3p0022 | 3.37 | 4.57 | 1.88 | 2.45 | 0.44 |
| syn2_t33w13_wl3p458 | 3.46 | 5.80 | 1.72 | 3.22 | 0.59 |
| geoclaw_2050 | 3.48 | 5.25 | 3.61 | 6.42 | 0.42 |
| syn_ts_808_27_3p7885 | 3.75 | 6.92 | 1.73 | 3.03 | 0.60 |
| syn2_t857w1_wl3p800 | 3.80 | 6.96 | 1.69 | 2.81 | 0.63 |
| syn2_t116w1_wl4p130 | 4.13 | 6.88 | 1.79 | 3.03 | 0.83 |
| syn_ts_605_5_3p7563 | 4.46 | 6.75 | 2.01 | 4.09 | 1.07 |
| syn2_t198w16_wl4p722 | 4.72 | 6.50 | 2.39 | 5.79 | 0.72 |

### Arrival labels

| | error at 96 h, all sites | at the 121 joined power nodes | at the other sites | two halves of the simulator | flood rule alone | rank correlation at 96 h | count error at 96 h |
|---|---|---|---|---|---|---|---|
| poster surrogate against the previous labels | 2.79 (2.68, 2.90) | n/a | n/a | 0.44 | 36.4 | 0.889 | 3.5 % |
| as it is, against the new labels | 4.66 (4.72, 4.60) | 6.84 | 4.61 | 0.59 | 35.7 | 0.845 | 4.7 % |
| retrained, against the new labels | 3.16 (3.13, 3.18) | 4.24 | 3.13 | 0.59 | 35.7 | 0.898 | 3.4 % |

Error at 96 h by system, as it is: power 4.22, telecom 4.50, hospital 3.04, subway 5.70, water 4.66, fuel 4.93.
Error at 96 h by system, retrained: power 2.66, telecom 3.09, hospital 3.19, subway 4.28, water 3.69, fuel 2.94.
Learned flood curves (median in m, seed 1 / seed 2; poster values in brackets): power 5.42 / 8.68 (0.60 / 0.60), telecom 0.30 / 0.30 (0.30 / 0.30), hospital 0.61 / 0.61 (0.60 / 0.61), subway 0.10 / 0.10 (0.10 / 0.10), water 0.50 / 0.50 (0.50 / 0.50), fuel 0.50 / 0.50 (0.50 / 0.50).

| test storm | level (m) | as it is | retrained | at joined power nodes, retrained | two halves of the simulator |
|---|---|---|---|---|---|
| syn2_t449w6_wl2p103 | 2.10 | 1.49 | 1.67 | 2.78 | 0.20 |
| syn_ts_914_6_1p2955 | 2.17 | 0.97 | 1.02 | 0.69 | 0.14 |
| syn2_t580w24_wl2p439 | 2.44 | 2.53 | 2.46 | 3.73 | 0.65 |
| syn2_t934c34_wl2p777 | 2.78 | 2.53 | 2.12 | 2.34 | 0.61 |
| syn2_t270w17_wl3p116 | 3.12 | 4.09 | 2.46 | 3.22 | 0.52 |
| syn_ts_258_9_3p0022 | 3.37 | 6.89 | 2.77 | 2.63 | 0.87 |
| syn2_t33w13_wl3p458 | 3.46 | 4.68 | 4.96 | 3.48 | 1.12 |
| geoclaw_2050 | 3.48 | 9.53 | 6.40 | 12.03 | 0.66 |
| syn_ts_808_27_3p7885 | 3.75 | 4.71 | 4.02 | 5.42 | 0.47 |
| syn2_t857w1_wl3p800 | 3.80 | 7.87 | 4.52 | 4.17 | 0.57 |
| syn2_t116w1_wl4p130 | 4.13 | 4.69 | 2.54 | 4.08 | 0.53 |
| syn_ts_605_5_3p7563 | 4.46 | 5.60 | 3.24 | 5.88 | 0.69 |
| syn2_t198w16_wl4p722 | 4.72 | 4.95 | 2.87 | 4.61 | 0.60 |

## 4. How the 1,000 runs of a storm are distributed (sites failed by 96 h)

The means above hide where the change is. For each storm the two versions' runs are pooled and split at the largest gap between the 2.5th and 97.5th percentile. A gap under 150 sites counts as one group of runs. Otherwise the storm has a low and a high group, and the table gives the share of runs in the high group under each version ("unchanged" = within 0.5 points; "new" = under 2 % before and at least 5 % now).

### Static labels

| | storms | expected flood seeds | his power nodes out per run | high group, previous version | high group, Jesse's layer | high group sits above the low one by |
|---|---|---|---|---|---|---|
| one group of runs | 19 | 57 to 660 | 0.00 to 9.36 | | | |
| two groups, share unchanged | 21 | 97 to 257 | 0.00 to 0.08 | 2.6 to 97.0 % | 2.6 to 97.0 % | 1093 to 1270 sites |
| new high group | 31 | 296 to 619 | 1.94 to 7.74 | 0.0 to 1.7 % | 7.4 to 25.7 % | 867 to 1125 sites |

New high group: from 7.4 % of runs in the smallest of these storms to 25.7 % in the largest.
One group does not always mean no change: 2 of the one-group storms have more than one of his power nodes out per run. They show no gap of 150 sites, but 16.6 to 17.7 % of their runs under Jesse's layer end above the worst of the 1,000 previous-version runs.

| third | median run | 95th percentile | 99th percentile | runs milder | runs the same | runs worse | worse by 500 sites or more | runs above the previous version's worst run |
|---|---|---|---|---|---|---|---|---|
| small | 575 -> 570 | 915 -> 910 | 990 -> 985 | 18.0 % | 81.7 % | 0.3 % | 0.0 % | 0.0 % |
| middle | 1,988 -> 1,925 | 2,103 -> 2,411 | 2,144 -> 2,523 | 82.6 % | 5.3 % | 12.1 % | 3.6 % | 7.0 % |
| large | 2,464 -> 2,337 | 2,573 -> 3,462 | 2,736 -> 4,259 | 69.1 % | 0.0 % | 30.8 % | 20.0 % | 19.0 % |

(Percentiles are taken per storm over its runs and then averaged over the storms of the third; previous version -> Jesse's layer.)

### Arrival labels

| | storms | expected flood seeds | his power nodes out per run | high group, previous version | high group, Jesse's layer | high group sits above the low one by |
|---|---|---|---|---|---|---|
| one group of runs | 19 | 57 to 629 | 0.00 to 8.52 | | | |
| two groups, share unchanged | 21 | 97 to 257 | 0.00 to 0.08 | 2.6 to 97.0 % | 2.6 to 97.0 % | 1049 to 1278 sites |
| new high group | 8 | 386 to 660 | 2.96 to 9.36 | 0.0 to 0.0 % | 5.6 to 14.4 % | 876 to 1341 sites |
| high share falls | 20 | 206 to 501 | 0.15 to 5.22 | 4.5 to 98.7 % | 1.5 to 95.2 % | 920 to 1242 sites |
| high share rises | 3 | 533 to 619 | 5.52 to 7.74 | 51.2 to 58.0 % | 57.6 to 68.2 % | 951 to 1153 sites |

Largest moves of the high group's share: `geoclaw_2050` 97.0 -> 47.9 %; `syn2_t78w9_wl3p232` 67.8 -> 49.2 %; `syn2_t433w18_wl4p363` 51.2 -> 68.2 %; `syn2_t858w3_wl3p342` 62.2 -> 45.5 %; `syn_ts_258_9_3p0022` 58.9 -> 44.8 %.
New high group: from 5.6 % of runs in the smallest of these storms to 14.4 % in the largest.
One group does not always mean no change: 6 of the one-group storms have more than one of his power nodes out per run. They show no gap of 150 sites, but 18.6 to 25.6 % of their runs under Jesse's layer end above the worst of the 1,000 previous-version runs.

| third | median run | 95th percentile | 99th percentile | runs milder | runs the same | runs worse | worse by 500 sites or more | runs above the previous version's worst run |
|---|---|---|---|---|---|---|---|---|
| small | 610 -> 603 | 971 -> 965 | 1,065 -> 1,060 | 21.8 % | 77.4 % | 0.8 % | 0.0 % | 0.0 % |
| middle | 2,464 -> 2,266 | 2,824 -> 2,885 | 2,914 -> 3,251 | 83.7 % | 4.4 % | 11.9 % | 2.6 % | 3.9 % |
| large | 3,589 -> 3,585 | 3,709 -> 4,528 | 3,736 -> 4,614 | 66.8 % | 0.3 % | 32.8 % | 13.5 % | 19.7 % |

(Percentiles are taken per storm over its runs and then averaged over the storms of the third; previous version -> Jesse's layer.)

## 5. Notes on the record

- **Two commits, one code.** The label campaign was submitted at `8c84a54`. The branch on Torch was fast-forwarded to `dcafc0e` when 79 of its 142 tasks were done, 16 were running and 47 had not started. `dcafc0e` changes no file a label run reads (src, config, data, its scripts and job file); the submit script checked that on Torch before queuing the second chain.
- **Depths.** The 20 old synthetic storms read the frozen campaign's own depth file, the GeoClaw trio and the 48 new storms the tracked depth tables, as the previous labels did. The first job file asked for a frozen depth file for the trio as well; none exists, and it was corrected before any job ran.
- **Static labels and the 6 h horizon.** In static labels his peak state is placed 6 h after the peak by construction, so "failed by 6 h" counts his power failures but nothing they cause. Arrival labels stamp his state at peak - 12 h, - 6 h or the peak, and are the fairer reading of the early horizon.
- **A field name in the arrival JSON.** `nodes.<name>.legacy_flood_seed` is the share of runs with a failure hour at or before 0. In static records that is a flood seed; in arrival records it means down at or before the peak, by any cause. The pairing check and the surrogate's seed shares use the records' own seed lists, not this field.
- **Prediction S7 was badly posed.** It asked for a rank correlation above 0.9 at 96 h; the poster surrogate's own value on its own labels is 0.857 (static). The threshold was written without looking that up.
- **Not traced.** Which sites make up the high group that Jesse's layer adds in large storms, and why `geoclaw_2050` with arrival timing tips half as often. Both are stated here as counts, not as mechanisms.

## 6. The predictions, scored

| | held | what happened |
|---|---|---|
| C1 | yes | by 6 h -19.6 % (predicted -15 to -22 %) |
| C2 | yes | by 96 h +1.4 % (predicted -1 to +7 %) |
| C3 | yes | smallest third -1.0 % (predicted within +-2 %), largest third +3.7 % (predicted +3 to +12 %) |
| C4 | yes | largest third: spread 85 -> 456, ratio 5.4 (predicted at least 3) |
| C5 | yes | power -17.7 % (-10 to -20), subway -17.5 % (-10 to -20), telecom +2.8 % (+2 to +9), fuel +7.3 % (+6 to +17) |
| C6 | **no** | arrival by 6 h -4.1 %, by 96 h -0.3 %; static -19.6 %, +1.4 % |
| C7 | yes | 7 of 8 storms inside the pilot's interval (predicted at least 6 of 8) |
| C8 | yes | seed shares outside the join identical to the previous targets in 70 of 70 storms (static), 70 of 70 storms (arrival) |
| S1 | yes | as it is: static 4.35 points (predicted 2.5 to 5), arrival 4.66 (predicted 3.5 to 6.5) |
| S2 | yes | retrained: static 1.74 points (predicted 1.0 to 2.0), arrival 3.16 (predicted 2.8 to 4.5) |
| S3 | yes | retrained error is 40 % of the as-it-is error, static (predicted under 60 %) |
| S4 | yes | two halves of the simulator's runs, static: 0.56 points (predicted 0.4 to 0.9; 0.32 under the previous labels) |
| S5 | **no** | retrained, static: 2.73 points at the joined power nodes against 1.74 at all sites (predicted 2 to 8 and at least twice) |
| S6 | yes | power median in the four retrained runs: 5.79, 9.57, 5.42, 8.68 m (predicted above 2 m); largest move of another median 0.006 m (predicted at most 0.02) |
| S7 | **no** | rank correlation at 96 h, retrained, static: 0.882 (predicted above 0.9) |

12 of 15 scored predictions held.

