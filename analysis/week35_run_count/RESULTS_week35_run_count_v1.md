# Week 35: how many simulator runs are enough?

Failed by 96 h. Test pool chunks 0-4, reference pool chunks 5-9 (independent draws). Metric definitions: see the script header.

## Runs needed in theory (independent runs; 95 % interval half-width)

| Site failure probability | +-5 points | +-2 points | +-1 point | within 50 % of p | within 20 % of p | within 10 % of p |
|---|---|---|---|---|---|---|
| 50.0% | 385 | 2,401 | 9,604 | 16 | 97 | 385 |
| 10.0% | 139 | 865 | 3,458 | 139 | 865 | 3,458 |
| 1.0% | 16 | 96 | 381 | 1,522 | 9,508 | 38,031 |
| 0.1% | 2 | 10 | 39 | 15,351 | 95,941 | 383,762 |

For all 6,231 sites at once (Bonferroni) the multiplier on the run count is (4.46 / 1.96)^2 = 5.2.

## geoclaw_2050

Expected failures 2182; 2489 sites with reference frequency above 5 %, 37 rare sites (0 to 2 %). 6.56 s per run on this machine. Chunk 0 against the tracked per-run counts: {'runs_compared': 1000, 'runs_identical': 1000}.

| Runs N | Blocks | Mean error, all sites (points) | Mean error, at-risk sites (points) | min to max over blocks | Theory, at-risk | Site errors added up / failures | Worst site (points) | Rare sites: relative error | Rare sites estimated as 0 | Minutes, this machine | Minutes, one Torch core |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 100 | 0.65 | 1.60 | 1.10 to 2.27 | 1.67 | 1.9% | 17.6 | 1.68 | 79% | 5.5 | 0.6 |
| 100 | 50 | 0.46 | 1.14 | 0.88 to 1.41 | 1.19 | 1.3% | 12.1 | 1.46 | 65% | 10.9 | 1.1 |
| 200 | 25 | 0.34 | 0.84 | 0.68 to 0.98 | 0.85 | 1.0% | 8.5 | 1.21 | 49% | 21.9 | 2.3 |
| 500 | 10 | 0.22 | 0.54 | 0.47 to 0.63 | 0.55 | 0.6% | 5.3 | 0.89 | 29% | 54.7 | 5.7 |
| 1,000 | 5 | 0.16 | 0.38 | 0.34 to 0.44 | 0.41 | 0.4% | 4.1 | 0.72 | 18% | 109.3 | 11.4 |
| 2,000 | 2 | 0.12 | 0.30 | 0.27 to 0.32 | 0.31 | 0.3% | 2.9 | 0.61 | 9% | 218.7 | 22.8 |
| 5,000 | 1 | 0.08 | 0.20 | 0.20 to 0.20 | 0.24 | 0.2% | 2.3 | 0.53 | 8% | 546.7 | 57.0 |

Surrogate, one pass of 11.6 ms (error measured against the 1,000-run production labels):

| Metric | Surrogate error | Simulator runs for the same error | Simulator time, one Torch core |
|---|---|---|---|
| Mean error, all sites | 2.10 points | < 50 | n/a |
| Mean error, at-risk sites | 4.23 points | < 50 | n/a |
| Site errors added up / failures | 6.0% | < 50 | n/a |

## syn2_t580w24_wl2p439

Expected failures 1140; 1928 sites with reference frequency above 5 %, 100 rare sites (0 to 2 %). 1.57 s per run on this machine. Chunk 0 against the tracked per-run counts: {'runs_compared': 1000, 'runs_identical': 1000}.

