# NYC Infrastructure Cascade Analysis

Predicting flood-induced cascading failures across NYC critical infrastructure using a heterogeneous graph pipeline and graph neural networks.

**Lab:** Climate, Energy, and Risk Analytics Lab, NYU Tandon School of Engineering
**Advisors:** Prof. Yuki Miura (primary), Prof. Yuzhang Lin (power systems)
**Researcher:** Tanmay Jain, NYU Courant Institute

---

## AGU26 poster NH21E-2754

**From Storm Footprints to Systemic Failure: CascadeGNN for Modeling Flood-Driven Infrastructure Cascades in New York City**

Tanmay Jain, Jesse Litvin, Gwyneth Nolde, Yuzhang Lin, Yuki Miura
AGU Annual Meeting 2026, abstract NH21E-2754

This branch holds the code and the score files behind the poster: a Monte Carlo simulator of flood-driven cascading failures across 6,231 New York City infrastructure sites (power, telecom, water, fuel, subway, hospitals), and CascadeGNN, a graph neural network trained on the simulator's output that maps a storm's flood map to each site's probability of failure. The sections after this one describe the project as of Week 6 and predate the poster.

### What each folder holds

| Folder | Contents |
|---|---|
| `src/` | The pipeline: data download, graph construction, flood overlay, the cascade simulator (`src/simulation/`), the models (`src/gnn/`) |
| `scripts/` | One script per experiment, named by week. Each table script states its predictions, written before the runs, in its header |
| `hpc/` | Slurm job files used for the training and scoring campaigns |
| `config/` | Simulator and model settings |
| `data/graph_v1_frozen/` | The infrastructure graph every experiment uses |
| `data/flood/` | Flood depth and arrival time at each site, per storm |
| `data/hpc_results_aug2026/` | Score files (one JSON per trained model), training histories and job logs |
| `analysis/` | Result tables built from the score files; `analysis/audit_week34/` is the simulator audit |
| `reports/` | Notes and slide decks |
| `tests/` | Unit tests for the within-system cascade rules |

### Reproduce

No training or GPU is needed. The command reads tracked JSON files and rewrites a results file that should come out byte-identical to the tracked one (`git status` stays clean).

| Poster number | Command | Where it appears |
|---|---|---|
| One-rule sensitivity range, -71% to +69% (5 storms, 200 paired runs) | `python scripts/week34_assemble_results_v1.py --dir analysis/audit_week34` | `analysis/audit_week34/RESULTS_week34_audit_v1.md`, section 4: -71.1 % with SCADA links off, +69.3 % when external sites may flood |

The other poster numbers are stored in the tracked score files; no script in this branch prints them. All are at 96 h for model `a1a_lognormal_l1` on the 13 test storms, as the mean of the two starts (`_s1`, `_s2`), for the static cell (`static_plain`) and the timed cell (`arrival_timing`).

| Poster number | File under `data/hpc_results_aug2026/` | Field, per storm under `test_per_scenario` |
|---|---|---|
| CascadeGNN mean absolute error, mean and worst storm | `gnn_fragility_numbers_v1/e2e_a1a_lognormal_l1_<cell>_s<1,2>.json` | `model.mae_all_per_t`, last entry, times 100 |
| Flood damage alone | same files | `b0_fragility.mae_all_per_t`, last entry, times 100 |
| Simulator split-half | same files | `floor_split_half.mae_all_per_t`, last entry, times 100 |
| Nearest-storm lookup, mean, worst storm, and storms where it is closer | `gnn_direct_numbers_v1/direct_<cell>_n50_s1.json` | `b1_lookup.mae_all_per_t`, last entry, times 100 |
| Time per forward pass | the four `e2e_a1a_lognormal_l1_*` files | `speed_ms_per_pass` (top level) |
| Storm `syn_ts_258_9_3p0022`: flooded sites and expected failures by 96 h | `gnn_fragility_numbers_v1/e2e_a1a_lognormal_l1_static_plain_s1.json` | `n_wet`; `model.true_count_per_t`, last entry |

### Data sources and credit

Telecom sites derive from OpenCelliD (CC BY-SA 4.0); gas stations from OpenStreetMap contributors (ODbL). Flood maps come from the lab's GISSR model and from GeoClaw; the flood models themselves are not part of this repository.

---

## Overview

This project models cascading failures across six interdependent urban infrastructure systems — power, water, telecom, subway, hospitals, and fuel — under three NYC DEP flood scenarios. The pipeline combines physics-based simulation with graph neural networks following the I³ framework.

### Research question

Given a flood scenario over NYC, which infrastructure nodes fail directly, and which fail through cascading dependencies propagated through the interconnected network?

### Week 6 key findings

Under the Extreme 2080 scenario (500-year storm with 2080 sea level rise):
- 298 nodes fail directly from flooding
- 797 total nodes fail after 96 hours of cascade propagation
- Amplification ratio of 2.67x, consistent with published cascade literature (Brunner et al. ~2.16x reference)
- Four Manhattan hospitals — Bellevue, NYU Langone, Mount Sinai Beth Israel, Mount Sinai NYEE — fail through cascade in 98.9% of Monte Carlo runs despite not being directly flooded. These are the same hospitals that evacuated during Hurricane Sandy in 2012.

