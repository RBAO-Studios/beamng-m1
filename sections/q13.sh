#!/bin/sh
# plants, picture trees and crops of sections 8 to 12, then the unbroken level
rm -f work/reg5.log; export OMP_NUM_THREADS=1; ALL="1 2 3 4 5 6 7 8 9 10 11 12 13 14"; B=out_u/levels/m1_unbroken
F="${*:-8 9 10 11 12}"
[ -n "$SKIPLUSH" ] || for r in $F; do echo $r; done | xargs -P 3 -I{} sh -c 'REGION={} python3 -W ignore lush.py > work/r{}/log_lush.txt 2>&1 || echo "{} lush FAILED" >> work/reg5.log'; echo lush >> work/reg5.log
python3 - $F <<'P'
import sys,os,numpy as np
for r in sys.argv[1:]:
    np.save(f'work/r{r}/dm.npy',np.full(len(np.load(f'work/r{r}/trees.npz')['P']),999.))
    f=f'out_u/levels/m1_unbroken/cards_{r}.json'
    if not os.path.exists(f):open(f,'w').write('[]')
P
python3 -W ignore unbroken.py out_u $ALL > work/log_unb0.txt 2>&1 || echo "unbroken first FAILED" >> work/reg5.log
for r in $F; do echo $r; done | xargs -P 3 -I{} sh -c 'REGION={} python3 -W ignore cards.py out_u {} > work/r{}/log_cards.txt 2>&1 || echo "{} cards FAILED" >> work/reg5.log'; echo cards >> work/reg5.log
for r in $F; do echo $r; done | xargs -P 3 -I{} sh -c 'if [ {} = 8 ]; then P=crops.py; else P=cane_crops.py; fi; REGION={} python3 -W ignore $P out_u > work/r{}/log_crops.txt 2>&1 || echo "{} crops FAILED" >> work/reg5.log'; echo crops >> work/reg5.log
python3 -W ignore unbroken.py out_u $ALL > work/log_unb.txt 2>&1 || echo "unbroken FAILED" >> work/reg5.log; echo unb >> work/reg5.log
