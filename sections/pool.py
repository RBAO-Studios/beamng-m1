# how many plants of each kind can be needed at once: within 2.35 km of the car, twice near a join
import json,numpy as np,sys
from scipy.spatial import cKDTree
def need(B,idx,PAD=2300.):
    S=idx['sections'];out=np.zeros(len(idx['plants']),int);P=[];K=[]
    for c in idx['cells']:
        a=np.array(open(f"{B}/trees/{c['f']}").read().split(),float).reshape(-1,6);k=np.bincount(a[:,0].astype(int)-1,minlength=len(out));o=S[c['s']-1]['c'];P.append((c['x']+o[0],c['y']+o[1]));K.append(k)
    T=cKDTree(P);K=np.array(K);A=np.array(idx['paths']['nb'])[::25,:2];sm=[np.array(s['p']) for s in idx['seams']]
    for p in A:
        n=K[T.query_ball_point(p,PAD)].sum(0);out=np.maximum(out,n*(2 if any(np.hypot(*(p-q))<11000 for q in sm) else 1))
    return [int(q*1.03)+10 if q else 0 for q in out]
