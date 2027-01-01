"""Driving lanes for AI traffic on the unbroken map: both carriageways as nodes, one file for each map frame.
Writes out_u/levels/m1_unbroken/traffic/{section}.json = {nb:[[x,y,z,lanes,speed km/h],...], sb:[...]} in the frame of that section, each in the direction of travel,
with EXTRA metres of the neighbours. Usage: lanes.py OUT"""
import sys,os,json,subprocess,numpy as np
OUT=sys.argv[1];H=os.path.dirname(os.path.abspath(__file__));EXTRA=8500.;LIFT=20.;LANE=3.5
if len(sys.argv)<3:
    R=json.load(open(H+'/regions.json'));P={}
    for r in range(1,len(R)+1):P[r]=json.loads(subprocess.run([sys.executable,'-W','ignore',__file__,OUT,str(r)],env={**os.environ,'REGION':str(r),**({'M1DATA':H+'/data5'} if r<12 else {})},capture_output=True,text=True,check=True).stdout.splitlines()[-1])
    os.makedirs(OUT+'/levels/m1_unbroken/traffic',exist_ok=True);tot=0
    for r in P:
        o={};c=np.array(R[r-1]['c'])
        for k,order in(('nb',(r-1,r,r+1)),('sb',(r+1,r,r-1))):
            L=[]
            for q in order:
                if q not in P:continue
                a=np.array(P[q][k]);s=np.r_[0,np.cumsum(np.hypot(*np.diff(a[:,:2],axis=0).T))]
                if q!=r:a=a[s>s[-1]-EXTRA] if q==order[0] else a[s<EXTRA]
                if len(L) and len(a) and np.hypot(*(L[-1][:2]-a[0,:2]))<18:a=a[1:]   # the same place at the line between two sections
                L+=list(a)
            a=np.array(L);g=np.hypot(*np.diff(a[:,:2],axis=0).T);assert g.max()<135 and g.min()>1,(r,k,g.max(),g.min());a[:,:2]-=c;o[k]=[[round(v[0],2),round(v[1],2),round(v[2]+LIFT,2),int(v[3]),int(v[4])] for v in a]
        tot+=sum(map(len,o.values()));json.dump(o,open(f'{OUT}/levels/m1_unbroken/traffic/{r}.json','w'),separators=(',',':'));print(r,{k:len(v) for k,v in o.items()},'lanes',{k:sorted({v[3] for v in q}) for k,q in o.items()},'speed',sorted({v[4] for q in o.values() for v in q}))
    print('nodes in all',tot);sys.exit()
from common import *
from scipy.ndimage import minimum_filter1d
o={}
for ci,k,a,b in((0,'nb',S0,S1),(1,'sb',SB0,SB1)):
    c=chains[ci];s=np.arange(a,b+1e-6,10.);s=np.r_[s,b] if b-s[-1]>2 else s;s=np.unique(np.minimum(s,length(c)).round(3));s=s[np.r_[True,np.diff(s)>1.5]];Lw,Rw=lp(c,'L',s),lp(c,'R',s);w=Lw+Rw
    n=np.maximum(1,np.floor((minimum_filter1d(w,17)+.5)/LANE)).astype(int)    # only lanes that go on for 80 m both ways
    lat=Rw-n*LANE/2;lat=np.convolve(np.pad(lat,3,mode='edge'),np.ones(7)/7,'valid') # measured from the median, where the through lanes are
    p=at(c,s,lat);v=np.array([[q for t,q in c['spd'] if t<=x][-1] for x in s]);keep=np.zeros(len(s),bool);keep[[0,-1]]=True;br=np.where((np.diff(n)!=0)|(np.diff(v)!=0))[0]+1;keep[br]=True
    st=list(zip(np.where(keep)[0][:-1],np.where(keep)[0][1:]))
    while st:
        i,j=st.pop()
        if j-i<2:continue
        t=((s[i+1:j]-s[i])/(s[j]-s[i]))[:,None];d=np.abs(p[i+1:j]-(p[i]+(p[j]-p[i])*t));e=np.maximum(np.hypot(d[:,0],d[:,1]),d[:,2]*.8)
        if e.max()>.3 or s[j]-s[i]>110:m=i+1+int(e.argmax()) if e.max()>.3 else (i+j)//2;keep[m]=True;st+=[(i,m),(m,j)]
    o[k]=np.c_[p[:,0]+CX,p[:,1]+CY,p[:,2],n,v][keep].round(3).tolist()
print(json.dumps(o))
