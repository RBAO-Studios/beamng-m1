"""Paints the green pictures of the Coffs Coast: row 1 gum trees, row 2 rainforest with palms, row 3 banana rows, row 4 blueberry row, net, net again. Usage: cardtex_g.py OUT"""
import sys,cardtex as K,numpy as np
from PIL import Image,ImageDraw,ImageFilter
S,Q=512,2;rng=np.random.default_rng(23);K.rng=np.random.default_rng(23)
def down(im,w=S,h=S):a=np.asarray(im,float)/255;p=a[...,:3]*a[...,3:];f=lambda v:v.reshape(h,Q,w,Q,-1).mean((1,3));al=f(a[...,3:]);return np.concatenate([f(p)/np.maximum(al,1e-3),al],-1)
col=lambda c,b=1.:tuple(int(np.clip(v*b,0,1)*255) for v in c)+(255,)
def balls(d,cx,cy,rx,ry,m,c,b,big=(3,8)):
    a=rng.uniform(0,2*np.pi,m);r=np.sqrt(rng.random(m));x=cx+rx*r*np.cos(a);y=cy+ry*r*np.sin(a)
    for i in np.argsort(-y+rng.normal(0,ry*.5,m)):
        up=np.clip(.5-(y[i]-cy)/(2*ry),0,1);s=rng.uniform(*big)*Q/2;e=rng.uniform(.4,1);d.ellipse([x[i]-s,y[i]-s*e,x[i]+s,y[i]+s*e],fill=col(c,b*(.4+.6*up)*rng.uniform(.75,1.2)))
def blade(d,x,y,ang,L,w,droop,c,b,feather=0,notch=0):     # one arching leaf
    t=np.linspace(0,1,16);th=ang-np.sign(np.cos(ang) or 1)*droop*t**1.4;px=x+np.r_[0,np.cumsum(np.cos(th[1:]))]*L/15;py=y-np.r_[0,np.cumsum(np.sin(th[1:]))]*L/15
    nx,ny=np.sin(th),np.cos(th)
    if feather:
        for i in range(1,16):
            for q in np.linspace(0,1,3):
                k=min(14,i-1);X=px[k]+(px[k+1]-px[k])*q;Y=py[k]+(py[k+1]-py[k])*q;l=w*np.sin(np.pi*min(.97,.12+.85*i/16))
                for s in(1,-1):d.line([(X,Y),(X+np.cos(th[k])*l*.5+s*nx[k]*l*.5,Y+l*rng.uniform(.6,1.))],fill=col(c,b*rng.uniform(.75,1.15)*(1.1-.35*q)),width=Q+1)
        d.line(list(zip(px,py)),fill=col((.55,.6,.3),b),width=Q);return
    pr=w/2*np.sin(np.pi*np.clip(.06+t*.94,0,1))**.55
    for s,l in((1,1.),(-1,.8)):                          # both halves, one of them shaded
        for i in range(15):
            if notch and rng.random()<notch:continue
            d.polygon([(px[i],py[i]),(px[i+1],py[i+1]),(px[i+1]+s*nx[i+1]*pr[i+1],py[i+1]+s*ny[i+1]*pr[i+1]),(px[i]+s*nx[i]*pr[i],py[i]+s*ny[i]*pr[i])],fill=col(c,b*l*(1.08-.3*t[i])*rng.uniform(.93,1.07)))
    d.line(list(zip(px,py)),fill=col((.62,.68,.34),b),width=Q)
def rain(palms):                              # rainforest edge: round dense crowns, palms above, big leaves at the foot
    n=S*Q;im=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(im)
    for q in range(105):v=rng.random();balls(d,rng.uniform(.08,.92)*n,n*(.97-.45*v),n*.08,n*.055,130,(.30,.40,.16),.45+.2*v)
    for i in rng.permutation(6):
        x=(.14+.145*i)*n;top=rng.uniform(.10,.36)*n;c=[(.36,.50,.17),(.42,.55,.18),(.28,.43,.17)][rng.integers(3)];tone=rng.uniform(.75,1.05);d.line([(x,n),(x,top+n*.2)],fill=col((.42,.40,.34),.8),width=6*Q)
        for b in range(17):
            a=rng.uniform(0,2*np.pi);r=np.sqrt(rng.random());balls(d,x+r*np.cos(a)*n*.08,top+n*.13+r*np.sin(a)*n*.10,n*.05,n*.042,110,c,tone*(1-.25*r*np.sin(a)))
    for i in range(palms):
        x=rng.uniform(.18,.82)*n;top=rng.uniform(.13,.34)*n;d.line([(x+rng.uniform(-10,10),n),(x,top)],fill=col((.60,.60,.52),.85),width=5*Q);d.line([(x,top+34*Q),(x,top)],fill=col((.40,.55,.25)),width=7*Q)
        for a in np.r_[np.linspace(.0,np.pi,11)+rng.uniform(-.1,.1,11)]:blade(d,x,top,a+.35*np.cos(a),n*.135,n*.05,1.5,(.38,.54,.17),rng.uniform(.75,1.1),1)
    for i in range(16):
        x=rng.uniform(.08,.92)*n
        for a in np.linspace(.35,np.pi-.35,6):blade(d,x,n*rng.uniform(.93,.99),a,n*rng.uniform(.07,.12),n*.03,.9,(.40,.58,.16),rng.uniform(.6,1.))
    e=n*.012;d.rectangle([0,0,e,n],fill=(0,)*4);d.rectangle([n-e,0,n,n],fill=(0,)*4);return down(im)
