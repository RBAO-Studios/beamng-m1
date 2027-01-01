import json,zlib,os
from concurrent.futures import ProcessPoolExecutor
def c(a):b=open(a[1],'rb').read();return f'{a[0]},{zlib.crc32(b):08x},{len(b)}'
if __name__=='__main__':
    n=json.load(open('/tmp/need.json'));old=sum(1 for _ in open('playtest/list.csv'))
    with ProcessPoolExecutor(4) as ex:L=list(ex.map(c,sorted(n.items()),chunksize=300))
    open('playtest/list.csv','w').write('\n'.join(L)+'\n');print(old,len(L),L[0])
