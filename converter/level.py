"""Level description, materials, scene objects, spawn points and test data."""
import sys,json,uuid,os,shutil
from common import *
from terrain import SB0,SB1
ROOT=sys.argv[1];LV='m1_hawkesbury_test';B=f'{ROOT}/levels/{LV}';A=f'/levels/{LV}/art'
pid=lambda n:str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),n))
os.makedirs(f'{B}/art/textures',exist_ok=True)
for f in os.listdir('tex'):shutil.copy(f'tex/{f}',f'{B}/art/textures/{f}')
T=lambda n:f'{A}/textures/{n}'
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
 mat('m1_ground_far',shadow=False,baseColorMap=T('m1_ground_far_b.color.png'),roughnessFactor=1)]
M+=[mat(f'm1_ground_{j}','GRASS',baseColorMap=T(f'm1_ground_{j}_b.color.png'),detailMap=T('m1_ground_detail3.data.png'),detailScale=[544,544],roughnessFactor=1,useAnisotropic=True) for j in range(3)]
for f in json.load(open('signs/shapes.json')):
    shutil.copy(f"signs/tex/{f['mat']}_b.color.dds",f'{B}/art/textures/');M.append(mat(f['mat'],'METAL',baseColorMap=T(f['mat']+'_b.color.png'),roughnessFactor=.45,useAnisotropic=True))
M+=[mat('m1_wall','CONCRETE',baseColorFactor=[.43,.35,.24,1],roughnessFactor=.85),mat('m1_roof','METAL',baseColorFactor=[.105,.15,.12,1],roughnessFactor=.45,metallicFactor=.2),mat('m1_trim','METAL',baseColorFactor=[.06,.075,.068,1],roughnessFactor=.5),
 mat('m1_door','METAL',baseColorFactor=[.025,.085,.06,1],roughnessFactor=.5),mat('m1_glass','GLASS',baseColorFactor=[.19,.26,.28,1],roughnessFactor=.2),mat('m1_wood','WOOD',baseColorFactor=[.21,.107,.045,1],roughnessFactor=.75),mat('m1_signblue','METAL',baseColorFactor=[.007,.06,.31,1],roughnessFactor=.45)]
