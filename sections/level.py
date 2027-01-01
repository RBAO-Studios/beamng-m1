"""Level description, materials, scene objects, spawn points and test data."""
import sys,json,uuid,os,shutil
from common import *
from terrain import RT
ROOT=sys.argv[1];B=f'{ROOT}/levels/{LV}';A=f'/levels/{LV}/art';SHARED='/art/m1/textures'
pid=lambda n:str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),n))
T=lambda n:f'{SHARED}/{n}'
TL=lambda n:f'{A}/textures/{n}'
pid=lambda n:str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),LV+n))
def mat(n,ground=None,double=False,shadow=True,**st):
    s=dict(metallicFactor=0,roughnessFactor=.9);s.update(st);m=dict(name=n,mapTo=n);m['class']='Material';m.update(version=1.5,persistentId=pid('mat'+n),Stages=[s,{},{},{}])
    if ground:m['groundType']=ground
    if double:m['doubleSided']=True
    if not shadow:m['castShadows']=False
    m['materialTag0']='m1';return m
M=[mat('m1_asphalt','ASPHALT',baseColorMap=T('m1_asphalt_b.color.png'),normalMap=T('m1_asphalt_nm.normal.png'),roughnessMap=T('m1_asphalt_r.data.png'),roughnessFactor=1,useAnisotropic=True),
 mat('m1_line','ASPHALT',baseColorFactor=[.72,.72,.69,1],roughnessFactor=.6),
 mat('m1_verge','GRAVEL',baseColorMap=T('m1_verge_b.color.png'),useAnisotropic=True),
 mat('m1_concrete','CONCRETE',baseColorMap=T('m1_concrete_b.color.png'),useAnisotropic=True),
 mat('m1_rock','ROCK',baseColorMap=T('m1_rock_b.color.png'),normalMap=T('m1_rock_nm.normal.png'),useAnisotropic=True),
 mat('m1_steel','METAL',True,baseColorFactor=[.62,.64,.63,1],metallicFactor=.35,roughnessFactor=.55),
 mat('m1_post','ASPHALT',baseColorFactor=[.88,.88,.86,1],roughnessFactor=.6),mat('m1_red','ASPHALT',baseColorFactor=[.6,.03,.02,1],roughnessFactor=.4),
 mat('m1_water',shadow=False,baseColorFactor=[.045,.085,.08,1],roughnessFactor=.12),
 mat('m1_tunnel','CONCRETE',True,baseColorMap=T('m1_concrete_b.color.png'),baseColorFactor=[.55,.54,.52,1],useAnisotropic=True),
 mat('m1_shotcrete','ROCK',True,baseColorMap=T('m1_rock_b.color.png'),normalMap=T('m1_rock_nm.normal.png'),baseColorFactor=[.62,.64,.66,1],useAnisotropic=True),
 mat('m1_lamp','METAL',True,shadow=False,baseColorFactor=[1,.96,.86,1],emissiveFactor=[1,.93,.78],emissive=True,glow=True),
 mat('m1_dark','METAL',baseColorFactor=[.012,.013,.014,1],roughnessFactor=.6)]
GT=json.load(open(W+'ground_tex.json'))
for i,j in GT['near']:n=f'm1_g{RID}_{i}_{j}'.replace('-','m');M.append(mat(n,'GRASS',baseColorMap=TL(n+'_b.color.png'),detailMap=T('m1_ground_detail3.data.png'),detailScale=[784,784],roughnessFactor=1,useAnisotropic=True))
for i,j in GT['far']:n=f'm1_f{RID}_{i}_{j}'.replace('-','m');M.append(mat(n,shadow=False,baseColorMap=TL(n+'_b.color.png'),roughnessFactor=1))
objs=[o for p in('ground','road','barrier','sign','site','town') for o in json.load(open(W+f'build_{p}.json'))['objs']]
used={m for o in objs if o['name'].startswith('sign_') for m in __import__('re').findall('<material id="([^"]+)"',open(f"{B}/art/shapes/{o['name']}.dae").read())}
for f in json.load(open('signs/shapes.json')):
    if f['mat'] in used:M.append(mat(f['mat'],'METAL',baseColorMap=T('../signs/'+f['mat']+'_b.color.png').replace('/textures/../','/'),roughnessFactor=.45,useAnisotropic=True))
