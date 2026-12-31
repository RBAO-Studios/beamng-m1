while pgrep -f "region.sh 2" >/dev/null; do sleep 2; done
for r in 3 4 5 6 7 8; do sh region.sh $r > work/run$r.txt 2>&1; done
