#!/bin/bash
# Week 36: submits everything that follows the label campaign, as one chain on Torch.
#   campaign table (2 tasks, CPU)                                                           after the label campaign
#   targets (2 tasks, CPU) -> training smoke (2 tasks, 5 epochs) -> training (4 tasks) -> audit (8 tasks)   (GPU from the smoke on)
# Each step starts only if every task of the step before it ended with exit code 0; otherwise Slurm cancels the rest.
# Run from the login node:   bash hpc/week36_submit_surrogate_chain.sh            (--replace cancels an earlier one still queued)
set -euo pipefail
REPLACE=0; [[ "${1:-}" == "--replace" ]] && REPLACE=1
cd "$SCRATCH/interdependency-cascade"
R="$SCRATCH/results"
BR=$(git rev-parse --abbrev-ref HEAD)
[[ "$BR" == "feat/week36-jesse-3snap" ]] || { echo "STOP: on branch $BR, expected feat/week36-jesse-3snap"; exit 2; }
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "STOP: tracked files have uncommitted changes:"; git status --short --untracked-files=no | head -20; exit 2
fi
for f in hpc/week36_campaign_table_v1.sbatch hpc/week36_targets_jesse3_v1.sbatch hpc/campaign_gnn_jesse3_v1.sbatch hpc/audit_gnn_jesse3_v1.sbatch \
         scripts/week36_jesse3_campaign_table_v1.py scripts/week36_jesse3_targets_v1.py scripts/week36_jesse3_surrogate_audit_v1.py; do
  [[ -f "$f" ]] || { echo "STOP: missing $f (pull the branch first)"; exit 2; }
done
[[ -f logs/week36_jesse3_chain_jobs.txt ]] || { echo "STOP: no logs/week36_jesse3_chain_jobs.txt (the label campaign was not submitted from here)"; exit 2; }
read -r G S P < logs/week36_jesse3_chain_jobs.txt
# The label campaign may still be running from this working tree. Its tasks read these paths when they start; they must be
# exactly as at the commit the campaign was submitted from, or its records would come from two versions of the code.
CAMP_COMMIT=8c84a54
CAMP_PATHS="src config data scripts/week36_jesse3_label_run_v1.py scripts/week36_jesse3_gate_v1.py scripts/gissr48_label_run_v1.py scripts/dynamic_forcing_reduction_check.py scripts/dynamic_forcing_reduction_run.py scripts/week34_audit_common_v1.py hpc/campaign_jesse3_v1.sbatch hpc/scenarios_jesse3_71.txt"
git cat-file -e "$CAMP_COMMIT^{commit}" 2>/dev/null || { echo "STOP: commit $CAMP_COMMIT (the label campaign's) is not in this repository"; exit 2; }
N_CH=$(git diff --name-only "$CAMP_COMMIT" HEAD -- $CAMP_PATHS | wc -l)
(( N_CH == 0 )) || { echo "STOP: $N_CH files the label campaign reads differ from $CAMP_COMMIT:"; git diff --name-only "$CAMP_COMMIT" HEAD -- $CAMP_PATHS | head; exit 2; }
echo "files the label campaign reads (src, config, data, its scripts and job file): unchanged since $CAMP_COMMIT, the commit it was submitted from"

# ---- things that exist only on Torch; all must be there before anything is queued ------------------------------
BAD=0
chk() { if (( $1 >= $2 )); then echo "  ok   $3: $1"; else echo "  MISSING $3: $1, expected $2"; BAD=$((BAD + 1)); fi; }
echo "prerequisites:"
chk "$(ls "$R"/gnn_direct_targets_v1/static/*.pt 2>/dev/null | wc -l)" 70 "previous targets, static (gnn_direct_targets_v1/static)"
chk "$(ls "$R"/gnn_direct_targets_v1/arrival/*.pt 2>/dev/null | wc -l)" 70 "previous targets, arrival (gnn_direct_targets_v1/arrival)"
chk "$(ls "$R"/legacy_v1_n1000/cascade_results_nyc_*.json 2>/dev/null | wc -l)" 23 "previous labels, static, old storms (legacy_v1_n1000)"
chk "$(ls "$R"/gissr48_v1/static/cascade_results_nyc_*.json 2>/dev/null | wc -l)" 48 "previous labels, static, new storms (gissr48_v1/static)"
chk "$(ls "$R"/dynamic_v1/arrival_h360/cascade_results_nyc_*.json 2>/dev/null | wc -l)" 23 "previous labels, arrival, old storms (dynamic_v1/arrival_h360)"
chk "$(ls "$R"/gissr48_v1/arrival_h360/cascade_results_nyc_*.json 2>/dev/null | wc -l)" 48 "previous labels, arrival, new storms (gissr48_v1/arrival_h360)"
N_CK=0
for c in static_plain arrival_timing; do for s in 1 2; do
  D="$R/gnn_fragility_v1/e2e_a1a_lognormal_l1_${c}_s${s}"; [[ -f "$D/best.pt" && -f "$D/history.json" ]] && N_CK=$((N_CK + 1))