M+=[mat('m1_wall','CONCRETE',baseColorFactor=[.43,.35,.24,1],roughnessFactor=.85),mat('m1_roof','METAL',baseColorFactor=[.105,.15,.12,1],roughnessFactor=.45,metallicFactor=.2),mat('m1_trim','METAL',baseColorFactor=[.06,.075,.068,1],roughnessFactor=.5),
 mat('m1_door','METAL',baseColorFactor=[.025,.085,.06,1],roughnessFactor=.5),mat('m1_glass','METAL',baseColorFactor=[.19,.26,.28,1],roughnessFactor=.2),mat('m1_wood','WOOD',baseColorFactor=[.21,.107,.045,1],roughnessFactor=.75),mat('m1_signblue','METAL',baseColorFactor=[.007,.06,.31,1],roughnessFactor=.45)]
for o in objs:
    if o['name'].startswith('rest_'):n_=o['name'];M.append(mat(f'm1_site_{n_}','CONCRETE',baseColorMap=T(f'm1_site_{n_}_b.color.png').replace('/textures/','/signs/'),roughnessFactor=.85))
WTEX=dict(w_cream='render',w_brick='brick',w_white='board',w_grey='board',w_tan='render',r_terra='rooftile',r_grey='corr',r_dark='rooftile',r_red='corr',r_light='corr')   # pictures of walls and roofs, near white, coloured by the factor
M+=[mat('m1_'+n,'METAL' if n[0]=='r' else 'CONCRETE',**(dict(baseColorMap=T('m1_'+WTEX[n]+'_b.color.png'),useAnisotropic=True,baseColorFactor=[min(1,v*1.3) for v in c]+[1]) if n in WTEX else dict(baseColorFactor=[*c,1])),roughnessFactor=r_) for n,c,r_ in(('w_cream',(.55,.47,.34),.9),('w_brick',(.27,.105,.065),.9),('w_white',(.68,.67,.63),.8),('w_grey',(.33,.34,.34),.8),('w_tan',(.42,.33,.22),.9),('r_terra',(.33,.115,.06),.8),('r_grey',(.25,.265,.27),.5),('r_dark',(.055,.06,.065),.55),('r_red',(.2,.045,.035),.55),('r_light',(.5,.51,.5),.5),('brand',(.02,.12,.33),.45))]
M+=[mat('m1_p_'+n,'CONCRETE',baseColorMap=T('m1_pic_house_b.color.png'),baseColorFactor=[min(1,v*1.22) for v in c]+[1],roughnessFactor=.8) for n,c in dict(cream=(.55,.47,.34),brick=(.27,.105,.065),white=(.68,.67,.63),grey=(.33,.34,.34),tan=(.42,.33,.22)).items()]
M+=[mat('m1_city','CONCRETE',baseColorMap=T('m1_city_b.color.png'),roughnessFactor=.75,useAnisotropic=True),mat('m1_street','ASPHALT',baseColorMap=T('m1_street_b.color.png'),roughnessFactor=.9,useAnisotropic=True),mat('m1_lot','ASPHALT',baseColorMap=T('m1_lot_b.color.png'),roughnessFactor=.9,useAnisotropic=True)]
M.append(mat('m1_sign_back','METAL',baseColorFactor=[.27,.29,.3,1],roughnessFactor=.6))
json.dump({m['name']:m for m in M},open(f'{B}/art/m1.materials.json','w'),indent=2)
# scene
def items(rel,rows):
    p=f'{B}/main/{rel}';os.makedirs(p,exist_ok=True);open(f'{p}/items.level.json','w',newline='\n').write(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
def ob(cls,name,parent=None,**k):
    d={'name':name,'class':cls,'persistentId':pid(cls+name)}
    if parent:d['__parent']=parent
    d.update(k);return d
groups=sorted({o['group'] for o in objs}-set())
items('',[ob('SimGroup','MissionGroup',enabled='1')]);items('MissionGroup',[ob('SimGroup',g,'MissionGroup') for g in['PlayerDropPoints','Sky']+groups])
for g in groups:items('MissionGroup/'+g,[ob('TSStatic',o['name'],g,position=[round(q,3) for q in o['pos']],shapeName=f"{A}/shapes/{o['name']}.dae",collisionType=o['coll'],decalType='None',**({} if o['shadow'] else {'castShadows':False})) for o in objs if o['group']==g])
sp=[];rows=[];TT=RG['title'].split(' to ');PL=[(n,s) for n,s in json.load(open('places.json')) if S0+2500<s<S1-1500]
SPN=[('spawn_default',0,S0+60,f'Northbound start, {TT[0]}',f'Drive north to {TT[1]}.'),('spawn_southbound',1,SB0+60,f'Southbound start, {TT[1]}',f'Drive south to {TT[0]}.')]+[(f'spawn_{i+1:02d}',0,s,f'{n}, northbound',f'{(s-S0)/1000:.0f} km from the southern end of this section.') for i,(n,s) in enumerate(PL)]
for n,ci,s,title,desc in SPN:
    c=chains[ci];p,q=at(c,s,1.75),at(c,s+6,1.75);d=(q-p)/np.linalg.norm(q-p);h=np.hypot(d[0],d[1]);f=np.array([d[0]/h,d[1]/h]);p=p+[0,0,.4]
    # cars face -Y in their own frame, so the marker is turned half a circle from the driving direction; mainLevel.lua corrects it if the game reads it the other way
    rows.append(ob('SpawnSphere',n,'PlayerDropPoints',position=np.round(p,3).tolist(),rotationMatrix=np.round([-f[1],f[0],0,-f[0],-f[1],0,0,0,1],6).tolist(),dataBlock='SpawnSphereMarker',autoplaceOnSpawn='0',enabled='1',homingCount='0',indoorWeight='1',isAIControlled='0',lockCount='0',outdoorWeight='1',radius=5,sphereWeight='1'))
    sp.append(dict(name=n,title=title,desc=desc,pos=np.round(p,3).tolist(),dir=np.round(d,5).tolist()))
for q in sp:assert RT.query(q['pos'][:2])[0]<14,('start point is not on the motorway',q)
items('MissionGroup/PlayerDropPoints',rows)
items('MissionGroup/Sky',[ob('LevelInfo','theLevelInfo','Sky',canvasClearColor=[1,1,1,255],enabled='1',fogAtmosphereHeight=1000,fogColor=[.741,.816,.925,1],fogDensity=.0001,globalEnviromentMap='BNG_Sky_01_cubemap',gravity=-9.81,nearClip=.1,visibleDistance=16000),
 ob('ScatterSky','sunsky','Sky',position=[0,0,100],ambientScale=[1,.894,.78,1],ambientScaleGradientFile='art/sky_gradients/default/gradient_ambient.png',azimuth=57.3,colorize=[.22,.349,.608,1],colorizeGradientFile='art/sky_gradients/default/gradient_colorize.png',elevation=144,enableFogFallBack=False,flareScale=5,flareType='BNG_Sunflare_3',fogScale=[.396,.667,1,1],fogScaleGradientFile='art/sky_gradients/default/gradient_fog.png',mieScattering=.00043,moonMat='Moon_Mat',moonScale=.3,nightColor=[1,.894,.78,1],nightCubemap='nightCubemap',nightFogColor=[.396,.667,1,1],nightFogGradientFile='art/sky_gradients/default/gradient_fog.png',nightGradientFile='art/sky_gradients/default/gradient_ambient.png',occlusionScale=.025,skyBrightness=40,sunScale=[.996,.812,.706,1],sunScaleGradientFile='art/sky_gradients/default/gradient_sunscale.png',useNightCubemap=True),
 ob('TimeOfDay','tod','Sky',position=[0,0,100],axisTilt=10,play=False,dayLength=1800,startTime=.08,time=.08)])
km=(S1-S0)/1000
json.dump(dict(title=f'M1 section {RID} of {len(REGIONS)}: {RG["title"]}',description=f'M1 Pacific Motorway and Highway at true 1:1 scale, Sydney towards Brisbane. Section {RID}: {RG["title"]}, {km:.0f} km each way. Roads (c) OpenStreetMap contributors (ODbL). Elevation: Geoscience Australia and NSW Spatial Services (CC BY 4.0). Tree positions: canopy height map by Meta and World Resources Institute (CC BY 4.0), source imagery (c) 2016 Vantor. Ground colour: contains modified Copernicus Sentinel data 2026.',previews=['preview.jpg'],size=[int(v) for v in np.ptp(RT.data,axis=0)+4000],biome='East coast bush and farmland',roads='Motorway',suitablefor='Highway driving',features=RG['title'],country='Australia',region='New South Wales',authors='RBAO Studio Development',defaultSpawnPointName='spawn_default',supportsTraffic=False,supportsTimeOfDay=True,
 spawnPoints=[dict(objectname=s['name'],translationId=s['title'],description=s['desc'],preview='preview.jpg') for s in sp]),open(f'{B}/info.json','w'),indent=2,ensure_ascii=False)
# trees and bushes: BeamNG's own plants, only pointed at, with copies of their material definitions
if os.path.exists(W+'trees.npz'):
    from trees import KIND,SOLID
    z=np.load(W+('trees_base.npz' if RID>=12 and os.path.exists(W+'trees_base.npz') else 'trees.npz'));os.makedirs(f'{B}/art/forest',exist_ok=True);shutil.rmtree(f'{B}/forest',ignore_errors=True);os.makedirs(f'{B}/forest');D_={};cnt={}
    key=np.char.add(np.char.add('m1_',z['n']),np.where((z['d']<SOLID)&(z['bush']==0),'_solid',''))
    for n in np.unique(key).tolist():
        w=np.where(key==n)[0];k=n[3:].replace('_solid','');bush=bool(z['bush'][w[0]]);c_,s_=np.cos(z['yaw'][w]),np.sin(z['yaw'][w]);P=z['P'][w];sc=z['s'][w];cnt[n]=len(w)
        with open(f'{B}/forest/{n}.forest4.json','w',newline='\n') as f:
            f.writelines('{"ctxid":0,"pos":[%.2f,%.2f,%.2f],"rotationMatrix":[%.4g,%.4g,0,%.4g,%.4g,0,0,0,1],"scale":%.3g,"type":"%s"}\n'%(*p,a,b,-b,a,q,n) for p,a,b,q in zip(P.tolist(),c_.tolist(),s_.tolist(),sc.tolist()))
        D_[n]={'name':n,'internalName':n,'class':'TSForestItemData','persistentId':pid('forest'+n),'shapeFile':KIND[k][0],'collidable':'_solid' in n,'branchAmp':.01 if bush else .15,'detailAmp':.3 if bush else .15,'detailFreq':4 if bush else 1,'mass':1 if bush else 10,'trunkBendScale':.02 if bush else .005,'windScale':.5}
    json.dump(D_,open(f'{B}/art/forest/managedItemData.json','w'),indent=1);shutil.copy('plants.materials.json',f'{B}/art/plants.materials.json')
    with open(f'{B}/main/MissionGroup/items.level.json','a',newline='\n') as f_:f_.write(json.dumps(ob('Forest','theForest','MissionGroup',position=[0,0,0]),separators=(',',':'))+'\n')
    print('forest',cnt)
ck=[]
for ci,a,b in((0,S0+10,S1-10),(1,SB0+10,SB1-10)):
    c=chains[ci]
    for s in np.arange(a,b,100.):
        for lat in(-3.5,0.,3.5):
            if abs(lat)<min(lp(c,'L',s),lp(c,'R',s)):ck.append(np.round(at(c,s,lat),3).tolist()+[round(s/1000,2),'NB' if ci==0 else 'SB'])
path=[[np.round(at(c,s,1.75),2).tolist() for s in np.arange(a+20,b-20,20.)] for c,a,b in((chains[0],S0,S1),(chains[1],SB0,SB1))]
nb_=lambda k,sp:{} if not 0<=k<len(REGIONS) else dict(level=f"m1_{k+1:02d}_{REGIONS[k]['key']}",spawn=sp,title=REGIONS[k]['title'])
join={k:v for k,v in dict(nextLevel=nb_(RID,'spawn_default'),prevLevel=nb_(RID-2,'spawn_southbound')).items() if v}
json.dump(dict(**join,version=2,level=LV,section=RID,title=RG['title'],spawns=sp,checks=ck,path=dict(nb=path[0],sb=path[1]),speed=dict(nb=[[s-S0,v] for s,v in chains[0]['spd']],sb=[[s-SB0,v] for s,v in chains[1]['spd']])),open(f'{B}/m1_test.json','w'),separators=(',',':'));print(len(objs),'objects',len(ck),'road checks',len(sp),'start points')
open(f'{B}/mainLevel.lua','w',newline='\n').write(open('mainLevel.lua').read().replace('@LEVEL@',LV));import section_preview;section_preview.draw(f'{B}/preview.jpg')
