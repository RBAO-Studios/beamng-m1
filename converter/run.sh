cd /root/work; rm -f build_*.json
for p in ground road barrier sign site; do ( python3 -W ignore build.py /root/work/mod $p > log_$p.txt 2>&1 || echo "$p FAILED" ) & done; wait; tail -n 6 log_*.txt
