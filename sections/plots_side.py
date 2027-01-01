"""Adds a few open blueberry blocks that can be seen from the motorway: gentle cleared ground 24 to 80 m from it. These places are made up; the farms of plots.py are traced. Usage: REGION=8 plots_side.py"""
import shapely;from scipy.spatial import cKDTree;from common import *;import terrain as TR
from scipy.ndimage import label,binary_opening
O=[o for o in json.load(open(W+'plots.json')) if not o.get('guess')];U=shapely.union_all([shapely.Polygon(o['p'][0],o['p'][1:]).buffer(8) for o in O]);shapely.prepare(U)
z=np.load(W+'trees_base.npz');P=z['P'][z['bush']==0][:,:2];KT=cKDTree(P);RS=TR.road_samples(4.,True);KR=cKDTree(RS[:,:2]);KF=cKDTree(np.load(W+'foot.npy'));R=TR.RT.data;RZ=np.concatenate([at(chains[c],np.arange(a,b,4.),0*np.arange(a,b,4.))[:,2] for c,a,b in((0,S0,S1),(1,SB0,SB1))])
g=4.;X,Y=np.meshgrid(np.arange(185000-CX,192500-CX,g),np.arange(369500-CY,378300-CY,g));q=np.c_[X.ravel(),Y.ravel()];d,i=TR.RT.query(q,distance_upper_bound=100);ok=(d>34)&(d<92);w=np.where(ok)[0];p=q[w];h=ground(p[:,0],p[:,1]);h2=ground(p[:,0]+8,p[:,1]);h3=ground(p[:,0],p[:,1]+8);dz=h-RZ[i[w]]
k=(KT.query(p)[0]>5)&(KR.query(p)[0]>16)&(KF.query(p)[0]>10)&(np.hypot(h2-h,h3-h)/8<.24)&(dz>-3.5)&(dz<12)&(h>1.5)&~shapely.contains_xy(U,p[:,0],p[:,1]);m=np.zeros(len(q),bool);m[w[k]]=True;m=binary_opening(m.reshape(X.shape),iterations=3);L,n=label(m);c=[]
for j in range(1,n+1):
    s=L==j
    if s.sum()*g*g<4500:continue
    a=shapely.union_all(shapely.box(X[s]-g/2,Y[s]-g/2,X[s]+g/2,Y[s]+g/2)).buffer(5).buffer(-7).buffer(2).simplify(3)
    for a in getattr(a,'geoms',[a]):
        if a.area>3500:c.append((a.area,a))
c.sort(key=lambda v:-v[0]);got=[]
for ar,a in c:
    m_=np.array(a.centroid.coords[0])
    if all(np.hypot(*(m_-o))>500 for o in got) and len(got)<5:
        if ar>16000:a=a.intersection(shapely.Point(m_).buffer(95));a=max(getattr(a,'geoms',[a]),key=lambda v:v.area)
        got.append(m_);O.append(dict(kind='berry',guess=True,p=[np.round(np.array(r.coords),2).tolist() for r in [a.exterior,*a.interiors]],d=float(TR.RT.query(np.array(a.exterior.coords))[0].min())));print('blueberries at',(m_+[CX,CY]).round(),round(a.area/1e4,2),'ha',round(O[-1]['d']),'m from the road')
json.dump(O,open(W+'plots.json','w'))
