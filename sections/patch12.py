"""One ground corner that stuck 8 cm through the road at the north mouth of the Tugun tunnel. Run after build.py / un_q.sh for section 12. Usage: patch12.py ROOT"""
import sys,re,glob,json,numpy as np
V=np.array([-1587.5,27070.]);n=0
for man in('work/r12/build_ground_u.json','work/r12/build_ground.json'):
    try:O=json.load(open(man))['objs']
    except OSError:continue
    for o in O:
        q=np.array(o['pos'])
        if not o['name'].startswith('ground') or abs(q[:2]-V).max()>700:continue
        for f in glob.glob(f"{sys.argv[1]}/levels/*/art/shapes/**/{o['name']}.dae",recursive=True):
            if 'm1_12' not in f and '/r12/' not in f:continue
            t=open(f).read()
            def r(m):
                global n
                P=np.array(m[2].split(),float).reshape(-1,3);k=(abs(P[:,:2]+q[:2]-V).max(1)<.02)&(P[:,2]+q[2]>-2.5)&(P[:,2]+q[2]<-1)
                if not k.any():return m[0]
                n+=int(k.sum());P[k,2]=-3.75-q[2];return m[1]+' '.join('%.3f'%x for x in P.ravel())+m[3]
            u=re.sub(r'(<float_array id="[^"]*-p-a" count="\d+">)([^<]*)(<)',r,t)
            if u!=t:open(f,'w').write(u);print(f)
print('corners lowered',n)
