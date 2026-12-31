import json,numpy as np
R='/root/work/data/'
CX,CY=2900.,7100.          # map centre in the three.js frame (metres east, north)
S0,S1=16000.,26000.        # northbound chainage of the section
I=json.load(open(R+'index.json'));INFO=json.load(open(R+'info.json'))
_f=np.fromfile(R+'roads.bin','<f4').reshape(-1,10);_i=np.fromfile(R+'roads.bin','<i4').reshape(-1,10)
chains=I['chains'];_o=0
for _k,c in enumerate(chains):
    n=c['n'];d=_f[_o:_o+n].astype(float);c['id']=_k
    c['x']=_i[_o:_o+n,0]/1000-CX;c['y']=_i[_o:_o+n,1]/1000-CY;_o+=n
    for j,k in enumerate(['h','L','R','cf','sl','sr','fl','drop']):c[k]=d[:,2+j].copy()
    c['fl']=np.nan_to_num(c['fl']).round().astype(int)
    a=np.r_[0,np.arange(n-1)];b=np.r_[np.arange(1,n),n-1];tx=c['x'][b]-c['x'][a];ty=c['y'][b]-c['y'][a];l=np.hypot(tx,ty);l[l==0]=1
    c['nx']=ty/l;c['ny']=-tx/l
def lp(c,k,s):
    f=np.asarray(s,float)/c['st'];n=c['n'];a=c[k]
    if f.ndim==0:f=float(f);i=min(n-2,max(0,int(f)));t=min(1.,max(0.,f-i));return a[i]+(a[i+1]-a[i])*t
    i=np.clip(f.astype(int),0,n-2);t=np.clip(f-i,0,1);return a[i]+(a[i+1]-a[i])*t
def at(c,s,lat,dh=0):
    if np.ndim(s)==0:
        nx,ny=lp(c,'nx',s),lp(c,'ny',s);l=(nx*nx+ny*ny)**.5
        return np.array([lp(c,'x',s)+nx/l*lat,lp(c,'y',s)+ny/l*lat,lp(c,'h',s)+lp(c,'cf',s)*lat+dh])
    nx,ny=lp(c,'nx',s),lp(c,'ny',s);l=np.hypot(nx,ny)
    return np.stack([lp(c,'x',s)+nx/l*lat,lp(c,'y',s)+ny/l*lat,lp(c,'h',s)+lp(c,'cf',s)*lat+dh],-1)
# terrain
T=json.load(open(R+'tiles.json'));TB=np.fromfile(R+'tiles.bin','<i2').reshape(-1,65,65)
TS=64
_ix=[{} for _ in range(6)]
for k,(l,x,y) in enumerate(T):_ix[l][(x,y)]=k
def ground0(x,y,minlev=0):             # the model's own ground
    x=np.asarray(x,float)+CX;y=np.asarray(y,float)+CY;h=np.full(x.shape,np.nan);todo=np.ones(x.shape,bool)
    for l in range(minlev,6):
        s=INFO['s0']*2**l;fx=(x-INFO['ox'])/s;fy=(y-INFO['oy'])/s;ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int)
        lo=(ix[todo].min() if todo.any() else 0,iy[todo].min() if todo.any() else 0)
        W=int(ix.max()-ix.min()+1);H=int(iy.max()-iy.min()+1);m=np.full((H,W),-1);x0,y0=ix.min(),iy.min()
        for (a,b),k in _ix[l].items():
            if 0<=a-x0<W and 0<=b-y0<H:m[b-y0,a-x0]=k
        t=m[iy-y0,ix-x0];w=todo&(t>=0)
        if not w.any():continue
        u=(fx[w]-ix[w])*TS;v=(fy[w]-iy[w])*TS;i=np.minimum(63,u.astype(int));j=np.minimum(63,v.astype(int));a=u-i;b=v-j;A=TB[t[w]];r=np.arange(len(i))
        h[w]=((A[r,j,i]*(1-a)+A[r,j,i+1]*a)*(1-b)+(A[r,j+1,i]*(1-a)+A[r,j+1,i+1]*a)*b)*INFO['q'][l];todo&=~w
    return h

def ground(x,y,minlev=0):              # with the rest areas levelled
    import sites
    h=ground0(x,y,minlev);X=np.asarray(x,float);return sites.shape(X.ravel(),np.asarray(y,float).ravel(),h.ravel()).reshape(h.shape)
