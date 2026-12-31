for r in ${@:-2 3 4 5 6 7 1 8}; do date +%T; TERRAIN=1 N=3 bash region_q.sh $r > work/run$r.txt 2>&1; echo "== done $r"; done; date +%T; echo ALLDONE
