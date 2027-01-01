"""Adds sections 9 to 12 and moves the older cuts to the newest model's chainage. Run once."""
import os,sys,json,numpy as np
os.environ['REGION']='0'
from scipy.spatial import cKDTree
import importlib
def get(d):os.environ['M1DATA']=d;sys.modules.pop('common',None);return importlib.import_module('common')
A=get('/root/m1/data_old');B=get('/root/m1/data5');nb,sb=B.chains[:2];Tn,Ts=[cKDTree(np.c_[c['x'],c['y']]) for c in(nb,sb)]
def proj(c,T,p):
    k=T.query(p)[1];best=None
    for i in(k-1,k):
        if i<0 or i+1>=c['n']:continue
        u=np.array([c['x'][i],c['y'][i]]);v=np.array([c['x'][i+1],c['y'][i+1]])-u;t=np.clip((p-u)@v/(v@v),0,1);d=np.hypot(*(u+t*v-p))
        if best is None or d<best[0]:best=(d,(i+t)*c['st'])
    return round(float(best[1]),3)
R=json.load(open('regions_old.json'))
for r in R:
    r['nb']=[proj(nb,Tn,A.at(A.chains[0],s,0.)[:2]) for s in r['nb']]
    r['sb']=[proj(sb,Ts,B.at(nb,s,0.)[:2]) for s in r['nb'][::-1]]
L=B.length(nb);busy=np.zeros(nb['n'],bool)
for c in B.chains[2:]:
    d,j=Tn.query(np.c_[c['x'],c['y']],distance_upper_bound=700 if c['cls'] else 250);j=j[np.isfinite(d)]
    if len(j):busy[max(0,j.min()-40):j.max()+40]=True
for ci,a,b,*_ in B.I['bridges']+B.I['bores']:
    if ci==0:busy[max(0,int(a/4)-60):int(b/4)+60]=True
S0=R[-1]['nb'][1];cut=[S0]
for k in(1,2,3):
    t=int((S0+(L-S0)*k/4)/4);w=np.where(~busy)[0];j=w[np.abs(w-t).argmin()];cut.append(j*4.);print(k,j*4,'wanted',t*4)
cut.append(int(L)//4*4-8.)
for k,(key,ti) in enumerate((('grafton','Coffs Harbour to Grafton'),('clarence','Grafton to Woodburn'),('ballina','Woodburn to Bangalow'),('tweed','Bangalow to Tweed Heads'))):
    a,b=cut[k],cut[k+1];i=slice(int(a/4),int(b/4));x,y=nb['x'][i],nb['y'][i];q=[proj(sb,Ts,B.at(nb,s,0.)[:2]) for s in(b,a)];q[0]=max(8.,q[0]);q[1]=min(q[1],B.length(sb)-8)
    R.append(dict(key=key,nb=[a,b],sb=q,c=[float(round((x.min()+x.max())/2,-2)),float(round((y.min()+y.max())/2,-2))],title=ti));print(R[-1],'size',(x.max()-x.min()).round(),(y.max()-y.min()).round())
json.dump(R,open('regions.json','w'),indent=1)
