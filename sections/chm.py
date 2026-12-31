"""Canopy height map (Meta and WRI, CC BY 4.0) around the motorway, on a 2 m grid in the map's own frame."""
from common import *
import terrain as TR
from concurrent.futures import ThreadPoolExecutor as TP
import math
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',GDAL_CACHEMAX='600')
import rasterio;from rasterio.vrt import WarpedVRT;from pyproj import Transformer
URL='/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/%s.tif'
CRS='+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +x_0=0 +y_0=0 +datum=WGS84'      # the exact frame of the three.js model
B=1024;ll=Transformer.from_crs(CRS,'EPSG:4326',always_xy=True)
def qk(x,y,z=10):
    lon,lat=ll.transform(x+CX,y+CY);n=2**z;a=int((lon+180)/360*n);b=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n);return ''.join(str(((a>>i)&1)+2*((b>>i)&1)) for i in range(z-1,-1,-1))
lo=np.floor((TR.RT.data.min(0)-900)/B).astype(int);hi=np.ceil((TR.RT.data.max(0)+900)/B).astype(int)
cells=[(i,j) for i in range(lo[0],hi[0]) for j in range(lo[1],hi[1]) if TR.RT.query([(i+.5)*B,(j+.5)*B])[0]<900+B*.71]
def get(k):
    i,j=k;t=rasterio.transform.from_origin(i*B+CX,(j+1)*B+CY,2,2);a=None
    for q in {qk((i+u)*B,(j+v)*B) for u in(0,1) for v in(0,1)}:
        try:
            with rasterio.open(URL%q) as d,WarpedVRT(d,crs=CRS,transform=t,width=B//2,height=B//2,nodata=255) as v:b=v.read(1)
        except rasterio.errors.RasterioIOError as e:print('missing',q,str(e)[:80]);continue
        a=b if a is None else np.where(a==255,b,a)
    return a[::-1]                        # row 0 = south
if __name__=='__main__':
    with TP(24) as p:A=np.stack(list(p.map(get,cells)))
    print(len(cells),'blocks, no data',(A==255).mean());A[A==255]=0
    P=np.concatenate([at(c,s,0*s)[:,:2] for c,a,b in TR.NEAR[:2] for s in [np.arange(a,b,7.)]]);IX={k:n for n,k in enumerate(cells)}
    def h(p):
        k=np.floor(p/B).astype(int);n=np.array([IX.get(tuple(q),0) for q in k.tolist()]);ij=((p-k*B)/2).astype(int);return A[n,ij[:,1],ij[:,0]]
    G=[(float(np.minimum(h(P+o),10).mean()),o) for o in [(x,y) for x in range(-10,11,2) for y in range(-10,11,2)]];m,o=min(G);print('canopy on the motorway',round(G[60][0],2),'best shift',o,round(m,2));np.savez_compressed(W+'chm.npz',cells=np.array(cells),A=A,shift=np.array(o) if m<G[60][0]-.03 else np.zeros(2))
