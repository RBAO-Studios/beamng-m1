"""Sign list for the section, sign textures and outlines. Usage: sign_tex.py SRC INDEX_JSON   (SRC: the three.js files)"""
import sys,os,json,subprocess,numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import ConvexHull
from common import *
from terrain import RT
from dds import dds
SRC,IDX=sys.argv[1:3];os.makedirs('signs/tex',exist_ok=True);S=[]
for s in json.load(open(IDX))['signs']:
    if RT.query([s['x']-CX,s['y']-CY])[0]>400:continue
    if any(q['x']==s['x'] and q['y']==s['y'] for q in S):print('two signs in one place, kept the first; dropped',s['k'],s['s']);continue
    S.append(s)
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
# rest area signs, drawn here because the model has none: white on blue
import sites
from PIL import ImageDraw,ImageFont
FT=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',s)
def rest(k,w,h,lines,arrow=None):
    im=Image.new('RGB',(1024,int(1024*h/w)),(255,255,255));d=ImageDraw.Draw(im);W,H=im.size;d.rounded_rectangle((12,12,W-13,H-13),30,fill=(0,72,152))
    for txt,x,y,s in lines:
        if txt in('P','T'):                      # parking and toilets
            d.rounded_rectangle((x*W-s*.6,y*H-s*.6,x*W+s*.6,y*H+s*.6),14,fill=(255,255,255))
            if txt=='P':d.text((x*W,y*H),'P',font=FT(s),fill=(0,72,152),anchor='mm')
            else:
                for q,f in((-.27,0),(.27,1)):
                    cx=x*W+q*s;cy=y*H;d.ellipse((cx-s*.1,cy-s*.5,cx+s*.1,cy-s*.3),fill=(0,72,152));d.polygon([(cx-s*(.08 if f else .17),cy-s*.27),(cx+s*(.08 if f else .17),cy-s*.27),(cx+s*(.24 if f else .12),cy+s*.15),(cx-s*(.24 if f else .12),cy+s*.15)],fill=(0,72,152))
                    for e in(-.06,.06):d.rectangle((cx+(e-.04)*s,cy+s*.1,cx+(e+.04)*s,cy+s*.5),fill=(0,72,152))
                d.rectangle((x*W-3,y*H-s*.5,x*W+3,y*H+s*.5),fill=(0,72,152))
        else:d.text((x*W,y*H),txt,font=FT(s),fill=(255,255,255),anchor='mm')
    if arrow:
        x,y,s,g=arrow;c,z=np.cos(g),np.sin(g);P=[(-.5,-.09),(.08,-.09),(.08,-.3),(.5,0),(.08,.3),(.08,.09),(-.5,.09)];d.polygon([(x*W+s*(a*c-b*z),y*H+s*(a*z+b*c)) for a,b in P],fill=(255,255,255))
    m='m1_sign_'+k.lower();p2=lambda v:int(min(1024,2**np.ceil(np.log2(v))));dds(f'signs/tex/{m}_b.color.dds',im.resize((p2(W),p2(H)),Image.LANCZOS));im.save(f'signs/{k}.png');out.append(dict(k=k,fw=w,fh=h,mat=m,polys=[[[0,1],[1,1],[1,0],[0,0]]]))
rest('restahead',3.6,2.1,[('REST AREA',.5,.24,150),('NEXT EXIT',.5,.80,112),('P',.38,.52,120),('T',.62,.52,120)])
rest('restturn',2.4,1.5,[('REST AREA',.5,.27,160),('P',.2,.68,170),('T',.45,.68,170)],(.77,.68,260,-np.pi/4))
rest('restturnL',2.4,1.5,[('REST AREA',.5,.27,160),('P',.55,.68,170),('T',.8,.68,170)],(.23,.68,260,-3*np.pi/4))
rest('restp',.9,1.1,[('P',.5,.36,420),('2 km/h' if 0 else 'TOILETS',.5,.83,170)])
for k,ci,s_,sd in sites.SIGNS:
    c=chains[ci];p=at(c,s_,sd*sites.edge0(c,sd,s_));n=np.array([lp(c,'nx',s_),lp(c,'ny',s_)]);n=n/np.hypot(*n);t_=np.array([-n[1],n[0]]);n=n*sd
    S.append(dict(k=k,m='post',x=float(p[0]+CX),y=float(p[1]+CY),h=float(p[2]),nx=float(n[0]),ny=float(n[1]),tx=float(t_[0]),ty=float(t_[1]),r=0,w=3,c=ci,s=s_))
json.dump(S,open('signs/list.json','w'))
assert len({o['mat'] for o in out})==len(out);json.dump(out,open('signs/shapes.json','w'));print(len(S),'signs',len(out),'faces',sum(len(o['polys']) for o in out),'plates')
