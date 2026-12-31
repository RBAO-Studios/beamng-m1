"""Quick perspective pictures of finished pieces, without the game."""
import sys,json,numpy as np
sys.path.insert(0,'/root/work');OUT=sys.argv[1:];sys.argv=['x','/root/work/mod']
from verify import dae
from PIL import Image,ImageDraw
from common import ground
COL=dict(m1_asphalt=(84,84,90),m1_line=(245,245,245),m1_verge=(150,132,98),m1_concrete=(178,176,170),m1_steel=(150,155,152),m1_wall=(182,166,138),m1_roof=(92,112,100),m1_trim=(66,74,70),m1_door=(40,86,70),m1_glass=(125,148,155),m1_wood=(130,94,60),m1_signblue=(20,70,160),m1_rock=(165,135,100),m1_red=(200,30,30),m1_post=(230,230,225))
R='/root/work/mod';P=json.load(open(R+'/levels/m1_hawkesbury_test/m1_test.json'))['pieces'];TR_=json.load(open('/root/work/trees.json'));C={}
def shot(fn,eye,to,fov=62,W=1280,H=640,reach=260,lod=0,trees=True):
    eye,to=np.array(eye,float),np.array(to,float);f=to-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);k=W/2/np.tan(np.radians(fov/2));T=[];L=np.array([.4,-.5,.77])
    for p in P:
        if p['group'] not in('M1_road','M1_ground','M1_barriers','M1_signs') or abs(p['pos'][0]-eye[0])>600 or abs(p['pos'][1]-eye[1])>600:continue
        if p['shape'] not in C:C[p['shape']]=dae(open(R+p['shape'],'rb').read())
        ks=[q for q in C[p['shape']] if not q.startswith('Colmesh')];V,F,M,_=C[p['shape']][ks[min(lod,len(ks)-1)] if p['name'].startswith('rest') else ks[0]];V=V+p['pos'];c=V[F].mean(1);w=np.linalg.norm(c-eye,axis=1)<reach
        for t,m in zip(V[F[w]],M[w]):T.append((t,m))
    pol=[]
    for t,m in T:
        n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n)+1e-12;d=t-eye
        if n@d[0]>=0:continue
        z=d@f
        q=np.c_[d@r,d@u,z]
        if z.max()<.3:continue
        if z.min()<.3:                                  # clip to the near side
            o=[]
            for i in range(3):
                a,b=q[i],q[(i+1)%3]
                if a[2]>=.3:o.append(a)
                if (a[2]-.3)*(b[2]-.3)<0:s=(.3-a[2])/(b[2]-a[2]);o.append(a+(b-a)*s)
            q=np.array(o)
        x,y=W/2+q[:,0]/q[:,2]*k,H/2-q[:,1]/q[:,2]*k
        if x.max()<0 or x.min()>W or y.max()<0 or y.min()>H:continue
        c=np.array(COL.get(m,(98,104,66) if 'ground' in m else (0,72,152) if 'sign' in m or 'rest' in m and 'site' not in m else (200,60,200)))*(.62+.38*max(0,n@L));s=np.linalg.norm(d,axis=1).mean()
        pol.append((s+(3 if 'ground' in m else 1 if m=='m1_verge' else 0)-(.05 if m=='m1_line' else 0),list(zip(x,y)),tuple(int(v) for v in c)))
    if trees:
        for n,x,y,z0,yaw,s,dd,bush in TR_:
            h=dict(tall=22.5,double=14.7,group=20.3,scraggly=3.8,fluffy=2.5,shrub=3.1)[n]*s;d=np.array([x,y,z0])-eye;z=d@f
            if z<2 or z>reach:continue
            X,Y0,Y1=W/2+d@r/z*k,H/2-(d@u)/z*k,H/2-((d+[0,0,h])@u)/z*k;w_=h*.28/z*k
            if -w_<X<W+w_:pol.append((np.linalg.norm(d),(X-w_,Y1,X+w_,Y0-(Y0-Y1)*(.0 if bush else .3)),(70,88,52)))
    im=Image.new('RGB',(W,H),(178,200,222));dr=ImageDraw.Draw(im)
    for s,q,c in sorted(pol,key=lambda t:-t[0]):
        if len(q)==4 and not isinstance(q[0],tuple):dr.ellipse(q,fill=c)
        elif len(q)>2:dr.polygon(q,fill=c)
    im.save(fn)
if __name__=='__main__':
    shot('/tmp/r1.png',(1284,2555,5.2),(1284,2632,6.6));shot('/tmp/r2.png',(1346,2925,14.5),(1355,2845,9.5));shot('/tmp/r3.png',(1290,2650,8.3),(1274,2636,8.6),fov=75);shot('/tmp/r4.png',(1352,2822,11.8),(1349,2871,11.4),fov=70)
