# trees, level files, check, zip and publish for finished sections
for r in "$@"; do PARTS=" " NOTEX=1 bash region_q.sh $r > work/run$r.txt 2>&1
if grep -q "problems: none" work/run$r.txt && ! grep -qE "holes [1-9]|in the way [1-9]|FAILED|Error" work/run$r.txt; then echo "$r clean"; sh publish.sh 0$r zips/m1_0${r}_*.zip 2>&1 | tail -1; else echo "$r CHECK"; cut -c1-300 work/run$r.txt; fi; done; echo RELEVELDONE
