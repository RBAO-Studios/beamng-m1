"""Procedural textures plus the ground colour, all sized for a 6 GB card."""
import numpy as np,json,os,sys
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
from common import *
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True);rng=np.random.default_rng(7)
def fbm(h,w,f0,octs,gain=.5):           # tiling noise, 0..1, mean .5
    a=np.zeros((h,w));amp=1;tot=0
    for o in range(octs):
        fy,fx=max(1,int(f0[0]*2**o)),max(1,int(f0[1]*2**o))
        if fy>h or fx>w:break
        g=rng.random((fy,fx));y=np.arange(h)/h*fy;x=np.arange(w)/w*fx
        a+=amp*map_coordinates(g,np.meshgrid(y,x,indexing='ij'),order=1,mode='grid-wrap');tot+=amp;amp*=gain
    a/=tot;return np.clip(.5+(a-a.mean())/(a.std()*5),0,1)
srgb=lambda l:np.where(l<=.0031308,l*12.92,1.055*np.clip(l,1e-9,None)**(1/2.4)-.055)
lin=lambda s:np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
def save(n,a):Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{n}',optimize=False);print(n,a.shape)
def nrm(h,k):                            # OpenGL normal map from a tiling height field
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;n=np.stack([-dx,dy,np.ones_like(h)],-1);return n/np.linalg.norm(n,axis=-1)[...,None]*.5+.5
c3=lambda *a:np.array(a)
# asphalt: 7 m (two lanes) across, 14 m along
H,W=2048,1024;grain=rng.random((H,W));grain=.6*grain+.4*gaussian_filter(rng.random((H,W)),1,mode='wrap')*1;f1=fbm(H,W,(4,2),6);f2=fbm(H,W,(64,32),3)
lp_=(np.arange(W)/W*2)%1;wheel=np.exp(-((lp_-.24)/.09)**2)+np.exp(-((lp_-.76)/.09)**2);oil=np.exp(-((lp_-.5)/.1)**2)
b=.099*(.82+.36*f1)*(.9+.2*f2)*(.72+.56*grain)*(1+wheel*.12-oil*.16*(.5+f1));save('m1_asphalt_b.color.png',srgb(b[...,None]*c3(.99,1,1.02)));save('m1_asphalt_nm.normal.png',nrm(gaussian_filter(grain,.7,mode='wrap'),1.1));save('m1_asphalt_r.data.png',np.clip(.86+.1*(grain-.5)-.08*wheel+.04*oil,0,1))
# verge gravel, 4 m tile
g=rng.random((512,512));g=.5*g+.5*gaussian_filter(rng.random((512,512)),1.5,mode='wrap');a=fbm(512,512,(4,4),6)[...,None];col=c3(.21,.175,.12)*(1-a)+c3(.13,.13,.07)*a;save('m1_verge_b.color.png',srgb(col*(.65+.7*g)[...,None]))
# concrete, 4 m tile
a=fbm(512,512,(3,3),7);st=fbm(512,512,(2,40),4);save('m1_concrete_b.color.png',srgb((c3(.40,.385,.35)*(.72+.35*a+.12*rng.random((512,512)))[...,None]*(1-.22*np.clip(st-.55,0,1)*3)[...,None])))
# Hawkesbury sandstone, 24 m wide x 12 m tall, bedding planes and iron stain
n=1024;y=np.arange(n)[:,None]/n;wob=fbm(n,n,(2,2),4);bed=(y*8+(wob-.5)*.6);k=np.floor(bed);fr=bed-k;rs=rng.random(64);tone=rs[(k.astype(int))%8]
grain=.5*fbm(n,n,(32,32),5)+.5*rng.random((n,n));q=c3(.335,.255,.165)*(1-tone[...,None])+c3(.47,.375,.26)*tone[...,None];s1=np.clip((fbm(n,n,(3,3),5)-.5)*4,0,1)[...,None]*.5;q=q*(1-s1)+c3(.40,.215,.10)*s1;s2=np.clip((fbm(n,n,(2,12),5)-.52)*5,0,1)[...,None]*.6;q=q*(1-s2)+c3(.105,.097,.085)*s2
line=np.exp(-(np.minimum(fr,1-fr)/.02)**2)*np.clip((fbm(n,n,(4,4),4)-.3)*3,0,1);x=np.arange(n)[None]/n;jf=(x*4+rs[8+(k.astype(int))%8]+(wob-.5)*.15)%1;joint=np.exp(-(np.minimum(jf,1-jf)/.006)**2)
q=q*((.66+.68*grain)*(1-.6*line)*(1-.5*joint))[...,None];save('m1_rock_b.color.png',srgb(q));save('m1_rock_nm.normal.png',nrm(gaussian_filter(grain*.6-line-joint,1,mode='wrap'),1.0))
# neutral close-up detail for the ground, grey 50 % = no change
def save_dds(n,a):                        # DXT1 with every smaller size, so the game has nothing to convert
    import io,struct
    im=Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8));body=b'';k=0;w=im.width;head=None
    while w>=4:
        f=io.BytesIO();im.resize((w,w),Image.BOX).save(f,'DDS',pixel_format='DXT1');b=f.getvalue();head=head or bytearray(b[:128]);body+=b[128:];k+=1;w//=2
    body+=body[-8:]*2;k+=2
    struct.pack_into('<I',head,8,0xA1007);struct.pack_into('<I',head,20,im.width**2//2);struct.pack_into('<I',head,28,k);struct.pack_into('<I',head,108,0x401008);open(f'{OUT}/{n}','wb').write(bytes(head)+body);print(n,k,'sizes')
d=np.clip(.5+.20*(fbm(1024,1024,(24,24),5)-.5)+.12*(rng.random((1024,1024))-.5),0,1);save_dds('m1_ground_detail3.data.dds',np.repeat(d[...,None],3,2))
# ground colour from the model's Sentinel-2 images
src=[(np.asarray(Image.open(R+f).convert('RGB'))/255.,r) for f,r in(('b2.jpg',INFO['bands'][2]),('b3.jpg',INFO['bands'][3]),('base.jpg',INFO['base']))]
def sat(E,N):
    out=np.zeros(E.shape+(3,));done=np.zeros(E.shape,bool)
    for im,(x0,y0,w,h) in src:
        u=(E+CX-x0)/w;v=(N+CY-y0)/h;m=(u>0)&(u<1)&(v>0)&(v<1)&~done
        for c in range(3):out[m,c]=map_coordinates(im[...,c],[(1-v[m])*im.shape[0]-.5,u[m]*im.shape[1]-.5],order=1,mode='nearest')
        done|=m
    assert done.all();return lin(out)
from scipy.spatial import cKDTree
rt=[]
for ci,a,b in((0,S0,S1),(1,487860.,497980.)):s=np.arange(a,b,8.);rt.append(at(chains[ci],s,0*s)[:,:2])
RT=cKDTree(np.concatenate(rt))
def ground_tex(name,x0,y0,size,px):      # image row 0 = north
    m=(np.arange(px)+.5)/px*size;E,N=np.meshgrid(x0+m,y0+size-m);g=sat(E,N);st=max(1,px//512)
    d=np.kron(RT.query(np.stack([E[::st,::st],N[::st,::st]],-1))[0],np.ones((st,st)))[:px,:px]
    mx,mn=g.max(-1),g.min(-1);sa=(mx-mn)/(mx+.002);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    forest=ss(.12,.045,g[...,1])*ss(.12,.3,sa);grey=1-ss(.10,.32,sa);k=max(2,int(size/60));a1=fbm(px,px,(max(1,k//6),)*2,4);a2=fbm(px,px,(k,)*2,5)
    gk=g/(1+g.mean(-1)[...,None]*3.2);gm=gk.mean(-1)[...,None];gk=gm+(gk-gm)*.8
    t=((1-forest)*.38*ss(-.1,.3,1-sa))[...,None];col=gk*1.75*(1-t)+c3(.115,.115,.06)*(.7+.6*a2)[...,None]*t+forest[...,None]*c3(.010,.014,.004)
    q=ss(.35,.7,a2)[...,None];scrub=c3(.085,.11,.04)*(1-q)+c3(.205,.175,.095)*q;near=1-ss(40,260,d);t=(grey*.6*near)[...,None];col=col*(1-t)+scrub*t
    t=(.5*near)[...,None];col=col*(1-t)+scrub*(.75+.4*(1-forest))[...,None]*t
    col*=(.62+.76*(.5*a2+.5*rng.random((px,px))*1.0))[...,None]*(.86+.28*a1)[...,None];save(name,srgb(col))
for j in range(3):ground_tex(f'm1_ground_{j}_b.color.png',-2176,-6144-128+4096*j,4352,2048)
ground_tex('m1_ground_far_b.color.png',-8192,-8192,16384,2048)
json.dump(dict(near=[[-2176,-6272+4096*j,4352] for j in range(3)],far=[-8192,-8192,16384]),open('/root/work/ground_tex.json','w'))
