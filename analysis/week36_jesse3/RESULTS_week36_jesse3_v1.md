# Week 36 results: Jesse's three-snapshot power model as the simulator's power layer

Built by `scripts/week36_jesse3_assemble_results_v1.py` from `week36_jesse3_pilot_v1.json` (commit 6a8853a) and `data/external/jesse_power_3snap`. Predictions: `week36_predictions_v1.md`, written before the runs.

## What was compared

Two versions of the power layer on the frozen v1 graph, everything else identical, the same random draws in both, so the two versions of a storm are paired run by run.

- **Previous version (legacy)**: a power node fails directly by the project's flood rule (lognormal, median 0.6 m).
- **Jesse's power layer (jesse3)**: the 121 power nodes joined to his nodes take no flood failure of their own. Run i takes run i of his batch of 23 Nov 2026 (71 storms, 1,000 runs each; grid state 12 h before the peak, 6 h before it, and at the peak). Static mode: the nodes out in his run at the peak fail 6 h after it. Arrival mode: each node fails at the snapshot where his run first has it out. Links into power from other systems (the monitoring link among them) are live in both versions.

**Failed by h**: number of sites with a failure hour of at most h hours after the storm peak, mean over runs. **Change**: Jesse's layer minus the previous version, run by run; the range after +- is 1.96 standard errors of that paired difference. **Storm size**: expected number of sites failed directly by flooding under the project's rules.

These are pilot sizes (40 to 150 runs per storm), run in a cloud container that reproduces `scripts/week34_smoke_reference_v1.json` exactly. The 1,000-run campaign is `hpc/campaign_jesse3_v1.sbatch` and has not been run.

## 1. Jesse's batch itself

- His headline numbers reproduce from the run files: 0.219 / 0.297 / 3.746 of his 175 nodes out per run at -12 h / -6 h / the peak. 92 % of all node failures first appear at the peak snapshot.
- Cause of the node failures at the peak, by his own split: 30 % the node's own flooding, 68 % a network bus it is tied to going out, 2 % both. No node fails in more than 36.5 % of the runs of any storm.
- It is all or nothing by bus: 81.8 % of runs have no bus out and average 0.87 nodes out; 13.3 % have one bus out and average 13.4; 4.9 % have two or more and average 25.8. The 18 % of runs with a bus out hold 81 % of all node failures.
- Overload trips are rare: 6.1 % of runs have any line tripped on overload at the peak (6,773 trips in 71,000 runs).
- 44.5 % of all runs have no node out at the peak; 5.9 % have 20 or more.
- New Jersey network: his failed-node set differs from the fixed-import run in 19 of 71,000 runs (mean nodes out at the peak 3.746 against 3.743; overload trips 6,773 against 7,308).

## 2. Static flooding, all 71 storms

| Horizon | Previous version | Jesse's power layer | Change |
|---|---|---|---|
| by 6 h | 44,494 | 36,196 | -18.7 % |
| by 24 h | 72,266 | 71,469 | -1.1 % |
| by 48 h | 84,596 | 79,866 | -5.6 % |
| by 96 h | 118,838 | 123,725 | +4.1 % |

Sum over the 71 storms of the mean number of failed sites per run. By 6 h the count is lower in 65 of 71 storms and unchanged in 6; by 96 h it is lower in 33, higher in 32 and unchanged in 6 (6 storms have no power exposure and an empty state in his runs, and every run is identical in the two versions).

The storms share their random draws (run i uses the same flood, buffer and power draws in every storm), so the storms are not independent samples and the runs are. On the first 40 runs of every storm, the change of the sum over storms is -18.5 % +- 1.6 points by 6 h and +4.2 % +- 4.3 points by 96 h.

By storm size (thirds of the storms, smallest to largest):

| Storms | Flood-failed sites | Direct power failures, previous rule | Power nodes out in Jesse's run | Change by 6 h | Change by 96 h | Spread of the 96-h count (sd), previous -> Jesse |
|---|---|---|---|---|---|---|
| smallest third (23) | 57 to 162 | 0.4 | 0.00 | -4.7 % | -0.9 % | 283 -> 285 |
| middle third (23) | 171 to 372 | 5.5 | 1.32 | -17.0 % | +0.2 % | 190 -> 285 |
| largest third (25) | 376 to 660 | 13.9 | 6.41 | -21.7 % | +8.0 % | 96 -> 604 |

