"""Adds sections 13 and 14 (Queensland) and moves section 12 to the chainage of the newest model (data6). Run once."""
import os,sys,json,numpy as np
os.environ['REGION']='0'
from scipy.spatial import cKDTree
import importlib
def get(d):os.environ['M1DATA']=d;sys.modules.pop('common',None);return importlib.import_module('common')
A=get('/root/m1/data5');B=get('/root/m1/data6');nb,sb=B.chains[:2];Tn,Ts=[cKDTree(np.c_[c['x'],c['y']]) for c in(nb,sb)]
for k in(504,529,3528,3534,2387,2388):c=A.chains[k];print('old repair',k,c['x'].mean().round(),c['y'].mean().round())
def proj(c,T,p):
    k=T.query(p)[1];best=None
    for i in(k-1,k):
        if i<0 or i+1>=c['n']:continue
        u=np.array([c['x'][i],c['y'][i]]);v=np.array([c['x'][i+1],c['y'][i+1]])-u;t=np.clip((p-u)@v/(v@v),0,1);d=np.hypot(*(u+t*v-p))
        if best is None or d<best[0]:best=(d,(i+t)*c['st'])
    return round(float(best[1]),3)
R=json.load(open('regions_12.json'))
a0=proj(nb,Tn,A.at(A.chains[0],R[11]['nb'][0],0.)[:2]);a1=proj(nb,Tn,A.at(A.chains[0],R[11]['nb'][1],0.)[:2])
L=B.length(nb);busy=np.zeros(nb['n'],int)
for c in B.chains[2:]:
    if c['hw']not in('motorway_link','motorway','trunk','primary'):continue
    d,j=Tn.query(np.c_[c['x'],c['y']],distance_upper_bound=60);j=j[np.isfinite(d)]
    if len(j):busy[max(0,j.min()-30):j.max()+30]+=1
for ci,a,b,*_ in B.I['bridges']+B.I['bores']:
    if ci==0:busy[max(0,int(a/4)-40):int(b/4)+40]+=1
w=np.where(busy==0)[0]*nb['st'];
r=[];s=None
for x in w[w>786000]:
    if s is None or x-e>5:
        if s is not None and e-s>150:r.append((round(s),round(e)))
        s=x
    e=x
print('quiet lengths',[q for q in r if 825000<q[0]<870000]);want=(a1+L)/2;print('middle',want)
cut=float(os.environ.get('CUT',0)) or min((float((p+q)//2) for p,q in r),key=lambda v:abs(v-want));end=float(L//4*4-8)
def ext(a,b):
    k=slice(int(a/nb['st']),int(b/nb['st']));x,y=nb['x'][k],nb['y'][k];return [float(round((x.min()+x.max())/2,-2)),float(round((y.min()+y.max())/2,-2))],(x.max()-x.min()).round(),(y.max()-y.min()).round()
def both(a,b):
    q=[proj(sb,Ts,B.at(nb,s,0.)[:2]) for s in(b,a)];q[0]=max(8.,q[0]);return dict(nb=[round(a,3),round(b,3)],sb=q)
R[11].update(both(a0,a1));print(R[11])
for key,ti,a,b in(('gold_coast','Tweed Heads to Yatala',a1,cut),('brisbane','Yatala to Brisbane',cut,end)):
    c,sx,sy=ext(a,b);R.append(dict(key=key,**both(a,b),c=c,title=ti));print(R[-1],'size',sx,sy)
json.dump(R,open('regions.json','w'),indent=1)
