"""Picture of a section for the game's level list: satellite colours, the route, places. Usage: section_preview.py OUT.jpg"""
import sys
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import map_coordinates
from common import *
Image.MAX_IMAGE_PIXELS=None
def draw(out):
    w,h=1280,720;P=np.concatenate([np.c_[c['x'],c['y']][int(a/4):int(b/4)] for c,a,b in((chains[0],S0,S1),)]);lo,hi=P.min(0),P.max(0);m=max((hi[1]-lo[1])/(h*.80),(hi[0]-lo[0])/(w*.5));mid=(lo+hi)/2;mid=mid-[w*.17*m,0]
    E,N=np.meshgrid(mid[0]+(np.arange(w)-w/2)*m,mid[1]-(np.arange(h)-h/2)*m);g=np.zeros((h,w,3));done=np.zeros((h,w),bool)
    for f in('north','base'):
        x0,y0,a,b=INFO[f];im=np.asarray(Image.open(R+f+'.jpg').convert('RGB'));u,v=(E+CX-x0)/a,(N+CY-y0)/b;k=(u>0)&(u<1)&(v>0)&(v<1)&~done
        for c in range(3):g[k,c]=map_coordinates(im[...,c].astype(np.float32),[(1-v[k])*im.shape[0]-.5,u[k]*im.shape[1]-.5],order=1,mode='nearest')
        done|=k
    g=np.where(done[...,None],g*1.15+8,[72,77,61]);sh=np.clip(1-np.arange(w)/620,0,1)[None,:,None]*.75;g=g*(1-sh)+np.array([12,20,24])*sh
    I=Image.fromarray(np.clip(g,0,255).astype(np.uint8)).resize((w*2,h*2),3);d=ImageDraw.Draw(I);T=lambda q:[tuple(p) for p in (((np.asarray(q)[:,:2]-mid)/m*[1,-1]+[w/2,h/2])*2).tolist()];F=lambda n,s:ImageFont.truetype(f'/usr/share/fonts/opentype/inter/InterDisplay-{n}.otf',s*2)
    c=chains[0];d.line(T(np.c_[c['x'],c['y']][::15]),fill=(200,205,210),width=5,joint='curve');d.line(T(P[::8]),fill=(10,60,40),width=20,joint='curve');d.line(T(P[::8]),fill=(255,205,60),width=11,joint='curve')
    a,b=RG['title'].split(' to ')
    for q,n in((P[0],a),(P[-1],b)):x,y=T([q])[0];d.ellipse([x-14,y-14,x+14,y+14],fill='white',outline=(10,60,40),width=5);d.text((x+30,y),n,font=F('Bold',20),fill='white',anchor='lm',stroke_width=5,stroke_fill=(15,30,28))
    d.rounded_rectangle([88,100,88+230,100+110],22,fill=(0,105,62),outline='white',width=6);d.text((88+115,155),'M1' if RID<3 else 'A1',font=F('Bold',36),fill='white',anchor='mm')
    d.text((88,300),f'Section {RID} of 8',font=F('Regular',24),fill=(215,225,222));d.text((88,370),a+' to',font=F('Bold',38),fill='white');d.text((88,470),b,font=F('Bold',38),fill='white');d.text((88,600),f'{(S1-S0)/1000:.0f} km each way, true to size',font=F('Regular',20),fill=(215,225,222))
    I.resize((w,h),1).save(out,quality=88)
if __name__=='__main__':draw(sys.argv[1])
