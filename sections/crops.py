"""Rows of bananas and blueberries and the nets over them, as pictures on light shapes. Usage: REGION=8 crops.py OUT   (after cards.py, writes crops_8.json)"""
import sys,glob,shapely
from common import *
import terrain as TR
from dae import Mesh,write
from lush import plots,rowspace,surface,REAL
OUT=sys.argv[1];B=f'{OUT}/levels/m1_unbroken';SH=f'{B}/art/shapes/r{RID}';rng=np.random.default_rng(3);surf=surface();TILE=128.;MAT='m1_treecards_g'
for f in glob.glob(SH+'/crop*.dae'):os.remove(f)
M={}                                      # (kind of piece, tile) -> [all rows, every other row]
def cellv(r):return 1-(r+1)/4+.002,1-r/4-.002
def put(kind,p,zt,uv,both,n=(0,0,1.)):    # a quad from ground points a b and heights over them
    k=(kind,*np.floor(np.mean([q[:2] for q in p],0)/TILE).astype(int).tolist());m=M.setdefault(k,[Mesh(),Mesh()])
    for q in m[:2 if both else 1]:
        q.quad(p,MAT,uv,n);q.quad([p[1],p[0],p[3],p[2]],MAT,[uv[1],uv[0],uv[3],uv[2]],n)
def lines(g,e,f,c,step):                  # rows: pieces of straight lines inside the plot
    v=(np.array(g.exterior.coords)-c)@np.c_[e,f];lo,hi=v.min(0),v.max(0)
    for i,y in enumerate(np.arange(lo[1]+step/2,hi[1],step)):
        l=shapely.intersection(g,shapely.LineString([c+e*(lo[0]-5)+f*y,c+e*(hi[0]+5)+f*y]))
        for s in getattr(l,'geoms',[l]):
            if s.geom_type=='LineString' and s.length>3:yield i,np.array(s.coords[0]),np.array(s.coords[-1])
def cut(a,b,L):
    n=max(1,round(np.hypot(*(b-a))/L));return [a+(b-a)*t for t in np.linspace(0,1,n+1)]
cnt=dict(banana=0,berry=0,net=0)
for kind,g,dmin in plots():
    e=rowspace(g);f=np.array([-e[1],e[0]]);c=np.array(g.centroid.coords[0]);cnt[kind]+=1
    if kind=='banana':
        lo,hi=cellv(2)
        for i,a,b in lines(g,e,f,c,3.6):
            q=cut(a,b,8.);z=surf(np.array(q));near=TR.RT.query(np.array(q))[0]-12
            for j in range(len(q)-1):
                h=rng.uniform(3.6,4.5);u=.5*rng.integers(2)+.002;u=(u,u+.496) if rng.random()<.5 else (u+.496,u);kn='cropnear' if near[j:j+2].min()<REAL else 'crop';w=rng.uniform(-.4,.4,2)[:,None]*f;p,r=q[j]+w[0],q[j+1]+w[1]
                put(kn,[[*p,z[j]-.25],[*r,z[j+1]-.25],[*r,z[j+1]+h],[*p,z[j]+h]],0,[(u[0],lo),(u[1],lo),(u[1],hi),(u[0],hi)],i%2==0)
                if (i+j)%2==0:             # and one across, for the view along the row
                    m=(p+r)/2;s,t=m-f*4,m+f*4;zz=surf(np.array([s,t]))
                    if shapely.contains_xy(g,*s) and shapely.contains_xy(g,*t):put(kn,[[*s,zz[0]-.25],[*t,zz[1]-.25],[*t,zz[1]+h],[*s,zz[0]+h]],0,[(u[0],lo),(u[1],lo),(u[1],hi),(u[0],hi)],(i+j)%4==0)
    elif kind=='berry':
        lo,hi=cellv(3)
        for i,a,b in lines(g,e,f,c,3.):
            q=cut(a,b,8.);z=surf(np.array(q))
            for j in range(len(q)-1):
                h=rng.uniform(1.45,1.8);p,r=q[j],q[j+1];m=(p+r)/2;zm=(z[j]+z[j+1])/2
                for a1,b1,z1,z2 in((p,m,z[j],zm),(m,r,zm,z[j+1])):
                    u=(.002,.248) if rng.random()<.5 else (.248,.002)
                    for sd in(-1,1):put('crop',[[*(a1+f*sd*.65),z1-.1],[*(b1+f*sd*.65),z2-.1],[*(b1+f*sd*.12),z2+h],[*(a1+f*sd*.12),z1+h]],0,[(u[0],lo),(u[1],lo),(u[1],hi),(u[0],hi)],i%2==0)
    else:
        lo,hi=cellv(3);cu=lo+(hi-lo)*.6;H=lambda y:3.5+.8*(y%2)   # roof goes up and down every 6 m
        rows={}
        top=lambda p:np.max([surf(p+o) for o in np.array([[0,0],[3,0],[-3,0],[0,3],[0,-3]])],0)   # the net passes over every bump
        for i,a,b in lines(g,e,f,c,6.):
            pt=np.array(cut(a,b,7.));z=top(pt)+4.9
            for sd in(-1,1):
                ed=pt+f*sd*3;ze=top(ed)+4.2
                for j in range(len(pt)-1):put('crop',[[*pt[j],z[j]],[*pt[j+1],z[j+1]],[*ed[j+1],ze[j+1]],[*ed[j],ze[j]]],0,[(.252,cu+.02),(.498,cu+.02),(.498,cu+.075),(.252,cu+.075)],True)
        for a,b in zip(np.array(g.exterior.coords)[:-1],np.array(g.exterior.coords)[1:]):
            if np.hypot(*(b-a))<.5:continue
            q=np.array(cut(a,b,8.));o=np.array([(b-a)[1],-(b-a)[0]])/np.hypot(*(b-a));o=o if not shapely.contains_xy(g,*((a+b)/2+o*.5)) else -o;ft=q+o*1.1;z,zf=top(q)+.6,surf(ft)
            for j in range(len(q)-1):put('crop',[[*ft[j],zf[j]-.3],[*ft[j+1],zf[j+1]-.3],[*q[j+1],z[j+1]+4.0],[*q[j],z[j]+4.0]],0,[(.252,lo),(.498,lo),(.498,cu-.01),(.252,cu-.01)],True)
