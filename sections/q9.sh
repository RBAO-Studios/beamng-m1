#!/bin/sh
# the new sections from start to finish, four jobs at a time
rm -f work/reg.log; export OMP_NUM_THREADS=1
for r in 9 10 11 12; do (REGION=$r python3 -W ignore terrain.py > work/r$r/log_terrain.txt 2>&1 || echo "$r terrain FAILED" >> work/reg.log) & done; wait; echo terr >> work/reg.log
for p in town road sign site barrier ground; do for r in 9 10 11 12; do echo "$r $p"; done; done | xargs -P 4 -L 1 sh -c 'REGION=$0 python3 -W ignore build.py out_9 $1 > work/r$0/log_$1.txt 2>&1 || echo "$0 $1 FAILED" >> work/reg.log'; echo built >> work/reg.log
for r in 9 10 11 12; do (REGION=$r python3 -W ignore trees.py > work/r$r/log_trees.txt 2>&1 || echo "$r trees FAILED" >> work/reg.log) & done; wait; echo trees >> work/reg.log
