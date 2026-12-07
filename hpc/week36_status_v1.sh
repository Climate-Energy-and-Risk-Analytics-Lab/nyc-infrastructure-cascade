#!/bin/bash
# Week 36: one-screen status of the label-campaign chain submitted by hpc/week36_submit_jesse3_chain.sh.
#   bash hpc/week36_status_v1.sh
cd "$SCRATCH/interdependency-cascade" || exit 2
read -r G S P < logs/week36_jesse3_chain_jobs.txt || { echo "no logs/week36_jesse3_chain_jobs.txt"; exit 2; }
echo "== $(date '+%F %T') commit $(git rev-parse --short HEAD) | gates $G, smoke $S, production $P"
for j in "$G" "$S" "$P"; do
  echo "-- job $j: $(sacct -j "$j" -X -n --format=State 2>/dev/null | awk '{print $1}' | sort | uniq -c | tr '\n' ' ')"
done
echo "-- gates:"; grep -hE "^G[0-9]|WEEK 36 GATES|GATE FAIL" logs/jesse3-v1-"${G}"_142.out 2>/dev/null | cut -c1-230
echo "-- smoke: $(cat logs/jesse3-v1-"${S}"_*.out 2>/dev/null | grep -c 'LABEL RUN OK') of 9 tasks ok"
grep -h "LABEL RUN OK" logs/jesse3-v1-"${S}"_*.out 2>/dev/null | cut -c1-200
echo "-- production: $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'runs=1000') of 142 tasks ok" \
     "(static $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'mode=static'), arrival $(cat logs/jesse3-v1-"${P}"_*.out 2>/dev/null | grep 'LABEL RUN OK' | grep -c 'mode=arrival'))"
echo "-- result files: static $(ls "$SCRATCH"/results/jesse3_v1/static/cascade_results_nyc_*.json 2>/dev/null | wc -l), arrival $(ls "$SCRATCH"/results/jesse3_v1/arrival_h360/cascade_results_nyc_*.json 2>/dev/null | wc -l) (71 each when done)"
echo "-- problems (first 12 lines):"
grep -lE "STOP|GATE FAIL|Traceback|Error|CANCELLED|TIME LIMIT|oom" logs/jesse3-v1-"${G}"_*.out logs/jesse3-v1-"${S}"_*.out logs/jesse3-v1-"${P}"_*.out 2>/dev/null | head -5
grep -hE "STOP|GATE FAIL|Traceback|Error:|CANCELLED|TIME LIMIT|oom-kill" logs/jesse3-v1-"${G}"_*.out logs/jesse3-v1-"${S}"_*.out logs/jesse3-v1-"${P}"_*.out 2>/dev/null | sort | uniq -c | head -12
echo "-- queue: $(squeue -u "$USER" -h 2>/dev/null | wc -l) of your jobs or tasks in the queue"