Failed by 96 h, by system (sum over storms of the mean per run):

| System | Previous version | Jesse's power layer | Change |
|---|---|---|---|
| power | 1,733 | 1,479 | -14.6 % |
| telecom | 77,273 | 81,398 | +5.3 % |
| hospital | 2,359 | 2,329 | -1.3 % |
| subway | 10,646 | 8,945 | -16.0 % |
| water | 4,165 | 4,254 | +2.1 % |
| fuel | 22,661 | 25,320 | +11.7 % |

Staten Island sites failed by 96 h: 2,649 -> 3,942 (+48.8 %); everywhere else: 116,189 -> 119,784 (+3.1 %).

## 3. The 8 storms run at 150 paired runs

| Storm | Flood-failed sites | Direct power failures, previous rule | Power nodes out in Jesse's run | By 6 h, previous | Change | By 96 h, previous | Change | sd of the 96-h count, previous -> Jesse |
|---|---|---|---|---|---|---|---|---|
| syn_ts_914_6_1p2955 | 91 | 0.1 | 0.00 | 190 | -3 +- 2 (-1.5 %) | 309 | -4 +- 2 (-1.3 %) | 46 -> 46 |
| syn2_t580w24_wl2p439 | 140 | 0.9 | 0.00 | 282 | -21 +- 4 (-7.4 %) | 1167 | -10 +- 3 (-0.9 %) | 600 -> 603 |
| geoclaw_2026 | 206 | 7.9 | 0.87 | 457 | -70 +- 4 (-15.3 %) | 1976 | -56 +- 7 (-2.8 %) | 82 -> 66 |
| syn_ts_880_9_2p6632 | 277 | 5.6 | 0.17 | 584 | -110 +- 6 (-18.8 %) | 1979 | -37 +- 16 (-1.9 %) | 142 -> 145 |
| geoclaw_2050 | 296 | 11.0 | 3.09 | 676 | -122 +- 8 (-18.1 %) | 2184 | -32 +- 43 (-1.5 %) | 54 -> 267 |
| syn_ts_258_9_3p0022 | 352 | 8.2 | 3.05 | 740 | -126 +- 8 (-17.1 %) | 2177 | +24 +- 49 (+1.1 %) | 101 -> 304 |
| syn_ts_605_5_3p7563 | 611 | 16.7 | 7.23 | 1367 | -353 +- 21 (-25.8 %) | 2557 | +163 +- 80 (+6.4 %) | 116 -> 516 |
| syn2_t198w16_wl4p722 | 660 | 18.2 | 9.09 | 1461 | -356 +- 24 (-24.4 %) | 2663 | +172 +- 76 (+6.5 %) | 171 -> 470 |

Runs grouped by how many project power nodes are out in Jesse's paired run at the peak (all runs of these storms pooled; change in failed sites by 96 h in that run):

| Power nodes out in his run | Runs | Share of runs | Mean change by 6 h | Mean change by 96 h |
|---|---|---|---|---|
| 0 | 605 | 50 % | -69 | -50 |
| 1-5 | 434 | 36 % | -212 | -57 |
| 6-19 | 95 | 8 % | -292 | +287 |
| 20+ | 66 | 6 % | -194 | +918 |

