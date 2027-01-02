"""The unbroken drive: one thin level that streams the pieces of several sections. Usage: unbroken.py OUT section..."""
import sys,json,os,shutil,uuid,re,glob,numpy as np
import importlib
os.environ['REGION']='0'
import common as C
OUT=sys.argv[1];SEC=[int(q) for q in sys.argv[2:]];B=f'{OUT}/levels/m1_unbroken';H=C.HERE;R=C.REGIONS;lv=lambda j:f"m1_{j:02d}_{R[j-1]['key']}";nb,sb=C.chains[:2]
os.makedirs(B+'/art',exist_ok=True);shutil.rmtree(B+'/trees',ignore_errors=True);shutil.rmtree(B+'/main',ignore_errors=True)
import subprocess
S6=json.loads(subprocess.run([sys.executable,'-c',"import common as C,numpy as np,json\nr={}\nfor j in range(12,len(C.REGIONS)):\n  nb=C.chains[0];s=C.REGIONS[j-1]['nb'][1];d=C.at(nb,s+30,0.)[:2]-C.at(nb,s-30,0.)[:2];d/=np.hypot(*d);r[j]=[C.at(nb,s,0.)[:2].tolist(),d.tolist()]\nprint(json.dumps(r))"],env={**os.environ,'REGION':'0','M1DATA':H+'/data6'},capture_output=True,text=True,check=True).stdout.splitlines()[-1])
def seam(j):                               # line between section j and j+1, in the model's own frame; from section 12 on the newest model
    if str(j) in S6:return tuple(np.array(q) for q in S6[str(j)])
    s=R[j-1]['nb'][1];d=C.at(nb,s+30,0.)[:2]-C.at(nb,s-30,0.)[:2];d/=np.hypot(*d);return C.at(nb,s,0.)[:2],d
