"""Trees whose branches reach in front of a big sign (the rule in trees.py counts crowns a little too small). Few trees, so they are only left out of the unbroken map's list.
Usage: M1DATA=.. REGION=n signview.py OUT_U   writes OUT_U/notree_N.json; run before unbroken.py"""
import sys
from common import *
import numpy as np,json
from scipy.spatial import cKDTree
z=np.load(W+'trees.npz');s=z['s'];T=(z['bush']==0)&(np.load(W+'dm.npy')<130);q=z['P'][:,:2];K=cKDTree(q);rad=8.5*s;G=json.load(open(W+'placed.json'));hid=np.zeros(len(q),bool);n=0
for g in G:
    if g['w']<2.2:continue
    c=np.array(g['c'][:2]);ch=min(chains[:2],key=lambda c_:np.hypot(c_['x']-c[0],c_['y']-c[1]).min());j=np.hypot(ch['x']-c[0],ch['y']-c[1]).argmin()*ch['st']
    if np.hypot(*(at(ch,j,0.)[:2]-c))>30:continue
    ix=np.array(K.query_ball_point(c,185.),int);h=np.zeros(len(q),bool)
    for b in(30,60,90,120,150):
        if j-b<0 or not len(ix):continue
        e=at(ch,j-b,0.)[:2];v=c-e;t=np.clip(((q[ix]-e)@v)/(v@v),0,1);h[ix]|=(np.hypot(*(q[ix]-e-t[:,None]*v).T)<rad[ix]*1.1+.5+g['w']/2*t)&T[ix]
    n+=h.any();hid|=h
json.dump(np.where(hid)[0].tolist(),open(f'{sys.argv[1]}/notree_{RID}.json','w'));print(RID,'trees left out',int(hid.sum()),'beside',int(n),'signs')
