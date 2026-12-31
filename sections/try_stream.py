# Runs the streaming on a stand-in game: drives across the line and back and counts what exists.
from lupa import LuaRuntime
import json,sys
L=LuaRuntime(unpack_returned_tuples=True);g=L.globals()
D='out_u/levels/m1_unbroken/'
def tab(o):
    if isinstance(o,dict):return L.table_from({k:tab(v) for k,v in o.items()})
    if isinstance(o,list):return L.table_from([tab(v) for v in o])
    return o
g.jsonReadFile=lambda p:tab(json.load(open('out_u'+p)))
g.INDEX=tab(json.load(open(D+'index.json')))
L.execute('''
local mt={} mt.__index=mt
function vec3(x,y,z) return setmetatable({x=x,y=y,z=z},mt) end
function mt:distance(o) return math.sqrt((self.x-o.x)^2+(self.y-o.y)^2+(self.z-o.z)^2) end
function mt:length() return math.sqrt(self.x^2+self.y^2+self.z^2) end
objs={};nid=0;reloads=0;live=0
function createObject(c) nid=nid+1;local o={id=nid,f={}};
 function o:setField(k,i,v) self.f[k]=v end function o:setPosition(p) self.p=p end function o:registerObject(n) assert(not names[n],'name twice '..n);names[n]=true;self.n=n;objs[self.id]=self;live=live+1 end
 function o:getID() return self.id end function o:delete() objs[self.id]=nil;names[self.n]=nil;live=live-1 end function o:addObject() end return o end
names={}
scenetree={findObjectById=function(i) return objs[i] end}
be={reloadCollision=function() reloads=reloads+1 end}
function hptimer() return {stop=function() return 0 end} end
CAR=vec3(0,0,0);VEL=vec3(0,30,0)
veh={getPosition=function() return CAR end,getVelocity=function() return VEL end,getDirectionVector=function() return VEL end,setClusterPosRelRot=function(s,n,x,y,z) CAR=vec3(x,y,z) end,getRefNodeId=function() return 0 end,getID=function() return 1 end}
core_camera={getCameraDataById=function() end}
function getPlayerVehicle() return veh end function getAllVehicles() return {veh} end
function quatFromDir() end
spawn={safeTeleport=function(v,p) CAR=vec3(p.x,p.y,p.z) end}
S=(loadstring or load)(SRC)()
items=0
local D={createNewItem=function(s,k,m,z) assert(k and z>0.1 and z<5,z);return m end,addItem=function() items=items+1 end,removeItem=function() items=items-1 end}
scenetree.findObject=function(n) return n=='theForest' and {getData=function() return D end} or {name=n} end
function QuatF() return {getMatrix=function() return {setPosition=function(s,p) s.p=p end} end} end
function log(a,b,c) error(c) end
T=(loadstring or load)(TRE)()
'''.replace('TRE','[==['+open('stream_trees.lua').read()+']==]').replace('SRC','[==['+open('stream.lua').read()+']==]'))
S=g.S;I=json.load(open(D+'index.json'))
near=[s for s in I['spawns'] if s['s']==1][-1]
g.CAR=g.vec3(*near['pos']);g.readFile=lambda p:open('out_u'+p).read();g.T.start(g.INDEX);S.trees=g.T;S.start(g.INDEX);S.onUpdate(.03)
P=I['paths']['nb'];C=[s['c'] for s in I['sections']]
import numpy as np
A=np.array(P);sm=I['seams'][0];q=((A[:,:2]-sm['p'])@np.array(sm['d']));k=int(np.argmin(np.hypot(*(A[:,:2]-sm['p']).T)));print('line at path point',k,'of',len(P))
def report(t):
    f=S.info().frame;print(t,'frame',f,'live',g.live,'plants',g['items'],'reloads',g.reloads,{a:dict(b) for a,b in S.info().items() if str(a).startswith('set')})
def go(seq):
    for n,i in enumerate(seq):
        for u in range(8):                     # 20 m in 8 frames
            f=S.info().frame;p=np.array(P[i]);p2=np.array(P[seq[min(n+1,len(seq)-1)]]);w=p+(p2-p)*u/8
            before=f;g.CAR=g.vec3(w[0]-C[f-1][0],w[1]-C[f-1][1],w[2]);S.onUpdate(.03)
            if S.info().frame!=before:
                f2=S.info().frame;e=np.hypot(g.CAR.x+C[f2-1][0]-w[0],g.CAR.y+C[f2-1][1]-w[1]);report(f'  moved {before}->{f2}, {(w[:2]-sm["p"])@np.array(sm["d"]):.0f} m past the line, error {e:.4f}')
report('start')
f=S.info().frame;a=k-450
S.place(1,g.vec3(P[a][0]-C[0][0],P[a][1]-C[0][1],P[a][2]),g.vec3(0,1,0));report('placed')
for _ in range(40):S.onUpdate(.03)
go(list(range(a,k+450)));report('north end')
go(list(range(k+449,k-450,-1)));report('south end')
S.stop();print('left over',g.live,g['items'])
