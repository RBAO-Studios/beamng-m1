"""Collada writer for BeamNG shapes. Structure: base00 > start01 > <mesh>_a<pixels>, plus Colmesh-1."""
import numpy as np
class Mesh:
    def __init__(s):s.v=[];s.t=[];s.m=[];s.n=0      # vertex rows: x y z nx ny nz u v
    def add(s,verts,tris,mat):
        verts=np.asarray(verts,float).reshape(-1,8);tris=np.asarray(tris,int).reshape(-1,3)
        s.v.append(verts);s.t.append(tris+s.n);s.m+= [mat]*len(tris);s.n+=len(verts)
    def quad(s,p,mat,uv=None,n=None):               # 4 corners, counter-clockwise from the outside
        p=np.asarray(p,float)
        if n is None:
            a0,a1,a2=(p[2]-p[0]).tolist();b0,b1,b2=(p[3]-p[1]).tolist();n=(a1*b2-a2*b1,a2*b0-a0*b2,a0*b1-a1*b0);l=(n[0]**2+n[1]**2+n[2]**2)**.5;n=(n[0]/l,n[1]/l,n[2]/l) if l>1e-9 else (0,0,1.)
        r=np.zeros((4,8));r[:,:3]=p;r[:,3:6]=n
        if uv is not None:r[:,6:]=uv
        s.v.append(r);k=s.n;s.t.append(np.array([[k,k+1,k+2],[k,k+2,k+3]]));s.m+=[mat,mat];s.n+=4
    def done(s,o=(0,0,0)):
        if not s.v:return None
        v=np.concatenate(s.v);t=np.concatenate(s.t);m=np.array(s.m);v=v.copy();v[:,:3]-=o
        k=np.round(v*np.array([1e3]*3+[1e3]*3+[1e4]*2)).astype(np.int64)
        _,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();v=v[ix];t=inv[t]
        a,b,c=(v[t[:,i],:3] for i in range(3));ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2;ok=ar>1e-6
        return v,t[ok],m[ok]
def _f(a,d):a=np.asarray(a,float).ravel();return ' '.join(('%.*f'%(d,x)).rstrip('0').rstrip('.') or '0' for x in a.tolist())
def _geom(i,name,d):
    v,t,m=d;nv=len(v);assert nv<60000,(name,nv);g=f'g{i}';s=[]
    for nm,c,dec,par in(('p',slice(0,3),3,'XYZ'),('n',slice(3,6),3,'XYZ'),('u',slice(6,8),4,'ST')):
        k=len(par);s.append(f'<source id="{g}-{nm}"><float_array id="{g}-{nm}-a" count="{nv*k}">{_f(v[:,c],dec)}</float_array><technique_common><accessor source="#{g}-{nm}-a" count="{nv}" stride="{k}">'+''.join(f'<param name="{x}" type="float"/>' for x in par)+'</accessor></technique_common></source>')
    s.append(f'<vertices id="{g}-v"><input semantic="POSITION" source="#{g}-p"/></vertices>')
    mats=sorted(set(m.tolist()))
    for q in mats:
        k=np.repeat(t[m==q].ravel(),3).tolist();s.append(f'<triangles material="{q}" count="{len(k)//9}"><input semantic="VERTEX" source="#{g}-v" offset="0"/><input semantic="NORMAL" source="#{g}-n" offset="1"/><input semantic="TEXCOORD" source="#{g}-u" offset="2" set="0"/><p>{" ".join(map(str,k))}</p></triangles>')
    node=f'<node id="{name}" name="{name}" type="NODE"><instance_geometry url="#{g}"><bind_material><technique_common>'+''.join(f'<instance_material symbol="{q}" target="#{q}"/>' for q in mats)+'</technique_common></bind_material></instance_geometry></node>'
    return f'<geometry id="{g}" name="{name}"><mesh>{"".join(s)}</mesh></geometry>',node,mats
def write(path,meshes):
    """meshes: list of (node name, (verts, tris, materials))"""
    gs,ns,ms=[],[],set()
    for i,(name,d) in enumerate(meshes):
        a,b,c=_geom(i,name,d);gs.append(a);ns.append(b);ms|=set(c)
    ms=sorted(ms)
    open(path,'w',newline='\n').write('<?xml version="1.0" encoding="utf-8"?>\n<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1"><asset><unit name="meter" meter="1"/><up_axis>Z_UP</up_axis></asset>'
     '<library_effects>'+''.join(f'<effect id="{m}-fx"><profile_COMMON><technique sid="common"><lambert><diffuse><color>0.6 0.6 0.6 1</color></diffuse></lambert></technique></profile_COMMON></effect>' for m in ms)+'</library_effects>'
     '<library_materials>'+''.join(f'<material id="{m}" name="{m}"><instance_effect url="#{m}-fx"/></material>' for m in ms)+'</library_materials>'
     '<library_geometries>'+'\n'.join(gs)+'</library_geometries><library_visual_scenes><visual_scene id="scene" name="scene"><node id="base00" name="base00" type="NODE"><node id="start01" name="start01" type="NODE">'
     +'\n'.join(ns)+'</node></node></visual_scene></library_visual_scenes><scene><instance_visual_scene url="#scene"/></scene></COLLADA>\n')
