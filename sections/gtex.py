"""Ground colour pictures of the region, from the model's Sentinel-2 images. Usage: gtex.py ROOT"""
import sys
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
from common import *
from dds import dds
import terrain as TR
from multiprocessing import Pool
OUT=f'{sys.argv[1]}/levels/{LV}/art/textures';import shutil;shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT)
rng=np.random.default_rng(7)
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
from rasterio.features import rasterize;from affine import Affine;import shapely
CANE=[(shapely.Polygon(o['p'][0]),dict(tall=1,short=2).get(o['state'],3 if o['col'][0]>.33 else 4)) for o in (json.load(open(W+'plots.json')) if RID>8 and os.path.exists(W+'plots.json') else [])]   # the cane fields
CITY=None
if RID>=12:
    import city
    _m=city.mask_shapes();CITY=(shapely.STRtree([q[0] for q in _m]),_m)
G=json.load(open(W+'ground_tex.json'));RT=TR.RT
_b=RT.data.min(0)-26000+[CX,CY],RT.data.max(0)+26000+[CX,CY];src=[]
for i,r in enumerate(INFO['bands']):
    if r and r[1]<_b[1][1] and r[1]+r[3]>_b[0][1]:src.append((np.asarray(Image.open(R+f'b{i}.jpg').convert('RGB')),r))
for f in('base','north'):src.append((np.asarray(Image.open(R+f+'.jpg').convert('RGB')),INFO[f]))
def sat(E,N):
    out=np.zeros(E.shape+(3,));done=np.zeros(E.shape,bool)
    for im,(x0,y0,w,h) in src:
        u=(E+CX-x0)/w;v=(N+CY-y0)/h;m=(u>0)&(u<1)&(v>0)&(v<1)&~done
        for c in range(3):out[m,c]=map_coordinates(im[...,c].astype(np.float32)/255.,[(1-v[m])*im.shape[0]-.5,u[m]*im.shape[1]-.5],order=1,mode='nearest')
        done|=m
    return lin(out)
def ground_tex(name,x0,y0,size,px):      # image row 0 = north
    m=(np.arange(px)+.5)/px*size;E,N=np.meshgrid(x0+m,y0+size-m);g=sat(E,N);st=max(1,px//512)
    d=np.kron(RT.query(np.stack([E[::st,::st],N[::st,::st]],-1))[0],np.ones((st,st)))[:px,:px]
    mx,mn=g.max(-1),g.min(-1);sa=(mx-mn)/(mx+.002);ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    forest=ss(.12,.045,g[...,1])*ss(.12,.3,sa);grey=1-ss(.10,.32,sa);k=max(2,int(size/60));a1=fbm(px,px,(max(1,k//6),)*2,4);a2=fbm(px,px,(k,)*2,5)
    gk=g/(1+g.mean(-1)[...,None]*3.2);gm=gk.mean(-1)[...,None];gk=gm+(gk-gm)*.8
    t=((1-forest)*.38*ss(-.1,.3,1-sa))[...,None];col=gk*1.75*(1-t)+c3(.115,.115,.06)*(.7+.6*a2)[...,None]*t+forest[...,None]*c3(.010,.014,.004)
    q=ss(.35,.7,a2)[...,None];scrub=c3(.085,.11,.04)*(1-q)+c3(.205,.175,.095)*q;near=1-ss(40,260,d);t=(grey*.6*near)[...,None];col=col*(1-t)+scrub*t
    t=(.5*near)[...,None];col=col*(1-t)+scrub*(.75+.4*(1-forest))[...,None]*t
    if RID>=8:                           # the green coast around Coffs Harbour, and the cane country
        from lush import lush
        l=lush(N+CY);y=col.mean(-1);green=y[...,None]*(c3(.80,1.48,.44)*(1-q)+c3(1.03,1.42,.48)*q);t=(l*.68)[...,None];col=col*(1-t)+green*t
        t=(l*.62*near*(1-forest*.6))[...,None];col=col*(1-t)+(c3(.062,.128,.026)*(1-q)+c3(.115,.165,.044)*q)*t
    if CANE:
        ra=rasterize([(g_,v_) for g_,v_ in CANE],(px,px),transform=Affine(size/px,0,x0,0,-size/px,y0+size),dtype='int32')if CANE else None
        for v_,c_ in((1,c3(.070,.110,.028)),(2,c3(.085,.125,.038)),(3,c3(.190,.140,.085)),(4,c3(.120,.085,.055))):
            t=((ra==v_)*(.72 if v_<3 else .6))[...,None];col=col*(1-t)+c_*(.8+.4*a2)[...,None]*t
    if CITY and size<9000:               # streets, car parks and yards, averaged from half a pixel
        bx=shapely.box(x0,y0,x0+size,y0+size);w=CITY[0].query(bx)
        if len(w):
            for v_,c_,f_ in((2,c3(.155,.15,.14),.8),(1,c3(.085,.085,.087),.92)):
                L_=[CITY[1][i][0] for i in w if CITY[1][i][1]==v_]
                if not L_:continue
                ra=rasterize(L_,(2*px,2*px),transform=Affine(size/px/2,0,x0,0,-size/px/2,y0+size),dtype='uint8').reshape(px,2,px,2).mean((1,3))
                t=(ra*f_)[...,None];col=col*(1-t)+c_*(.85+.3*a2)[...,None]*t
    col*=(.62+.76*(.5*a2+.5*rng.random((px,px))))[...,None]*(.86+.28*a1)[...,None];dds(f'{OUT}/{name}_b.color.dds',Image.fromarray((np.clip(srgb(col),0,1)*255+.5).astype(np.uint8)))
def one(a):
    global rng
    k,(i,j)=a;rng=np.random.default_rng(abs(hash((k,i,j)))%2**32)
    if k=='near':ground_tex(f'm1_g{RID}_{i}_{j}'.replace('-','m'),i*6144-64,j*6144-64,6272,2048)
    else:ground_tex(f'm1_f{RID}_{i}_{j}'.replace('-','m'),i*16384,j*16384,16384,1024)
if __name__=='__main__':
    jobs=[(k,tuple(v)) for k in('near','far') for v in G[k]]
    with Pool(int(os.environ.get('N','4'))) as p:p.map(one,jobs,chunksize=1)
    print(len(jobs),'ground pictures')
