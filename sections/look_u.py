"""Pictures of the unbroken road without the game. Usage: REGION=8 look_u.py OUT.jpg "E,N,side,height,ahead,lookside" ... (nearest point of the northbound road to E,N in the model's frame; metres)"""
import sys,subprocess,tempfile,shutil;from PIL import Image;from collections import defaultdict
from common import *
from look import soup
from scipy.spatial import cKDTree
B=HERE+'/out_u/levels/m1_unbroken';I_=json.load(open(B+'/index.json'));sec=next(i for i,s in enumerate(I_['sections'],1) if s['number']==RID);PC=[p for p in I_['pieces'] if p['s']==sec and p['k'] in('ground','far','road','barrier','sign','trees','strip')]
nb=np.array(I_['paths']['nb']);T=cKDTree(nb[:,:2]);jobs=[];tmp=tempfile.mkdtemp(dir=HERE+'/view')
for i,v in enumerate(sys.argv[2:]):
    E,N,la,h,ah,ls=[float(q) for q in v.split(',')];k=T.query([E,N])[1];pt=lambda k,l:nb[k]-[CX,CY,0]+np.r_[(lambda d:np.array([d[1],-d[0]])/np.hypot(*d))(nb[k+1,:2]-nb[k-1,:2])*l,0]
    e=pt(k,la);e[2]+=h;t=pt(min(len(nb)-2,k+int(ah/20)),ls);t[2]+=min(h,3);D=defaultdict(list)
    for p in PC:
        d=max(0,np.hypot(p['x']-e[0],p['y']-e[1])-p['r'])
        if d<dict(ground=2600,far=7000,trees=1900,strip=700).get(p['k'],700):
            f=p['f'][1:];f=('out_u/' if 'm1_unbroken' in f else 'out/')+f
            for m,x in soup(f'{HERE}/{f}',0 if d<500 else 1).items():x=x.copy();x[:,:2]+=np.array([p['x'],p['y']],np.float32);D[m].append(x)
    ps=[]
    for m,x in D.items():f=f'{i}_{m}.bin';np.concatenate(x).tofile(f'{tmp}/{f}');ps.append(dict(m=m,f=f'/{os.path.basename(tmp)}/{f}'))
    jobs.append(dict(lv='',objs=ps,trees=[],shots=[dict(fn=f'{tmp}/{i}.jpg',eye=e.tolist(),to=t.tolist())]))
json.dump(jobs,open(tmp+'/j.json','w'));subprocess.run(['node',HERE+'/view/viewu.js',tmp+'/j.json'],check=True,timeout=170)
n=len(jobs);im=Image.new('RGB',(1920,540*((n+1)//2)))
for i in range(n):im.paste(Image.open(f'{tmp}/{i}.jpg').resize((960,540)),((i%2)*960,(i//2)*540))
im.save(sys.argv[1],quality=88);shutil.rmtree(tmp)
