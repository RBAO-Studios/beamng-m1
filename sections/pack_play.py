"""The unbroken map as ONE mod for playtesters: takes exactly the files it uses, follows every reference. Usage: pack_play.py OUT.zip"""
import json,re,os,sys,glob,zipfile,time
from concurrent.futures import ProcessPoolExecutor
U='out_u/';need={};miss=set();game=set()
def find(p):
    p=p.lstrip('/')
    c=[U+p,'out/'+p,'extra/'+p]
    if p.startswith('art/m1/textures/'):c.append('shared/'+os.path.basename(p))
    if p.startswith('art/m1/signs/'):c.append('signs/tex/'+os.path.basename(p))
    for f in c:
        if os.path.isfile(f):return p,f
    b,e=os.path.splitext(p)
    if e.lower() in('.png','.dds','.jpg'):
        for x in('.dds','.png','.jpg'):
            for f in c:
                if os.path.isfile(os.path.splitext(f)[0]+x):return b+x,os.path.splitext(f)[0]+x
def add(p):
    if not(p.startswith('/levels/m1_') or p.startswith('/art/m1') or p.startswith('levels/m1_') or p.startswith('art/m1')):game.add(p);return
    r=find(p)
    if r:need[r[0]]=r[1]
    else:miss.add(p)
def mats(f):
    t=open(f,errors='ignore').read();return set(re.findall(r'<material id="[^"]*" name="([^"]*)"',t))|set(re.findall(r'<instance_material symbol="[^"]*" target="#([^"]*)"',t)),re.findall(r'<init_from>([^<]*\.[a-z]+)</init_from>',t)
if __name__=='__main__':
    L=U+'levels/m1_unbroken/'
    for a,_,fs in [*os.walk(L[:-1]),*os.walk(U+'lua'),*os.walk('extra/lua')]:
        for f in fs:
            q=os.path.join(a,f)
            if '/art/shapes/' in q and '/shapes/plants/' not in q or f.startswith(('joined_','single_','cards_','crops_')):continue
            need[os.path.relpath(q,'extra' if q.startswith('extra') else U)]=q
    I=json.load(open(L+'index.json'))
    for p in I['pieces']:add(p['f'])
    n0=len(need);txt=[f for f in need.values() if f.endswith(('.json','.lua'))]
    for f in txt:
        if f.endswith('index.json'):continue
        for p in re.findall(r'"(/?(?:levels|art|assets)/[^"]+?\.[A-Za-z0-9]{2,4})"',open(f,errors='ignore').read()):add(p)
        for p in re.findall(r"'(/?(?:levels|art)/[^']+?\.[A-Za-z0-9]{2,4})'",open(f,errors='ignore').read()):add(p)
    M=set(json.load(open(L+'art/m1.materials.json')))|set(json.load(open(L+'art/plants.materials.json')))
    D=[f for f in need.values() if f.endswith('.dae')];mm=set();tex=set()
    with ProcessPoolExecutor(4) as ex:
        for a,b in ex.map(mats,D,chunksize=200):mm|=a;tex|=set(b)
    left={m for m in mm if m not in M and m.replace('-material','') not in M}
    print(len(need),'files',round(sum(os.path.getsize(f) for f in need.values())/1e6),'MB unpacked; shapes',len(D));print('MISSING',sorted(miss)[:10],len(miss));print('materials without definition',sorted(left)[:20],len(left));print('pictures named in shapes',sorted(tex)[:5]);print('from the game itself',len(game),sorted(game)[:4])
    json.dump(need,open('/tmp/need.json','w'));json.dump(sorted(game),open('/tmp/game.json','w'))
    if len(sys.argv)>1:
        for f in glob.glob('playtest/*.txt'):need['levels/m1_unbroken/'+os.path.basename(f)]=f
        with zipfile.ZipFile(sys.argv[1]+'.part','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for a in sorted(need):
                i=zipfile.ZipInfo(a,time.gmtime(os.path.getmtime(need[a])+11*3600)[:6]);i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o644<<16;z.writestr(i,open(need[a],'rb').read())
        os.replace(sys.argv[1]+'.part',sys.argv[1]);print('ZIP',round(os.path.getsize(sys.argv[1])/1e6),'MB')
