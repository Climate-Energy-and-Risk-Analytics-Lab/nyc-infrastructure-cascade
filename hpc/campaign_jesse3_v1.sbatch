#!/bin/bash
#SBATCH --job-name=jesse3-v1
#SBATCH --account=torch_pr_1108_tandon_advanced
#SBATCH --partition=cpu_short
#SBATCH --array=0-142%16
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8GB
#SBATCH --time=01:30:00
#SBATCH --requeue
#SBATCH --output=logs/jesse3-v1-%A_%a.out
#
# Label campaign jesse3_v1 (Week 36): all 71 storms, N=1000 Monte Carlo, power layer from Jesse's three-snapshot
# power-flow batch of 23 Nov 2026 (data/external/jesse_power_3snap, batch tanmay_v1), in the two label modes:
#   static   flood seeds at t = 0, frozen grid [0, 6, 24, 48, 96]; his state at the peak lands at the t = 6 floor
#                                                                   -> $SCRATCH/results/jesse3_v1/static
#   arrival  flood seeds at hydrograph arrival, looks to peak + 360 h; each power node at its snapshot hour
#                                                                   -> $SCRATCH/results/jesse3_v1/arrival_h360
# Same engine, generators (fragility 42, buffer 43), graph, clock and offsets as legacy_v1_n1000, dynamic_v1/arrival_h360
# and gissr48_v1, so run i here pairs with run i of those folders. Depths, exactly as the legacy labels read them:
#   lines 1-20  (20 old synthetic storms)  the frozen campaign's own depth file, legacy_v1_n1000/temp_nodes_nyc_<storm>.geojson
#   lines 21-23 (GeoClaw 2026/2050/2080)   the tracked depth table; the frozen campaign kept no depth file for these three
#                                          (multi_scenario_runner.py deletes it when it finishes), and dynamic_v1 read the
#                                          table for them too. Table and frozen node file agree to 5e-16 m at every site.
#   lines 24-71 (48 new storms)            the tracked depth table
#
# Task i in 0..141 -> mode = i / 71 (0 static, 1 arrival), storm = line (i % 71) + 1 of hpc/scenarios_jesse3_71.txt
#                     (lines 1-23 = hpc/scenarios23.txt, lines 24-71 = hpc/scenarios_gissr48.txt).
# Task 142 = gates: scripts/week36_jesse3_gate_v1.py (loader against his counts, storm list, join, legacy arm unchanged,
#                     static_peak reduction, defaults untouched). Submit it alone first.
#
# Acceptance: 143 COMPLETED; task 142 ends with "WEEK 36 GATES: PASS"; 142 "LABEL RUN OK" lines, all with runs=1000;
#             71 cascade_results_nyc_*.json files in each of the two output folders.
# Cheap first:  sbatch --test-only hpc/campaign_jesse3_v1.sbatch
#               sbatch --array=142 hpc/campaign_jesse3_v1.sbatch                              (gates, about 2 min)
#               SMOKE=1 sbatch --array=0,2,22,30,70,71,73,93,141 hpc/campaign_jesse3_v1.sbatch (N=20)
# Production:   sbatch --array=0-141%16 hpc/campaign_jesse3_v1.sbatch
# The run with the New Jersey network (JESSE_BATCH=tanmay_v1_njnet) changes his failed-node set in 19 of 71,000 runs;
# it is not part of this campaign.

set -euo pipefail
export PYTHONUNBUFFERED=1
mkdir -p logs

source "$SCRATCH/miniforge3/bin/activate" flood
cd "$SCRATCH/interdependency-cascade"

N_ST=71
[[ -n "${SLURM_ARRAY_TASK_ID:-}" ]] || { echo "GATE FAIL: run as an array task (sbatch --array=...)"; exit 2; }
I=$SLURM_ARRAY_TASK_ID
SMOKE=${SMOKE:-0}
case "$SMOKE" in
  0) N_MC=1000; ROOT_OUT="$SCRATCH/results/jesse3_v1" ;;
  1) N_MC=20;   ROOT_OUT="$SCRATCH/results/jesse3_v1_smoke" ;;
  *) echo "GATE FAIL: SMOKE must be 0 or 1, got '$SMOKE'"; exit 2 ;;
