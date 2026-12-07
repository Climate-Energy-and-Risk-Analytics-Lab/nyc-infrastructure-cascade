#!/bin/bash
#SBATCH --job-name=gnn-jesse3
#SBATCH --account=torch_pr_1108_tandon_advanced
#SBATCH --array=0-3
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32GB
#SBATCH --gres=gpu:l40s:1
#SBATCH --partition=l40s_public
#SBATCH --time=01:30:00
#SBATCH --requeue
#SBATCH --output=logs/gnn-jesse3-%A_%a.out
#
# Week 36: the poster surrogate (arm a1a_lognormal_l1 of hpc/campaign_gnn_fragility_v1.sbatch) retrained on the targets
# made with Jesse's power layer. Same code (src/gnn is byte-identical to feat/direct-model, checked below by tree id),
# same split (50 / 7 / 13 storms), same command line, same two seeds and initialisations; only the targets differ.
#   task i -> cell = i % 2 (0 static_plain, 1 arrival_timing), torch seed = 1 + i / 2 (seed 1 perturb_up, seed 2 perturb_down)
#   targets     $SCRATCH/results/gnn_direct_targets_jesse3_v1/<mode>   (hpc/week36_targets_jesse3_v1.sbatch; must have passed)
#   checkpoints $SCRATCH/results/gnn_jesse3_v1/e2e_a1a_lognormal_l1_<cell>_s<seed>      (SMOKE=1: gnn_jesse3_v1_smoke, 5 epochs)
# The poster checkpoints in $SCRATCH/results/gnn_fragility_v1 are not touched.
# Acceptance: 4 COMPLETED, each log ends with "done: ... best epoch ..."; then hpc/audit_gnn_jesse3_v1.sbatch.

source $SCRATCH/miniforge3/bin/activate flood
cd $SCRATCH/interdependency-cascade
mkdir -p logs
export PYTHONUNBUFFERED=1
unset GNN_STORM_CONTEXT GNN_TIMING_FEATURES GNN_TIMING_CSV GNN_TARGET SCENARIO_SET CASCADE_RESULTS_DIR SYN_RESULTS_DIR GNN_CKPT_DIR HETERODATA

[[ -n "${SLURM_ARRAY_TASK_ID:-}" ]] || { echo "[gate] FAIL: run as an array task (sbatch --array=...)"; exit 1; }
case "${SMOKE:-0}" in 0|1) ;; *) echo "[gate] FAIL: SMOKE must be 0 or 1"; exit 1 ;; esac
I=$SLURM_ARRAY_TASK_ID
(( I >= 0 && I < 4 )) || { echo "[gate] FAIL: task id $I out of range"; exit 1; }
CELLS=(static_plain arrival_timing)
MODES=(static arrival)
TIMING_FLAGS=(0 1)
ARM=a1a_lognormal_l1
CELL_I=$(( I % 2 )); TSEED=$(( 1 + I / 2 ))
CELL=${CELLS[$CELL_I]}; MODE=${MODES[$CELL_I]}; TIMING=${TIMING_FLAGS[$CELL_I]}
INIT=perturb_up; [[ "$TSEED" == "2" ]] && INIT=perturb_down
EXTRA="--fragility lognormal --frag_init $INIT --lambda_seed 1.0  --frag_regime joint      --detach_phi 1"

export GNN_TARGET=marginal
export SCENARIO_SET=w29_all
export HETERODATA=data/graph/nyc_infra_heterodata_v1_frozen_failover_edges.pt
export GNN_TIMING_CSV=data/flood/timing/node_timing_jesse22_plus_gissr48_v1.csv   # read in every cell: arrival needs the arrival hour
[[ "$TIMING" == "1" ]] && export GNN_TIMING_FEATURES=1
TG_ROOT=$SCRATCH/results/gnn_direct_targets_jesse3_v1
CACHE=$TG_ROOT/$MODE
ATTEST=$TG_ROOT/targets_${MODE}.json
FP=analysis/gnn/week33_fragility_fingerprint_v1.json
FP32=analysis/gnn/week31_direct_fingerprint_${MODE}_v1.json
CK_ROOT=$SCRATCH/results/gnn_jesse3_v1; [[ "${SMOKE:-0}" == "1" ]] && CK_ROOT=$SCRATCH/results/gnn_jesse3_v1_smoke
NAME=e2e_${ARM}_${CELL}_s${TSEED}
export GNN_CKPT_DIR=$CK_ROOT/$NAME
mkdir -p "$GNN_CKPT_DIR"
echo "task=$I name=$NAME arm=$ARM cell=$CELL mode=$MODE torch_seed=$TSEED init=$INIT timing=${GNN_TIMING_FEATURES:-unset} extra=[$EXTRA] cache=$CACHE ckpt=$GNN_CKPT_DIR smoke=${SMOKE:-0} commit=$(git rev-parse --short HEAD) branch=$(git rev-parse --abbrev-ref HEAD)"

