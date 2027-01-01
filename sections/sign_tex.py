"""Sign list for the section, sign textures and outlines. Usage: sign_tex.py SRC INDEX_JSON   (SRC: the three.js files)"""
import sys,os,json,subprocess,numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import ConvexHull
from common import *
import hashlib
from dds import dds
SRC=sys.argv[1];os.makedirs('signs/tex',exist_ok=True);U=[]
def need(k,t=None):
    u=dict(k=k) if t is None else dict(k=k,t=t)
    if u not in U:U.append(u)
for s in I['signs']:
    T=s.get('t')
    if s['m']=='qgan':
        if T['lim']:need('vsl',T['lim'])
        if T['g']:need('qgf',T['g'])
    elif s['m'] in('tgan','vgan','tsig','tins','crown','portb'):
        if s['m'] in('tgan','vgan') or s['m']=='tins' and not T.get('msg'):need('vsl',T['lim'])
        if s['m'] in('tgan','portb'):need('ledm',T['msg'])
        if s['m']=='tins':need('leds',T['msg']) if T.get('msg') else need('larr',0)
        if s['m']=='tsig':need('lamps3',0)
        if s['m']=='crown':need('crownp',0)
    else:need(s['k'],T)
json.dump(U,open('signs/uniq.json','w'));subprocess.run(['node','signs_faces.js',SRC,'signs/uniq.json','signs'],check=True)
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
    p2=lambda v:int(min(1024,2**np.ceil(np.log2(v)-.4)));m='m1_sign_'+f['k'].lower()+('_'+''.join(c for c in str(f['t']).lower() if c.isalnum())[:20]+'_'+hashlib.md5(json.dumps(f['t']).encode()).hexdigest()[:4] if f.get('t') else '')
    dds(f'signs/tex/{m}_b.color.dds',Image.fromarray(rgb).resize((p2(W),p2(H)),Image.LANCZOS));out.append(dict(f,mat=m,polys=polys))
# rest area signs, drawn here because the model has none: white on blue
from PIL import ImageDraw,ImageFont
FT=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',s)
def rest(k,w,h,lines,arrow=None,col=(0,72,152)):
    im=Image.new('RGB',(1024,int(1024*h/w)),(255,255,255));d=ImageDraw.Draw(im);W,H=im.size;d.rounded_rectangle((12,12,W-13,H-13),30,fill=col)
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
    m='m1_sign_'+k.lower();p2=lambda v:int(min(1024,2**np.ceil(np.log2(v)-.4)));dds(f'signs/tex/{m}_b.color.dds',im.resize((p2(W),p2(H)),Image.LANCZOS));im.save(f'signs/{k}.png');out.append(dict(k=k,fw=w,fh=h,mat=m,polys=[[[0,1],[1,1],[1,0],[0,0]]]))
rest('restahead',3.6,2.1,[('REST AREA',.5,.24,150),('NEXT EXIT',.5,.80,112),('P',.38,.52,120),('T',.62,.52,120)])
rest('svcahead',3.6,2.6,[('SERVICE CENTRE',.5,.2,112),('FUEL  FOOD',.5,.42,104),('P',.38,.63,112),('T',.62,.63,112),('NEXT EXIT',.5,.86,100)])
rest('restturn',2.4,1.5,[('REST AREA',.5,.27,160),('P',.2,.68,170),('T',.45,.68,170)],(.77,.68,260,-np.pi/4))
rest('restturnL',2.4,1.5,[('REST AREA',.5,.27,160),('P',.55,.68,170),('T',.8,.68,170)],(.23,.68,260,-3*np.pi/4))
rest('restp',.9,1.1,[('P',.5,.36,420),('2 km/h' if 0 else 'TOILETS',.5,.83,170)])
rest('endmap',9.,3.6,[('END OF THE MAP',.5,.24,98),('Bald Hills, Brisbane',.5,.53,76),('Wahroonga, Sydney  908 km',.5,.79,62)],col=(0,105,62))   # the northern end
rest('endsoon',4.2,2.,[('MAP ENDS',.5,.32,160),('500 m',.5,.70,160)],col=(0,105,62))
assert len({o['mat'] for o in out})==len(out);json.dump(out,open('signs/shapes.json','w'));print(len(out),'faces',sum(len(o['polys']) for o in out),'plates')
