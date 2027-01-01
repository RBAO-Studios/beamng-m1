"""Runs traffic.lua with the streaming on a stand-in game: presses 'spawn traffic', drives over joins both ways, checks every place."""
from lupa import LuaRuntime
import json,sys,numpy as np
L=LuaRuntime(unpack_returned_tuples=True);g=L.globals();D='out_u/levels/m1_unbroken/'
def tab(o):
    if isinstance(o,dict):return L.table_from({k:tab(v) for k,v in o.items()})
    if isinstance(o,list):return L.table_from([tab(v) for v in o])
    return o
g.jsonReadFile=lambda p:tab(json.load(open('out_u'+p)));I=json.load(open(D+'index.json'));g.INDEX=tab(I)
L.execute(r'''
local mt={} mt.__index=mt
function vec3(x,y,z) return setmetatable({x=x,y=y,z=z},mt) end
function mt:length() return math.sqrt(self.x^2+self.y^2+self.z^2) end
function mt:distance(o) return vec3(self.x-o.x,self.y-o.y,self.z-o.z):length() end
function quatFromDir(d) return d end
function hptimer() return {stop=function() return 0 end} end
function log(a,b,c) if a~='I' then LOGS=(LOGS or '')..c..'\n' end end
pos0={} W={} nid=0
local V={} V.__index=V
function V:getID() return self.id end function V:getPosition() return vec3(self.p.x,self.p.y,self.p.z) end function V:getVelocity() return vec3(self.d.x*self.s,self.d.y*self.s,0) end
function V:getDirectionVector() return self.d end function V:getActive() return true end function V:setDynDataFieldbyName() end function V:getRefNodeId() return 0 end
function V:queueLuaCommand(c) local x,y,z=c:match('vec3%((%S+), (%S+), (%S+)%)');if not x then return end;self.s=math.sqrt(x*x+y*y+z*z);assert(self.s<28.1);KICKS=(KICKS or 0)+1 end function V:setMeshAlpha() end function V:getJBeamFilename() return self.jbeam end
function V:delete() W[self.id]=nil;m1_traffic.onVehicleDestroyed(self.id) end
function mk(m,c,p,d) nid=nid+1;local v=setmetatable({id=nid,jbeam=m,c=c,p=p,d=d,s=0},V);W[nid]=v;if (m=='us_semi' or m=='percheron') and not c:find('box') and not c:find('tank') then COUP[nid]={[7]={x=0,y=0,z=0,couplerTag='fifthwheel_v2'}} elseif m=='dryvan' or m=='tanker' or m=='flatbed' or m=='eu_trailers' then COUP[nid]={[3]={x=0,y=0,z=0,tag='fifthwheel_v2'}} end return v end
function getObjectByID(i) return W[i] end
function getAllVehicles() local r={} for _,v in pairs(W) do r[#r+1]=v end return r end
function getPlayerVehicle() return W[1] end
core_camera={getPosition=function() return W[1].p end}
function castRayStatic(o,d,l) if l==8 then return GROUND(o.x,o.y,o.z) else return l end end
COUP={} core_vehicles={getCouplerOffset=function(i) return COUP[i] or {} end,spawnNewVehicle=function(m,o) return mk(m,o.config,o.pos,o.rot) end}
PAIRS={} core_trailerRespawn={getTrailerData=function() return PAIRS end}
map={getMap=function() return {nodes=NODES} end,request=function(id) REQ=(REQ or 0)+1 end,reset=function(n) NODES=n;RESETS=(RESETS or 0)+1;m1_traffic.onNavgraphReloaded() end}
STATE='off' LIST={} DATA={}
m1_stream={info=function() return {frame=FRAME} end,wide=function(x) WIDE=x end}
function respawn(id) local q=gameplay_traffic_trafficUtils.findSafeSpawnPoint(nil,nil,100,500,200) local v=W[id];local fp,fd=gameplay_traffic_trafficUtils.finalizeSpawnPoint(q.pos,q.dir,q.n1,q.n2,{});GAPS=GAPS or {};for _,w in pairs(W) do if w~=v and w.s>5 then local rx,ry=w.p.x-fp.x,w.p.y-fp.y;local f,l=rx*fd.x+ry*fd.y,math.abs(rx*fd.y-ry*fd.x);if f<0 and f>-45-2*w.s and l<2.7 then GAPS[#GAPS+1]=-f end end end;v.p=vec3(fp.x,fp.y,fp.z);v.d=fd;v.s=5;v.n1=q.n1;v.n2=q.n2;SPOTS[#SPOTS+1]={q.pos.x,q.pos.y,q.pos.z,W[1].p.x,W[1].p.y,q.n1,q.n2,q.dir.x,q.dir.y};
 m1_traffic.onVehicleResetted(id);local t=PAIRS[id];if t then W[t.trailerId].p=v.p;COUPLE=(COUPLE or 0)+1;if not FAIL then m1_traffic.onCouplerAttached(id,t.trailerId) end end end
SPOTS={}
gameplay_traffic={getState=function() return STATE end,getTrafficList=function() return LIST end,getTrafficData=function() return DATA end,onTrafficStarted=function() STARTS=(STARTS or 0)+1 end,forceTeleport=function(id) respawn(id) end}
gameplay_traffic_trafficUtils={createTrafficGroup=function(n) local r={} for i=1,EMPTY and 0 or n do r[i]={model='simple_traffic',config='covet_base'} end return r end,findSafeSpawnPoint=function() error('game finder used') end,finalizeSpawnPoint=function() error('game lane used') end}
core_multiSpawn={spawnGroup=function(gr,n,o) assert(o.customTransforms and #o.customTransforms>=n);local ids={} for i=1,n do local v=mk(gr[i].model,gr[i].config,o.customTransforms[i].pos,o.customTransforms[i].rot);ids[i]=v.id;LIST[i]=v.id;DATA[v.id]={respawn={activeRadius=80},state='active'} end;STATE='on';m1_traffic.onVehicleGroupSpawned(ids,1,'autoTraffic');return 1 end}
extensions={load=function() end}
m1_traffic=assert((loadstring or load)([==['''+open('traffic.lua').read()+''']==]))()
mk('player','x',vec3(0,0,0),vec3(0,1,0))
''')
P={k:np.array(v)[:,:3] for k,v in I['paths'].items()};C=[np.array(s['c']) for s in I['sections']];bad=[]
g.GROUND=lambda x,y,z:3.1 if np.hypot(x-g.W[1].p.x,y-g.W[1].p.y)<600 else 8.   # solid only near the player
T=g.m1_traffic;T.start()
for side,a in(('nb',5),('sb',13),('nb',13)):
    A=P[side];j=I['seams'][a-1];k=int(np.argmin(np.hypot(*(A[:,:2]-j['p']).T)));f=a if side=='nb' else a+1;g.FRAME=f;me=g.W[1];step=1
    for n,i in enumerate(range(k-150,k+130)):                 # 20 m a step
        p=A[i];d=(A[i+1]-p)[:2];d/=np.hypot(*d);f2=f
        if n==158:
            f2=a+1 if side=='nb' else a;dx=C[f-1]-C[f2-1]
            for v in list(g.W.values()):v.p=g.vec3(v.p.x+dx[0],v.p.y+dx[1],v.p.z)
            f=f2;g.FRAME=f;T.moved(f)
        me.p=g.vec3(p[0]-C[f-1][0],p[1]-C[f-1][1],p[2]);me.d=g.vec3(d[0],d[1],0);me.s=0 if n<5 else 30
        if n==4 and g.STATE=='off':
            T.onNavgraphReloaded();g.EMPTY=True;print('game finds none:',[v.config for v in g.gameplay_traffic_trafficUtils.createTrafficGroup(7).values()]);g.EMPTY=False;G=g.gameplay_traffic_trafficUtils.createTrafficGroup(12);print([v.model+' '+v.config for v in G.values()]);g.core_multiSpawn.spawnGroup(G,12,L.table_from({'name':'autoTraffic'}))
            F=[(round(v.p.x-me.p.x),round(v.p.y-me.p.y)) for v in list(g.W.values())[1:]];print('first places',F);q=np.array(F);print('closest pair',min(np.hypot(*(q[x]-q[y])) for x in range(12) for y in range(x)))
        for _ in range(8):T.onUpdate(.083)
        for v in list(g.W.values()):                            # cars drive on along their own way
            if v.id==1:continue
            v.p=g.vec3(v.p.x+v.d.x*v.s*.66,v.p.y+v.d.y*v.s*.66,v.p.z)
    i=T.info();print(side,'join',a,{k:(dict(v) if hasattr(v,'keys') else v) for k,v in i.items()},'vehicles',len(list(g.W.keys())),'resets',g.RESETS,'starts',g.STARTS,'coupled',g.COUPLE,'pushes',g.KICKS)
