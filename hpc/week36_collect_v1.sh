#!/bin/bash
# Week 36: gathers the small result files of the two chains into one archive for the repository.
#   bash hpc/week36_collect_v1.sh        -> $SCRATCH/week36_results_v1.tgz  (a few MB; no record files, no checkpoints)
# The archive unpacks to analysis/week36_jesse3/campaign/ and analysis/week36_jesse3/surrogate/.
set -euo pipefail
cd "$SCRATCH/interdependency-cascade"
R="$SCRATCH/results"
STAGE=$(mktemp -d "$SCRATCH/week36_collect_XXXXXX")
C="$STAGE/analysis/week36_jesse3/campaign"; U="$STAGE/analysis/week36_jesse3/surrogate"
mkdir -p "$C" "$U/numbers" "$U/history" "$U/smoke_history"
n=0; cpf() { if [[ -f "$1" ]]; then cp "$1" "$2"; n=$((n + 1)); else echo "   not there yet: $1"; fi; }
for m in static arrival; do
  cpf "$R/jesse3_v1_tables/week36_jesse3_campaign_${m}_v1.json" "$C/"
  cpf "$R/jesse3_v1_tables/week36_jesse3_campaign_${m}_by_storm_v1.csv" "$C/"
  cpf "$R/jesse3_v1_tables/week36_jesse3_campaign_${m}_runs_v1.json" "$C/"
  cpf "$R/gnn_direct_targets_jesse3_v1/targets_${m}.json" "$C/week36_jesse3_targets_${m}_v1.json"
done
# what each of the 142 label runs recorded about itself (depth source, seconds, means), one file
python - "$R/jesse3_v1" "$C/week36_jesse3_label_run_meta_v1.json" <<'PYEOF'
import glob, json, os, sys
root, out = sys.argv[1], sys.argv[2]
meta = {d: {os.path.basename(f)[5:-5]: json.load(open(f)) for f in sorted(glob.glob(os.path.join(root, d, "meta_*.json")))} for d in ("static", "arrival_h360")}
json.dump(meta, open(out, "w"), indent=1); print(f"   label-run meta: static {len(meta['static'])}, arrival {len(meta['arrival_h360'])}")
PYEOF
for kind in retrained asis; do for c in static_plain arrival_timing; do for s in 1 2; do
  cpf "$R/gnn_jesse3_numbers_v1/${kind}_e2e_a1a_lognormal_l1_${c}_s${s}.json" "$U/numbers/"
done; done; done
for c in static_plain arrival_timing; do for s in 1 2; do
  cpf "$R/gnn_jesse3_v1/e2e_a1a_lognormal_l1_${c}_s${s}/history.json" "$U/history/e2e_a1a_lognormal_l1_${c}_s${s}.json"
done; done
for c in static_plain arrival_timing; do
  cpf "$R/gnn_jesse3_v1_smoke/e2e_a1a_lognormal_l1_${c}_s1/history.json" "$U/smoke_history/e2e_a1a_lognormal_l1_${c}_s1.json"
done
# the accounting record of every job of the two chains, and the status screen
JOBS=$(cat logs/week36_jesse3_chain_jobs.txt logs/week36_surrogate_chain_jobs.txt 2>/dev/null | tr ' \n' ',,' | sed 's/,*$//' || true)
sacct -j "$JOBS" -X -n -P --format=JobID,JobName,Partition,State,ExitCode,Elapsed,Start,End > "$C/week36_sacct_v1.txt" 2>/dev/null || echo "   sacct not available"
bash hpc/week36_status_v1.sh > "$C/week36_status_v1.txt" 2>&1 || true
echo "commit $(git rev-parse HEAD) branch $(git rev-parse --abbrev-ref HEAD) collected $(date '+%F %T')" > "$C/week36_collected_from_v1.txt"
tar -C "$STAGE" -czf "$SCRATCH/week36_results_v1.tgz" analysis
echo "collected $n result files -> $SCRATCH/week36_results_v1.tgz ($(du -h "$SCRATCH/week36_results_v1.tgz" | cut -f1))"
echo "On the Mac:   scp $USER@login.torch.hpc.nyu.edu:$SCRATCH/week36_results_v1.tgz ~/Desktop/RA/_week36_handoff/"
