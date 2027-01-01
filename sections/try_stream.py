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
TOD={time=0};core_environment={getTimeOfDay=function() TOD.time=(TOD.time+0.01)%1;return TOD end};reloadsM=0
scenetree={findObjectById=function(i) return objs[i] end}
be={reloadCollision=function() reloads=reloads+1 end}
function hptimer() return {stop=function() return 0 end} end
CAR=vec3(0,0,0);VEL=vec3(0,30,0)
veh={getPosition=function() return CAR end,getVelocity=function() return VEL end,getDirectionVector=function() return VEL end,setClusterPosRelRot=function(s,n,x,y,z) CAR=vec3(x,y,z) end,getRefNodeId=function() return 0 end,getID=function() return 1 end}
core_camera={getCameraDataById=function() end}
function getPlayerVehicle() return veh end function getAllVehicles() return {veh} end
function quatFromDir() end
spawn={safeTeleport=function(v,p) CAR=vec3(p.x,p.y,p.z) end}
S=assert((loadstring or load)(SRC))()
items=0
local I={} I.__index=I function I:getPosition() return self.p end function I:getKey() return self end function I:getUid() return 1 end
local D={createNewItem=function(s,k,m,z) assert(k and z>0.1 and z<5,z);return setmetatable({p=m.p},I) end,addItem=function(s,i) return i end,
updateItem=function(s,k,from,kd,m,z) assert(from.x==k.p.x and from.y==k.p.y and z>0.1 and z<5 and kd);local a,b=k.p.z>-2000,m.p.z>-2000;if a and not b then items=items-1 elseif b and not a then items=items+1 end;return setmetatable({p=m.p},I) end}
scenetree.findObject=function(n) return n=='theForest' and {getData=function() return D end} or {name=n,getField=function() SUN=((SUN or 27)+91)%180-90;return tostring(SUN) end,setField=function(s,f,i,v) assert(tonumber(v)>=1 and tonumber(v)<=20000,v) end,flush=function() end,reload=function() reloadsM=reloadsM+1 end} end
function QuatF() return {getMatrix=function() return {setPosition=function(s,p) s.p=p end} end} end
function log(a,b,c) error(c) end
T=assert((loadstring or load)(TRE))()
'''.replace('TRE','[==['+open('stream_trees.lua').read()+']==]').replace('SRC','[==['+open('stream.lua').read()+']==]'))
S=g.S;I=json.load(open(D+'index.json'))
near=I['spawns'][0]
g.CAR=g.vec3(*near['pos']);g.readFile=lambda p:open('out_u'+p).read();g.T.start(g.INDEX);S.trees=g.T;S.start(g.INDEX);S.onUpdate(.03)
import numpy as np,time
C=[s['c'] for s in I['sections']]
def report(t):print(t,'frame',S.info().frame,'live',g.live,'plants',g['items'],'reloads',g.reloads)
for P,rev in((I['paths']['nb'],0),(I['paths']['sb'],1)):
    A=np.array(P);print('from',A[0].round(),'to',A[-1].round())
    for a,sm in list(enumerate(I['seams'],1))[::-1 if rev else 1]:
        k=int(np.argmin(np.hypot(*(A[:,:2]-sm['p']).T)));first=a+1 if rev else a
        lo,hi=k-420,k+80;S.place(first,g.vec3(P[lo][0]-C[first-1][0],P[lo][1]-C[first-1][1],P[lo][2]),g.vec3(0,1,0))
        for _ in range(40):S.onUpdate(.03)
        moves=[];w0=time.time();worst=0
        for i in range(lo,hi):
            for u in range(8):
                f=S.info().frame;p=np.array(P[i]);w=p+(np.array(P[i+1])-p)*u/8;g.CAR=g.vec3(w[0]-C[f-1][0],w[1]-C[f-1][1],w[2]);t=time.perf_counter();S.onUpdate(.03);worst=max(worst,time.perf_counter()-t);f2=S.info().frame
                if f2!=f:moves.append((f,f2,round(float((w[:2]-sm['p'])@np.array(sm['d']))),round(float(np.hypot(g.CAR.x+C[f2-1][0]-w[0],g.CAR.y+C[f2-1][1]-w[1])),4)))
        print('SB' if rev else 'NB','join',a,'moves',moves,'live',g.live,'plants',g['items'],'mean ms',round((time.time()-w0)/((hi-lo)*8)*1000,2),'worst',round(worst*1000))
print('short',g.T.stats.short,'made',g.T.stats.made);# reset after a join: the car goes back to a place given in the frame before
a=1;sm=I['seams'][0];A=np.array(I['paths']['nb']);k=int(np.argmin(np.hypot(*(A[:,:2]-sm['p']).T)))
for home in(True,False):
    lo=k-30;h=[A[lo][0]-C[0][0],A[lo][1]-C[0][1],A[lo][2]];S.place(1,g.vec3(*h),g.vec3(0,1,0))
    for _ in range(40):S.onUpdate(.03)
    for i in range(lo,k+30):
        for u in range(8):f=S.info().frame;w=A[i]+(A[i+1]-A[i])*u/8;g.CAR=g.vec3(w[0]-C[f-1][0],w[1]-C[f-1][1],w[2]);S.onUpdate(.03)
    was=S.info().frame;q=h if home else [A[lo+7][0]-C[0][0]+3,A[lo+7][1]-C[0][1],A[lo+7][2]];g.CAR=g.vec3(*q);g.VEL=g.vec3(0,2176214,0);S.onUpdate(.03);g.VEL=g.vec3(0,30,0)
    for _ in range(40):S.onUpdate(.03)
    f=S.info().frame;print('reset' if home else 'recover','in frame',was,'-> frame',f,'off by',round(float(np.hypot(g.CAR.x-q[0],g.CAR.y-q[1])),2))
print('light changes',g.reloadsM,'error',S.error);S.stop();print('left over',g.live,g['items'])