rows=[];tris=0
for (kind,i,j),(A,B2) in M.items():
    o=np.array([(i+.5)*TILE,(j+.5)*TILE,0]);n=f'{kind}_{i}_{j}'.replace('-','m');a,b=A.done(o),B2.done(o);tris+=len(a[1]);write(f'{SH}/{n}.dae',[('crop_a90',a)]+([('crop_a3',b)] if b else []));rows.append(dict(name=n,kind='strip' if kind=='cropnear' else 'trees',pos=o.tolist(),r=TILE/2))
json.dump(rows,open(f'{B}/crops_{RID}.json','w'));print(cnt,len(rows),'shapes',tris,'triangles')

# banana plants for beside the road: arching leaves, further off a picture on two planes
D=f'{B}/art/shapes/plants';os.makedirs(D,exist_ok=True);v3,v4=cellv(3)
def plant(H,L,wd,nl,young):
    m=Mesh();r=.13*H/2.4 if not young else .07
    for k in range(4):
        a,b=k*np.pi/2,(k+1)*np.pi/2;p,q=np.array([np.cos(a),np.sin(a)]),np.array([np.cos(b),np.sin(b)]);m.quad([[*p*r*1.25,-.3],[*q*r*1.25,-.3],[*q*r*.7,H],[*p*r*.7,H]],MAT,[(.80,v3),(.95,v3),(.95,v4),(.80,v4)],(*((p+q)*.5),.6))
    for k in range(nl):
        a=k*2.4+rng.uniform(-.2,.2);d=np.array([np.cos(a),np.sin(a),0]);s=np.array([-d[1],d[0],0]);up=rng.uniform(.75,1.2)*(1.15-.55*k/nl);l=L*rng.uniform(.88,1.1);p=np.array([0,0,H-.12*(k%3)]);pts=[p];th=up
        for i in range(4):p=p+l/4*(d*np.cos(th)+np.array([0,0,np.sin(th)]));pts.append(p);th-=(.52 if i else .3)*rng.uniform(.9,1.15)
        for i in range(4):
            u0,u1=.502+.246*i/4,.502+.246*(i+1)/4;fo=np.array([0,0,-.12*wd])     # a slight fold along the middle
            for sd in(1,-1):
                w=s*sd*wd/2;vm,ve=(v3+v4)/2,(v3 if sd>0 else v4);q=[pts[i],pts[i+1],pts[i+1]+w+fo,pts[i]+w+fo];uv=[(u0,vm),(u1,vm),(u1,ve),(u0,ve)];nn=np.array([d[0]*.25+s[0]*sd*.2,d[1]*.25+s[1]*sd*.2,1.]);nn/=np.linalg.norm(nn);m.quad(q,MAT,uv,nn);m.quad([q[1],q[0],q[3],q[2]],MAT,[uv[1],uv[0],uv[3],uv[2]],nn)
    return m
def cross(h,w):
    m=Mesh();lo,hi=cellv(2)
    for a in(0,np.pi/2):
        d=np.array([np.cos(a),np.sin(a)])*w/2
        for s_ in(1,-1):e_=d*s_;u=(.004,.248)[::s_];m.quad([[*-e_,-.2],[*e_,-.2],[*e_,h],[*-e_,h]],MAT,[(u[0],lo),(u[1],lo),(u[1],hi),(u[0],hi)],(0,0,1.))
    return m
for n,H,L,wd,nl,y,cw in(('m1_banana',2.5,2.5,.72,9,0,3.4),('m1_banana_young',1.25,1.6,.48,7,1,2.)):
    a=plant(H,L,wd,nl,y);write(f'{D}/{n}.dae',[(n+'_a45',a.done()),(n+'_far_a2',cross(4.1 if not y else 2.4,cw).done())]);print(n,len(a.done()[1]),'triangles')
# road pieces of the green part with grass creeping over the gravel edge
from lush import lush
O=[(o['name'],o['pos']) for o in json.load(open(W+'build_road.json'))['objs']];k=0
for f in glob.glob(SH+'/road_*.dae'):os.remove(f)
for n,pos in O:
    l=lush(pos[1]+CY);t=open(f'{HERE}/{"out"}/levels/{LV}/art/shapes/{n}.dae').read()
    if l>.25 and 'm1_verge' in t:open(f'{SH}/{n}.dae','w',newline='\n').write(t.replace('m1_verge','m1_verge_g' if l>.66 else 'm1_verge_m'));k+=1
print(k,'road pieces with green edges')
