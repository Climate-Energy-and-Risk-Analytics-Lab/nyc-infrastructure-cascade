#!/bin/bash
# Week 36: submits the label campaign with Jesse's power layer as one chain on Torch.
#   gates (task 142)  ->  smoke (9 tasks, 20 runs each)  ->  production (142 tasks, 1,000 runs each)
# Each step starts only if every task of the step before it ended with exit code 0; otherwise Slurm cancels the rest.
# Run from the login node:   bash hpc/week36_submit_jesse3_chain.sh
#                            bash hpc/week36_submit_jesse3_chain.sh --replace    (first cancels an earlier chain's jobs
#                                                                                 that are still in the queue)
set -euo pipefail
REPLACE=0; [[ "${1:-}" == "--replace" ]] && REPLACE=1
cd "$SCRATCH/interdependency-cascade"
BR=$(git rev-parse --abbrev-ref HEAD)
[[ "$BR" == "feat/week36-jesse-3snap" ]] || { echo "STOP: on branch $BR, expected feat/week36-jesse-3snap"; exit 2; }
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "STOP: tracked files have uncommitted changes:"; git status --short --untracked-files=no | head -20; exit 2
fi
# an earlier chain still in the queue would write the same output files
if [[ -f logs/week36_jesse3_chain_jobs.txt ]]; then
  read -r OG OS OP < logs/week36_jesse3_chain_jobs.txt || true
  LIVE=""
  for j in ${OG:-} ${OS:-} ${OP:-}; do
    [[ -n "$(squeue -h -j "$j" 2>/dev/null)" ]] && LIVE="$LIVE $j"
  done
  if [[ -n "$LIVE" ]]; then
    if (( REPLACE )); then
      echo "cancelling the earlier chain's jobs still in the queue:$LIVE"; scancel $LIVE; sleep 5
    else
      echo "STOP: an earlier chain is still in the queue (jobs$LIVE). Rerun with --replace to cancel it and submit again."; exit 2
    fi
  fi
fi
for d in legacy_v1_n1000 gissr48_v1/static dynamic_v1/arrival_h360 gissr48_v1/arrival_h360; do
  [[ -d "$SCRATCH/results/$d" ]] || echo "NOTE: $SCRATCH/results/$d not found (legacy labels for the later comparison)"
done
# the 20 old synthetic storms (lines 1-20) read the frozen campaign's own depth file; every one must be there
MISSING=0
for SC in $(sed -n '1,20p' hpc/scenarios_jesse3_71.txt); do
  [[ -f "$SCRATCH/results/legacy_v1_n1000/temp_nodes_nyc_${SC}.geojson" ]] || { echo "MISSING depth file: legacy_v1_n1000/temp_nodes_nyc_${SC}.geojson"; MISSING=$((MISSING + 1)); }
done
echo "commit $(git rev-parse --short HEAD) on $BR | frozen-campaign depth files for the 20 old synthetic storms: $((20 - MISSING)) of 20"
(( MISSING == 0 )) || { echo "STOP: $MISSING frozen-campaign depth files are missing; nothing submitted"; exit 2; }
mkdir -p logs
sbatch --test-only hpc/campaign_jesse3_v1.sbatch
G=$(sbatch --parsable --array=142 hpc/campaign_jesse3_v1.sbatch); G=${G%%;*}
S=$(SMOKE=1 sbatch --parsable --dependency=afterok:"$G" --kill-on-invalid-dep=yes --array=0,2,22,30,70,71,73,93,141 hpc/campaign_jesse3_v1.sbatch); S=${S%%;*}
P=$(SMOKE=0 sbatch --parsable --dependency=afterok:"$S" --kill-on-invalid-dep=yes --array=0-141%16 hpc/campaign_jesse3_v1.sbatch); P=${P%%;*}
echo "$G $S $P" > logs/week36_jesse3_chain_jobs.txt
echo "SUBMITTED: gates job $G -> smoke job $S -> production job $P   (ids saved in logs/week36_jesse3_chain_jobs.txt)"
echo "Check later with:  bash hpc/week36_status_v1.sh"
