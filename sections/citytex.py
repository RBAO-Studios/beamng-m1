"""Paints the pictures of the city: one atlas (shared/m1_city_b) with house walls, roofs, apartment, office, warehouse and shop fronts and car colours, and tiling walls, roofs, street and car park. All drawn here; shop names are made up."""
import json,numpy as np;from PIL import Image,ImageDraw,ImageFont,ImageFilter
from dds import dds
rng=np.random.default_rng(11);F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',int(s))
C=lambda c,k=1.:tuple(int(max(0,min(255,v*k))) for v in c)
WALL=dict(cream=(198,184,158),brick=(142,84,66),white=(222,220,213),grey=(158,160,161),tan=(178,160,132));ROOF=dict(terra=(152,92,68),grey=(134,139,142),dark=(72,74,78),red=(122,58,50),light=(188,190,188))
S=4096;A=Image.new('RGB',(S,S),(128,128,128));cells={};pos=[0,0,0];G=16
def put(n,im):
    w,h=im.size
    if pos[0]+w+2*G>S:pos[0]=0;pos[1]+=pos[2];pos[2]=0
    assert pos[1]+h+2*G<=S,n
    a=np.pad(np.asarray(im),((G,G),(G,G),(0,0)),mode='edge');A.paste(Image.fromarray(a),(pos[0],pos[1]));x,y=pos[0]+G,pos[1]+G;cells[n]=[(x+.5)/S,1-(y+h-.5)/S,(x+w-.5)/S,1-(y+.5)/S];pos[0]+=w+2*G;pos[2]=max(pos[2],h+2*G)
