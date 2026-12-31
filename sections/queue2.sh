for r in 8 2 3 4 5 6 7 1; do date +%T; TERRAIN=1 bash region_q.sh $r > work/run$r.txt 2>&1; echo "== done $r"; done; date +%T; echo ALLDONE
