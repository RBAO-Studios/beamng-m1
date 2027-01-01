"""Paints the sugar cane: m1_cane (side of a tall field, a young row, a stubble row) and m1_canetop (seen from above). Usage: canetex.py DIR"""
import sys,cardtex as K,cardtex_g as G,numpy as np
from PIL import Image,ImageDraw
Q=2;rng=np.random.default_rng(31);G.rng=np.random.default_rng(31);W,H=1024*Q,1024*Q;col=G.col
def wrap(f,x,*a):                          # the picture joins up at its left and right edge
    for o in(-W,0,W):
        if -350*Q<x+o<W+350*Q:f(x+o,*a)
def side(h,metres,n,tall):
    im=Image.new('RGBA',(W,h),(0,0,0,0));d=ImageDraw.Draw(im);m=h/metres
    if tall:d.rectangle([0,h*.42,W,h],fill=(38,52,20,255))
    for i in range(n):
        x=rng.uniform(0,W);back=i/n;st=rng.integers(1<<31)
        def one(x):
            r=np.random.default_rng(st);G.rng=r
            if tall:
                top=h-r.uniform(1.75,2.35)*m;t=.45+.55*back;c=[(.52,.50,.22),(.45,.38,.20),(.50,.56,.24),(.36,.28,.20)][r.integers(4)]
                d.line([(x,h),(x+r.uniform(-.12,.12)*m,top)],fill=col(c,t*.85),width=int(.035*m))
                for k in range(int(r.integers(3,6))):y=h-r.uniform(.2,1.3)*m;G.blade(d,x,y,r.choice([-1.2,-1.9,-2.4,-.8]),r.uniform(.5,.9)*m,.05*m,.3,(.56,.48,.28),t*.8)     # dry leaves hang
                for k in range(8):
                    a=np.pi/2+r.uniform(-.75,.75);G.blade(d,x,top+r.uniform(-.1,1.0)*m,a,r.uniform(.9,1.55)*m,.075*m,r.uniform(.5,2.1),[(.44,.62,.18),(.50,.66,.22),(.38,.56,.16)][r.integers(3)],t*r.uniform(.8,1.15))
            else:
                t=.6+.4*back
                for k in range(9):a=np.pi/2+r.uniform(-.9,.9);G.blade(d,x+r.uniform(-.08,.08)*m,h,a,r.uniform(.55,1.12)*m,.055*m,r.uniform(.3,1.5),[(.46,.64,.20),(.52,.68,.24)][r.integers(2)],t*r.uniform(.8,1.15))
        wrap(one,x)
    return im
def down(im):
    a=np.asarray(im,float)/255;h,w=a.shape[:2];p=a[...,:3]*a[...,3:];f=lambda v:v.reshape(h//Q,Q,w//Q,Q,-1).mean((1,3));al=f(a[...,3:]);return np.concatenate([f(p)/np.maximum(al,1e-3),al],-1)
def top():
    n=512*Q;im=Image.new('RGBA',(n,n),(58,84,26,255));d=ImageDraw.Draw(im);m=n/6.4      # 6.4 m, four rows
    for i in range(1500):
        row=rng.integers(4);x=(row+.5+rng.normal(0,.17))*1.6*m;y=rng.uniform(0,n);a=rng.uniform(0,2*np.pi);L=rng.uniform(.5,1.)*m;c=[(.42,.60,.18),(.50,.66,.24),(.36,.53,.16)][rng.integers(3)];b=rng.uniform(.65,1.15)
        for ox in(-n,0,n):
            for oy in(-n,0,n):
                if -m<x+ox<n+m and -m<y+oy<n+m:
                    e=np.array([np.cos(a),np.sin(a)]);o=np.array([-e[1],e[0]])*.035*m;p=np.array([x+ox,y+oy]);d.polygon([tuple(p-o),tuple(p+e*L),tuple(p+o)],fill=col(c,b))
    return down(im)
if __name__=='__main__':
    import os
    D=sys.argv[1];os.makedirs(D,exist_ok=True);A=np.zeros((1024,1024,4))
    A[:512]=G.fit(down(side(1024,3.6,330,True)),(.078,.120,.030),.85);A[512:704]=G.fit(down(side(384,1.3,150,False)),(.088,.140,.034),.85)
    K.save(D+'/m1_cane',A);T=top();T[...,3]=1.;T=K.tone(T,(.075,.118,.030),.8);K.save(D+'/m1_canetop',T)
    bg=np.array([.62,.72,.82]);v=A[...,:3]*A[...,3:]+bg*(1-A[...,3:]);o=np.concatenate([v[:704],np.concatenate([T[...,:3]]*2,1)]);Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)).save('/tmp/cane_tex.png')