for n_ in('rest_nb','rest_sb'):shutil.copy(f'signs/tex/m1_site_{n_}_b.color.dds',f'{B}/art/textures/');M.append(mat(f'm1_site_{n_}','CONCRETE',baseColorMap=T(f'm1_site_{n_}_b.color.png'),roughnessFactor=.85))
M.append(mat('m1_sign_back','METAL',baseColorFactor=[.27,.29,.3,1],roughnessFactor=.6))
json.dump({m['name']:m for m in M},open(f'{B}/art/m1.materials.json','w'),indent=2)
# scene
def items(rel,rows):
    p=f'{B}/main/{rel}';os.makedirs(p,exist_ok=True);open(f'{p}/items.level.json','w',newline='\n').write(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
def ob(cls,name,parent=None,**k):
    d={'name':name,'class':cls,'persistentId':pid(cls+name)}
    if parent:d['__parent']=parent
    d.update(k);return d
objs=[o for p in('ground','road','barrier','sign','site') for o in json.load(open(f'build_{p}.json'))['objs']];groups=sorted({o['group'] for o in objs}-{'M1_side','M1_low'})   # the last two are made by mainLevel.lua only
items('',[ob('SimGroup','MissionGroup',enabled='1')]);items('MissionGroup',[ob('SimGroup',g,'MissionGroup') for g in['PlayerDropPoints','Sky']+groups])
for g in groups:items('MissionGroup/'+g,[ob('TSStatic',o['name'],g,position=[round(q,3) for q in o['pos']],shapeName=f"{A}/shapes/m1v2/{o['name']}.dae",collisionType=o['coll'],decalType='None',**({} if o['shadow'] else {'castShadows':False})) for o in objs if o['group']==g])
sp=[];rows=[]
for n,ci,s,title,desc in(('spawn_default',0,16060,'Northbound start, Cowan','Start of the section. Drive north through the sandstone cuttings to the Hawkesbury River.'),
  ('spawn_bridge_nb',0,22700,'Hawkesbury River bridge, northbound','Just before the bridge.'),('spawn_southbound',1,SB0+60,'Southbound start, Mount White side','Drive south, down to the river and up to Cowan.'),
  ('spawn_bridge_sb',1,SB0+2506,'Hawkesbury River bridge, southbound','Just before the bridge.')):
    c=chains[ci];p,q=at(c,s,1.75 if ci==1 else 3.5),at(c,s+6,1.75 if ci==1 else 3.5);d=(q-p)/np.linalg.norm(q-p);h=np.hypot(d[0],d[1]);f=np.array([d[0]/h,d[1]/h]);p=p+[0,0,.4]
    # cars face -Y in their own frame, so the marker is turned half a circle from the driving direction; mainLevel.lua corrects it if the game reads it the other way
    rows.append(ob('SpawnSphere',n,'PlayerDropPoints',position=np.round(p,3).tolist(),rotationMatrix=np.round([-f[1],f[0],0,-f[0],-f[1],0,0,0,1],6).tolist(),dataBlock='SpawnSphereMarker',autoplaceOnSpawn='0',enabled='1',homingCount='0',indoorWeight='1',isAIControlled='0',lockCount='0',outdoorWeight='1',radius=5,sphereWeight='1'))
    sp.append(dict(name=n,title=title,desc=desc,pos=np.round(p,3).tolist(),dir=np.round(d,5).tolist()))
from terrain import RT
for q in sp:assert RT.query(q['pos'][:2])[0]<10,('start point is not on the motorway',q)
items('MissionGroup/PlayerDropPoints',rows)
items('MissionGroup/Sky',[ob('LevelInfo','theLevelInfo','Sky',canvasClearColor=[1,1,1,255],enabled='1',fogAtmosphereHeight=1000,fogColor=[.741,.816,.925,1],fogDensity=.0001,globalEnviromentMap='BNG_Sky_01_cubemap',gravity=-9.81,nearClip=.1,visibleDistance=16000),
 ob('ScatterSky','sunsky','Sky',position=[0,0,100],ambientScale=[1,.894,.78,1],ambientScaleGradientFile='art/sky_gradients/default/gradient_ambient.png',azimuth=57.3,colorize=[.22,.349,.608,1],colorizeGradientFile='art/sky_gradients/default/gradient_colorize.png',elevation=144,enableFogFallBack=False,flareScale=5,flareType='BNG_Sunflare_3',fogScale=[.396,.667,1,1],fogScaleGradientFile='art/sky_gradients/default/gradient_fog.png',mieScattering=.00043,moonMat='Moon_Mat',moonScale=.3,nightColor=[1,.894,.78,1],nightCubemap='nightCubemap',nightFogColor=[.396,.667,1,1],nightFogGradientFile='art/sky_gradients/default/gradient_fog.png',nightGradientFile='art/sky_gradients/default/gradient_ambient.png',occlusionScale=.025,skyBrightness=40,sunScale=[.996,.812,.706,1],sunScaleGradientFile='art/sky_gradients/default/gradient_sunscale.png',useNightCubemap=True),
 ob('TimeOfDay','tod','Sky',position=[0,0,100],axisTilt=10,play=False,dayLength=1800,startTime=.08,time=.08)])
km=(S1-S0)/1000
json.dump(dict(title='M1 Hawkesbury River test (10 km)',description=f'Test section of the M1 Pacific Motorway at true 1:1 scale: {km:.0f} km each way from Cowan across the Hawkesbury River towards Mount White. Roads (c) OpenStreetMap contributors (ODbL). Elevation: Geoscience Australia 5 m LiDAR (CC BY 4.0), gaps filled from NSW Spatial Services. Tree positions: canopy height map by Meta and World Resources Institute (CC BY 4.0), source imagery (c) 2016 Vantor. Ground colour: contains modified Copernicus Sentinel data 2026.',previews=['preview.jpg'],size=[16240,16240],biome='Sandstone bushland and river',roads='Six-lane motorway',suitablefor='Highway driving',features='Hawkesbury River bridge, sandstone cuttings',country='Australia',region='New South Wales',authors='RBAO Studio Development',defaultSpawnPointName='spawn_default',supportsTraffic=False,supportsTimeOfDay=True,
 spawnPoints=[dict(objectname=s['name'],translationId=s['title'],description=s['desc'],preview='preview.jpg') for s in sp]),open(f'{B}/info.json','w'),indent=2,ensure_ascii=False)
# trees and bushes: BeamNG's own plants, only pointed at, with copies of their material definitions
if os.path.exists('trees.json'):
    from trees import KIND,SOLID
    TI_=json.load(open('trees.json'));os.makedirs(f'{B}/art/forest',exist_ok=True);shutil.rmtree(f'{B}/forest',ignore_errors=True);os.makedirs(f'{B}/forest');rowsF={};D_={}
    for k,x,y,z,yaw,s,d,bush in TI_:
        n=f"m1_{k}{'_solid' if d<SOLID and not bush else ''}";c_,s_=float(np.cos(yaw)),float(np.sin(yaw))
        rowsF.setdefault(n,[]).append(json.dumps(dict(ctxid=0,pos=[x,y,z],rotationMatrix=[round(c_,5),round(s_,5),0,round(-s_,5),round(c_,5),0,0,0,1],scale=s,type=n),separators=(',',':')))
        if n not in D_:
            D_[n]={'name':n,'internalName':n,'class':'TSForestItemData','persistentId':pid('forest'+n),'shapeFile':KIND[k][0],'collidable':'_solid' in n,'branchAmp':.01 if bush else .15,'detailAmp':.3 if bush else .15,'detailFreq':4 if bush else 1,'mass':1 if bush else 10,'trunkBendScale':.02 if bush else .005,'windScale':.5}
    for n,r in rowsF.items():open(f'{B}/forest/{n}.forest4.json','w',newline='\n').write('\n'.join(r)+'\n')
    json.dump(D_,open(f'{B}/art/forest/managedItemData.json','w'),indent=1);shutil.copy('plants.materials.json',f'{B}/art/plants.materials.json')
    with open(f'{B}/main/MissionGroup/items.level.json','a',newline='\n') as f_:f_.write(json.dumps(ob('Forest','theForest','MissionGroup',position=[0,0,0]),separators=(',',':'))+'\n')
    print('forest',{k:len(v) for k,v in rowsF.items()})
ck=[]
for ci,a,b in((0,S0+10,S1-10),(1,SB0+10,SB1-10)):
    c=chains[ci]
    for s in np.arange(a,b,25.):
        for lat in(-3.5,0.,3.5):
            if abs(lat)<min(lp(c,'L',s),lp(c,'R',s)):ck.append(np.round(at(c,s,lat),3).tolist()+[round((s-S0)/1000+16 if ci==0 else 26-(s-SB0)/1000,2),'NB' if ci==0 else 'SB'])
pieces=[dict(name=o['name'],group=o['group'],shape=f"{A}/shapes/m1v2/{o['name']}.dae",pos=o['pos'],coll=o['coll']) for o in objs if o['group']!='M1_far']
json.dump(dict(version=1,spawns=sp,checks=ck,pieces=pieces),open(f'{B}/m1_test.json','w'),separators=(',',':'));print(len(objs),'objects',len(ck),'road checks',len(pieces),'pieces')
shutil.copy('mainLevel.lua',f'{B}/mainLevel.lua')
