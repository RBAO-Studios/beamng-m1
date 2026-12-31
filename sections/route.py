"""The whole route for the in-game map: extra/art/m1/route.json, from the finished sections. Usage: route.py ROOT"""
import sys,json,glob,numpy as np
import common as C
ROOT=sys.argv[1];c=C.chains[0];nb=np.c_[c['x'],c['y'],c['z'] if 'z' in c else c['x']*0];s=np.arange(len(nb))*c['st']
def thin(p,tol):                          # Douglas-Peucker, without recursion
    keep=np.zeros(len(p),bool);keep[[0,-1]]=True;st=[(0,len(p)-1)]
    while st:
        a,b=st.pop()
        if b-a<2:continue
        v=p[b]-p[a];L=np.hypot(*v) or 1;d=np.abs((p[a+1:b]-p[a])@np.array([-v[1],v[0]]))/L;i=int(d.argmax())
        if d[i]>tol:keep[a+1+i]=True;st+=[(a,a+1+i),(a+1+i,b)]
    return np.where(keep)[0]
def pos(q,off):
    j=min(int(q/c['st']),len(nb)-2);d=nb[j+1,:2]-nb[j,:2];d/=np.hypot(*d);return nb[j,:2],d
out=dict(sections=[],line=[],stops=[],places=[])
for i,r in enumerate(C.REGIONS):
    a,b=r['nb'];w=np.where((s>=a)&(s<=b))[0];k=w[thin(nb[w,:2],12.)];lv=f"m1_{i+1:02d}_{r['key']}"
    out['sections'].append(dict(level=lv,title=r['title'],c=r['c'],from_=a,to=b,line=[[round(float(v),0) for v in nb[q,:2]]+[round(float(s[q]))] for q in k]))
    for f in glob.glob(f'{ROOT}/levels/{lv}/m1_test.json'):
        for q in json.load(open(f))['spawns']:out['places'].append(dict(section=i+1,name=q['name'],title=q['title'],pos=[round(q['pos'][0]+r['c'][0],1),round(q['pos'][1]+r['c'][1],1),q['pos'][2]],dir=q['dir']))
del out['line']
for q in json.load(open(C.HERE+'/poi/sites.json')):
    out['stops'].append(dict(name=q['name'],kind=q['kind'],side='northbound' if q['side']=='L' else 'southbound',km=round(q['s']/1000,1),pos=[round(v) for v in q['c']],section=next((i+1 for i,r in enumerate(C.REGIONS) if r['nb'][0]<=q['s']<=r['nb'][1]),0)))
json.dump(out,open(C.HERE+'/extra/art/m1/route.json','w'),separators=(',',':'));print(len(out['sections']),'sections',sum(len(x['line']) for x in out['sections']),'line points',len(out['places']),'start points',len(out['stops']),'stops')
