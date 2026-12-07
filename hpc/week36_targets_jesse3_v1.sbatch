#!/bin/bash
#SBATCH --job-name=jesse3-targets
#SBATCH --account=torch_pr_1108_tandon_advanced
#SBATCH --partition=cpu_short
#SBATCH --array=0-1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=32GB
#SBATCH --time=01:30:00
#SBATCH --requeue
#SBATCH --output=logs/jesse3-targets-%A_%a.out
#
# Week 36: the surrogate's targets from the label campaign with Jesse's power layer, with the checks that tie them to his
# library and to the previous labels (scripts/week36_jesse3_targets_v1.py: recount, pairing, his state present, shares valid).
#   task 0  static   $SCRATCH/results/jesse3_v1/static        -> $SCRATCH/results/gnn_direct_targets_jesse3_v1/static
#   task 1  arrival  $SCRATCH/results/jesse3_v1/arrival_h360  -> $SCRATCH/results/gnn_direct_targets_jesse3_v1/arrival
# Each task also writes the comparison with the previous targets at 1,000 runs (70 storms) to
#   $SCRATCH/results/gnn_direct_targets_jesse3_v1/targets_<mode>.json
# Acceptance: 2 COMPLETED, each log ends with "TARGETS PASSED (70 storms, label mode <mode>)".
# Run after the label campaign (hpc/campaign_jesse3_v1.sbatch) has all 142 tasks done; hpc/week36_submit_surrogate_chain.sh
# submits it with that dependency. About 25 minutes per task.

set -euo pipefail
export PYTHONUNBUFFERED=1
mkdir -p logs
source "$SCRATCH/miniforge3/bin/activate" flood
cd "$SCRATCH/interdependency-cascade"
unset GNN_STORM_CONTEXT GNN_TIMING_FEATURES GNN_TIMING_CSV GNN_TARGET SCENARIO_SET CASCADE_RESULTS_DIR SYN_RESULTS_DIR GNN_CKPT_DIR HETERODATA

[[ -n "${SLURM_ARRAY_TASK_ID:-}" ]] || { echo "GATE FAIL: run as an array task (sbatch --array=0-1)"; exit 2; }
I=$SLURM_ARRAY_TASK_ID
case "$I" in
  0) MODE=static;  LABELS="$SCRATCH/results/jesse3_v1/static" ;;
  1) MODE=arrival; LABELS="$SCRATCH/results/jesse3_v1/arrival_h360" ;;
  *) echo "GATE FAIL: task id $I out of range"; exit 2 ;;
esac
ROOT="$SCRATCH/results/gnn_direct_targets_jesse3_v1"
LEGACY="$SCRATCH/results/gnn_direct_targets_v1/$MODE"
echo "task=$I mode=$MODE labels=$LABELS cache=$ROOT/$MODE legacy=$LEGACY commit=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD)"

[[ "$(git rev-parse --abbrev-ref HEAD)" == "feat/week36-jesse-3snap" ]] || { echo "GATE FAIL: not on feat/week36-jesse-3snap"; exit 2; }
[[ "$(git status --porcelain --untracked-files=no | wc -l)" == "0" ]] || { echo "GATE FAIL: tracked files have uncommitted changes"; exit 2; }
N_REC=$(ls "$LABELS"/cascade_results_nyc_*.json 2>/dev/null | wc -l || true); N_META=$(ls "$LABELS"/meta_*.json 2>/dev/null | wc -l || true)
[[ "$N_REC" == "71" && "$N_META" == "71" ]] || { echo "GATE FAIL: $LABELS has $N_REC record files and $N_META meta files, expected 71 and 71 (campaign not finished)"; exit 2; }
N_LEG=$(ls "$LEGACY"/*.pt 2>/dev/null | wc -l || true)
(( N_LEG >= 70 )) || { echo "GATE FAIL: $LEGACY has $N_LEG target files, expected 70 (the previous labels' targets, written in Week 31)"; exit 2; }
python - <<PYEOF || exit 2
import json, glob, sys
bad = []
want_floor = 6.0 if "$MODE" == "static" else None        # the wrapper records the 6 h floor in static mode and no floor in arrival mode
for fp in sorted(glob.glob("$LABELS/meta_*.json")):
    m = json.load(open(fp)); fl = m.get("floor_h")
    floor_ok = (fl is None) if want_floor is None else (fl is not None and float(fl) == want_floor)
    if not (m.get("n") == 1000 and m.get("power") == "jesse3" and m.get("batch") == "tanmay_v1" and m.get("mode") == "$MODE" and floor_ok):
        bad.append((fp.rsplit("/", 1)[-1], m.get("n"), m.get("power"), m.get("batch"), m.get("mode"), fl))
print(f"[gate] 71 meta files: {71 - len(bad)} say 1,000 runs, power jesse3, batch tanmay_v1, mode $MODE, floor {want_floor} -> {'OK' if not bad else 'FAIL ' + str(bad[:3])}")
sys.exit(1 if bad else 0)
PYEOF

python scripts/week36_jesse3_targets_v1.py --label-mode "$MODE" --labels-dir "$LABELS" --cache-dir "$ROOT/$MODE" \
    --legacy-cache "$LEGACY" --out "$ROOT/targets_${MODE}.json"
