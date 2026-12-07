# Week 36, second part: the 1,000-run campaign and the surrogate. Predictions, written before the runs

Mon 7 Dec 2026. Branch `feat/week36-jesse-3snap`. Written and committed before the Torch campaign has produced a record
and before any surrogate has been trained on, or scored against, labels made with Jesse's power layer.

## What has been seen

- The pilot (`RESULTS_week36_jesse3_v1.md`): 71 storms at 40 to 150 runs, static; four storms in arrival mode.
- The targets script on the pilot's records (8 storms static at 150 runs, 4 storms arrival at 40 runs): its four checks
  pass, and flood-seed shares outside the 121 joined power nodes are identical in the two versions.
- The poster surrogate's tracked scores against the previous labels (`data/hpc_results_aug2026/gnn_fragility_numbers_v1`,
  arm `a1a_lognormal_l1`, 13 test storms, mean of two seeds), recomputed today: mean absolute error at 96 h
  1.02 points static (flood rule alone 24.7, two halves of the simulator's own runs 0.32) and 2.79 points arrival (36.4, 0.44).
  Its learned power curve sits on the assumed one (median 0.60 m).

Nothing below has been seen.

## C. The label campaign at 1,000 runs (previous version against Jesse's layer, same run index in both)

- **C1. Early horizon.** Failed sites by 6 h, summed over the 71 storms, static: down 15 to 22 % (pilot -18.7 %).
- **C2. Late horizon, all storms.** By 96 h the sum changes by between -1 % and +7 % (pilot +4.1 %, not separable from zero).
- **C3. Late horizon by storm size** (thirds by expected flood seeds). Smallest third within +-2 %; largest third up 3 to 12 %
  (pilot +8.0 %).
- **C4. Spread.** In the largest third the run-to-run standard deviation of failed sites by 96 h is at least 3 times the
  previous version's (pilot 96 against 604).
- **C5. By system at 96 h, summed over storms.** Power down 10 to 20 %, subway down 10 to 20 %, telecom up 2 to 9 %,
  fuel up 6 to 17 % (pilot -14.6, -16.0, +5.3, +11.7).
- **C6. Arrival mode.** Same signs as static for the all-storm sums at 6 h and at 96 h.
- **C7. The pilot's intervals hold.** For the 8 storms run at 150 runs, the 1,000-run change by 96 h falls inside the
  pilot's 95 % interval in at least 6 of 8.
- **C8. Pairing.** Flood-seed shares outside the join are identical to the previous labels' in all 70 storms of the
  surrogate's split, both modes (this is a check in the targets script; a miss stops the surrogate jobs).

## S. The surrogate (`a1a_lognormal_l1`, unchanged code, 50 / 7 / 13 storms, two seeds, error = mean |p - simulator share| at 96 h over the 13 test storms)

Two questions: how wrong is the poster surrogate against the new labels if it is left as it is, and how much of that
does retraining on the new labels recover. The model code is not touched. Its inputs still carry each site's depth, but
under the new labels a joined power node never fails as a flood seed: it fails when Jesse's run has it out, which depends
on depths at his buses, up to 11 km away, that the surrogate does not see.

- **S1. Left as it is.** Scored against the new labels the poster surrogate's error rises from 1.02 to between 2.5 and 5
  points (static) and from 2.79 to between 3.5 and 6.5 (arrival).
- **S2. Retrained.** Error between 1.0 and 2.0 points static and between 2.8 and 4.5 arrival: worse than before, better
  than S1.
- **S3. Retraining recovers most of it.** Retrained error is under 60 % of the left-as-it-is error (static).
- **S4. The floor rises.** The error between two halves of the simulator's own runs rises from 0.32 to between 0.4 and
  0.9 points (static), because a bus outage in about one run in five moves hundreds of sites at once.
- **S5. Where the retrained error sits.** At the 121 joined power nodes the retrained error is between 2 and 8 points
  and at least twice the all-site error (static).
- **S6. What the learned power curve does.** In all four retrained runs the power median leaves 0.6 m and ends above
  2 m (the curve is told that wet power nodes never seed). The other five curves stay within 0.02 m of the poster's
  medians, because seeds outside the join are unchanged.
- **S7. Ranking.** Spearman rank correlation at 96 h stays above 0.9 for the retrained model on the 13-storm mean.

## What would change the plan

- C8 failing: the campaign is not paired with the previous labels; stop and find out why before any training.
- S2 missing high (retrained error above S1's lower bound): the unchanged surrogate cannot represent the new power
  layer from depth alone, and the next step is to give it his per-node outage probability as an input, not more epochs.
- S6 missing (power median stays near 0.6 m): the seed term is not doing what the design says; read the seed loss before
  trusting any other number.
