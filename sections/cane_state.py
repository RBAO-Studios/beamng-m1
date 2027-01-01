"""Summer state of the cane fields: the picture was taken in the harvest, so most of the cut fields grow again. Usage: cane_state.py N..."""
import json,sys,shapely,random
for r in sys.argv[1:]:
    f=f'/root/m1/work/r{r}/plots.json';rng=random.Random(int(r));out=[]
    for o in json.load(open(f)):
        o.setdefault('was',o['state']);A=shapely.Polygon(o['p'][0]).area
        if A<5500:continue
        v=rng.random();o['state']=o['was']
        if o['was']=='cut' and o['col'][0]>.30:o['state']='tall' if v<.45 else 'short' if v<.75 else 'cut'
        if o['was']=='short' and v<.35:o['state']='tall'
        if o['was']=='cut' and o['col'][0]<=.30:continue      # dark ground: swamp, not cane
        out.append(o)
    json.dump(out,open(f,'w'));print(r,{s:sum(o['state']==s for o in out) for s in('tall','short','cut')})
