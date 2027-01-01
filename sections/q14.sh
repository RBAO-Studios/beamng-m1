export OMP_NUM_THREADS=1;rm -f work/reg6.log
REGION=12 python3 -W ignore build.py out ground > work/r12/log_ground.txt 2>&1 || echo "ground FAILED" >> work/reg6.log &
(REGION=12 N=3 python3 -W ignore gtex.py out > work/r12/log_gtex.txt 2>&1 || echo "gtex FAILED" >> work/reg6.log) &
wait; sh un_q.sh 12 >> work/reg6.log; python3 -W ignore solid.py out_u 12 joined > work/r12/log_solid.txt 2>&1; echo ground >> work/reg6.log
