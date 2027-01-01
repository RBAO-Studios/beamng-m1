"""Takes cane away where there is a town, and everything north of the Tweed River. Usage: cane_city.py N..."""
import sys,os;os.environ['REGION']='0'
from common import *
import shapely
from scipy.spatial import cKDTree
B=cKDTree([np.mean(b['p'],0) for b in json.load(open(HERE+'/poi/buildings.json'))]);top=at(chains[0],773800.,0.)[1];print('no cane north of',top)
for r in sys.argv[1:]:
    f=f'{HERE}/work/r{r}/plots.json';c0=np.array(REGIONS[int(r)-1]['c']);L=json.load(open(f));out=[]
    for o in L:
        c=np.array(shapely.Polygon(o['p'][0]).representative_point().coords[0])+c0;n=len(B.query_ball_point(c,300.))
        if c[1]>top or n>=(14 if o.get('guess') else 40):continue
        out.append(o)
    json.dump(out,open(f,'w'));print(r,len(L),'->',len(out))
