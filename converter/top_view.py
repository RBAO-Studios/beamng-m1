# top view of the finished road surface, old over new
import sys,numpy as np,glob,json,os
sys.path.insert(0,'/root/work');sys.argv=['x','/root/work/mod']
from verify import dae
from PIL import Image,ImageDraw
from common import *
COL={'m1_asphalt':(72,72,78),'m1_line':(255,255,255),'m1_verge':(150,130,95),'m1_concrete':(185,185,190),'m1_steel':(255,120,0),'m1_post':(0,200,255),'m1_sign_back':(255,0,0)}
def draw(root,cx,cy,hw,hh,sc,ang):
    im=Image.new('RGB',(int(hw*2*sc),int(hh*2*sc)),(60,85,45));dr=ImageDraw.Draw(im);tr=[];ca,sa=np.cos(ang),np.sin(ang)
    for p in json.load(open(f'{root}/levels/m1_hawkesbury_test/m1_test.json'))['pieces']:
        if p['group'] not in('M1_road','M1_barriers','M1_signs') or abs(p['pos'][0]-cx)>700 or abs(p['pos'][1]-cy)>700:continue
        g=dae(open(root+p['shape'],'rb').read());k=[q for q in g if not q.startswith('Colmesh')][0];P,F,M,_=g[k];P=P+p['pos'];X,Y=P[:,0]-cx,P[:,1]-cy;U=np.c_[X*ca+Y*sa,-X*sa+Y*ca];Q=(U*[1,-1]+[hw,hh])*sc
        for f,m in zip(F,M):
            q=Q[f]
            if (np.abs(U[f])<[hw+9,hh+9]).any():tr.append((P[f,2].max()+(5 if m=='m1_steel' else 0),[tuple(v) for v in q],COL.get(m,(230,40,200))))
    for _,q,c in sorted(tr,key=lambda t:t[0]):dr.polygon(q,fill=c)
    return im
if __name__=='__main__':
    nb,sb=chains[:2]
    for name,c,s in(('nb_exit',nb,23800),('nb_entry',nb,24330),('nb_lane_end',nb,24560),('sb_exit',sb,489240),('sb_entry',sb,490100),('sb_entry2',sb,489900)):
        a,b=at(c,s-5,0.),at(c,s+5,0.);ang=np.arctan2(*(b-a)[1::-1][:2]) if 0 else np.arctan2(b[1]-a[1],b[0]-a[0]);p=at(c,s,0.);o=[draw(r,p[0],p[1],160,24,5,ang) for r in('/root/work/mod_v7','/root/work/mod')]
        im=Image.new('RGB',(1600,490),'white');im.paste(o[0],(0,0));im.paste(o[1],(0,250));im.save(f'/tmp/v_{name}.png')
