#!/bin/sh
# Builds one region from start to finish: region.sh N [OUT]. Steps that do not depend on each other run side by side.
export REGION=$1; O=${2:-out}; L=work/r$1; mkdir -p $L; cd "$(dirname "$0")"
[ -f $L/terrain.npz -a -z "$TERRAIN" ] || python3 -W ignore terrain.py > $L/log_terrain.txt 2>&1 || exit 1
[ -f $L/chm.npz ] || python3 -W ignore chm.py > $L/log_chm.txt 2>&1 &
for p in ${PARTS:-ground road barrier sign site town}; do (python3 -W ignore build.py $O $p > $L/log_$p.txt 2>&1 || echo "region $1 $p FAILED") & done; wait
python3 -W ignore trees.py > $L/log_trees.txt 2>&1 & [ -n "$NOTEX" ] || N=${N:-2} python3 -W ignore gtex.py $O > $L/log_gtex.txt 2>&1 & wait
python3 -W ignore level.py $O > $L/log_level.txt 2>&1 && python3 -W ignore verify.py $O > $L/log_verify.txt 2>&1; python3 pack.py $O zips $(ls $O/levels | grep "$(printf m1_%02d_ $1)"); cat $L/log_verify.txt; grep -h "FAILED\|Error" $L/log_*.txt