HOW=os.environ.get('SOLID','joined')
DROP={(3,'town_48_29'),(11,'town_m26_m55')}  # single houses just past a section's end, on the lanes of the next section (town.py now avoids them)
NOTREE={12:[(-45.72,24996.52),(-40.55,24976.23)]}   # trees in front of a sign that the rule in trees.py does not catch (Brisbane, Tugun, Tweed Heads, km 781.7)
LIFT=20.                                 # metres the whole map stands higher: BeamNG keeps a solid floor at height 0 in levels without terrain (Tugun tunnel: -5.8 m)
idx=dict(lift=LIFT,sections=[],pieces=[],seams=[],spawns=[],cells=[],plants=[]);M={};plants={};items={};paths=dict(nb=[],sb=[])
KIND=dict(ground='ground',road='road',barrier='barrier',sign='sign',site='site',town='town')
def box(path):                             # half the side of the square a piece covers, about its position
    t=open(path).read(400000);m=re.search(r'-p-a" count="\d+">([^<]*)',t);v=np.array(m.group(1).split(),float);v=v[:len(v)//3*3].reshape(-1,3);return float(np.abs(v[:,:2]).max())
for n,j in enumerate(SEC,1):
    c=R[j-1]['c'];W=f'{H}/work/r{j}/';first=len(idx['pieces'])+1;src=f'{H}/out/levels/{lv(j)}'
    for part,k in KIND.items():
        f=W+f"build_{part}{'_u' if part=='ground' else ''}.json"
        for o in json.load(open(f))['objs']:
            if (j,o['name']) in DROP:continue
            if o['name']=='water':kk,r='far',99999.
            else:kk=('far' if o['group']=='M1_far' else k);r=2048. if kk=='far' else 256.
            p=f"/levels/m1_unbroken/art/shapes/r{j}/{o['name']}.dae" if part=='ground' else f"/levels/{lv(j)}/art/shapes/{o['name']}.dae"
            if os.path.exists(f"{B}/art/shapes/r{j}/{o['name']}.dae"):p=f"/levels/m1_unbroken/art/shapes/r{j}/{o['name']}.dae"   # changed near a join
            if o['name'].startswith('suburb_'):r=512.
            if kk=='ground':q=re.match(r'ground_(\d+)',o['name']);r=float(q.group(1))/2
            idx['pieces'].append(dict(f=p,k=kk,s=n,x=o['pos'][0],y=o['pos'][1],r=r,**({} if o['coll']=='None' else dict(c=o['coll']))))
    if os.path.exists(f'{B}/{HOW}_{j}.json'):   # small tiles carry the car instead of the pieces that are drawn
        for q in idx['pieces'][first-1:]:
            if q['k']=='ground':q.pop('c',None)
        for o in json.load(open(f'{B}/{HOW}_{j}.json')):
            q=re.match(r'[a-z]+_(\d+)',o['name']);idx['pieces'].append(dict(f=f"/levels/m1_unbroken/art/shapes/r{j}/{o['name']}.dae",k='solid',s=n,x=o['pos'][0],y=o['pos'][1],r=float(q.group(1))/2,c='Collision Mesh'))
    else:print('section',j,'has no small solid tiles')
    for o in json.load(open(f'{B}/cards_{j}.json')):idx['pieces'].append(dict(f=f"/levels/m1_unbroken/art/shapes/r{j}/{o['name']}.dae",k=o['kind'],s=n,x=o['pos'][0],y=o['pos'][1],r=o['r']))   # picture trees, see cards.py
    if os.path.exists(f'{B}/crops_{j}.json'):
        for o in json.load(open(f'{B}/crops_{j}.json')):idx['pieces'].append(dict(f=f"/levels/m1_unbroken/art/shapes/r{j}/{o['name']}.dae",k=o['kind'],s=n,x=o['pos'][0],y=o['pos'][1],r=o['r']))   # farms, see crops.py
    M.update(json.load(open(src+'/art/m1.materials.json')));plants.update(json.load(open(src+'/art/plants.materials.json')))
    if j>=8:                               # plants of the green coast, see lush.py
        plants.update(json.load(open('lush.materials.json')));base=json.load(open(f'{H}/out/levels/{lv(8)}/art/forest/managedItemData.json'))
        for k,f_ in json.load(open(W+'lush_shapes.json')).items():
            for q in('','_solid') if k[:4]=='rain' else ('',):
                it=dict(base['m1_'+('bangalow' if k[:4]=='rain' else 'shrub')+q]);it.update(name=f'm1_{k}{q}',internalName=f'm1_{k}{q}',persistentId=str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),'lush'+k+q)),shapeFile=f_);items[f'm1_{k}{q}']=it
    for k,v in json.load(open(src+'/art/forest/managedItemData.json')).items():items.setdefault(k,v)
    g=json.load(open(W+'ground_tex.json'));u=json.load(open(W+'ground_tex_u.json'));assert all(q in g[k] for k in u for q in u[k]),'a ground picture is missing'
    sec=dict(c=c,title=R[j-1]['title'],first=first,last=len(idx['pieces']),number=j,level='/levels/'+lv(j));T=json.load(open(src+'/m1_test.json'))
    for q in T['spawns']:idx['spawns'].append(dict(s=n,name=f"s{j}_{q['name'][6:]}",title=q['title'],desc=q['desc'],pos=[q['pos'][0],q['pos'][1],round(q['pos'][2]+LIFT,3)],dir=q['dir']))
    for k in('nb','sb'):paths[k].append([[round(p[0]+c[0],2),round(p[1]+c[1],2),round(p[2]+LIFT,2)] for p in T['path'][k]])
    if n<len(SEC):p,d=seam(j);idx['seams'].append(dict(p=p.round(3).tolist(),d=d.round(8).tolist()))
    # plants, cut at the lines
    z=dict(np.load(W+'trees.npz'));P=z['P'];keep=np.load(W+'dm.npy')<130.   # real plants only beside the road, pictures stand further out
    for jj,sd in((j,-1),(j-1,1)):
        if jj in SEC and jj+1 in SEC:p,d=seam(jj);keep&=((P[:,:2]+c-p)@d)*sd>0
    for q in NOTREE.get(j,[]):k_=np.hypot(*(P[:,:2]-q).T)<.5;assert k_.sum()==1,(j,q,'tree not found');keep&=~k_
    if os.path.exists(f'{OUT}/notree_{j}.json'):keep[json.load(open(f'{OUT}/notree_{j}.json'))]=False   # signview.py
    from_=len(idx['cells'])+1;key=np.char.add(np.char.add('m1_',z['n']),np.where((z['d']<15)&(z['bush']==0),'_solid',''))[keep]
    for k in np.unique(key):
        if k not in idx['plants']:idx['plants'].append(str(k))
    pi=np.array([idx['plants'].index(k)+1 for k in key]);P=P[keep];A=np.rint(np.c_[pi,P*100,z['yaw'][keep]*1000,z['s'][keep]*1000]).astype(int);ce=np.floor(P[:,:2]/250).astype(int);u,inv=np.unique(ce,axis=0,return_inverse=True);os.makedirs(f'{B}/trees/{j}',exist_ok=True)
    o=np.argsort(inv.ravel(),kind='stable');cut=np.r_[0,np.cumsum(np.bincount(inv.ravel()))]
    for i,(a,b) in enumerate(u.tolist()):open(f'{B}/trees/{j}/{i}.txt','w').write(' '.join(map(str,A[o[cut[i]:cut[i+1]]].ravel().tolist())));idx['cells'].append(dict(f=f'{j}/{i}.txt',s=n,x=a*250+125,y=b*250+125))
    sec['cells']=[from_,len(idx['cells'])];idx['sections'].append(sec)
