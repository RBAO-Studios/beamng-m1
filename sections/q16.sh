#!/bin/sh
# unbroken versions of sections 12 to 14, from finished terrain_u
rm -f work/reg8.log; export OMP_NUM_THREADS=1 UNB=1
for p in ground barrier; do for r in 12 13 14; do echo "$r $p"; done; done | xargs -P 3 -L 1 sh -c 'REGION=$0 python3 -W ignore build.py out_u $1 > work/r$0/log_$1_u.txt 2>&1 || echo "$0 $1 FAILED" >> work/reg8.log'; echo built >> work/reg8.log
python3 patch12.py out > work/log_p12.txt; python3 patch12.py out_u >> work/log_p12.txt
for r in 12 13 14; do (python3 -W ignore solid.py out_u $r joined > work/r$r/log_solid.txt 2>&1 || echo "$r solid FAILED" >> work/reg8.log) & done; wait; echo solid >> work/reg8.log
