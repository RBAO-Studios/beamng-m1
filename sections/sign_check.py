"""Signs that stand on any road (ramps too). Usage: REGION=n sign_check.py"""
from common import *
import terrain as TR
from scipy.spatial import cKDTree
def roads():
    P=[];Q=[]
    for c,a,b in TR.NEAR:
        s=np.arange(a,b,1.)
        if len(s)<2:continue
        L=lp(c,'L',s)+lp(c,'sl',s);Rr=lp(c,'R',s)+lp(c,'sr',s);p=at(c,s,0*s);nx,ny=lp(c,'nx',s),lp(c,'ny',s);P.append(p);Q.append(np.c_[nx,ny,L,Rr,lp(c,'cf',s),np.full(len(s),c['id']),s])
    return np.concatenate(P),np.concatenate(Q)
P,Q=roads();K=cKDTree(P[:,:2])
def on(p,zlo,zhi,m=.05,skip=()):             # road under a point, between two heights; returns depth inside the seal and the road
    best=None
    for j in K.query_ball_point(p,13.):
        d=p-P[j,:2];n=Q[j,:2]/np.hypot(*Q[j,:2]);al=-d[0]*n[1]+d[1]*n[0]
        if abs(al)>.8 or Q[j,5] in skip:continue
        la=d@n;e=min(la+Q[j,2],Q[j,3]-la);z=P[j,2]+Q[j,4]*la
        if e>m and zlo<z<zhi and (best is None or e>best[0]):best=(float(e),int(Q[j,5]),float(Q[j,6]))
    return best
if __name__=='__main__':
    bad=[]
    for g in json.load(open(W+'placed.json')):
        c=np.array(g['c']);d=np.array(g['d'][:2]);r=np.array([-d[1],d[0]]);w=g['w'];m=1 if w<1.3 else 2 if w<3.6 else 3;b0=c[2]-g['h']/2;road=b0-g['bot'];h=None
        for q in [np.array(q) for q in g['posts']] if 'posts' in g else [c[:2]+r*(0 if m==1 else (i/(m-1)-.5)*w*.66) for i in range(m)]:
            h=max([x for x in(h,on(q,road-2.5,c[2]+g['h']/2)) if x],default=None)
        for v in(-.5,.5):                    # the board itself, when it hangs low over a lane
            if b0-road<4.5:x=on(c[:2]+r*v*w,road-1.,c[2]+g['h']/2,.35);h=max([y for y in(h,x) if y],default=None)
        if h:bad.append((g['k'],g['chain'],round(g['s']),round(w,1),[round(h[0],2),h[1],round(h[2])],[round(float(v)) for v in c[:2]]))
    from collections import Counter
    print(RID,len(bad),Counter(b[0] for b in bad).most_common(12));json.dump(bad,open(W+'bad_signs.json','w'))
    for b in bad[:int(os.environ.get('SHOW','0'))]:print('  ',b)
