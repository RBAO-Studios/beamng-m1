#!/bin/sh
# one region of the unbroken road: ground cut at the joins, barriers without end walls
r=$1; export UNB=1 REGION=$r OMP_NUM_THREADS=1
python3 -W ignore terrain.py > work/r$r/log_terrain_u.txt 2>&1 && python3 -W ignore build.py out_u ground > work/r$r/log_ground_u.txt 2>&1 && python3 -W ignore build.py out_u barrier > work/r$r/log_barrier_u.txt 2>&1 && echo "region $r done" || echo "region $r FAILED"
