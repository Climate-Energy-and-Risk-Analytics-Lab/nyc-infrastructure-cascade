# Week 36: Jesse's three-snapshot power model in the cascade simulator. Predictions, written before the runs

Sun 6 Dec 2026. Branch `feat/week36-jesse-3snap`, from `feat/week34-audit` (`58f0324`).

## What is being compared

Two versions of the power layer, everything else identical (frozen v1 graph, fragility generator 42, buffer generator 43, same
depth tables), so the two arms of a storm are paired run by run.

- **legacy**: a power node fails directly by the project's flood rule (lognormal, median 0.6 m), at the flood's hour.
- **jesse3**: the 121 power nodes joined to Jesse's OSI nodes take no flood seed. Run i takes run i of his batch of
  23 Nov 2026 (`handoff_tanmay_v1`, 71 storms, 1,000 runs, states at 12 h before the peak, 6 h before it, and at the peak).
  Static mode: the nodes out in his run at the peak fail 6 h after it (the Week 19 floor). Arrival mode: each node fails at
  the snapshot where his run first has it out. Dependency links into power (the monitoring link among them) stay live in both arms.

## Known before any simulation (computed from the depth tables and his files, not predictions)

- His headline numbers reproduce exactly from the run files, for both packages (71,000 runs each, all converged).
- Expected direct power failures per storm, legacy rule: 6.82 on average over the 71 storms (0 to 18.2), all of them on joined
  nodes. His state at the peak, mapped to project nodes: 2.15 on average (0 to 9.4). Ratio of sums 0.32, correlation across storms 0.95.
- 1.13 of his 2.15 are on nodes the project flags external (20 Staten Island substations), which never take a flood seed in the legacy arm.
- Before the peak his state is almost empty on project nodes: 0.05 nodes per run at -12 h, 0.08 at -6 h.
- His run-to-run spread is wide: 44.5 % of all runs have no failure at the peak, 6 % have 20 or more of his 175 nodes out.
- The run with the New Jersey network changes the failed-node set in 19 of 71,000 runs at the peak, none before.

Seen before writing this file: one 5-run smoke of the wrapper on `syn_ts_605_5_3p7563` (static: 2,552 legacy against 3,017 jesse3
by 96 h; 1,289 against 1,040 by 6 h). A2 and A1 below are therefore not blind for that storm.

## Predictions (static mode unless stated; "storms with power exposure" = legacy rule expects at least 1 direct power failure)

- **A1. Early horizon falls.** By 6 h the jesse3 arm has fewer failed sites than legacy in at least 80 % of the storms with power
  exposure; typical size -5 % to -25 %.
- **A2. Late horizon splits by storm size.** By 96 h: in storms where his state has fewer than 0.5 mapped nodes out per run the
  change is within +-5 % for at least 80 % of them; in the 10 storms with the largest state the jesse3 arm has MORE failed sites than
  legacy in at least 7 of 10.
- **A3. Where the extra failures are.** In the 10 largest storms the extra failures by 96 h are mostly outside power itself
  (telecom first), and at least half of the extra failed power nodes are the Staten Island ones.
- **A4. Wider spread.** In the 10 largest storms the run-to-run standard deviation of failed sites by 96 h is at least 1.2 times the legacy one.
- **A5. Two-outcome storm.** In `syn2_t580w24_wl2p439` (his state is empty in 1,000 of 1,000 runs, legacy expects 0.9 direct power
  failures) the share of runs in the high outcome falls.
- **A6. New Jersey network.** Coupled records with the `tanmay_v1_njnet` library equal those with `tanmay_v1` except in runs where his
  mapped state differs; mean failed sites by 96 h differ by less than 0.5 % in `syn2_t198w16_wl4p722`, the storm with the most differing runs.
- **A7. Arrival mode.** Same sign as static at 96 h in each storm run in both modes. At the peak (offset 0) the jesse3 arm is lower
  than legacy in storms with at least 5 expected direct power failures, because legacy power seeds land hours before the peak and
  his state is nearly empty until the peak.
- **A8. The 6-h floor.** Landing his peak state at the peak instead of 6 h after it raises the 6-h count, and changes the 96-h count by less than 2 %.

A miss is reported as a miss.

## Runs planned (cloud container, 2 cores; production campaign sizes are for Torch)

- All 71 storms, static, both arms, 40 paired runs.
- Eight storms at 150 paired runs: geoclaw_2026, geoclaw_2050, syn_ts_258_9, syn_ts_880_9, syn_ts_605_5, syn2_t580w24, syn2_t198w16, syn_ts_914_6.
- Arrival mode, both arms, 40 paired runs: geoclaw_2026, syn_ts_605_5, syn2_t198w16, syn_ts_880_9.
- Floor 0 h, jesse3 only, 100 runs: geoclaw_2026, syn_ts_605_5. New Jersey library, jesse3 only, 150 runs: syn2_t198w16.
