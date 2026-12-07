# Three-Snapshot Power Cascade Results with the NJ Network — `tanmay_v1_njnet`

Monte Carlo power-grid failure results for all 71 storms in `jesse_node_depths_3times_v1`, **with a model of the New Jersey (PSE&G) network supplying the NY import landings.** Each storm is run 1000 times. Every run is evaluated at three times: 12 h before peak, 6 h before peak, and at peak.

This is the companion to the `tanmay_v1` package. The flood depths, random draws, network, failure curve and cascade rules are the same. The only change is that NJ imports come from the NJ network model (section 3.4) instead of four fixed generators.

- **Batch run:** 2026-11-23
- **Batch folder:** `tanmay_v1_njnet`
- **Output tag:** `<storm>_line0pct_3snap_njnet`

---

## 1. Headline results

**All 71,000 runs converged at every snapshot.**

| Snapshot | Storms with any OSI failure | Mean OSI nodes failed (avg over storms) | Mean lines tripped on overload | DC-fallback runs | GOETHALS cut off / rescued |
|---|---|---|---|---|---|
| −12 h | 50 | 0.22 | 0.003 | 83 | 0 / 0 |
| −6 h | 65 | 0.30 | 0.002 | 92 | 0 / 0 |
| Peak | 71 | 3.74 | 0.103 | 2558 | 311 / 250 |

These are nearly identical to `tanmay_v1`. Section 4 compares the two batches run by run.

### Nearly all failures happen at peak

Before peak there are a few direct floods of OSI nodes and almost no cascade. The exceptions:
- **gwyn_605_5:** 27% of its peak OSI failures have already happened by −12 h (3.48 of 13.01).
- **syn2_t198w16:** 19% have happened by −6 h (3.00 of 15.99).

### Heaviest storms

Mean OSI nodes failed at peak:

| Storm | Mean OSI failed |
|---|---|
| syn2_t198w16 | 15.99 |
| syn2_t66w12 | 14.67 |
| syn2_t117w7 | 13.36 |
| gwyn_605_5 | 13.01 |
| syn2_t459w5 | 12.87 |
| syn2_t433w18 | 12.18 |
| syn2_t874w0 | 11.82 |
| syn2_t13w19 | 11.38 |

### GeoClaw storms

Mean OSI nodes failed at peak:

| Storm | Mean OSI failed |
|---|---|
| gc_2026 | 1.46 |
| gc_2050 | 5.00 |
| gc_2080 | 7.44 |

### NJ imports

- **Base case:** the NJ network delivers about 579 MW to NY:
  - 130 MW at GOETHALS
  - 200 MW at FARRAGUT
  - 100 MW at W 49TH ST
  - 150 MW at GOWANUS
- **Before peak:** no NJ supply is lost in any run.
- **At peak:**
  - Supply is lost in 1,671 of 71,000 run-snapshots, across 17 storms.
  - In 1,667 of them, GOWANUS itself flooded, so its 150 MW (radial from Bayonne Energy Center) was lost.
  - In the other 4 the NY network largely collapsed (34–36 buses out), and the whole 579 MW was lost. These were 3 runs of syn2_t198w16 and 1 of syn2_t66w12.
- **NJ ties:** no tie between NJ and NY tripped on overload in any run.
- **Linden** failed in 3,352 peak runs (4.7%).

**`batch_summary_tanmay_v1_njnet.csv` is the place to start.** It has one row per storm per snapshot.

---

## 2. Files

There are five files per storm. `<tag>` = `<storm>_line0pct_3snap_njnet`.

