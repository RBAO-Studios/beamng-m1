"""Overtaking on a stand-in road: cars with own speeds follow the rules of traffic.lua; counts passes, returns and collisions."""
import re,numpy as np
src=open('try_traffic.py').read();exec(src[:src.index("P={k:np.array")])
L.execute('''
GROUND=function(x,y,z) return 3 end;FRAME=5
for k,f in pairs({setSpeed=1}) do end
local V=getmetatable(W[1]).__index
function V:queueLuaCommand(c) local s=c:match('setSpeed%(([%d.]+)%)') if s then self.want=tonumber(s) end
 local d,x=c:match('laneChange%(nil, ([%d.]+), ([-%d.]+)%)') if d then self.lc={tonumber(d),tonumber(x),tonumber(d)} CH=(CH or 0)+1 end
 local a,b,z=c:match('vec3%((%S+), (%S+), (%S+)%)') if a then self.s=math.sqrt(a*a+b*b+z*z) end end
''')
g.jsonReadFile=lambda p:(lambda o:tab({q:[v[:3]+[2]+v[4:] for v in o[q]] for q in o}) if 'traffic' in p else tab(o))(json.load(open('out_u'+p)))
T=g.m1_traffic;T.start();N=json.load(open(D+'traffic/5.json'));nb=np.array(N['nb'])[:,:5];st=np.r_[0,np.cumsum(np.hypot(*np.diff(nb[:,:2],axis=0).T))]
nb[:,3]=2;T.onUpdate(.05)
def put(s,lat):
    i=min(len(st)-2,int(np.searchsorted(st,s,'right')-1));a,b=nb[i],nb[i+1];u=(b-a)[:2]/np.hypot(*(b-a)[:2]);p=a[:2]+u*(s-st[i]);return p[0]+u[1]*lat,p[1]-u[0]*lat,a[2],u
g.STATE='on';S={}
def add(k,s,lat,v):
    x,y,z,u=put(s,lat);c=g.mk(k,'x',g.vec3(x,y,z),g.vec3(u[0],u[1],0));c.s=v;c.want=30;S[c.id]=[s,lat];return c
me=g.W[1];S[1]=[20000.,-1.75];me.want=30.5;me.s=30
for n in range(14):
    c=add('us_semi' if n%3==2 else 'simple_traffic',19600+n*60.+(n%2)*9,-1.75 if n%4 else 1.75,25);g.LIST[n+1]=c.id;g.DATA[c.id]=L.table_from({'respawn':L.table_from({'activeRadius':900}),'state':'active'})
T.onNavgraphReloaded();hits=set();right=0;tot=0;order0=None
for k in range(4*200):
    for i,c in list(g.W.items()):
        s,lat=S[i]
        if i!=1 and abs(s-S[1][0])>440:                    # recycled by the game: comes back ahead
            s=S[1][0]+(-300 if s>S[1][0] else 380);
            if min(abs(q[0]-s) for j,q in S.items() if j!=i)<35:continue
            lat=-1.75;c.s=22;T.onVehicleResetted(i)
        lead=[(q[0]-s,g.W[j].s) for j,q in S.items() if j!=i and 0<q[0]-s<70 and abs(q[1]-lat)<1.9]
        t=c.want
        if lead:gap,v=min(lead);t=min(t,v+(gap-22)*.15)
        c.s=max(0,c.s+np.clip(t-c.s,-5,1.2)*.25)
        if c.lc:
            d=min(c.lc[1],c.s*.25);lat+=c.lc[2]*d/c.lc[3];c.lc[1]-=d
            if c.lc[1]<=0:c.lc=None
        s+=c.s*.25;S[i]=[s,lat];x,y,z,u=put(s,lat);c.p=g.vec3(x,y,z);c.d=g.vec3(u[0],u[1],0);tot+=1;right+=lat>0
    for i in S:
        for j in S:
            if i<j and k>40 and abs(S[i][0]-S[j][0])<5 and abs(S[i][1]-S[j][1])<1.9:hits.add((i,j,k)) or print('hit',k,i,j,S[i],S[j],g.W[i].s,g.W[j].s) if (i,j) not in {h[:2] for h in hits} else None
    for _ in range(3):T.onUpdate(.0834)
i=T.info();print('passes',i.passes,'returns',i.returns,'lane changes',g.CH,'collisions',len({h[:2] for h in hits}),'share on the right',round(right/tot,2),'error',i.error);print('wished km/h',sorted(round(c.want*3.6) for c in g.W.values()));print('side positions',sorted({round(q[1],1) for q in S.values()}),'log',g.LOGS)