esac
STAMP="commit=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD) uncommitted_files=$(git status --porcelain --untracked-files=no | wc -l)"

# ---- fail-fast gates ---------------------------------------------------------------------------
for f in data/graph_v1_frozen/nyc_infra_nodes_all_flood.geojson data/graph_v1_frozen/nyc_infra_graph_all_flood.graphml \
         config/dynamic_forcing_gissr48_v1.yaml hpc/scenarios_jesse3_71.txt scripts/week36_jesse3_label_run_v1.py scripts/week36_jesse3_gate_v1.py \
         data/external/jesse_power_3snap/tanmay_v1_runs.csv.gz data/external/jesse_power_3snap/storm_map_v1.csv \
         data/external/jesse_power_3snap/osi_node_ward_assignment_v2.csv data/flood/gissr48_node_depths_v1.csv data/flood/jesse22_node_depths_v1.csv \
         data/flood/timing/node_timing_jesse22_plus_gissr48_v1.csv data/flood/timing/node_timing_jesse22_plus_gissr48_v1_summary.csv; do
  [[ -f "$f" ]] || { echo "GATE FAIL: missing $f"; exit 2; }
done
[[ "$(grep -c . hpc/scenarios_jesse3_71.txt)" == "$N_ST" ]] || { echo "GATE FAIL: scenario list is not $N_ST lines"; exit 2; }
[[ "$(git status --porcelain --untracked-files=no | wc -l)" == "0" || "${ALLOW_DIRTY:-0}" == "1" ]] || { echo "GATE FAIL: tracked files have uncommitted changes (ALLOW_DIRTY=1 to run anyway)"; exit 2; }

if (( I == 2 * N_ST )); then
  echo "task=$I GATES $STAMP"
  python scripts/week36_jesse3_gate_v1.py --scratch "$SCRATCH/results/jesse3_v1_gate"
elif (( I >= 0 && I < 2 * N_ST )); then
  MODES=(static arrival)
  MODE=${MODES[$(( I / N_ST ))]}
  LINE=$(( I % N_ST + 1 ))
  SC=$(sed -n "${LINE}p" hpc/scenarios_jesse3_71.txt)
  [[ -n "$SC" ]] || { echo "GATE FAIL: empty scenario for task $I"; exit 2; }
  OUT="$ROOT_OUT/static"; [[ "$MODE" == "arrival" ]] && OUT="$ROOT_OUT/arrival_h360"
  DEPTH_ARGS=()
  if (( LINE <= 20 )); then          # old synthetic storm: the frozen campaign's own depths, so the records pair with legacy_v1_n1000
    [[ "$SC" == syn_ts_* ]] || { echo "GATE FAIL: line $LINE is $SC, expected one of the 20 old synthetic storms"; exit 2; }
    GJ="$SCRATCH/results/legacy_v1_n1000/temp_nodes_nyc_${SC}.geojson"
    [[ -f "$GJ" ]] || { echo "GATE FAIL: missing $GJ"; exit 2; }
    DEPTH_ARGS=(--depth-geojson "$GJ")
  elif (( LINE <= 23 )); then        # GeoClaw trio: no frozen depth file exists for them; the tracked table (see the header)
    [[ "$SC" == geoclaw_20* ]] || { echo "GATE FAIL: line $LINE is $SC, expected a GeoClaw storm"; exit 2; }
  fi
  echo "task=$I mode=$MODE scenario=$SC power=jesse3 batch=tanmay_v1 n_mc=$N_MC out=$OUT $STAMP"
  python scripts/week36_jesse3_label_run_v1.py --scenario "$SC" --mode "$MODE" --power jesse3 --batch tanmay_v1 --floor 6 \
      --n "$N_MC" --out "$OUT" ${DEPTH_ARGS[@]+"${DEPTH_ARGS[@]}"}
else
  echo "GATE FAIL: task id $I out of range"; exit 2
fi
