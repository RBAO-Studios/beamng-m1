#!/bin/sh
# ground, roads and everything on them for the sections that changed, then pictures of the ground
rm -f work/reg4.log; export OMP_NUM_THREADS=1
for r in 9 10 11; do (REGION=$r python3 -W ignore terrain.py > work/r$r/log_terrain.txt 2>&1 || echo "$r terrain FAILED" >> work/reg4.log) & done; REGION=12 python3 -W ignore build.py out road > work/r12/log_road.txt 2>&1 || echo "12 road FAILED" >> work/reg4.log; wait
for p in road sign barrier ground; do for r in 9 10 11; do echo "$r $p"; done; done | xargs -P 4 -L 1 sh -c 'REGION=$0 python3 -W ignore build.py out $1 > work/r$0/log_$1.txt 2>&1 || echo "$0 $1 FAILED" >> work/reg4.log'; echo built >> work/reg4.log
for r in 9 10 11 12; do echo $r; done | xargs -P 2 -I{} sh -c 'REGION={} N=2 python3 -W ignore gtex.py out > work/r{}/log_gtex.txt 2>&1 || echo "{} gtex FAILED" >> work/reg4.log'; echo gtex >> work/reg4.log
for r in 9 10 11 12; do (REGION=$r python3 -W ignore level.py out > work/r$r/log_level.txt 2>&1 && REGION=$r python3 -W ignore verify.py out > work/r$r/log_verify.txt 2>&1 || echo "$r level FAILED" >> work/reg4.log) & done; wait; echo level >> work/reg4.log
for r in 9 10 11; do echo $r; done | xargs -P 2 -I{} sh -c 'sh un_q.sh {} >> work/reg4.log; python3 -W ignore solid.py out_u {} joined > work/r{}/log_solid.txt 2>&1 || echo "{} solid FAILED" >> work/reg4.log'; echo un >> work/reg4.log