def bananas():                                # 8 m of a row, 4 m high
    w,h=2*S*Q,S*Q;m=w/8;im=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(im);P=[]
    for i in range(4):x=(1+2*i+rng.uniform(-.25,.25))*m;P+=[(x,rng.uniform(1.9,2.5)),(x+rng.choice([-1,1])*rng.uniform(.4,.7)*m,rng.uniform(.6,1.4))]
    for x,H in sorted(P,key=lambda q:-q[1]*0+rng.random()):
        big=H>1.7;top=h-H*m;sw=(.14 if big else .08)*m
        for q in range(9):d.polygon([(x-sw+q*sw*2/9,h),(x-sw+(q+1)*sw*2/9,h),(x-sw*.6+(q+1)*sw*1.2/9,top),(x-sw*.6+q*sw*1.2/9,top)],fill=col([(.46,.50,.24),(.40,.38,.20),(.36,.28,.16)][rng.integers(3)],.55+.5*q/9))
        if big:
            for a in(rng.uniform(-1.5,-1.1),rng.uniform(-2.1,-1.7)):blade(d,x,top+.35*m,a,rng.uniform(.9,1.3)*m,.22*m,.2,(.50,.40,.22),.8)
        A=np.linspace(.12,np.pi-.12,9 if big else 6)+rng.uniform(-.12,.12,9 if big else 6);L=(1.75 if big else 1.1)*m
        for a in sorted(A,key=lambda a:np.sin(a)*-1+rng.random()*.6):blade(d,x,top,a,L*rng.uniform(.85,1.1),(.52 if big else .3)*m,rng.uniform(.9,1.5),(.42,.60,.15),rng.uniform(.68,1.12),notch=.07)
        if big and rng.random()<.5:           # the bunch in its bag
            s=rng.choice([-1,1]);bx,by=x+s*.27*m,top+.25*m;c=[(.40,.50,.58),(.72,.74,.70)][rng.integers(2)]
            for q in range(6):d.ellipse([bx-.15*m+q*.02*m,by+q*.02*m,bx+.15*m-q*.015*m,by+.75*m-q*.03*m],fill=col(c,.7+.07*q))
    d.rectangle([0,h-.12*m,w,h],fill=(0,)*4)
    for q in range(500):x=rng.uniform(0,w);l=rng.uniform(.08,.3)*m;d.line([(x,h),(x+rng.uniform(-.1,.1)*m,h-l)],fill=col((.36,.46,.16),rng.uniform(.5,1)),width=Q)
    return down(im,2*S)
def berries():                                # 4 m of hedge, 1.7 m high
    n=S*Q;im=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(im)
    for q in range(75):v=rng.random();balls(d,rng.uniform(-.02,1.02)*n,n*(.90-.60*v),n*.10,n*.10,110,[(.32,.44,.18),(.38,.50,.20),(.44,.50,.22)][rng.integers(3)],.6+.45*v,(5,12))
    for q in range(110):x=rng.uniform(0,n);y=n*(1-rng.uniform(.75,.95));d.line([(x,n*.35),(x,y)],fill=col((.42,.52,.2),rng.uniform(.8,1.1)),width=Q);balls(d,x,y+n*.05,n*.02,n*.05,16,(.42,.56,.2),1.,(5,10))
    for q in range(260):x,y=rng.uniform(0,n),n*rng.uniform(.3,.85);s=rng.uniform(3,5)*Q;d.ellipse([x-s,y-s,x+s,y+s],fill=col((.24,.28,.50),rng.uniform(.7,1.2)))
    return down(im)