S=np.array([q['pos'][:2] for q in idx['spawns']]);D=np.hypot(*(S[:,None]-S[None]).transpose(2,0,1));D[np.diag_indices(len(S))]=1e9;print('start points',len(S),'closest pair',D.min().round())
idx['paths']={k:sum(v if k=='nb' else v[::-1],[]) for k,v in paths.items()}
from pool import need;idx['pool']=need(B,idx);print('plants kept ready',sum(idx['pool']))
fx={}
for j in SEC:                                          # roadfix.py: road shapes without hidden layers
    f=f'{OUT}/roadfix_{j}.json';fx.update(json.load(open(f)) if os.path.exists(f) else {})
for j in SEC:                                          # pierfix.py: bridge piers as solid as they look
    f=f'{OUT}/pierfix_{j}.json';fx.update(json.load(open(f)) if os.path.exists(f) else {})
for j in SEC:                                          # signfix.py: sign posts turned square to their sign
    f=f'{OUT}/signfix_{j}.json';fx.update(json.load(open(f)) if os.path.exists(f) else {})
for p in idx['pieces']:p['f']=fx.get(p['f'],p['f'])
print('road shapes replaced',len(fx));json.dump(idx,open(B+'/index.json','w'),separators=(',',':'));M['m1_treecards']={'name':'m1_treecards','mapTo':'m1_treecards','class':'Material','version':1.5,'persistentId':str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),'treecards')),'Stages':[dict(baseColorMap='/levels/m1_unbroken/art/textures/m1_treecards_b.color.png',baseColorFactor=[.75,.75,.75,1],emissive=True,emissiveFactor=[.35,.35,.35],emissiveMap='/levels/m1_unbroken/art/textures/m1_treecards_b.color.png',emissiveIntensityNits=20000,opacityMap='/levels/m1_unbroken/art/textures/m1_treecards_o.data.png',metallicFactor=0,roughnessFactor=1),{},{},{}],'alphaTest':True,'alphaRef':115,'castShadows':False,'materialTag0':'m1'}
g_=json.loads(json.dumps(M['m1_treecards']).replace('m1_treecards','m1_treecards_g'));g_['persistentId']=str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),'treecards_g'));M['m1_treecards_g']=g_
for q,o_ in(('m1_cane',''),('m1_canetop','')):               # sugar cane, see canetex.py
    v=json.loads(json.dumps(M['m1_treecards']).replace('m1_treecards',q));v['persistentId']=str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),q));M[q]=v
M['m1_canetop'].update(alphaTest=False);M['m1_canetop']['Stages'][0].pop('opacityMap')
for q,f_ in(('g',[.74,.97,.50,1]),('m',[.86,.97,.74,1])):
    v=json.loads(json.dumps(M['m1_verge']).replace('m1_verge"','m1_verge_'+q+'"'));v['Stages'][0]['baseColorFactor']=f_;v['persistentId']=str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),'verge'+q));M['m1_verge_'+q]=v
