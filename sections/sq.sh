r=$1;D=$([ $r -lt 8 ] && echo data_old || echo data5); export M1DATA=$D REGION=$r OMP_NUM_THREADS=1
python3 -W ignore build.py out_s sign > work/r$r/log_sign.txt 2>&1 || echo "$r sign FAILED"; grep "left out\|^sign" work/r$r/log_sign.txt | tail -4 | cut -c1-260; python3 -W ignore sign_check.py 2>&1 | tail -1 | cut -c1-250