def net():                                    # upper 40 percent roof, lower part a wall with posts and bushes behind it
    n=S*Q;im=Image.new('RGB',(n,n),col((.74,.76,.75))[:3]);d=ImageDraw.Draw(im);r=int(n*.4)
    for i in range(3):y=r*(i+.5)/3;d.rectangle([0,y-r*.05,n,y+r*.05],fill=col((.66,.70,.67))[:3])
    d.rectangle([0,r,n,n],fill=col((.68,.71,.69))[:3])
    for q in range(260):x,y=rng.uniform(0,n),rng.uniform(r+(n-r)*.62,n);s=rng.uniform(15,40);d.ellipse([x-s,y-s,x+s,y+s],fill=col((.50,.57,.46),rng.uniform(.9,1.1))[:3])
    im=im.filter(ImageFilter.GaussianBlur(9));d=ImageDraw.Draw(im)
    for i in range(5):x=n*(i+.5)/5;d.line([(x,r),(x,n)],fill=col((.48,.46,.42))[:3],width=4*Q)
    d.line([(0,r+6),(n,r+6)],fill=col((.55,.56,.55))[:3],width=4*Q);a=np.asarray(im,float)/255*(1+rng.normal(0,.03,(n,n,1)));return down(Image.fromarray((np.dstack([a.clip(0,1),np.ones((n,n))])*255).astype(np.uint8),'RGBA'))
def leaf():                                   # tip at the right; torn edges
    n=S*Q;im=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(im);N=90;t=np.linspace(0,1,N+1);w=n*.47*np.sin(np.pi*np.clip(.05+t*.95,0,1))**.5
    for s in(1,-1):
        gap=0
        for i in range(N):
            if gap<=0 and rng.random()<.05:gap=rng.integers(1,3)
            gap-=1;y0=n*.012*(1-t[i]);q=[(t[i]*n,n/2+s*y0),(t[i+1]*n,n/2+s*y0),(min(n,t[i+1]*n+w[i]*.22),n/2+s*w[i+1]),(min(n,t[i]*n+w[i]*.22),n/2+s*w[i])]
            if gap>=0:q=[q[0],q[1],tuple((np.array(q[1])*.75+np.array(q[2])*.25)),tuple((np.array(q[0])*.75+np.array(q[3])*.25))]
            d.polygon(q,fill=col((.42,.60,.15),(1.02 if s>0 else .9)*rng.uniform(.86,1.1)))
    d.polygon([(0,n*.485),(n*.96,n*.497),(n*.96,n*.503),(0,n*.515)],fill=col((.66,.72,.38)));return down(im)
def stem():
    n=S*Q;im=Image.new('RGBA',(n,n),(0,0,0,0));d=ImageDraw.Draw(im)
    for i in range(40):x=n*(.1+.8*i/40);d.rectangle([x,0,x+n*.022,n],fill=col([(.46,.52,.24),(.42,.42,.22),(.38,.30,.18)][rng.integers(3)],.6+.5*np.sin(np.pi*i/40)))
    for i in range(14):x=rng.uniform(.05,.8)*n;y=rng.uniform(.1,.6)*n;d.polygon([(x,y),(x+n*.12,y),(x+n*.06+rng.uniform(-.1,.1)*n,y+n*rng.uniform(.2,.4))],fill=col((.44,.33,.18),rng.uniform(.6,1)))
    return down(im)
def fit(a,to,flat=.8):                        # average colour, and no dark edges under the see-through part
    a=K.tone(a.copy(),to,flat);m=a[...,3]>.35;c=a[m][:,:3].mean(0);im=Image.fromarray((np.where(m[...,None],a[...,:3],c).clip(0,1)*255).astype(np.uint8));bl=np.asarray(im.filter(ImageFilter.GaussianBlur(6)),float)/255;a[...,:3]=np.where(m[...,None],a[...,:3],bl);return a
if __name__=='__main__':
    A=np.zeros((4*S,4*S,4))
    for i in range(4):A[:S,i*S:(i+1)*S]=fit(K.clump([1,.93,.97,.88][i]),(.064,.088,.032));A[S:2*S,i*S:(i+1)*S]=fit(rain([2,0,4,1][i]),[(.050,.088,.024),(.044,.076,.022),(.056,.094,.026),(.046,.080,.022)][i])
    for i in(0,1):A[2*S:3*S,2*i*S:2*(i+1)*S]=fit(bananas(),(.088,.150,.030),.9)
    A[3*S:,:S]=fit(berries(),(.058,.098,.034));A[3*S:,S:2*S]=fit(net(),(.25,.285,.27),1.5);A[3*S:,2*S:3*S]=fit(leaf(),(.088,.150,.030),.9);A[3*S:,3*S:]=fit(stem(),(.10,.095,.04),.9)
    K.save(sys.argv[1],A);bg=np.array([.62,.72,.82]);v=A[...,:3]*A[...,3:]+bg*(1-A[...,3:]);Image.fromarray((np.clip(v,0,1)*255).astype(np.uint8)).resize((1200,1200)).save('/tmp/cards_g.png')
