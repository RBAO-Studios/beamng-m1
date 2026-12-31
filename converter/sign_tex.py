"""Sign list for the section, sign textures and outlines. Usage: sign_tex.py SRC INDEX_JSON   (SRC: the three.js files)"""
import sys,os,json,subprocess,numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import ConvexHull
from common import *
from terrain import RT
SRC,IDX=sys.argv[1:3];os.makedirs('signs/tex',exist_ok=True);S=[]
for s in json.load(open(IDX))['signs']:
    if RT.query([s['x']-CX,s['y']-CY])[0]>400:continue
    if any(q['x']==s['x'] and q['y']==s['y'] for q in S):print('two signs in one place, kept the first; dropped',s['k'],s['s']);continue
    S.append(s)
def dds(fn,im):                          # DXT1 with every smaller size, so the game has nothing to convert
    import io,struct
    w,h=im.size;W,H=w,h;body=b'';k=0;head=None
    while True:
        f=io.BytesIO();im.resize((max(4,w),max(4,h)),Image.BOX).save(f,'DDS',pixel_format='DXT1');b=f.getvalue();head=head or bytearray(b[:128]);body+=b[128:128+max(1,(w+3)//4)*max(1,(h+3)//4)*8];k+=1
        if w==h==1:break
        w,h=max(1,w//2),max(1,h//2)
    struct.pack_into('<I',head,8,0xA1007);struct.pack_into('<I',head,20,W*H//2);struct.pack_into('<I',head,28,k);struct.pack_into('<I',head,108,0x401008);open(fn,'wb').write(bytes(head)+body)
U=[]
for s in S:
    k={a:s[a] for a in('k','t') if s.get(a) is not None}
    if k not in U:U.append(k)
json.dump(S,open('signs/list.json','w'));json.dump(U,open('signs/uniq.json','w'));subprocess.run(['node','signs_faces.js',SRC,'signs/uniq.json','signs'],check=True)
out=[]
for i,f in enumerate(json.load(open('signs/faces.json'))):
    a=np.array(Image.open(f'signs/{i}.png').convert('RGBA')).astype(float);H,W=a.shape[:2];op=a[...,3]>200
    lab,n=nd.label(op);polys=[]
    for q in range(1,n+1):
        y,x=np.where(lab==q)
        if len(x)<60:continue
        h=ConvexHull(np.r_[np.c_[x,y],np.c_[x+1,y],np.c_[x,y+1],np.c_[x+1,y+1]]);p=h.points[h.vertices];assert h.volume/len(x)<1.03,(f['k'],h.volume/len(x))   # every plate is convex
        keep=[p[0]]
        for v in p[1:]:
            if np.hypot(*(v-keep[-1]))>max(W,H)*.004:keep.append(v)
        p=np.array(keep);e=np.roll(p,-1,0)-p;ar=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
        if ar>0:p=p[::-1]                           # picture y runs down, so this is counter-clockwise when seen from the front
        polys.append((p/[W,H]).tolist())
    ix=nd.distance_transform_edt(~op,return_distances=False,return_indices=True);rgb=a[...,:3][tuple(ix)].astype(np.uint8)       # no see-through pixels
    p2=lambda v:int(min(1024,2**np.ceil(np.log2(v))));m='m1_sign_'+f['k'].lower()+('_'+''.join(c for c in str(f['t']).lower() if c.isalnum())[:20] if f.get('t') else '')
    dds(f'signs/tex/{m}_b.color.dds',Image.fromarray(rgb).resize((p2(W),p2(H)),Image.LANCZOS));out.append(dict(f,mat=m,polys=polys))
assert len({o['mat'] for o in out})==len(out);json.dump(out,open('signs/shapes.json','w'));print(len(S),'signs',len(out),'faces',sum(len(o['polys']) for o in out),'plates')