def noise(im,k=5,blot=7):
    a=np.asarray(im).astype(float);h,w=a.shape[:2];b=np.asarray(Image.fromarray((rng.random((max(2,h//48),max(2,w//48)))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)).astype(float)/255-.5
    return Image.fromarray(np.clip(a+(rng.normal(0,k,(h,w))+b*blot*2)[...,None],0,255).astype(np.uint8))
def glass(d,box,base=(66,86,98),blind=.3):
    x0,y0,x1,y1=box;k=rng.uniform(.7,1.25);d.rectangle(box,fill=C(base,k));h=y1-y0
    d.polygon([(x0,y0),(x0+(x1-x0)*.6,y0),(x0,y0+h*.7)],fill=C(base,k*1.3))
    if rng.random()<blind:d.rectangle((x0,y0,x1,y0+h*rng.uniform(.25,.8)),fill=C((196,192,182),rng.uniform(.75,1)))
def streaks(im,n,c=12):
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(n):x=rng.integers(im.width);y=rng.integers(im.height);d.rectangle((x,y,x+rng.integers(2,7),y+rng.integers(20,140)),fill=(40,38,34,c))
    return im
# house walls: three bays of 3.6 m, one floor of 2.75 m
for n,c in WALL.items():
    for t in range(2):
        im=Image.new('RGB',(660,168),c);d=ImageDraw.Draw(im)
        if n=='brick':
            for y in range(0,168,5):d.line((0,y,660,y),fill=C(c,.86))
        elif n in('white','grey'):
            for y in range(0,168,11):d.line((0,y,660,y),fill=C(c,.84),width=2)
        for b in range(3):
            x=b*220+40
            if b==1 and t==0:d.rectangle((x+20,30,x+84,168),fill=C((92,70,54) if rng.random()<.5 else (60,74,82)));d.rectangle((x+98,36,x+140,110),fill=(228,228,222));glass(d,(x+103,41,x+135,105))
            else:d.rectangle((x-5,35,x+131,119),fill=(232,232,226));glass(d,(x,40,x+60,114));glass(d,(x+66,40,x+126,114));d.rectangle((x-9,119,x+135,125),fill=C(c,.75))
        d.rectangle((0,0,660,9),fill=C(c,.62));put(f'h_{n}_{t}',noise(im))
# roofs
def tiles(c,w,h,corr):
    im=Image.new('RGB',(w,h),c);d=ImageDraw.Draw(im)
    if corr:
        for x in range(0,w,8):d.rectangle((x,0,x+2,h),fill=C(c,.82));d.rectangle((x+4,0,x+5,h),fill=C(c,1.1))
    else:
        for y in range(0,h,14):
            d.rectangle((0,y,w,y+3),fill=C(c,.68))
            for x in range((y//14%2)*9,w,18):d.line((x,y,x,y+14),fill=C(c,.84))
            for x in range(0,w,18):
                if rng.random()<.3:d.rectangle((x+1,y+4,x+16,y+13),fill=C(c,rng.uniform(.88,1.12)))
    return noise(im,4,10)
for n,c in ROOF.items():put('r_'+n,tiles(c,360,252,n in('grey','light')))
def flat(c):
    im=Image.new('RGB',(512,512),c);d=ImageDraw.Draw(im)
    for x in range(0,512,10):d.line((x,0,x,512),fill=C(c,.93))
    for y in(128,300,420):d.rectangle((0,y,512,y+5),fill=C(c,.8))
    for _ in range(7):x,y=rng.integers(30,450,2);d.rectangle((x+4,y+4,x+32,y+26),fill=C(c,.5));d.rectangle((x,y,x+28,y+22),fill=C(c,1.08))
    return noise(streaks(im,20),5,16).resize((360,360),Image.LANCZOS)
put('flat_light',flat((176,178,176)));put('flat_grey',flat((132,134,134)))
# apartment fronts: 8 bays of 4 m, 12 floors of 3.1 m
def apart(c,rail,gl):
    bw,fh=112,84;im=Image.new('RGB',(bw*8,fh*12),c);d=ImageDraw.Draw(im)
    for f in range(12):
        y=f*fh
        for b in range(8):
            x=b*bw
            if b%4 in(0,1,3):              # balcony: shade, sliding doors, rail
                d.rectangle((x+5,y+9,x+bw-5,y+fh),fill=C(c,.42));glass(d,(x+14,y+18,x+56,y+fh-3),(58,76,88),.35);glass(d,(x+60,y+18,x+bw-14,y+fh-3),(58,76,88),.35)
                if rng.random()<.3:q=C((170+60*rng.random(),120+90*rng.random(),90+90*rng.random()));d.rectangle((x+20,y+60,x+34,y+fh),fill=q)
                if gl:
                    d.rectangle((x+3,y+54,x+bw-3,y+fh-2),fill=(128,152,160))
                    for q in range(x+3,x+bw,27):d.line((q,y+54,q,y+fh),fill=(198,204,206),width=2)
                    d.line((x+3,y+54,x+bw-3,y+54),fill=(220,222,222),width=3)
                else:d.rectangle((x+3,y+54,x+bw-3,y+fh),fill=C(rail))
            else:glass(d,(x+22,y+24,x+bw-22,y+66),(62,82,94),.45);d.rectangle((x+18,y+66,x+bw-18,y+70),fill=C(c,.8))
        d.rectangle((0,y,bw*8,y+8),fill=C(c,1.08));d.line((0,y+9,bw*8,y+9),fill=C(c,.5),width=2)
    return noise(streaks(im,60,10),3,6).resize((784,882),Image.LANCZOS)
put('ap_white',apart((226,224,216),(206,204,198),True));put('ap_sand',apart((204,186,156),(176,150,118),False));put('ap_grey',apart((172,176,178),(92,98,104),True));put('ap_brick',apart((150,92,72),(214,210,200),False))
# offices: 8 bays of 3.2 m, 12 floors of 3.5 m
def office(c,g,full):
    bw,fh=80,84;im=Image.new('RGB',(bw*8,fh*12),c);d=ImageDraw.Draw(im)
    for f in range(12):
        for b in range(8):
            x,y=b*bw,f*fh;q=(x+2,y+(20 if full else 26),x+bw-2,y+fh-(1 if full else 12));glass(d,q,g,.22)
            if full:d.rectangle((x+2,y+1,x+bw-2,y+18),fill=C(g,rng.uniform(.5,.62)))
        if not full:d.line((0,f*fh+fh-12,bw*8,f*fh+fh-12),fill=C(c,.7),width=3)
    return noise(im,3,8).resize((560,882),Image.LANCZOS)
put('of_blue',office((150,160,166),(74,110,132),True));put('of_dark',office((70,76,82),(52,66,76),True));put('of_band',office((204,200,190),(64,82,92),False));put('of_green',office((168,178,176),(70,112,110),True))
# warehouses: 24 m by 8 m, one front with roller doors and office, one plain side
def ware(c,front,band):
    im=Image.new('RGB',(1200,400),c);d=ImageDraw.Draw(im)
    for x in range(0,1200,12):d.rectangle((x,0,x+4,400),fill=C(c,.88));d.line((x+8,0,x+8,400),fill=C(c,1.06))
    d.rectangle((0,270,1200,400),fill=(168,164,156))
    for x in range(0,1200,300):d.line((x,270,x,400),fill=(128,124,118),width=3)
    if front:
        d.rectangle((0,0,1200,46),fill=band)
        for x in(60,470):
            d.rectangle((x-8,122,x+268,400),fill=C(c,.55));d.rectangle((x,130,x+260,400),fill=(196,198,198))
            for y in range(130,400,9):d.line((x,y,x+260,y),fill=(160,163,164),width=2)
        d.rectangle((860,190,1150,400),fill=(58,62,66))
        for b in range(4):glass(d,(866+b*71,198,931+b*71,392),(70,92,104),.2)
        d.rectangle((850,172,1160,190),fill=band)
    else:
        for x in range(90,1200,240):glass(d,(x,90,x+110,130),(86,104,112),0)
    return noise(streaks(im,40),4,10).resize((900,300),Image.LANCZOS)
for n,c,b in(('cream',(206,200,182),(60,92,72)),('grey',(158,166,170),(30,70,120)),('blue',(112,134,152),(222,222,216)),('white',(220,222,220),(168,44,36))):put('wf_'+n,ware(c,True,b));put('ws_'+n,ware(c,False,b))
# shop fronts: 4 shops of 6 m, 4.6 m high
names=['CAFE','BAKERY','PHARMACY','TYRES','FURNITURE','GYM','PIZZA','HARDWARE','BOTTLE SHOP','FLOORING','SUSHI','PET FOOD','BARBER','LAUNDRY','SEAFOOD','SURF'];cols=[(176,38,34),(24,74,140),(28,104,66),(226,160,28),(44,46,50),(232,232,226),(12,120,130),(190,84,30)]
for s in range(4):
    im=Image.new('RGB',(1200,230),(196,192,184));d=ImageDraw.Draw(im)
    for b in range(4):
        x=b*300;c=cols[(s*3+b*5)%8];d.rectangle((x+4,76,x+296,230),fill=(52,54,56))
        for q in range(4):glass(d,(x+10+q*71,84,x+75+q*71,224),(88,106,112) if q!=2 else (52,62,68),0);
        for q in range(3):
            if rng.random()<.6:z=x+14+rng.integers(0,220);d.rectangle((z,150,z+36,222),fill=C(cols[rng.integers(8)],rng.uniform(.5,1)))
        d.rectangle((x+2,14,x+298,64),fill=c);t=names[s*4+b];z=40
        while d.textlength(t,font=F(z))>270:z-=2
        d.text((x+150,39),t,font=F(z),fill=(250,250,245) if sum(c)<560 else (40,42,46),anchor='mm');d.rectangle((x,66,x+300,74),fill=(150,150,146))
    put(f'shop_{s}',noise(im,3,4).resize((990,190),Image.LANCZOS))
# plain render for parapets, and car colours
for n,c in WALL.items():put('p_'+n,noise(streaks(Image.new('RGB',(256,128),c),14),4,10))
for n,c in dict(c0=(225,226,226),c1=(232,232,230),c2=(150,154,158),c3=(44,46,50),c4=(150,26,26),c5=(30,62,120),c6=(96,100,104),glass=(34,42,48),tyre=(24,24,25),pole=(160,164,164),conc=(170,167,160)).items():put(n,Image.new('RGB',(40,40),c))
print('atlas used to row',pos[1]+pos[2]);dds('shared/m1_city_b.color.dds',A);json.dump(cells,open('citytex.json','w'))
# tiling pictures, 4 m square: mean near white, the material gives the colour
def tile(n,a):dds(f'shared/m1_{n}_b.color.dds',a.convert('RGB'))
N=1024;im=Image.new('RGB',(N,N),(176,172,166));d=ImageDraw.Draw(im)
for r in range(46):
    for k in range(-1,17):
        x=(k+(r%2)*.5)*N/16;v=rng.uniform(.82,1.1);y=r*N/46
        for o in(0,N) if x<0 else (0,):d.rectangle((x+o+2,y+2,x+o+N/16-2,y+N/46-2),fill=C((228,222,218),v))
tile('brick',noise(im,5,0));im=Image.new('RGB',(N,N),(232,232,230));d=ImageDraw.Draw(im)
for r in range(22):y=r*N/22;d.rectangle((0,y,N,y+7),fill=(150,150,148));d.rectangle((0,y+7,N,y+16),fill=(214,214,212))
tile('board',noise(im,3,0));tile('render',noise(Image.new('RGB',(N,N),(230,229,226)),5,0));im=Image.new('RGB',(512,512),(226,226,226));d=ImageDraw.Draw(im)
for x in range(0,512,16):d.rectangle((x,0,x+4,512),fill=(182,182,182));d.rectangle((x+8,0,x+11,512),fill=(246,246,246))
tile('corr',noise(im,3,0));tile('rooftile',tiles((226,226,226),504,504,False).resize((512,512)))
im=Image.fromarray(np.clip(rng.normal(92,7,(512,512,1))*[1,1,1.02],0,255).astype(np.uint8));d=ImageDraw.Draw(im,'RGBA')     # street: u across, 8 m long
d.rectangle((0,0,14,512),fill=(176,172,162,255));d.rectangle((498,0,512,512),fill=(176,172,162,255));d.rectangle((14,0,34,512),fill=(60,58,54,90));d.rectangle((478,0,498,512),fill=(60,58,54,90))
for _ in range(5):x=rng.integers(60,420);y=rng.integers(0,420);d.rectangle((x,y,x+60,y+80),fill=(58,58,60,110))
tile('street',im);im=Image.fromarray(np.clip(rng.normal(98,6,(1024,1024,1))*[1,1,1.02],0,255).astype(np.uint8));d=ImageDraw.Draw(im,'RGBA')       # car park: 15 m (6 bays) by 18 m (bay, lane, bay)
for k in range(6):
    for y0,y1 in((0,307),(717,1024)):d.rectangle((k*1024/6,y0,k*1024/6+6,y1),fill=(226,226,220,235))
for k in range(12):x=(k+.5)*1024/12;d.ellipse((x-16,120,x+16,170),fill=(50,48,46,70));d.ellipse((x-16,850,x+16,900),fill=(50,48,46,70))
tile('lot',im);A.resize((1024,1024)).save('prev/atlas.png')
