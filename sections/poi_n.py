import sys,time,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow.parquet as pq
B=(152.6,-30.25,153.75,-28.0);f=fs.S3FileSystem(anonymous=True,region='us-west-2')
bb=(pc.field('bbox','xmin')<B[2])&(pc.field('bbox','xmax')>B[0])&(pc.field('bbox','ymin')<B[3])&(pc.field('bbox','ymax')>B[1])
Q=dict(road=('transportation',['class','names','subclass','geometry'],pc.field('class').isin(['service','unclassified','residential','trunk','primary','secondary','tertiary','living_street','unknown'])),segment=('transportation',['class','names','subclass','geometry'],pc.field('class')=='motorway'),
 place=('places',['names','basic_category','taxonomy','confidence','operating_status'],None),
 infrastructure=('base',['names','subtype','class','geometry'],pc.field('class').isin(['parking','toilets','rest_area','picnic_table','fuel','charging_station','drinking_water','waste_disposal','information','bench'])),
 land_use=('base',['names','subtype','class','geometry'],pc.field('class').isin(['rest_area','services','service','fuel','farmland','orchard','plant_nursery','highway','track'])),
 building=('buildings',['names','subtype','class','height','num_floors','geometry'],None))
ty=sys.argv[1];th,c,x=Q[ty];t=time.time();d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={dict(road="segment").get(ty,ty)}',filesystem=f,format='parquet')
T=d.to_table(columns=c+['bbox'],filter=bb if x is None else bb&x);pq.write_table(T,'/root/m1/poi_n/'+ty+'.parquet');print(ty,T.num_rows,round(time.time()-t))
