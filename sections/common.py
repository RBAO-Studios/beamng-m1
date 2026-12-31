"""Shared data and helpers. The region comes from the environment variable REGION (1..n, see regions.json)."""
import json,os,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));R=os.environ.get('M1DATA',HERE+'/data')+'/'
REGIONS=json.load(open(HERE+'/regions.json')) if os.path.exists(HERE+'/regions.json') else []
RID=int(os.environ.get('REGION','0'));RG=REGIONS[RID-1] if RID and REGIONS else None
CX,CY=RG['c'] if RG else (0.,0.)                       # map centre in the three.js frame (metres east, north)
if RG:S0,S1=RG['nb'];SB0,SB1=RG['sb']                  # chainage of the region on both carriageways
W=f'{HERE}/work/r{RID}/'                               # scratch files of the region
if RG:os.makedirs(W,exist_ok=True)
LV=f'm1_{RID:02d}_{RG["key"]}' if RG else ''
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
UNB=bool(os.environ.get('UNB'))                      # building for the unbroken drive: ground ends exactly on the seam lines
def seams():                           # (point, direction north along the road, side kept: -1 before the line, 1 after it)
    out=[];nb=chains[0]
    for s,side in(([(S1,-1)] if RID<len(REGIONS) else [])+([(S0,1)] if RID>1 else [])):
        d=at(nb,s+30,0.)[:2]-at(nb,s-30,0.)[:2];out.append((at(nb,s,0.)[:2],d/np.hypot(*d),side))
    return out
length=lambda c:(c['n']-1)*c['st']
# underground lengths: (chain, from, to, kind) ; kind 0 rock tunnel, 1 planted arch, 2 NorthConnex
BORES=[(b[0],b[1],b[2],b[3]) for b in I['bores']]+[(w['c'],w['tun'][0],w['tun'][1],2) for w in I['walls']]
def under(ci,s):return any(b[0]==ci and b[1]<=s<=b[2] for b in BORES)
# terrain
T=json.load(open(R+'tiles.json'));TB=np.memmap(R+'tiles.bin','<i2','r').reshape(-1,65,65)
TS=64;OX,OY=INFO['ox'],INFO['oy']
_nx=[int(np.ceil(420000/(INFO['s0']*2**l)))+2 for l in range(6)];_ix=[np.full((n,n),-1,np.int32) for n in _nx]
for k,(l,x,y) in enumerate(T):
    if 0<=x<_nx[l] and 0<=y<_nx[l]:_ix[l][y,x]=k
def ground0(x,y,minlev=0):             # the model's own ground; -6 (under the sea) where it has none
    x=np.asarray(x,float)+CX;y=np.asarray(y,float)+CY;h=np.full(x.shape,np.nan);todo=np.ones(x.shape,bool)
    for l in range(minlev,6):
        s=INFO['s0']*2**l;fx=(x-OX)/s;fy=(y-OY)/s;ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);n=_nx[l]
        ok=(ix>=0)&(iy>=0)&(ix<n)&(iy<n);t=np.where(ok,_ix[l][np.clip(iy,0,n-1),np.clip(ix,0,n-1)],-1);w=todo&(t>=0)
        if not w.any():continue
        u=(fx[w]-ix[w])*TS;v=(fy[w]-iy[w])*TS;i=np.minimum(63,u.astype(int));j=np.minimum(63,v.astype(int));a=u-i;b=v-j;q=t[w]
        h[w]=((TB[q,j,i]*(1-a)+TB[q,j,i+1]*a)*(1-b)+(TB[q,j+1,i]*(1-a)+TB[q,j+1,i+1]*a)*b)*INFO['q'][l];todo&=~w
    h[todo]=-6;return h
def ground(x,y,minlev=0):              # with the rest areas levelled
    import sites,bores
    h=ground0(x,y,minlev);X=np.asarray(x,float).ravel();Y=np.asarray(y,float).ravel();return bores.lift(X,Y,sites.shape(X,Y,h.ravel())).reshape(h.shape)