S=[list(s.values()) for s in g.SPOTS.values()];D2=[np.hypot(s[0]-s[3],s[1]-s[4]) for s in S];print('placed in front of somebody',[round(x) for x in (g.GAPS.values() if g.GAPS else [])]);print('places',len(S),'distance',round(min(D2)),round(max(D2)),'sides',{k:sum(k in s[5] for s in S) for k in('_nb_','_sb_')})
g.FAIL=True;K=[T.info().trailers]
for v in list(g.LIST.values()):g.gameplay_traffic.forceTeleport(v)
for _,t in g.PAIRS.items():pass
for k in list(g.PAIRS.keys()):T.onCouplerDetached(g.PAIRS[k].trailerId,k)
for _ in range(400):T.onUpdate(.083)
x=g.W[g.LIST[1]];x.s=0;g.FAIL=False
for _ in range(400):x.s=0;T.onUpdate(.083)
print('stuck cars moved',T.info().stuck)
print('trailers that do not couple are removed',K,T.info().trailers,'vehicles',len(list(g.W.keys())));n=g.NODES;links=0
for k,v in n.items():
    for q,e in v.links.items():links+=1;assert e.outNode==k and e.inNode==q
print('nodes',len(list(n.keys())),'links',links);T.stop();print('log',g.LOGS);assert not T.info().error