---

## Pipeline architecture

Five stages:

1. **Data acquisition** — download infrastructure data from HIFLD, MTA, OpenStreetMap, NYSERDA, OpenCelliD, and NYC DEP
2. **Graph construction** — build heterogeneous directed graph (6,231 nodes, 13,709 edges, 9 edge types)
3. **Flood overlay** — apply DEP flood scenarios via spatial join
4. **Monte Carlo simulation** — HAZUS-based fragility sampling plus cascade propagation (1000 runs per scenario)
5. **GNN prediction** — GraphTransformer + RGCN following I³ framework (in progress)

---

## Repository structure

```
.
├── src/
│   ├── data_acquisition/    # Download scripts (one per infrastructure type)
│   ├── graph/               # Graph construction, PyTorch Geometric conversion
│   ├── flood/               # DEP flood overlay pipeline
│   ├── simulation/          # Fragility curves, Monte Carlo, cascade simulation
│   └── visualization/       # Static (matplotlib) and interactive (folium) maps
├── data/
│   ├── power/               # Substations, transmission lines
│   ├── fuel/                # Gas stations, petroleum terminals
│   ├── healthcare/          # Hospitals
│   ├── transit/             # Subway stations
│   ├── water/               # Water infrastructure
│   ├── telecom/             # Cell towers (clustered)
│   ├── graph/               # Constructed heterogeneous graphs
│   ├── flood/               # Flood-tagged graphs
│   └── simulation/          # Aggregated cascade results (raw runs gitignored)
└── outputs/                 # Generated figures (gitignored)
```

Large raw data files and per-run simulation outputs are gitignored. They are regeneratable by running the download and simulation scripts.

---

## Setup

### Environment

```bash
conda create -n infra-cascade python=3.11
conda activate infra-cascade
pip install -r requirements.txt
```

Key packages: `networkx`, `geopandas`, `shapely`, `torch`, `torch-geometric`, `folium`, `matplotlib`, `pandas`.

### Run the pipeline

All scripts run from the project root.

```bash
# Stage 1: download raw data
python3 src/data_acquisition/download_power.py
python3 src/data_acquisition/download_hospitals.py
python3 src/data_acquisition/download_subway.py
python3 src/data_acquisition/download_water.py
python3 src/data_acquisition/download_fuel.py
python3 src/data_acquisition/download_telecom.py
python3 src/data_acquisition/fetch_dep_flood_maps.py

# Stage 2: build the heterogeneous graph
python3 src/graph/build_graph_nyc.py
python3 src/graph/convert_to_pyg_nyc.py

# Stage 3: apply DEP flood overlay
python3 src/flood/flood_overlay_v3.py nyc

# Stage 4: run cascade Monte Carlo across all three DEP scenarios
python3 src/simulation/multi_scenario_runner.py

# Stage 5: generate visualizations
python3 src/visualization/visualize_cascade_static_city.py
python3 src/visualization/visualize_cascade_interactive_city.py
```

---

## Current state (Week 6)

**Complete:**
- Citywide heterogeneous graph (6,231 nodes, 9 edge types, 13,709 directed edges)
- Three DEP flood scenarios applied via spatial join with geometric validation
- HAZUS-based Monte Carlo fragility sampling (1000 runs per scenario, 3000 total)
- Inter-infrastructure cascade propagation through dependency edges with buffer hours
- Static and interactive citywide visualizations

**In progress:**
- Intra-infrastructure power grid cascade via pandapower (awaiting electrical parameters)
- GraphTransformer + RGCN implementation for Stage 5 prediction
- Multi-hazard overlay combining DEP scenarios with Sandy GISSR storm surge

**Known limitations:**
- DEP flood maps exclude storm surge by design — surge-vulnerable infrastructure (FDR corridor, Staten Island coast) is under-represented
- Current cascade is rule-based with buffer hours rather than physics-based — pandapower integration pending
- Redundancy currently modeled as OR-gate rather than AND-gate for backup systems

---

## Data sources

| Infrastructure | Source | NYC count |
|---|---|---|
| Power substations | HIFLD (Rutgers mirror) | 208 |
| Transmission lines | HIFLD (Rutgers mirror) | 186 |
| Hospitals | NYC Facilities Database | 74 |
| Subway stations | MTA GTFS feed | 496 |
| Water infrastructure | NYC FacDB + DEP plants | 178 |
| Gas stations | OpenStreetMap + NYS ArcGIS | 1,181 |
| Petroleum terminals | NYSERDA Terminal Resiliency Assessment | 6 |
| Cell towers | OpenCelliD (clustered to 500m grid) | 4,150 |
| Flood scenarios | NYC DEP Stormwater Flood Maps | 3 scenarios |

---

## Contact

Tanmay Jain — Graduate Research Assistant, NYU Courant / CUSP
Primary advisor: Prof. Yuki Miura
