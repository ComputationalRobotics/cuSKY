#!/bin/bash
# Waits for the first of my pending H200 requests to start, cancels the others (pending, nothing is lost), and runs the
# stage-2 H200 session in it. Output: results/stage2_h200/session.log
R=$HOME/cuSKY; LOG=$R/results/stage2_h200/session.log; mkdir -p $R/results/stage2_h200
for i in $(seq 1 720); do
  JID=$(squeue -u $USER -h -t R -p gpu_h200 -o "%i %j" | awk '$2 ~ /^cusky(-s|-2h|-1h)?$/ {print $1; exit}')
  [ -n "$JID" ] && break
  sleep 60
done
[ -z "$JID" ] && { echo "no H200 allocation started in 12 h"; exit 1; }
for j in $(squeue -u $USER -h -t PD -p gpu_h200 -o "%i %j" | awk '$2 ~ /^cusky(-s|-2h|-1h)?$/ {print $1}'); do scancel $j; done
NC=$(squeue -j $JID -h -o %C); NODE=$(squeue -j $JID -h -o %N); TL=$(squeue -j $JID -h -o %l)
echo "$(date -Is) H200 job $JID on $NODE, $NC cores, limit $TL; spare requests cancelled" | tee -a $LOG
srun --jobid=$JID --overlap -c $NC bash $R/bench/stage2_h200_all.sh >> $LOG 2>&1
echo "$(date -Is) session ended (exit $?)" | tee -a $LOG