Per-site failure probability by 96 h (all 6,231 sites; the last column is the same measure between two halves of the previous version's runs, as a noise reference):

| Storm | Mean absolute change, points | Joined power nodes: mean change, points | Sites up by more than 10 points | Sites down by more than 10 points | Two halves of the previous version, points |
|---|---|---|---|---|---|
| syn_ts_914_6_1p2955 | 0.06 | -0.3 | 0 (0 on Staten Island) | 0 | 0.35 |
| syn2_t580w24_wl2p439 | 0.18 | -0.6 | 0 (0 on Staten Island) | 40 | 1.70 |
| geoclaw_2026 | 0.97 | -4.9 | 5 (0 on Staten Island) | 168 | 0.73 |
| syn_ts_880_9_2p6632 | 1.82 | -4.3 | 26 (0 on Staten Island) | 208 | 0.96 |
| geoclaw_2050 | 3.97 | -7.8 | 337 (52 on Staten Island) | 251 | 0.52 |
| syn_ts_258_9_3p0022 | 4.73 | -6.0 | 884 (205 on Staten Island) | 251 | 0.79 |
| syn_ts_605_5_3p7563 | 6.17 | -3.2 | 1603 (188 on Staten Island) | 303 | 0.68 |
| syn2_t198w16_wl4p722 | 5.24 | -1.0 | 954 (187 on Staten Island) | 226 | 0.67 |

## 4. Named substations in geoclaw_2026 (Sandy's surge on today's sea level)

| Substation | Depth, m | Previous version: flooded directly | down by 6 h | down by 96 h | Jesse's layer: out in his run | down by 6 h | down by 96 h |
|---|---|---|---|---|---|---|---|
| power_east_13th_street | 0.43 | 24 % | 100 % | 100 % | 0 % | 100 % | 100 % |
| power_mill_avenue | 0.07 | 0 % | 0 % | 100 % | 0 % | 0 % | 100 % |
| power_centerville | 0.00 | 0 % | 0 % | 100 % | 0 % | 0 % | 98 % |
| power_livonia_avenue | 0.00 | 0 % | 0 % | 98 % | 0 % | 0 % | 1 % |
| power_unknown124209 | 0.00 | 0 % | 100 % | 100 % | 0 % | 100 % | 100 % |
| power_gowanus | 0.12 | 0 % | 0 % | 66 % | 0 % | 0 % | 66 % |
| power_farragut | 2.22 | 99 % | 99 % | 99 % | 33 % | 33 % | 33 % |

Share of the 150 runs. A substation that is down without being out in his run was taken down by a link from another system.

## 5. Arrival mode (water arrives hour by hour; each power node fails at its snapshot hour)

| Storm | Runs | At the peak | By 6 h | By 24 h | By 96 h | By 360 h |
|---|---|---|---|---|---|---|
| geoclaw_2026 | 40 | 641 -> 560 (-12.7 %) | 1054 -> 926 (-12.2 %) | 1376 -> 1181 (-14.1 %) | 2122 -> 2070 (-2.4 %) | 2320 -> 2296 (-1.0 %) |
| syn2_t198w16_wl4p722 | 40 | 1893 -> 1825 (-3.6 %) | 2185 -> 2206 (+1.0 %) | 2896 -> 2963 (+2.3 %) | 3725 -> 3908 (+4.9 %) | 4070 -> 4254 (+4.5 %) |
| syn_ts_605_5_3p7563 | 40 | 2200 -> 1993 (-9.4 %) | 2418 -> 2374 (-1.8 %) | 3041 -> 3099 (+1.9 %) | 3726 -> 3911 (+5.0 %) | 4023 -> 4225 (+5.0 %) |
| syn_ts_880_9_2p6632 | 40 | 977 -> 898 (-8.0 %) | 1196 -> 1126 (-5.8 %) | 1436 -> 1398 (-2.7 %) | 2210 -> 2171 (-1.8 %) | 2381 -> 2330 (-2.1 %) |

Power nodes out in his run before the peak, mean per run: geoclaw_2026 0.00 of 0.82, syn2_t198w16_wl4p722 2.55 of 10.12, syn_ts_605_5_3p7563 3.17 of 8.07, syn_ts_880_9_2p6632 0.00 of 0.20.

## 6. Two settings checked

- **Landing his peak state at the peak instead of 6 h after it**, geoclaw_2026, 100 runs. Change against the previous version with the 6-h floor / without it: by 6 h -15.2 % / -14.0 %, by 24 h -5.6 % / -5.0 %, by 48 h -8.8 % / -7.7 %, by 96 h -2.7 % / -2.6 %.
- **Landing his peak state at the peak instead of 6 h after it**, syn_ts_605_5_3p7563, 100 runs. Change against the previous version with the 6-h floor / without it: by 6 h -25.3 % / -11.9 %, by 24 h +0.5 % / +2.2 %, by 48 h -6.6 % / -2.3 %, by 96 h +6.8 % / +8.0 %.
- **His run with the New Jersey network**, syn2_t198w16_wl4p722, 150 runs: his power state differs in 0 of these runs and the simulated outcome by 96 h in 0; mean failed by 96 h 2834.8 -> 2834.8. Over the whole library the two versions of his state differ in 19 of 71,000 runs. With the same draws and the same power state the simulator gives the same record, so the two libraries can differ in those runs only.

## 6b. Against the Week 20 campaign (earlier peak-only library, 1,000 runs per storm, `analysis/legacy_vs_jesse_v1`)

| Storm | Week 20: previous version -> earlier library, by 96 h | spread ratio | This pilot: previous version -> 23 Nov batch, by 96 h | spread ratio |
|---|---|---|---|---|
| syn_ts_914_6_1p2955 | 313 -> 310 (-1.0 %) | 1.0 | 309 -> 305 (-1.3 % +- 0.7) | 1.0 |
| geoclaw_2026 | 1971 -> 1927 (-2.2 %) | 1.1 | 1976 -> 1920 (-2.8 % +- 0.4) | 0.8 |
| syn_ts_880_9_2p6632 | 1974 -> 1933 (-2.1 %) | 1.1 | 1979 -> 1942 (-1.9 % +- 0.8) | 1.0 |
| geoclaw_2050 | 2186 -> 2170 (-0.7 %) | 4.7 | 2184 -> 2152 (-1.5 % +- 2.0) | 4.9 |
| syn_ts_258_9_3p0022 | 2177 -> 2157 (-0.9 %) | 2.2 | 2177 -> 2201 (+1.1 % +- 2.3) | 3.0 |
| syn_ts_605_5_3p7563 | 2552 -> 2761 (+8.2 %) | 5.1 | 2557 -> 2720 (+6.4 % +- 3.1) | 4.4 |

The sign of the 96-h change agrees in 16 of the 23 storms that both have (the six listed were run here at 150 runs, the others at 40). The two libraries are different batches of his model (different depths, bus ties and Staten Island rule), so this compares the pattern, not the numbers.


## 7. Predictions

| | Prediction | Result | Verdict |
|---|---|---|---|
| A1 | By 6 h lower in at least 80 % of storms with power exposure, typically -5 % to -25 % | lower in 51 of 51; middle 80 % of storms -24 % to -15 % | held |
| A2 | By 96 h within +-5 % where his state is small (at least 80 % of those storms); higher in at least 7 of the 10 storms with the largest state | within +-5 % in 37 of 37; higher in 10 of 10, with an interval that excludes zero in 9 of them (these storms share their draws, so this is close to one result seen ten times) | held |
| A3 | In those 10 storms the extra failures are mostly outside power, telecom first; at least half of the extra failed power nodes are on Staten Island | change summed over the 10 storms: power -37, telecom +1582, hospital +1, subway -432, water +50, fuel +959; power nodes -36.8 in all, Staten Island +37.5 | held for the systems; the power part was mis-stated: failed power nodes fall on net, with a gain on Staten Island and a larger loss elsewhere |
| A4 | Spread of the 96-h count at least 1.2 times wider in the 10 largest | wider by that much in 10 of 10 | held |
| A5 | Share of runs in the high outcome of syn2_t580w24 falls | 58.0 % -> 58.0 % (largest empty interval of the previous version 553 to 1587); 0 runs change side | missed |
| A6 | New Jersey library changes the outcome only where his state differs; under 0.5 % at 96 h | 0 of 150 simulated runs differ, his state differs in 0 of them; +0.0 %. Across the whole library his state differs in 19 of 71,000 runs, none among the runs simulated here | held, but not tested where it could fail |
| A7 | Arrival mode: same sign as static at 96 h; lower at the peak where the previous rule expects 5 or more direct power failures | same sign in 4 of 4; lower at the peak in 4 of 4 | held |
| A8 | Landing the peak state at the peak raises the 6-h count; under 2 % at 96 h | 6-h count higher: True; 96-h change +0.1 %, +1.0 % | held |

## 8. Limits

- Pilot sizes. His state is heavy-tailed (a bus out in about one run in five, with many nodes at once), so the 96-h change in the large storms carries wide intervals at 40 runs. The signs by 6 h are firm.
- His run and the simulator's run are paired by index only. His flood draws and the simulator's are independent, so a site can be flooded in one and dry in the other within a run.
- The 6-h floor in static mode is a convention carried from Week 19 (section 6 gives its size).
- His flood rule for substations (0 below 1.2 m, 7 % rising to 15 % at 3 m) and the project's (50 % at 0.6 m, 92 % at 1.2 m, over 99 % at 3 m) differ by a factor of 7 to 13 between 1.2 m and 3 m, and below 1.2 m his rule gives zero. Most of the change above comes from that difference and from his bus ties, not from power-flow overloads.
- The surrogate was not retrained. Its composition p >= phi uses the project's flood rule at every site, which no longer holds for the 121 joined power nodes under his layer.
