"""Quick perspective pictures of finished pieces, without the game. Usage: REGION=n shot.py ROOT OUT.png chain s lateral height look_ahead [fov] [reach]"""
import sys,re;from PIL import Image,ImageDraw
from common import *
from verify import dae
COL=dict(m1_asphalt=(84,84,90),m1_line=(245,245,245),m1_verge=(150,132,98),m1_concrete=(178,176,170),m1_steel=(150,155,152),m1_wall=(182,166,138),m1_roof=(92,112,100),m1_trim=(66,74,70),m1_door=(40,86,70),m1_glass=(125,148,155),m1_wood=(130,94,60),m1_signblue=(20,70,160),m1_rock=(165,135,100),m1_red=(200,30,30),m1_post=(230,230,225),m1_tunnel=(120,118,112),m1_shotcrete=(150,140,128),m1_lamp=(255,250,220),m1_dark=(30,30,32),m1_sign_back=(120,125,130),m1_brand=(200,60,40))
_S=None;_C={}
def shot(root,fn,eye,to,fov=65,Wd=1280,Ht=640,reach=260,trees=True):
    global _S
    B=f'{root}/levels/{LV}'
    if _S is None:_S=[json.loads(l) for d in os.listdir(B+'/main/MissionGroup') if d.startswith('M1_') for l in open(f'{B}/main/MissionGroup/{d}/items.level.json')]
    eye,to=np.array(eye,float),np.array(to,float);f=to-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);k=Wd/2/np.tan(np.radians(fov/2));Lt=np.array([.4,-.5,.77]);pol=[]
    for p in _S:
        if p['__parent']=='M1_far' or abs(p['position'][0]-eye[0])>reach+400 or abs(p['position'][1]-eye[1])>reach+400:continue
        q=p['shapeName']
        if q not in _C:_C[q]=dae(root+q)
        g=_C[q];V,F,M,_=g[[x for x in g if not x.startswith('Colmesh')][0]];V=V+p['position'];T=V[F];c=T.mean(1);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;w=(np.linalg.norm(c-eye,axis=1)<reach)&(((T-eye)@f).max(1)>.3);dbl=np.isin(M,['m1_steel','m1_tunnel','m1_shotcrete','m1_lamp']);w&=(((T[:,0]-eye)*n).sum(1)<0)|dbl
        for t,m,nn in zip(T[w],M[w],n[w]):
            d=t-eye;q3=np.c_[d@r,d@u,d@f]
            if q3[:,2].min()<.3:
                o=[]
                for i in range(3):
                    a,b=q3[i],q3[(i+1)%3]
                    if a[2]>=.3:o.append(a)
                    if (a[2]-.3)*(b[2]-.3)<0:s=(.3-a[2])/(b[2]-a[2]);o.append(a+(b-a)*s)
                q3=np.array(o)
            x,y=Wd/2+q3[:,0]/q3[:,2]*k,Ht/2-q3[:,1]/q3[:,2]*k
            if x.max()<0 or x.min()>Wd or y.max()<0 or y.min()>Ht:continue
            cc=np.array(COL.get(m,(98,110,66) if m[:4] in('m1_g','m1_f') else (30,120,70) if 'sign' in m else (200,60,200)))*(.62+.38*abs(nn@Lt));s=np.linalg.norm(d,axis=1).mean();pol.append((s+(3 if m[:4]=='m1_g' else 1 if m=='m1_verge' else 0)-(.05 if m=='m1_line' else 0),list(zip(x,y)),tuple(int(v) for v in cc)))
    if trees and os.path.exists(W+'trees.npz'):
        z=np.load(W+'trees.npz');P=z['P'];w=np.where((np.abs(P[:,:2]-eye[:2])<reach).all(1))[0];H=dict(tall=22.5,double=14.7,group=20.3,scraggly=3.8,fluffy=2.5,shrub=3.1)
        for i in w:
            h=H.get(str(z['n'][i]),8)*z['s'][i];d=P[i]-eye;zz=d@f
            if zz<2:continue
            X,Y0,Y1=Wd/2+d@r/zz*k,Ht/2-(d@u)/zz*k,Ht/2-((d+[0,0,h])@u)/zz*k;w_=h*.28/zz*k
            if -w_<X<Wd+w_:pol.append((np.linalg.norm(d),(X-w_,Y1,X+w_,Y0-(Y0-Y1)*(.0 if z['bush'][i] else .3)),(70,88,52)))
    im=Image.new('RGB',(Wd,Ht),(178,200,222));dr=ImageDraw.Draw(im)
    for s,q,c in sorted(pol,key=lambda t:-t[0]):
        if not isinstance(q[0],tuple):dr.ellipse(q,fill=c)
        elif len(q)>2:dr.polygon(q,fill=c)
    im.save(fn)
if __name__=='__main__':
    root,fn,ci,s,la,h,ah=sys.argv[1:8];c=chains[int(ci)];s=float(s);a=at(c,s,float(la),float(h));b=at(c,s+float(ah),float(la),float(h)*.8);shot(root,fn,a,b,*[float(v) for v in sys.argv[8:9]],reach=float(sys.argv[9]) if len(sys.argv)>9 else 260)
