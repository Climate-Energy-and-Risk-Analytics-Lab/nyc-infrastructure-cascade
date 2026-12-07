#!/bin/bash
# Week 36: one-screen status of the two chains (label campaign; tables, targets, surrogate).
#   bash hpc/week36_status_v1.sh
cd "$SCRATCH/interdependency-cascade" || exit 2
read -r G S P < logs/week36_jesse3_chain_jobs.txt || { echo "no logs/week36_jesse3_chain_jobs.txt"; exit 2; }
st() { sacct -j "$1" -X -n --format=State 2>/dev/null | awk '{print $1}' | sort | uniq -c | tr '\n' ' '; }
echo "== $(date '+%F %T') commit $(git rev-parse --short HEAD) | gates $G, smoke $S, production $P"
for j in "$G" "$S" "$P"; do echo "-- job $j: $(st "$j")"; done
echo "-- gates:"; grep -hE "^G[0-9]|WEEK 36 GATES|GATE FAIL" logs/jesse3-v1-"${G}"_142.out 2>/dev/null | cut -c1-230
echo "-- smoke: $(cat logs/jesse3-v1-"${S}"_*.out 2>/dev/null | grep -c 'LABEL RUN OK') of 9 tasks ok"
grep -h "LABEL RUN OK" logs/jesse3-v1-"${S}"_*.out 2>/dev/null | cut -c1-200
echo "-- production: $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'runs=1000') of 142 tasks ok" \
     "(static $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'mode=static'), arrival $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'mode=arrival'))"
echo "-- result files: static $(ls "$SCRATCH"/results/jesse3_v1/static/cascade_results_nyc_*.json 2>/dev/null | wc -l), arrival $(ls "$SCRATCH"/results/jesse3_v1/arrival_h360/cascade_results_nyc_*.json 2>/dev/null | wc -l) (71 each when done)"
echo "-- problems (first 12 lines):"
grep -lE "STOP|GATE FAIL|Traceback|Error|CANCELLED|TIME LIMIT|oom" logs/jesse3-v1-"${G}"_*.out logs/jesse3-v1-"${S}"_*.out logs/jesse3-v1-"${P}"_*.out 2>/dev/null | head -5
grep -hE "STOP|GATE FAIL|Traceback|Error:|CANCELLED|TIME LIMIT|oom-kill" logs/jesse3-v1-"${G}"_*.out logs/jesse3-v1-"${S}"_*.out logs/jesse3-v1-"${P}"_*.out 2>/dev/null | sort | uniq -c | head -12
if [[ -f logs/week36_surrogate_chain_jobs.txt ]]; then
  read -r TB TG SM TR AU < logs/week36_surrogate_chain_jobs.txt
  echo "== second chain | campaign table $TB, targets $TG, training smoke $SM, training $TR, audit $AU"
  for j in "$TB" "$TG" "$SM" "$TR" "$AU"; do echo "-- job $j: $(st "$j")"; done
  echo "-- campaign table:"; grep -hE "CAMPAIGN TABLE|^paired, all storms|^sum over storms|^pairing:" logs/jesse3-table-"${TB}"_*.out 2>/dev/null | cut -c1-330
  echo "-- targets:"; grep -hE "TARGETS (PASSED|FAILED|OK)|^sum over [0-9]+ storms" logs/jesse3-targets-"${TG}"_*.out 2>/dev/null | cut -c1-330
  echo "-- training smoke: $(grep -l '^done: ' logs/gnn-jesse3-"${SM}"_*.out 2>/dev/null | wc -l) of 2 done"
  echo "-- training: $(grep -l '^done: ' logs/gnn-jesse3-"${TR}"_*.out 2>/dev/null | wc -l) of 4 done"
  grep -hE "^done: |^head at best epoch" logs/gnn-jesse3-"${TR}"_*.out 2>/dev/null | cut -c1-260
  for f in logs/gnn-jesse3-"${TR}"_*.out; do [[ -f "$f" ]] && ! grep -q '^done: ' "$f" && echo "   running $(basename "$f"): $(grep -E '^Epoch' "$f" | tail -1 | cut -c1-150)"; done
  echo "-- audit: $(cat logs/gnn-jesse3-audit-"${AU}"_*.out 2>/dev/null | grep -c 'SURROGATE AUDIT OK') of 8 ok"
  grep -hE "^task=|13-storm mean error|SURROGATE AUDIT" logs/gnn-jesse3-audit-"${AU}"_*.out 2>/dev/null | sed -E 's/ ckpt=.*//' | cut -c1-200
  echo "-- problems, second chain (first 12 lines):"
  grep -hE "STOP|GATE FAIL|\[gate\] FAIL|FAIL:|Traceback|Error:|CANCELLED|TIME LIMIT|oom-kill|TARGETS FAILED|AUDIT FAILED" logs/jesse3-table-"${TB}"_*.out logs/jesse3-targets-"${TG}"_*.out \
       logs/gnn-jesse3-"${SM}"_*.out logs/gnn-jesse3-"${TR}"_*.out logs/gnn-jesse3-audit-"${AU}"_*.out 2>/dev/null | sort | uniq -c | head -12
fi
echo "-- queue: $(squeue -u "$USER" -h 2>/dev/null | wc -l) of your jobs or tasks in the queue"
squeue -u "$USER" -h -o "%.18i %.9P %.16j %.2t %.10M %R" 2>/dev/null | head -8
