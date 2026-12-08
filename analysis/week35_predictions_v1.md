# Week 35 predictions, written before the runs (24 Nov 2026)

Two studies. The predictions below are fixed before any 1,000-run chunk or 100-run arm exists. A miss is reported as a miss.

## A. How many simulator runs are enough (run-count study)

Design: three held-out storms (`syn2_t580w24_wl2p439`, two outcomes; `geoclaw_2050`, the other surge model; `syn_ts_258_9_3p0022`, an ordinary large storm). Ten independent chunks of 1,000 static runs per storm; chunk 0 uses the production generators (42 / 43). Test pool = chunks 0-4, reference pool = chunks 5-9. Error of an N-run estimate against the reference, failed by 96 h. Definitions are in the header of `scripts/week35_mc_convergence_v1.py`.

- **A1 (identity).** Chunk 0 reproduces the tracked per-run non-seed counts of the label campaign in 1,000 of 1,000 runs, for all three storms.
- **A2 (theory holds on average).** For `geoclaw_2050` and `syn_ts_258_9_3p0022`, the mean error at at-risk sites is within 25 % of the binomial line for every N from 200 up.
- **A3 (two outcomes make blocks disagree).** For `syn2_t580w24_wl2p439` at N = 100, the largest block error at at-risk sites is at least 3 times the smallest: about 1,200 sites move together with one switch, so their errors do not average out across sites.
- **A4 (equal-error run count).** The simulator needs between 30 and 1,000 runs to match the surrogate's recorded error at at-risk sites, in all three storms. Below 30 would mean the surrogate is worse than a handful of runs; above 1,000 would mean it is better than the labels it was trained on.
- **A5 (rare sites).** For sites with reference frequency between 0 and 2 %: at N = 100 at least half are estimated as exactly 0; at N = 1,000 the mean relative error is still at least 0.4.
- **A6 (speed).** One static run takes between 0.5 and 2.0 s on the Mac.

## B. Flood timing against surge timing, by evaluation step (time-step study)

Design: storm `syn_ts_880_9_2p6632`, 100 paired runs, arrival mode, arms U (baseline), W (whole flood 6 h earlier), Pplus (only the telecom surge clock 6 h later), V (flood 6 h later), Pminus (surge 6 h earlier), at five evaluation steps (campaign looks; uniform 6, 3, 2, 1 h). Then `syn_ts_258_9_3p0022` and `geoclaw_2050` with arms U, W, Pplus at three steps. Counts at peak + 360 h (the Week 25 measure) and at peak + 96 h.

Week 25 values on record for 880_9 at peak + 360 h: campaign looks, W - U = +315, Pplus - R = +75 (ratio 24 %); 3-h step, +244 and +229 (ratio 94 %).

- **B1 (translation).** The translated reference R equals U at 96 h and 360 h in 100 of 100 runs, at the campaign looks and at the 3-h step.
- **B2 (reproduction).** Campaign looks and the 3-h step reproduce the Week 25 changes to within 40 sites each. (The depth source differs at one site, `telecom_cluster_03042`, by 0.105 m, so exact equality is not expected.)
- **B3 (direction holds at finer steps).** At the 2-h and 1-h steps, Pplus - U is positive with a 95 % interval that excludes 0.
- **B4 (size holds at finer steps).** At the 2-h and 1-h steps the ratio (Pplus - U) / (W - U) lies between 0.6 and 1.3. If it falls outside, the 94 % was particular to the 3-h step.
- **B5 (mirror).** At every uniform step, V - U and Pminus - U are negative and within 60 sites of each other.
- **B6 (baseline not converged).** The baseline mean at peak + 360 h is higher at the 1-h step than at the 3-h step (Week 27 found no plateau).
- **B7 (other storms).** For `syn_ts_258_9_3p0022` and `geoclaw_2050`, Pplus - U is positive at the 3-h and 1-h steps. No prediction on the ratio there: if W - U is near 0 the ratio is not meaningful and the two changes are read on their own.