# ---- gates ----------------------------------------------------------------------------------------------------
[[ "$(git rev-parse --abbrev-ref HEAD)" == "feat/week36-jesse-3snap" ]] || { echo "[gate] FAIL: not on feat/week36-jesse-3snap"; exit 1; }
[[ "$(git status --porcelain --untracked-files=no | wc -l)" == "0" ]] || { echo "[gate] FAIL: tracked files have uncommitted changes"; exit 1; }
[[ "$(git rev-parse HEAD:src/gnn)" == "c559dc69676d288e73ca7a3329b66dd5b8eb43ea" ]] || { echo "[gate] FAIL: src/gnn is not the tree the poster surrogate was trained with (feat/direct-model)"; exit 1; }
[[ "$(git rev-parse HEAD:src/simulation/fragility.py)" == "a04277c50b81a1d8b00a484e69ded99c5f4b5b8f" ]] || { echo "[gate] FAIL: src/simulation/fragility.py differs from feat/direct-model"; exit 1; }
[[ "$GNN_CKPT_DIR" != *gnn_fragility_v1* ]] || { echo "[gate] FAIL: checkpoint folder points at the poster checkpoints"; exit 1; }
python - <<'PYEOF' || exit 1
import os, sys, torch
assert torch.cuda.is_available(), "CUDA not available on this node"
print(f"[gate] CUDA OK: {torch.cuda.get_device_name(0)}")
d = torch.load(os.environ["HETERODATA"], weights_only=False)
total = sum(d[nt].num_nodes for nt in d.node_types)
ok = total == 6231 and d["telecom"].num_nodes == 4150
print(f"[gate] heterodata {os.environ['HETERODATA']}: total={total} -> {'OK' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
PYEOF
python - <<PYEOF || exit 1
import json, sys
from pathlib import Path
ok = True
for fp, keys in ((Path("$FP"), ("F1", "F2", "F3", "F4", "F5", "F6")), (Path("$FP32"), ("F1", "F2", "F3", "F4", "F5"))):
    if not fp.exists():
        print(f"[gate] FAIL: no fingerprint result {fp}"); sys.exit(1)
    r = json.load(open(fp))
    checks = {k: r.get(k, {}).get("pass") for k in keys}
    ok_ = all(v is True for v in checks.values()); ok = ok and ok_
    print(f"[gate] build fingerprint {fp} (code identity; its targets check is about the previous labels): {checks} -> {'OK' if ok_ else 'FAIL'}")
at = Path("$ATTEST")
if not at.exists():
    print(f"[gate] FAIL: no targets result {at} (run hpc/week36_targets_jesse3_v1.sbatch first)"); sys.exit(1)
t = json.load(open(at))
ok_t = t.get("pass") is True and t.get("label_mode") == "$MODE" and t.get("storms_passed") == 70 and t.get("runs_required") == 1000 and not t.get("partial")
print(f"[gate] targets result {at}: pass={t.get('pass')} mode={t.get('label_mode')} storms passed={t.get('storms_passed')} runs={t.get('runs_required')} -> {'OK' if ok_t else 'FAIL'}")
from src.gnn import data
sp = data.load_direct_split()
storms = sp["train50"] + sp["val7"] + sp["test13"]
missing = [s for s in storms if not (Path("$CACHE") / f"{s}.pt").exists()]
print(f"[gate] targets in $CACHE: {len(storms) - len(missing)}/{len(storms)}; missing {missing[:5]} -> {'OK' if not missing else 'FAIL'}")
ok2 = data.TARGET == "marginal" and not data.STORM_CONTEXT and data.TIMING_FEATURES == ("$TIMING" == "1")
print(f"[gate] switches: target {data.TARGET}, storm context {'on' if data.STORM_CONTEXT else 'off'}, timing inputs {'on' if data.TIMING_FEATURES else 'off'} -> {'OK' if ok2 else 'FAIL'}")
from src.simulation.fragility import FRAGILITY_PARAMS
want = {"power": (0.6, 0.5), "telecom": (0.3, 0.6), "hospital": (0.6, 0.5), "subway": (0.1, 0.4), "water": (0.5, 0.5), "fuel": (0.5, 0.6)}
ok3 = {k: tuple(float(x) for x in v) for k, v in FRAGILITY_PARAMS.items()} == want
print(f"[gate] assumed fragility parameters unchanged: {'OK' if ok3 else 'FAIL'}")
sys.exit(0 if ok and ok_t and not missing and ok2 and ok3 else 1)
PYEOF
python -m src.gnn.train --help | grep -q -- "--fragility" || { echo "[gate] FAIL: train.py has no --fragility"; exit 1; }

if [[ "${SMOKE:-0}" == "1" ]]; then
  python -m src.gnn.train --mode train --target marginal --device cuda --seed 42 --torch_seed "$TSEED" --head hazard \
    --label_mode "$MODE" --train_storms 50 --marginal_cache "$CACHE" --max_epochs 5 --patience 3 --arm "$ARM" $EXTRA
else
  python -m src.gnn.train --mode train --target marginal --device cuda --seed 42 --torch_seed "$TSEED" --head hazard \
    --label_mode "$MODE" --train_storms 50 --marginal_cache "$CACHE" --max_epochs 600 --patience 50 --arm "$ARM" $EXTRA
fi
