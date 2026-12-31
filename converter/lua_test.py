import lupa.luajit21 as lj,json,sys
B=sys.argv[1]+'/levels/m1_hawkesbury_test/';L=lj.LuaRuntime(unpack_returned_tuples=True);G=L.globals();D=json.load(open(B+'m1_test.json'));saved={};msgs=[];made=[];dele=[];st=dict(p=D['spawns'][0]['pos'],v=0,d=[1,0,0],tele=0,reb=0)
def tl(o):return L.table_from([tl(x) for x in o]) if isinstance(o,list) else L.table_from({k:tl(v) for k,v in o.items()}) if isinstance(o,dict) else o
def py(o):
    if lj.lua_type(o)!='table':return o
    k=list(o.keys());return [py(o[i]) for i in k] if k and k==list(range(1,len(k)+1)) else {str(a):py(o[a]) for a in k}
L.execute('''local mt={};mt.__index=mt;function vec3(x,y,z)return setmetatable({x=x,y=y,z=z},mt)end;function mt:distance(o)return math.sqrt((self.x-o.x)^2+(self.y-o.y)^2+(self.z-o.z)^2)end;function mt:dot(o)return self.x*o.x+self.y*o.y+self.z*o.z end;function mt:length()return math.sqrt(self:dot(self))end''')
G.jsonReadFile=lambda p:tl(D);G.jsonWriteFile=lambda p,t,x:saved.update(r=py(t));G.ui_message=lambda t,s,c:msgs.append(t)
hz={(c[0],c[1]):c[2] for c in D['checks']};G.castRayStatic=lambda o,d,l:2.003
G.py_state=lambda k:(tl(st[k]) if isinstance(st[k],list) else st[k]);G.py_set=lambda k,v:st.__setitem__(k,py(v));G.py_made=lambda n:made.append(n);G.py_del=lambda n:dele.append(n)
L.execute('''local function v(k)local t=py_state(k);return vec3(t[1],t[2],t[3])end
local veh={};function veh:getPosition()return v('p')end;function veh:getDirectionVector()return v('d')end;function veh:getVelocity()return vec3(py_state('v'),0,0)end
function getPlayerVehicle()return veh end;be={reloadCollision=function()py_set('reb',py_state('reb')+1)end};spawn={safeTeleport=function(a,p,q)py_set('tele',py_state('tele')+1)end};function quatFromDir(d,u)return d end
function hptimer()return{stop=function()return 1.5 end}end
function createObject(c)local o={f={}};function o:setField(a,b,x)self.f[a]=x end;function o:setPosition(p)self.p=p end;function o:registerObject(n)assert(self.f.shapeName and self.p);py_made(n)end;return o end
scenetree={findObject=function(n)return{delete=function()py_del(n)end,addObject=function()end}end}''')
M=L.execute(open(B+'mainLevel.lua').read())
M.onClientStartMission();
def go(sec,v,path=None):
    st['v']=v
    for i in range(int(sec*30)):
        if path:st['p']=path(i/30)
        M.onUpdate(1/30)
go(8,0);assert st['tele']==1 and saved['r']['road']['holes']==0,saved
go(30,30);go(3,0);d=saved['r']['drives'];assert len(d)==1 and 29.9<d[0]['averageFps']<30.1,d
st['p']=D['spawns'][2]['pos'];go(.1,40000);go(2,0);assert len(saved['r']['drives'])==1;M.streamTest(True);c=D['checks'];nb=[x for x in c if x[4]=='NB'][1::3];go(320,30.5,lambda t:nb[min(len(nb)-1,int(t*30.5/25))][:3]);go(3,0);x=saved['r']['drives'][1];print(msgs);print(x,'made',len(made),'deleted',len(dele),'rebuilds',st['reb']);n=len(made);M.streamTest(False);assert len(D['pieces'])-len(dele)+len(made)==len(D['pieces']);M.onClientEndMission();M.onUpdate(.1);assert max(q['topSpeedKmh'] for q in saved['r']['drives'])<120;print('lua ok')