done; done
chk "$N_CK" 4 "poster checkpoints (gnn_fragility_v1/e2e_a1a_lognormal_l1_*)"
(( BAD == 0 )) || { echo "STOP: $BAD prerequisites are missing; nothing submitted"; exit 2; }

# ---- the label campaign: still running (then everything waits for it) or finished (then it is checked) ----------
DEP=()
if [[ -n "$(squeue -h -j "$P" 2>/dev/null)" ]]; then
  DEP=(--dependency=afterok:"$P" --kill-on-invalid-dep=yes)
  echo "label campaign job $P is still in the queue: the chain will start when all its tasks have ended with exit code 0"
else
  NS=$(ls "$R"/jesse3_v1/static/cascade_results_nyc_*.json 2>/dev/null | wc -l || true); NA=$(ls "$R"/jesse3_v1/arrival_h360/cascade_results_nyc_*.json 2>/dev/null | wc -l || true)
  NOK=$(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'runs=1000' || true)
  [[ "$NS" == "71" && "$NA" == "71" && "$NOK" == "142" ]] || { echo "STOP: label campaign job $P is not in the queue and is not complete (result files static $NS, arrival $NA, of 71 each; tasks ok $NOK of 142)"; exit 2; }
  echo "label campaign job $P has finished: 142 of 142 tasks ok, 71 result files in each folder"
fi

# ---- an earlier chain of this kind still in the queue would write the same files --------------------------------
if [[ -f logs/week36_surrogate_chain_jobs.txt ]]; then
  LIVE=""
  for j in $(cat logs/week36_surrogate_chain_jobs.txt); do [[ -n "$(squeue -h -j "$j" 2>/dev/null)" ]] && LIVE="$LIVE $j"; done
  if [[ -n "$LIVE" ]]; then
    if (( REPLACE )); then echo "cancelling the earlier chain's jobs still in the queue:$LIVE"; scancel $LIVE; sleep 5
    else echo "STOP: an earlier chain is still in the queue (jobs$LIVE). Rerun with --replace to cancel it and submit again."; exit 2; fi
  fi
fi

mkdir -p logs
for f in hpc/week36_campaign_table_v1.sbatch hpc/week36_targets_jesse3_v1.sbatch hpc/campaign_gnn_jesse3_v1.sbatch hpc/audit_gnn_jesse3_v1.sbatch; do sbatch --test-only "$f"; done
TB=$(sbatch --parsable ${DEP[@]+"${DEP[@]}"} hpc/week36_campaign_table_v1.sbatch); TB=${TB%%;*}
TG=$(sbatch --parsable ${DEP[@]+"${DEP[@]}"} hpc/week36_targets_jesse3_v1.sbatch); TG=${TG%%;*}
SM=$(SMOKE=1 sbatch --parsable --dependency=afterok:"$TG" --kill-on-invalid-dep=yes --array=0-1 hpc/campaign_gnn_jesse3_v1.sbatch); SM=${SM%%;*}
TR=$(SMOKE=0 sbatch --parsable --dependency=afterok:"$SM" --kill-on-invalid-dep=yes --array=0-3 hpc/campaign_gnn_jesse3_v1.sbatch); TR=${TR%%;*}
AU=$(sbatch --parsable --dependency=afterok:"$TR" --kill-on-invalid-dep=yes --array=0-7 hpc/audit_gnn_jesse3_v1.sbatch); AU=${AU%%;*}
echo "$TB $TG $SM $TR $AU" > logs/week36_surrogate_chain_jobs.txt
echo "SUBMITTED on commit $(git rev-parse --short HEAD): campaign table $TB | targets $TG -> training smoke $SM -> training $TR -> audit $AU"
echo "(ids saved in logs/week36_surrogate_chain_jobs.txt)   Check later with:  bash hpc/week36_status_v1.sh"
