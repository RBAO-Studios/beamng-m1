#!/bin/sh
rm -f work/reg2.log; export OMP_NUM_THREADS=1
for r in 10 11 12; do REGION=$r python3 -W ignore cane.py > work/r$r/log_cane.txt 2>&1 || echo "$r cane FAILED" >> work/reg2.log; done; echo cane >> work/reg2.log
for r in 9 10 11 12; do echo $r; done | xargs -P 2 -I{} sh -c 'REGION={} N=2 python3 -W ignore gtex.py out > work/r{}/log_gtex.txt 2>&1 || echo "{} gtex FAILED" >> work/reg2.log'; echo gtex >> work/reg2.log
for r in 9 10 11 12; do (REGION=$r python3 -W ignore level.py out > work/r$r/log_level.txt 2>&1 && REGION=$r python3 -W ignore verify.py out > work/r$r/log_verify.txt 2>&1 || echo "$r level FAILED" >> work/reg2.log) & done; wait; echo level >> work/reg2.log
