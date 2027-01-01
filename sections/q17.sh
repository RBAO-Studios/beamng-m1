#!/bin/sh
# after a new town part (streets in foot.npy): trees, ground pictures and level of sections 12 to 14
rm -f work/reg9.log; export OMP_NUM_THREADS=1
for r in 12 13 14; do (REGION=$r python3 -W ignore trees.py > work/r$r/log_trees.txt 2>&1 && cp work/r$r/trees.npz work/r$r/trees_base.npz || echo "$r trees FAILED" >> work/reg9.log) & done; wait; echo trees >> work/reg9.log
for r in 12 13 14; do echo $r; done | xargs -P 2 -I{} sh -c 'REGION={} N=2 python3 -W ignore gtex.py out > work/r{}/log_gtex.txt 2>&1 || echo "{} gtex FAILED" >> work/reg9.log'; echo gtex >> work/reg9.log
for r in 12 13 14; do (REGION=$r python3 -W ignore level.py out > work/r$r/log_level.txt 2>&1 || echo "$r level FAILED" >> work/reg9.log) & done; wait; echo level >> work/reg9.log
