#!/bin/sh
# trees and levels of sections 12 to 14, then plants and the unbroken level (no new ground pictures)
rm -f work/reg9.log work/reg5.log; export OMP_NUM_THREADS=1
for r in 12 13 14; do (REGION=$r python3 -W ignore trees.py > work/r$r/log_trees.txt 2>&1 && cp work/r$r/trees.npz work/r$r/trees_base.npz && REGION=$r python3 -W ignore level.py out > work/r$r/log_level.txt 2>&1 || echo "$r trees or level FAILED" >> work/reg9.log) & done; wait; echo level >> work/reg9.log
sh q13.sh 12 13 14
