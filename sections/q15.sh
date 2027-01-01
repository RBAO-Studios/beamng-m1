#!/bin/sh
# sections 12 to 14 (newest model) from the ground up
rm -f work/reg7.log; export OMP_NUM_THREADS=1
while pgrep -f "terrain.py" >/dev/null; do sleep 2; done; echo terr >> work/reg7.log
for p in road town sign site barrier ground; do for r in 12 13 14; do echo "$r $p"; done; done | xargs -P 4 -L 1 sh -c 'REGION=$0 python3 -W ignore build.py out $1 > work/r$0/log_$1.txt 2>&1 || echo "$0 $1 FAILED" >> work/reg7.log'; echo built >> work/reg7.log
for r in 13 14; do (REGION=$r python3 -W ignore trees.py > work/r$r/log_trees.txt 2>&1 || echo "$r trees FAILED" >> work/reg7.log) & done; wait; echo trees >> work/reg7.log
for r in 12 13 14; do echo $r; done | xargs -P 2 -I{} sh -c 'REGION={} N=2 python3 -W ignore gtex.py out > work/r{}/log_gtex.txt 2>&1 || echo "{} gtex FAILED" >> work/reg7.log'; echo gtex >> work/reg7.log
for r in 12 13 14; do (REGION=$r python3 -W ignore level.py out > work/r$r/log_level.txt 2>&1 && REGION=$r python3 -W ignore verify.py out > work/r$r/log_verify.txt 2>&1 || echo "$r level FAILED" >> work/reg7.log) & done; wait; echo level >> work/reg7.log
