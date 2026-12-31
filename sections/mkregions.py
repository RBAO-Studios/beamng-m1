"""Splits the route into regions at quiet places: no ramps, bridges or tunnels nearby."""
from common import *
from scipy.spatial import cKDTree
N=8;nb,sb=chains[0],chains[1];L=length(nb);busy=np.zeros(nb['n'],bool)
KT=cKDTree(np.c_[nb['x'],nb['y']])
for c in chains[2:]:
    d,j=KT.query(np.c_[c['x'],c['y']],distance_upper_bound=700 if c['cls'] else 250);j=j[np.isfinite(d)]
    if len(j):busy[max(0,j.min()-40):j.max()+40]=True
for ci,a,b,*_ in I['bridges']+I['bores']:
    if ci==0:busy[max(0,int(a/4)-60):int(b/4)+60]=True
KS=cKDTree(np.c_[sb['x'],sb['y']]);cut=[0]
for k in range(1,N):
    t=int(L/N*k/4);w=np.where(~busy)[0];j=w[np.abs(w-t).argmin()];cut.append(j*4.);print(k,j*4,'wanted',t*4)
cut.append(int(L)//4*4-8.)
K=['central_coast','newcastle','karuah','bulahdelah','taree','port_macquarie','kempsey','coffs_harbour'];out=[]
for k in range(N):
    a,b=cut[k],cut[k+1];q=[float(KS.query([lp(nb,'x',s),lp(nb,'y',s)])[1]*4.) for s in(a,b)];i=slice(int(a/4),int(b/4));x,y=nb['x'][i],nb['y'][i]
    out.append(dict(key=K[k],nb=[a,b],sb=[max(8.,q[1]),min(q[0],length(sb)-8)],c=[float(round((x.min()+x.max())/2,-2)),float(round((y.min()+y.max())/2,-2))]));print(out[-1],'size',x.max()-x.min(),y.max()-y.min())
json.dump(out,open(HERE+'/regions.json','w'),indent=1)
