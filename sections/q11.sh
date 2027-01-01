#!/bin/sh
rm -f work/reg3.log
for r in 8 9 10 11 12; do echo $r; done | xargs -P 2 -I{} sh -c 'sh un_q.sh {} >> work/reg3.log; python3 -W ignore solid.py out_u {} joined > work/r{}/log_solid.txt 2>&1 || echo "{} solid FAILED" >> work/reg3.log'; echo un >> work/reg3.log
