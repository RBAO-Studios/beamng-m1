"""Another level starts while the M1's start file is still loaded: it must do nothing there, and a fault in our start must not reach the game."""
import re
src=open('try_stream.py').read();exec(src[:src.index("S=g.S;I=json.load")])
g.T=None
L.execute('LOGS={};LOADED={};function log(a,b,c) LOGS[#LOGS+1]=a..\' \'..tostring(c) end;function ui_message() end;math.randomseed(1);beamng_version="x";function jsonWriteFile() end;PATH="";function getMissionFilename() return PATH end;extensions={setCompletedCallback=function(n,f) CB=f end,unload=function(n) UNL=n;MAIN.onExtensionUnloaded() end,load=function(...) for _,n in ipairs({...}) do LOADED[n]=true end end}')
L.execute("m1_stream=S;m1_streamTrees=assert((loadstring or load)([==["+open('stream_trees.lua').read()+"]==]))();m1_map={setSection=function() end};STARTS=0;m1_traffic={start=function() STARTS=STARTS+1 end,stop=function() STOPS=(STOPS or 0)+1 end,moved=function() end}")
L.execute("MAIN=assert((loadstring or load)([==["+open('mainLevel_u.lua').read()+"]==]))()")
g.readFile=lambda p:open('out_u'+p).read();m=g.MAIN;find=g.scenetree.findObject
def state():return dict(frame=g.S.info().frame,starts=g.STARTS,objects=g.live,plants=g.m1_streamTrees.stats and g.m1_streamTrees.stats.made,log=list(g.LOGS.values()))
sp=g.INDEX.spawns[1].pos;g.CAR=g.vec3(sp[1],sp[2],sp[3])
g.PATH='/levels/m1_unbroken/main/';m.onClientStartMission(g.PATH);[g.S.onUpdate(.03) for _ in range(5)];print('M1 started      ',state())
a=state()
L.execute('mainLevel=MAIN');m.onClientEndMission();g.CB();print('M1 ended        ',state(),'unloaded',g.UNL)
g.PATH='/levels/small_island/main.level.json'
L.execute("OLDF=scenetree.findObject;scenetree.findObject=function(n) if n=='theForest' then return OLDF(n) end end")   # none of our plants there
for arg in(g.PATH,None):m.onClientStartMission(arg);[g.S.onUpdate(.03) for _ in range(5)];m.onUpdate(.03);print('other level     ',arg,state())
n=g.live;L.execute("PATH=''");m.onClientStartMission(None);print('path unknown, plants missing: no error',state())
L.execute("scenetree.findObject=OLDF;PATH='/levels/m1_unbroken/main/'");m.onClientEndMission();g.LOGS=L.table();m.onClientStartMission(g.PATH);[g.S.onUpdate(.03) for _ in range(5)];print('M1 again        ',state())
L.execute("PATH='/levels/small_island/main/'");k=g.live;m.onClientStartMission(g.PATH);print('other level without an end before: objects left alone',k==g.live,state())
L.execute("PATH='/levels/m1_unbroken/main/';m1_stream.start=function() error('test fault') end");m.onClientStartMission(g.PATH);print('fault in our start stays with us',state()['log'][-1:])
