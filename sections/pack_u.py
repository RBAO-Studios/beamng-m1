"""Zips the unbroken level: m1_unbroken_01.zip ... hold the shapes of each section, m1_unbroken.zip the rest. Usage: pack_u.py ROOT OUTDIR [section]"""
import sys,os,glob
root,out,*w=sys.argv[1:];sys.argv=['pack.py',root,out];from pack import pack
if w:
    d=f'{root}/levels/m1_unbroken/art/shapes/r{int(w[0])}';pack(f'm1_unbroken_{int(w[0]):02d}',[(f,os.path.relpath(f,root)) for f in glob.glob(d+'/*.dae') if '/road_' not in f and '/sign_' not in f and '/fix_' not in f and '/pier_' not in f])
    R=glob.glob(d+'/road_*.dae')
    if R:pack(f'm1_unbroken_{int(w[0]):02d}_road',[(f,os.path.relpath(f,root)) for f in R])
elif 0:pass
else:
    import json;US={p['f'] for p in json.load(open(f'{root}/levels/m1_unbroken/index.json'))['pieces']};pack('m1_unbroken_signs',[(f,os.path.relpath(f,root)) for f in sorted(glob.glob(f'{root}/levels/m1_unbroken/art/shapes/r*/sign_*.dae')) if f[len(root):] in US])   # signs moved off the ramps, and with their posts turned (signfix.py)
    for a,b in((1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,13),(14,14)):pack(f'm1_unbroken_roads_{a:02d}',[(f,os.path.relpath(f,root)) for r in range(a,b+1) for f in glob.glob(f'{root}/levels/m1_unbroken/art/shapes/r{r}/fix_*.dae')])   # roadfix.py; GitHub takes files up to 100 MB
    pack('m1_unbroken_piers',[(f,os.path.relpath(f,root)) for f in glob.glob(f'{root}/levels/m1_unbroken/art/shapes/r*/pier_*.dae')])   # pierfix.py
    import filecmp
    for a,b in(('stream.lua','lua/ge/extensions/m1/stream.lua'),('stream_trees.lua','lua/ge/extensions/m1/streamTrees.lua'),('traffic.lua','lua/ge/extensions/m1/traffic.lua'),('mainLevel_u.lua','levels/m1_unbroken/mainLevel.lua')):assert filecmp.cmp(a,f'{root}/{b}',False),(a,'is newer than the built copy')
    F=[(os.path.join(a,f),os.path.relpath(os.path.join(a,f),root)) for d in('levels/m1_unbroken','lua') for a,_,fs in os.walk(root+'/'+d) for f in fs if not f.startswith(('joined_','single_','cards_','crops_'))];pack('m1_unbroken',[g for g in F if '/shapes/' not in g[1] or '/shapes/plants/' in g[1]])
