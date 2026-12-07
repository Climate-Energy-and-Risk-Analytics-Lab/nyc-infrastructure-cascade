#!/bin/bash
#SBATCH --job-name=gnn-jesse3-audit
#SBATCH --account=torch_pr_1108_tandon_advanced
#SBATCH --array=0-7
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32GB
#SBATCH --gres=gpu:l40s:1
#SBATCH --partition=l40s_public
#SBATCH --time=00:30:00
#SBATCH --output=logs/gnn-jesse3-audit-%A_%a.out
#
# Week 36: scores the surrogate against the targets made with Jesse's power layer (13 test storms, 7 validation storms),
# with scripts/week36_jesse3_surrogate_audit_v1.py (the Week 33 audit unchanged, plus the error at the 121 joined power nodes).
#   tasks 0-3  retrained   $SCRATCH/results/gnn_jesse3_v1/e2e_a1a_lognormal_l1_<cell>_s<seed>      every gate must pass
#   tasks 4-7  as it is    $SCRATCH/results/gnn_fragility_v1/e2e_a1a_lognormal_l1_<cell>_s<seed>   the poster checkpoints, not
#              retrained; trained on the previous labels, so their saved validation loss cannot match: G2 must be the
#              only gate that fails
#   task i -> j = i % 4, cell = j % 2 (0 static_plain, 1 arrival_timing), torch seed = 1 + j / 2
# Output: $SCRATCH/results/gnn_jesse3_numbers_v1/{retrained,asis}_e2e_a1a_lognormal_l1_<cell>_s<seed>.json
# The poster checkpoints' scores against the previous labels are tracked: data/hpc_results_aug2026/gnn_fragility_numbers_v1.
# Acceptance: 8 COMPLETED, each log ends with "SURROGATE AUDIT OK (all)" (tasks 0-3) or "SURROGATE AUDIT OK (cross)" (4-7).

source $SCRATCH/miniforge3/bin/activate flood
cd $SCRATCH/interdependency-cascade
mkdir -p logs
export PYTHONUNBUFFERED=1
unset GNN_STORM_CONTEXT GNN_TIMING_FEATURES GNN_TIMING_CSV GNN_TARGET SCENARIO_SET CASCADE_RESULTS_DIR SYN_RESULTS_DIR GNN_CKPT_DIR HETERODATA

[[ -n "${SLURM_ARRAY_TASK_ID:-}" ]] || { echo "[gate] FAIL: run as an array task"; exit 1; }
I=$SLURM_ARRAY_TASK_ID
(( I >= 0 && I < 8 )) || { echo "[gate] FAIL: task id $I out of range"; exit 1; }
CELLS=(static_plain arrival_timing)
MODES=(static arrival)
TIMING_FLAGS=(0 1)
ARM=a1a_lognormal_l1
J=$(( I % 4 )); CELL_I=$(( J % 2 )); TSEED=$(( 1 + J / 2 ))
CELL=${CELLS[$CELL_I]}; MODE=${MODES[$CELL_I]}; TIMING=${TIMING_FLAGS[$CELL_I]}
NAME=e2e_${ARM}_${CELL}_s${TSEED}
if (( I < 4 )); then
  KIND=retrained; EXPECT=all;   CKPT=$SCRATCH/results/gnn_jesse3_v1/$NAME/best.pt
else
  KIND=asis;      EXPECT=cross; CKPT=$SCRATCH/results/gnn_fragility_v1/$NAME/best.pt
fi
TG_ROOT=$SCRATCH/results/gnn_direct_targets_jesse3_v1
CACHE=$TG_ROOT/$MODE
ATTEST=$TG_ROOT/targets_${MODE}.json
OUT=$SCRATCH/results/gnn_jesse3_numbers_v1/${KIND}_${NAME}.json
mkdir -p "$(dirname "$OUT")"

export GNN_TARGET=marginal
export SCENARIO_SET=w29_all
export HETERODATA=data/graph/nyc_infra_heterodata_v1_frozen_failover_edges.pt
export GNN_TIMING_CSV=data/flood/timing/node_timing_jesse22_plus_gissr48_v1.csv
[[ "$TIMING" == "1" ]] && export GNN_TIMING_FEATURES=1
echo "task=$I kind=$KIND expect=$EXPECT name=$NAME cell=$CELL ckpt=$CKPT cache=$CACHE out=$OUT commit=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD)"

# ---- gates --------------------------------------------------------------------------------------------
[[ "$(git rev-parse --abbrev-ref HEAD)" == "feat/week36-jesse-3snap" ]] || { echo "[gate] FAIL: not on feat/week36-jesse-3snap"; exit 1; }
[[ "$(git status --porcelain --untracked-files=no | wc -l)" == "0" ]] || { echo "[gate] FAIL: tracked files have uncommitted changes"; exit 1; }
[[ "$(git rev-parse HEAD:src/gnn)" == "c559dc69676d288e73ca7a3329b66dd5b8eb43ea" ]] || { echo "[gate] FAIL: src/gnn is not the tree the poster surrogate was trained with"; exit 1; }
[[ -f "$CKPT" ]] || { echo "[gate] FAIL: no checkpoint $CKPT"; exit 1; }
[[ -f "$(dirname "$CKPT")/history.json" ]] || { echo "[gate] FAIL: training of $NAME not finished (no history.json)"; exit 1; }
[[ $(ls "$CACHE"/*.pt 2>/dev/null | wc -l) -ge 70 ]] || { echo "[gate] FAIL: target cache $CACHE incomplete"; exit 1; }
python - <<PYEOF || exit 1
import json, sys
from pathlib import Path
at = Path("$ATTEST")
if not at.exists():
    print(f"[gate] FAIL: no targets result {at}"); sys.exit(1)
t = json.load(open(at))
ok = t.get("pass") is True and t.get("label_mode") == "$MODE" and t.get("storms_passed") == 70 and t.get("runs_required") == 1000 and not t.get("partial")
print(f"[gate] targets result {at}: pass={t.get('pass')} mode={t.get('label_mode')} storms passed={t.get('storms_passed')} -> {'OK' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
PYEOF
python -c "import torch; assert torch.cuda.is_available(); print('[gate] CUDA OK:', torch.cuda.get_device_name(0))" || exit 1

# ---- audit --------------------------------------------------------------------------------------------
python scripts/week36_jesse3_surrogate_audit_v1.py --expect "$EXPECT" --ckpt "$CKPT" --cache "$CACHE" --arm "$ARM" --out "$OUT" --device cuda