json.dump(M,open(B+'/art/m1.materials.json','w'),separators=(',',':'));json.dump(plants,open(B+'/art/plants.materials.json','w'))
os.makedirs(B+'/art/forest',exist_ok=True);json.dump(items,open(B+'/art/forest/managedItemData.json','w'),indent=1)
# the level itself: sky, start points, an empty forest
pid=lambda n:str(uuid.uuid5(uuid.UUID('6f1d7d1e-3b0c-4c53-9a77-0d1a5c0b7e10'),'unbroken'+n))
def items_(rel,rows):os.makedirs(f'{B}/main/{rel}',exist_ok=True);open(f'{B}/main/{rel}/items.level.json','w',newline='\n').write(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
def ob(cls,name,parent=None,**k):return {'name':name,'class':cls,'persistentId':pid(cls+name),**({'__parent':parent} if parent else {}),**k}
items_('',[ob('SimGroup','MissionGroup',enabled='1')]);items_('MissionGroup',[ob('SimGroup',g,'MissionGroup') for g in('PlayerDropPoints','Sky')]+[ob('Forest','theForest','MissionGroup',position=[0,0,0])])
src=f'{H}/out/levels/{lv(SEC[0])}/main/MissionGroup/Sky/items.level.json';SKYFIX=dict(tod=dict(version=2,animate='0',animate0='0',azimuthOverride=0,enableStartTimeFallBack=False,latitude=-32.0,longitude=152.0,utcOffset='10',axisTilt=23.4,rotationMatrix=[1,0,0,0,1,0,0,0,1]),   # without these the sun stands still
 sunsky=dict(nightColor=[0,0,0,1],nightFogColor=[0,0,0,1],moonMat='Moon_Glow_Mat',moonScale=.05,moonAngularSize=.67,starVisibility=1,shadowDarkenColor=[0,0,0,0]))
items_('MissionGroup/Sky',[{**(q:=json.loads(l)),**SKYFIX.get(q['name'],{}),'persistentId':pid('sky'+str(i))} for i,l in enumerate(open(src))])
rows=[]
for q in idx['spawns']:
    f=np.array(q['dir'][:2]);f/=np.hypot(*f);rows.append(ob('SpawnSphere',q['name'],'PlayerDropPoints',position=q['pos'],rotationMatrix=np.round([-f[1],f[0],0,-f[0],-f[1],0,0,0,1],6).tolist(),dataBlock='SpawnSphereMarker',autoplaceOnSpawn='0',enabled='1',homingCount='0',indoorWeight='1',isAIControlled='0',lockCount='0',outdoorWeight='1',radius=5,sphereWeight='1'))
items_('MissionGroup/PlayerDropPoints',rows)
a,b=R[SEC[0]-1]['title'].split(' to ')[0],R[SEC[-1]-1]['title'].split(' to ')[1];km=sum((R[j-1]['nb'][1]-R[j-1]['nb'][0])/1000 for j in SEC)
I=json.load(open(f'{H}/out/levels/{lv(SEC[0])}/info.json'));I.update(title=f'M1 unbroken: {a} to {b}',defaultSpawnPointName=idx['spawns'][0]['name'],features=f'{a} to {b}',spawnPoints=[dict(objectname=s['name'],translationId=s['title'],description=s['desc'],preview='preview.jpg') for s in idx['spawns']],description=re.sub(r'Section \d.*?each way',f'{a} to {b}, {km:.0f} km each way without a loading screen',I['description']))
I.pop('region',None);I['supportsTraffic']=True;I['roadRules']=dict(rightHandDrive=True,turnOnRed=False);json.dump(I,open(B+'/info.json','w'),indent=2,ensure_ascii=False);shutil.copy(f'{H}/out/levels/{lv(SEC[0])}/preview.jpg',B+'/preview.jpg')
os.makedirs(f'{OUT}/lua/ge/extensions/m1',exist_ok=True);shutil.copy('stream.lua',f'{OUT}/lua/ge/extensions/m1/stream.lua');shutil.copy('stream_trees.lua',f'{OUT}/lua/ge/extensions/m1/streamTrees.lua')
shutil.copy('mainLevel_u.lua',B+'/mainLevel.lua');shutil.copy('traffic.lua',f'{OUT}/lua/ge/extensions/m1/traffic.lua')   # lanes.py makes traffic/*.json
print(len(idx['pieces']),'pieces',len(idx['cells']),'squares of plants',len(M),'materials')