| File | Contents |
|---|---|
| `mc3_run_summary_<tag>.csv` | One row per run per snapshot (3000 rows). It covers buses flooded (new and cumulative), OSI nodes failed by their own flooding, lines tripped on overload, buses, lines and transformers out of service, failed OSI node ids, solver used (AC or DC fallback), convergence, the GOETHALS / Linden columns, and the NJ columns below. |
| `mc3_element_failure_pct_<tag>.csv` | % of converged runs in which each bus, line and transformer is out at each snapshot. |
| `mc3_osi_node_failure_pct_<tag>.csv` | % failed for each OSI node at each snapshot. Each failure is split by cause: `own_flood` (the node's own HAZUS draw), `ward_bus` (a network bus it is tied to went out) or `both`. |
| `mc3_node_depths_<tag>.csv` | The depth (m) and HAZUS failure % used for every node at each snapshot. This is your depth table as the model read it. |
| `mc3_failed_buses_nonconverged_<tag>.csv` | Buses out in runs that did not converge. Empty for every storm in this batch. |

**NJ columns in `mc3_run_summary_<tag>.csv`:**

| Column | Meaning |
|---|---|
| `proxy_mw_GOETHALS_final`, `_FARRAGUT_`, `_W49TH_`, `_GOWANUS_` | MW the NJ network delivers at each NY landing bus at the end of the snapshot's cascade |
| `proxy_mw_total_final` | Sum of the four |
| `proxy_mw_lost` | Base-case total minus `proxy_mw_total_final` |
| `nj_failed` | Failed NJ stations (`LINDEN_230;LINDEN_345` when Linden fails, otherwise blank) |
| `nj_tripped` | NJ branches tripped on overload (blank in every run of this batch) |
| `n_nj_solves` | Number of NJ network solves in the run |

### Also in this folder

| File | Contents |
|---|---|
| `batch_summary_tanmay_v1_njnet.csv` | One row per storm × snapshot. |
| `run_batch.py` | Runs the batch (with `--nj-network`). |
| `summarize_batch.py` | Builds the summary CSV. |
| `compare_paired.py` | Compares this batch with `tanmay_v1` run by run. It needs the `tanmay_v1` results folder next to this one. |
| `paired_draw_check_njnet.csv` | For each storm × snapshot, the number of runs whose flood or Linden draws differ between the batches. It is 0 everywhere. |
| `paired_diff_by_storm_njnet.csv` | For each storm × snapshot: runs with a different NY outcome, and mean OSI failed, mean buses out, lines tripped and DC fallbacks in both batches. |
| `paired_diff_runs_njnet.csv` | The 402 run-snapshots whose NY outcome differs, with both batches' outages side by side (`_base` = `tanmay_v1`, `_njnet` = this batch). |

**Storm names** follow your delivery, with two renamings. Your `syn_ts_<a>_<b>_*` storms are named `gwyn_<a>_<b>` here, and `geoclaw_<yr>` storms are named `gc_<yr>`. The `syn2_*` names are unchanged.

---

## 3. Pipeline design

### 3.1 Inputs

| Input | Source |
|---|---|
| Flood depths | Your `jesse_node_depths_3times_v1` delivery: 71 storms × 225 nodes, with depths at peak, −6 h and −12 h. `convert_tanmay_3times.py` turns it into a long table (`storm, node_id, t_rel_h, depth_m`, 47,925 rows). |
| Power network | The **Texas A&M Model**: a reduced 50-bus NYC-metro network taken from the Texas A&M synthetic NYISO case (`2019_on_peak/nyiso_on_peak_v23_shunts_as_gen.m`). It was reduced with a Ward equivalent and is solved with pandapower 3.4. |
| NJ network | A proxy PSE&G network built in `nj_proxy_network.py` from OpenStreetMap topology (see 3.4). |
| Line ratings | RATE_A, the Normal rating column, converted to a current limit. A line trips when its loading is above 100%. |
| OSI nodes | 175 NY substation and plant nodes from `OSI_nodes.csv`, a merge of Rutgers and OpenStreetMap data and the same set of nodes your pipeline uses. Each node is tied to one or more network buses: by nearest neighbour, and to GOETHALS for every Staten Island node (see 3.5). |
| Failure curve | HAZUS substation flood curve: 0% below 1.2 m, rising linearly from 7% at 1.2 m to 15% at 3.0 m, and 15% above 3.0 m. |
| Ground elevations | USGS 3DEP 1 m elevation data at GOETHALS and inside the footprint of PSE&G's Linden 230 kV substation (OSM way 814576253). These are used only for the Linden depth estimate in 3.5. |

The 225 nodes in the depth table are the 50 network buses (`B<idx>`) and the 175 OSI nodes (`S*` substations, `P*` plants, `T*`).

### 3.2 Flood failure draws (per run)

**Buses and OSI nodes.** Every bus and OSI node uses the HAZUS curve above. Each node gets **one** random number u per run and fails at the **first** snapshot where u < p(depth at that time).
- A node's chance of having failed by peak is therefore its single peak-depth probability.
- The two earlier snapshots only add **when** the node failed.
- A node that has failed stays failed, even if the water falls before peak.

**Transmission lines have 0% flood risk.** They go out only in three ways:
- an end bus fails
- their section of the network is cut off (islanded)
- they trip on overload

HAZUS does not give a defensible flood curve for transmission lines.

**Data handling:**
- Blank depths mean no flooding, as you confirmed, and are used as 0 m.
- Depths above 8 m are clipped to 8 m.
- Each run's random numbers come from a fixed seed (42 + run id), so any run can be reproduced exactly. The seeds are the same as in `tanmay_v1`, so the two batches can be compared run by run.

### 3.3 Cascade at each snapshot

The three snapshots are run in time order on **one** network per run. Each snapshot does the following:
1. Takes the network as the previous snapshot left it, with every failure carried forward.
2. Removes the newly flooded buses.
3. Removes any section that no longer has a generator or connection to the slack bus (an island).
4. Re-solves the NJ network against the current NY network and sets the MW delivered at each landing bus (see 3.4).
5. Solves an AC power flow.
6. Trips every line above 100% of RATE_A, then repeats from the island-removal step until no line is overloaded and the NJ deliveries no longer change.

**Fallbacks and exemptions:**
- If AC does not converge, a DC power flow is used. These runs count as converged.
- The Queensbridge–Vernon lines are exempt from overload trips.
- Transformers do not trip on overload.

**OSI node failures.** An OSI node fails if either of these is true:
- its own flood draw fails it (`own_flood`)
- any network bus it is tied to is out (`ward_bus`)

### 3.4 NJ network model

The Texas A&M Model has no NJ network. Imports from New Jersey enter as four generators at the NY landing buses:

| NY landing bus | Base MW | Real NJ connection |
|---|---|---|
| GOETHALS | 130 | A-2253 230 kV tie from Linden 230 kV, plus G23L/G23M 345 kV cables from Linden Cogen / VFT |
| FARRAGUT | 200 | B3402 / C3403 345 kV cables from Hudson / Marion (phase-angle regulated) |
| W 49TH ST | 100 | Hudson Transmission Project (HTP): Bergen 230 kV → Ridgefield converter → 345 kV cable |
| GOWANUS | 150 | Bayonne Energy Center 345 kV submarine cable (radial) |

In `tanmay_v1` these generators were fixed. In this batch, **a separate NJ network sets them**. It is re-solved after every cascade step:

- **Topology.** It covers the substations on the real 345 kV and 230 kV paths between the four NJ terminals, the main local plants, and the PJM entry point at Roseland 500/230 kV. These come from OpenStreetMap, and Roseland is the slack.
- **Dispatch.** Local plants are dispatched in proportion to their nameplate capacity in the base case, then held fixed. The PJM slack absorbs every later change.
- **Bayonne Energy Center** is radial to GOWANUS, as in reality. If GOWANUS is lost, its 150 MW is lost and is not picked up by other ties.
- **Redistribution across the meshed landings** (GOETHALS, FARRAGUT and W 49TH):
  - They are joined on the NY side by an equivalent of the *current* NY network, recomputed at every re-solve.
  - Their total export is held at the base value, about 430 MW.
  - When one of these landings fails, the same total flows through the surviving ties, split by network impedance.
  - The phase-angle regulators are calibrated once, so the base case delivers exactly the fixed-generator MW, and are then held fixed.
- **Tie limits.** The NJ–NY ties carry their documented continuous ratings and trip above 100%, like NY lines.
- **Linden.** When Linden fails (3.5), its 230 kV and 345 kV stations are removed from the NJ network, and the flow redistributes.

The model makes no random draws of its own. Linden's draw comes from the same separate stream as in `tanmay_v1`, so all flood draws match between the two batches.

### 3.5 GOETHALS rescue (Staten Island)

**The problem.** The model represents **all of Staten Island with a single bus, GOETHALS (bus 570).** That bus is tied into the network only through GOWANUS and LEONARD STREET. All 27 Staten Island OSI nodes are tied only to GOETHALS. In the model, flooding at those two Brooklyn buses therefore cuts off GOETHALS, and all of Staten Island fails with it.

Real Staten Island does not fail this easily. It is also supplied from New Jersey, from PSE&G's Linden 230 kV substation over Con Edison's A-2253 tie (OSI node S215). In the NY power flow, GOETHALS still has no path to Linden that can keep it energised once the Brooklyn ties are cut. So without a correction, Staten Island fails far more often in the model than it would in reality.

**The fix.** It applies only when GOETHALS goes out **because of the cascade**: it was cut off or islanded, but its own flood draw did not fail it.
1. A failure draw is made for the Linden substation from its HAZUS probability. All runs use one draw per run, from a separate random stream.
2. Linden is not in your flood maps, so its depth is estimated from GOETHALS's depth. This assumes a level water surface across the Arthur Kill: Linden depth = GOETHALS depth + (2.332 − 2.331 m ground elevation), and 0 when GOETHALS is dry.
3. **If Linden survives,** GOETHALS and the 27 Staten Island OSI nodes are recorded as **not failed** for that run (`goethals_rescued = True`).
4. **If Linden fails,** or GOETHALS flooded directly, no rescue is made.

**Limits of the rescue:**
- It changes the reported results only. The power flow still runs with GOETHALS out.
- Once Linden has failed, it stays failed for the rest of the run.

**In this batch,** GOETHALS was cut off by the cascade in 311 peak run-snapshots across 8 heavy storms, and 250 of those were rescued. The most was syn2_t198w16, with 55 cut off and 49 rescued.

We tested the rescue logic before the batch by flooding GOWANUS and LEONARD STREET on purpose. GOETHALS was rescued if and only if it was cut off by the cascade and Linden survived.

---

## 4. Comparison with the fixed-generator batch (`tanmay_v1`)

**Same random draws.** Both batches use the same seeds, so every flood and Linden draw is identical run by run (checked for all 213,000 run-snapshots; see `paired_draw_check_njnet.csv`). Any difference comes from the NJ network alone.

| | −12 h | −6 h | Peak |
|---|---|---|---|
| Run-snapshots with any NY difference | 5 / 71,000 | 14 / 71,000 | 383 / 71,000 |
| Mean OSI nodes failed, `tanmay_v1` → this batch | 0.219 → 0.219 | 0.297 → 0.297 | 3.746 → 3.743 |
| Lines tripped on overload (total) | 221 → 231 | 134 → 152 | 6773 → 7308 |
| DC-fallback runs | 83 → 83 | 92 → 92 | 2585 → 2558 |
| GOETHALS cut off / rescued at peak | — | — | 312 / 251 → 311 / 250 |

**The NJ model makes almost no difference.**
- **About 0.2% of run-snapshots differ.** Almost all differences are extra overload trips on two 138 kV lines: PARKCHESTER–EAST 179TH ST and UNKNOWN124169–CORONA.
- **The number of failed OSI nodes changes in only 19 runs.** 18 have fewer failures and 1 has more. All 19 are in the heaviest storms.
- **The largest change for a single storm** is syn2_t198w16, where mean OSI failed at peak goes from 16.08 to 15.99.

**Why so little changes.** The power NJ exports through the meshed landings (GOETHALS, FARRAGUT and W 49TH) stays at about 430 MW. When a landing or Linden fails, that power shifts to the other landings instead of being lost. GOWANUS's supply (about 150 MW) is lost only when GOWANUS itself floods, and that bus is already out in those runs.

---

## 5. Caveats

- **Pre-peak depths come from your inferred values,** not from separate simulations: depth(t) = max(peak depth − (peak water level − water level at t), 0).
- **Some early snapshots are dry.** −12 h is blank in 20 storms and −6 h in 5. Blank means a flood depth of 0 m, so those snapshots have no flood failures.
- **Tides.** In 43 storms the water at −6 h is lower than at −12 h. Because failed nodes stay failed, a storm like gwyn_605_5 shows nothing new at −6 h.
- **11 buses are outside your flood map:** Marcy, Dunwoodie, Sprain Brook and the buses at the Nassau border. They are always dry in this batch.
- **For the 23 gwyn and gc storms,** your peak depths differ by up to 1.9 m at individual nodes from the depths we earlier sampled from the raster (correlation ≥ 0.99). Only 0–3 nodes per storm fall on the other side of the 1.2 m threshold, but peak results will not exactly match our earlier peak-only runs.
- **The RATE_A ratings appear to be standard values by voltage class,** not actual NYISO ratings.
- **DC-fallback runs count as converged.** About 3.6% of peak runs use the DC fallback, rising to about 29% in syn2_t198w16.
- **The NJ network is a proxy,** not a PSE&G planning model:
  - Its topology comes from OpenStreetMap.
  - Internal NJ branches use generic parameters for their voltage and construction, with lengths taken as straight-line distance × 1.15–1.20.
  - It carries no NJ internal load, only the export to NY, so the binding limits are the ties.
  - HTP and the VFT are in reality controlled links (back-to-back HVDC and a variable-frequency transformer). Here they are modelled as AC branches that share redistributed flow.
- **Linden is the only NJ station that can flood.** Every other NJ node is 0 m in all 71 of your storms.

---

## 6. Code

The package keeps our folder layout, so the scripts run as they are:

```
README.md                                   this file
2019_on_peak/Lat_Long_Substation_Locations.csv      bus coordinates (for maps)
Injection_Model/
  network_ward.json                         Texas A&M Model (pandapower)
  bus_results_ward.csv                      bus names, coordinates, base-case results
  Grid_modeling/osi_node_ward_assignment.csv        OSI node -> network bus ties
  OSM_geometry/line_geometry.json           line routes (for maps)
  Floodmaps/November_Maps/node_list_for_tanmay_v1.csv   the 225-node list we sent you
  Floodmaps/Tanmay/Tanmay_Nodes/
    convert_tanmay_3times.py                your delivery -> long depth table
    tanmay_3times_long_v1.csv               the long depth table used for this batch
    tanmay_3times_storm_map_v1.csv          your storm names -> ours
  HAZUS_Modeling/
    monte_carlo_cascade_3snap.py            the three-snapshot Monte Carlo (main script)
    monte_carlo_cascade.py                  shared model pieces (network, HAZUS curve, cascade, GOETHALS rescue)
    nj_import_model.py                      connects the NJ network to the Monte Carlo (--nj-network)
    nj_proxy_network.py                     the NJ network model itself
    plot_mc3_failure_map.py                 map of any storm's results
    plot_mc_failure_map.py                  map helpers
    Monte_Carlo/three_snapshot/tanmay_v1_njnet/   these results and scripts
```

**Requirements:** Python 3.11+ with pandapower 3.4, numpy, pandas, rasterio, folium and branca. numba is optional but speeds up the power flow a lot. Run commands from `Injection_Model/HAZUS_Modeling/`.

**One storm:**
```
python monte_carlo_cascade_3snap.py ../Floodmaps/Tanmay/Tanmay_Nodes/tanmay_3times_long_v1.csv --storms gc_2080 --n-runs 1000 --nj-network
```
Add `--out-dir DIR` to choose where results go. Leaving out `--nj-network` gives the fixed-generator version (`tanmay_v1`). Any table with the columns `storm, node_id, t_rel_h, depth_m` and our 225 node ids works as input. A new delivery in your format can be converted with `convert_tanmay_3times.py`.

**Full batch:** `python Monte_Carlo/three_snapshot/tanmay_v1_njnet/run_batch.py [n_workers] [n_runs]`, then `summarize_batch.py` in the same folder. This batch took 31 minutes on 6 workers.

### Maps

`plot_mc3_failure_map.py` makes an interactive map for **any storm** from the result CSVs. It does not re-run the model. For this batch, point it at this folder and tag:
```
python plot_mc3_failure_map.py <storm> --results-dir Monte_Carlo/three_snapshot/tanmay_v1_njnet --tag <storm>_line0pct_3snap_njnet
```
- The output is one HTML file with a switch between −12 h, −6 h and peak. It is written to the results folder as `mc3_failure_map_<storm>_line0pct_3snap_njnet.html`, unless `--out FILE` is given.
- **Colouring:** buses, lines, transformers and OSI nodes are coloured by the % of runs in which they are out, on one colour scale for all three snapshots. OSI nodes are diamonds, grey if they never failed.
- **Tooltips:** each element shows its flood depth at that snapshot. OSI nodes also show whether they failed from their own flooding or from a tied bus, and GOETHALS shows its rescue count.
- **Summary box:** convergence, mean OSI failed and rescues for each snapshot.
