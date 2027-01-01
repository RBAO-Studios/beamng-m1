"""Pictures of finished pieces without the game. Usage: REGION=n look.py OUT.jpg "chain,s,lateral,height,look_ahead[,look_lateral]" ... (up to 6 views, made into one sheet)"""
import sys,subprocess,tempfile;from PIL import Image
from common import *
import re
from collections import defaultdict
def soup(p,lod=0):                         # triangle soup per material of one mesh of a shape
    t=open(p).read();G=[g for g in re.findall(r'<geometry id="g\d+" name="([^"]+)"><mesh>(.*?)</mesh>',t,re.S) if not g[0].startswith('Colmesh')];g=G[min(lod,len(G)-1)][1];P,N,U=(np.fromstring(re.search(r'<float_array id="g\d+-%s-a" count="\d+">([^<]*)<'%k,g).group(1),sep=' ').reshape(-1,d) for k,d in(('p',3),('n',3),('u',2)));V=np.c_[P,N,U].astype(np.float32)
    return {m:V[np.fromstring(q,int,sep=' ').reshape(-1,3)[:,0]] for m,q in re.findall(r'<triangles material="([^"]+)" count="\d+">.*?<p>([^<]*)</p>',g)}
def main(out,views,root='out',reach=700):
    B=f'{HERE}/{root}/levels/{LV}';O=[json.loads(x) for d in os.listdir(B+'/main/MissionGroup') if d.startswith('M1_') for x in open(f'{B}/main/MissionGroup/{d}/items.level.json')];z=dict(np.load(W+'trees.npz')) if os.path.exists(W+'trees.npz') else None;H=dict(tall=22.5,double=14.7,group=20.3,scraggly=3.8,fluffy=2.5,shrub=3.1);jobs=[];tmp=tempfile.mkdtemp(dir=HERE+'/view')
    for i,v in enumerate(views):
        if v.startswith('at:'):q=[float(a) for a in v[3:].split(',')];e,t=np.array(q[:3]),np.array(q[3:6]);e[2]+=ground0(e[:1],e[1:2])[0];t[2]+=ground0(t[:1],t[1:2])[0]
        else:ci,s,la,h,ah,*lb=[float(q) for q in v.split(',')];c=chains[int(ci)];e=at(c,s,la,h);t=at(c,s+ah,lb[0] if lb else la,min(h,4) if h<20 else 0)
        D=defaultdict(list)
        for o in O:
            d=np.hypot(o['position'][0]-e[0],o['position'][1]-e[1])
            if d<(16000 if o['__parent']=='M1_far' else reach):
                for m,x in soup(f"{B}/art/shapes/{o['name']}.dae",0 if d<420 else 1).items():x=x.copy();x[:,:3]+=np.array(o['position'],np.float32);D[m].append(x)
        ps=[]
        for m,x in D.items():f=f'{i}_{m}.bin';np.concatenate(x).tofile(f'{tmp}/{f}');ps.append(dict(m=m,f=f'/{os.path.basename(tmp)}/{f}'))
        T=[]
        if z is not None:
            w=np.where(np.hypot(*(z['P'][:,:2]-e[:2]).T)<700)[0];T=[[*map(float,z['P'][k]),H.get(str(z['n'][k]),8)*float(z['s'][k]),(1.4 if z['bush'][k] else 3.6)*float(z['s'][k])] for k in w]
        jobs.append(dict(lv=LV,objs=ps,trees=T,shots=[dict(fn=f'{tmp}/{i}.jpg',eye=e.tolist(),to=t.tolist())]))
    json.dump(jobs,open(tmp+'/j.json','w'));subprocess.run(['node',HERE+'/view/view.js',tmp+'/j.json'],check=True,timeout=110)
    n=len(views);cols=2 if n>1 else 1;im=Image.new('RGB',(960*cols,540*((n+cols-1)//cols)))
    for i in range(n):im.paste(Image.open(f'{tmp}/{i}.jpg').resize((960,540)),((i%cols)*960,(i//cols)*540))
    im.save(out,quality=85);__import__('shutil').rmtree(tmp)
if __name__=='__main__':main(sys.argv[1],sys.argv[2:])
