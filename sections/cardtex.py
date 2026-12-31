"""Paints the picture trees: 8 different clumps of gum trees, 4 across and 2 down, with a see-through background. Usage: cardtex.py OUT (without _b.color.dds)"""
import sys,io,struct,numpy as np
from PIL import Image,ImageDraw,ImageFilter
S=512;Q=2;rng=np.random.default_rng(11)
def clump(tall):
    n=S*Q;im=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(im)
    def leaves(cx,cy,rx,ry,m,tone,lo=.35):          # a ball of leaves, lit from above
        a=rng.uniform(0,2*np.pi,m);r=np.sqrt(rng.random(m));x=cx+rx*r*np.cos(a);y=cy+ry*r*np.sin(a);o=np.argsort(-y+rng.normal(0,ry*.5,m))
        for i in o:
            up=.5-(y[i]-cy)/(2*ry);b=(lo+(1-lo)*np.clip(up,0,1))*tone*rng.uniform(.75,1.2);s=rng.uniform(3,8.5)*Q/2;g=rng.uniform(-.06,.06)
            c=tuple(int(np.clip(v*b,0,1)*255) for v in(.43+g,.47,.27-g*.5));e=rng.uniform(.4,1.);d.ellipse([x[i]-s,y[i]-s*e,x[i]+s,y[i]+s*e],fill=c+(255,))
    k=rng.integers(5,8);xs=np.sort(np.linspace(.16,.84,k)+rng.uniform(-.05,.05,k))*n;order=rng.permutation(k)
    for q in range(64):v=rng.random();leaves(rng.uniform(.07,.93)*n,n*(.98-.36*v),n*.07,n*.05,150,.40+.16*v,.55)   # dark growth underneath, so that nothing shines through
    for r,i in enumerate(order):
        tone=.62+.38*(r+1)/k;top=n*(1-tall*rng.uniform(.62,.985));x=xs[i];lean=rng.uniform(-.04,.04)*n;w=rng.uniform(5,8)*Q/2*1.4;c=int(150*tone)
        d.line([(x-lean,n),(x-lean*.4,n*.7),(x,top+n*.22)],fill=(int(c*.86),int(c*.88),int(c*.90),255),width=int(w*1.6))
        h=n-top
        for b in range(rng.integers(26,38)):
            t=rng.random();cy=top+n*.03+t*h*.62;spread=n*(.012+.085*np.sin(np.pi*min(1,.04+t*.9))**.8);cx=x+rng.uniform(-1,1)*spread
            if rng.random()<.6:d.line([(x,min(n,cy+n*.09)),(cx,cy)],fill=(int(c*.8),int(c*.74),int(c*.64),255),width=int(w*.6))
            leaves(cx,cy,n*rng.uniform(.024,.046),n*rng.uniform(.026,.05),95,tone*(1.02-.25*t))
    d.rectangle([0,0,n*.012,n],fill=(0,0,0,0));d.rectangle([n*.988,0,n,n],fill=(0,0,0,0));d.rectangle([0,0,n,n*.01],fill=(0,0,0,0))
    a=np.asarray(im,float)/255;p=a[...,:3]*a[...,3:];f=lambda v:v.reshape(S,Q,S,Q,-1).mean((1,3));al=f(a[...,3:]);return np.concatenate([f(p)/np.maximum(al,1e-3),al],-1)
def atlas():
    A=np.zeros((2*S,4*S,4))
    for i in range(8):A[(i//4)*S:(i//4+1)*S,(i%4)*S:(i%4+1)*S]=clump([1,.93,1,.86,.95,1,.88,.97][i])
    m=A[...,3]>.35;c=A[m][:,:3].mean(0)                         # colour under the see-through parts, so edges do not go dark
    im=Image.fromarray((np.dstack([np.where(m[...,None],A[...,:3],c),np.ones(m.shape)])*255).astype(np.uint8)[...,:3]);bl=np.asarray(im.filter(ImageFilter.GaussianBlur(6)),float)/255;A[...,:3]=np.where(m[...,None],A[...,:3],bl);return A
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
srgb=lambda l:np.where(l<=.0031308,l*12.92,1.055*np.clip(l,1e-9,None)**(1/2.4)-.055)
def tone(A,to=(.090,.088,.047),flat=.7):         # average colour as measured on the game's own trees, with softer light and shade
    m=A[...,3]>.45;l=lin(A[...,:3]);y=l.mean(-1,keepdims=True);my=y[m].mean();l=l/np.maximum(y,1e-5)*my*(np.maximum(y,1e-5)/my)**flat;l*=np.array(to)/l[m].mean(0);A[...,:3]=srgb(np.clip(l,0,1));return A
def head_(b,W,H,k,bits,fmt):
    h=bytearray(b[:128]);struct.pack_into('<I',h,8,0xA1007);struct.pack_into('<I',h,20,W*H*bits//8);struct.pack_into('<I',h,28,k);struct.pack_into('<I',h,108,0x401008)
    if fmt:h[84:88]=b'DX10';return bytes(h)+struct.pack('<5I',fmt,3,0,1,0)
    return bytes(h)
def save(fn,A,ref=.45):                          # two pictures: colour, and what is solid (the game wants it on its own)
    H,W=A.shape[:2];cov=(A[...,3]>ref).mean();C=O=b'';k=0;a=A;w,h=W,H
    while True:
        lo,hi=0.,8.
        for _ in range(18):                      # every smaller size keeps as many leaves as the big one
            m=(lo+hi)/2;lo,hi=(m,hi) if (np.clip(a[...,3]*m,0,1)>ref).mean()<cov else (lo,m)
        al=np.clip(a[...,3]*(lo if k else 1),0,1);out=[]
        for p in(np.clip(a[...,:3],0,1),np.repeat(al[...,None],3,2)):
            im=Image.fromarray((p*255+.5).astype(np.uint8));f=io.BytesIO();im.save(f,'DDS',pixel_format='DXT1');out.append(f.getvalue())
        if not k:hc=out[0]
        C+=out[0][128:128+w*h//2];O+=out[1][128:128+w*h//2];k+=1
        if w<=4 or h<=4:break
        a=a.reshape(h//2,2,w//2,2,4);q=a[...,3:].mean((1,3));a=np.concatenate([(a[...,:3]*(a[...,3:]+.02)).mean((1,3))/(q+.02),q],-1);w//=2;h//=2
    open(fn+'_b.color.dds','wb').write(head_(hc,W,H,k,4,72)+C);open(fn+'_o.data.dds','wb').write(head_(hc,W,H,k,4,0)+O);print(fn,W,H,k,'sizes, covered',round(cov,2))
if __name__=='__main__':
    A=tone(atlas());save(sys.argv[1],A);bg=np.array([.62,.72,.82]);v=A[...,:3]*A[...,3:]+bg*(1-A[...,3:]);Image.fromarray((np.clip(v,0,1)*255).astype(np.uint8)).resize((1024,512)).save('/tmp/cards.png')
