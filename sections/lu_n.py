import sys,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow.parquet as pq
from collections import Counter
B=(152.9,-29.85,153.65,-28.1);f=fs.S3FileSystem(anonymous=True,region='us-west-2')
bb=(pc.field('bbox','xmin')<B[2])&(pc.field('bbox','xmax')>B[0])&(pc.field('bbox','ymin')<B[3])&(pc.field('bbox','ymax')>B[1])
for ty in('land_use',):
    T=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme=base/type={ty}',filesystem=f,format='parquet').to_table(columns=['names','subtype','class','geometry','source_tags','bbox'],filter=bb);pq.write_table(T,f'poi_n/all_{ty}.parquet')
    R=T.to_pylist();print(len(R),Counter(r['class'] for r in R).most_common(25));c=Counter()
    for r in R:
        if r['class'] in('farmland','orchard','farmyard','meadow','plant_nursery'):
            t=dict(r['source_tags'] or []);c[(r['class'],t.get('crop'),t.get('produce'),t.get('trees'))]+=1
    print(c.most_common(30))