| Runs N | Blocks | Mean error, all sites (points) | Mean error, at-risk sites (points) | min to max over blocks | Theory, at-risk | Site errors added up / failures | Worst site (points) | Rare sites: relative error | Rare sites estimated as 0 | Minutes, this machine | Minutes, one Torch core |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 100 | 1.40 | 4.33 | 1.53 to 13.50 | 4.61 | 7.6% | 17.8 | 1.79 | 73% | 1.3 | 0.6 |
| 100 | 50 | 0.96 | 2.96 | 1.12 to 7.86 | 3.27 | 5.2% | 12.8 | 1.52 | 59% | 2.6 | 1.1 |
| 200 | 25 | 0.71 | 2.21 | 0.82 to 5.77 | 2.34 | 3.9% | 9.4 | 1.17 | 39% | 5.2 | 2.3 |
| 500 | 10 | 0.51 | 1.59 | 0.58 to 3.11 | 1.52 | 2.8% | 6.4 | 0.82 | 18% | 13.1 | 5.7 |
| 1,000 | 5 | 0.40 | 1.24 | 0.49 to 2.03 | 1.12 | 2.2% | 4.8 | 0.73 | 9% | 26.1 | 11.4 |
| 2,000 | 2 | 0.33 | 1.03 | 0.36 to 1.69 | 0.86 | 1.8% | 4.1 | 0.54 | 6% | 52.2 | 22.8 |
| 5,000 | 1 | 0.23 | 0.73 | 0.73 to 0.73 | 0.65 | 1.3% | 2.9 | 0.58 | 4% | 130.6 | 57.0 |

Surrogate, one pass of 11.6 ms (error measured against the 1,000-run production labels):

| Metric | Surrogate error | Simulator runs for the same error | Simulator time, one Torch core |
|---|---|---|---|
| Mean error, all sites | 1.38 points | 51 | 0.6 min |
| Mean error, at-risk sites | 3.87 points | 61 | 0.7 min |
| Site errors added up / failures | 7.4% | 53 | 0.6 min |

## syn_ts_258_9_3p0022

Expected failures 2176; 2583 sites with reference frequency above 5 %, 38 rare sites (0 to 2 %). 3.21 s per run on this machine. Chunk 0 against the tracked per-run counts: {'runs_compared': 1000, 'runs_identical': 999}.

| Runs N | Blocks | Mean error, all sites (points) | Mean error, at-risk sites (points) | min to max over blocks | Theory, at-risk | Site errors added up / failures | Worst site (points) | Rare sites: relative error | Rare sites estimated as 0 | Minutes, this machine | Minutes, one Torch core |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 100 | 0.87 | 2.07 | 1.44 to 3.14 | 2.08 | 2.5% | 18.9 | 1.61 | 79% | 2.7 | 0.6 |
| 100 | 50 | 0.62 | 1.49 | 1.05 to 1.91 | 1.48 | 1.8% | 12.8 | 1.40 | 67% | 5.3 | 1.1 |
| 200 | 25 | 0.43 | 1.03 | 0.83 to 1.32 | 1.05 | 1.2% | 9.4 | 1.18 | 52% | 10.7 | 2.3 |
| 500 | 10 | 0.27 | 0.65 | 0.53 to 0.79 | 0.69 | 0.8% | 6.2 | 0.88 | 34% | 26.7 | 5.7 |
| 1,000 | 5 | 0.20 | 0.47 | 0.36 to 0.56 | 0.51 | 0.6% | 4.7 | 0.67 | 24% | 53.5 | 11.4 |
| 2,000 | 2 | 0.14 | 0.33 | 0.32 to 0.34 | 0.39 | 0.4% | 3.3 | 0.58 | 18% | 106.9 | 22.8 |
| 5,000 | 1 | 0.10 | 0.24 | 0.24 to 0.24 | 0.29 | 0.3% | 3.0 | 0.41 | 5% | 267.4 | 57.0 |

Surrogate, one pass of 11.6 ms (error measured against the 1,000-run production labels):

| Metric | Surrogate error | Simulator runs for the same error | Simulator time, one Torch core |
|---|---|---|---|
| Mean error, all sites | 1.00 points | < 50 | n/a |
| Mean error, at-risk sites | 2.25 points | < 50 | n/a |
| Site errors added up / failures | 2.9% | < 50 | n/a |

