"""Zips one region (or 'shared') for the mods folder. Usage: pack.py ROOT OUTDIR shared|REGIONKEY..."""
import re,zipfile,sys,os,glob,time
root,out,*what=sys.argv[1:];os.makedirs(out,exist_ok=True)
def pack(name,files):
    p=f'{out}/{name}.zip'
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f,a in sorted(files,key=lambda q:q[1]):
            i=zipfile.ZipInfo(a,time.gmtime(os.path.getmtime(f)+11*3600)[:6])  # real build time, Sydney: the game renews its converted shapes by this date
            i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o644<<16;z.writestr(i,open(f,'rb').read())
    print(name,round(os.path.getsize(p)/1e6,1),'MB',len(files),'files')
for w in what:
    if w=='shared':pack('m1_shared',[(f,'art/m1/textures/'+os.path.basename(f)) for f in glob.glob('shared/*')]+[(f,'art/m1/signs/'+os.path.basename(f)) for f in glob.glob('signs/tex/*')]+[(os.path.join(a,f),os.path.relpath(os.path.join(a,f),'extra')) for a,_,fs in os.walk('extra') for f in fs])
    else:
        d=f'{root}/levels/{w}';F=[os.path.join(a,f) for a,_,fs in os.walk(d) for f in fs];G=[(f,os.path.relpath(f,root)) for f in F];T=[g for g in G if re.search(r'/shapes/(town|skyline|suburb)_',g[1])] if w[3:5]>='13' else [];T and pack(w+'_town',T);pack(w+'_shapes',[g for g in G if '/shapes/' in g[1] and g not in T]);pack(w,[g for g in G if '/shapes/' not in g[1]])
