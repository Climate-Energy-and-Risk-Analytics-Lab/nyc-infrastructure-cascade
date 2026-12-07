#!/bin/bash
#SBATCH --job-name=jesse3-table
#SBATCH --account=torch_pr_1108_tandon_advanced
#SBATCH --partition=cpu_short
#SBATCH --array=0-1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32GB
#SBATCH --time=01:30:00
#SBATCH --requeue
#SBATCH --output=logs/jesse3-table-%A_%a.out
#
# Week 36: the 1,000-run comparison, previous power layer against Jesse's, on the campaign's raw records, 71 storms.
#   task 0  static   previous: legacy_v1_n1000 (23 old storms) + gissr48_v1/static (48)        new: jesse3_v1/static
#   task 1  arrival  previous: dynamic_v1/arrival_h360 (23)   + gissr48_v1/arrival_h360 (48)   new: jesse3_v1/arrival_h360
# Output: $SCRATCH/results/jesse3_v1_tables/week36_jesse3_campaign_<mode>_v1.json, _by_storm_v1.csv, _runs_v1.json
# (scripts/week36_jesse3_campaign_table_v1.py; a storm already done is not recomputed when the task is requeued).
# Acceptance: 2 COMPLETED, each log ends with "CAMPAIGN TABLE OK (<mode>, 71 storms, 1000 runs)".

set -euo pipefail
export PYTHONUNBUFFERED=1
mkdir -p logs
source "$SCRATCH/miniforge3/bin/activate" flood
cd "$SCRATCH/interdependency-cascade"

[[ -n "${SLURM_ARRAY_TASK_ID:-}" ]] || { echo "GATE FAIL: run as an array task (sbatch --array=0-1)"; exit 2; }
I=$SLURM_ARRAY_TASK_ID
R="$SCRATCH/results"
case "$I" in
  0) MODE=static;  LEG="$R/legacy_v1_n1000,$R/gissr48_v1/static";              NEW="$R/jesse3_v1/static" ;;
  1) MODE=arrival; LEG="$R/dynamic_v1/arrival_h360,$R/gissr48_v1/arrival_h360"; NEW="$R/jesse3_v1/arrival_h360" ;;
  *) echo "GATE FAIL: task id $I out of range"; exit 2 ;;
esac
echo "task=$I mode=$MODE previous=$LEG new=$NEW commit=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD)"
[[ "$(git rev-parse --abbrev-ref HEAD)" == "feat/week36-jesse-3snap" ]] || { echo "GATE FAIL: not on feat/week36-jesse-3snap"; exit 2; }
[[ "$(git status --porcelain --untracked-files=no | wc -l)" == "0" ]] || { echo "GATE FAIL: tracked files have uncommitted changes"; exit 2; }
N_REC=$(ls "$NEW"/cascade_results_nyc_*.json 2>/dev/null | wc -l || true); N_META=$(ls "$NEW"/meta_*.json 2>/dev/null | wc -l || true)
[[ "$N_REC" == "71" && "$N_META" == "71" ]] || { echo "GATE FAIL: $NEW has $N_REC record files and $N_META meta files, expected 71 and 71 (campaign not finished)"; exit 2; }

python scripts/week36_jesse3_campaign_table_v1.py --mode "$MODE" --legacy-dirs "$LEG" --jesse3-dir "$NEW" --out-dir "$R/jesse3_v1_tables"
