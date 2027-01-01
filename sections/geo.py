"""Reading back built road shapes: geometries as (name, positions, normals, uv, {material: triangles})."""
import re,numpy as np
def load(f):
    t=open(f).read();out=[]
    for m in re.finditer(r'<geometry id="([^"]*)" name="([^"]*)">(.*?)</geometry>',t,re.S):
        b=m.group(3);A=[np.fromstring(x,sep=' ') for x in re.findall(r'<float_array[^>]*>([^<]*)<',b)]
        T=[(mm,np.fromstring(q,sep=' ',dtype=int)) for mm,q in re.findall(r'<triangles material="([^"]*)"[^>]*>.*?<p>([^<]*)</p>',b,re.S)];out.append((m.group(2),A,T,re.findall(r'<input[^>]*>',b)))
    return t,out
