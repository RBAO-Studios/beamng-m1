"""Does any sign panel or the space just in front of it touch the ground?"""
import json,numpy as np
from common import *
for z in json.load(open('signs/placed.json')):
    c=np.array(z['c']);d=np.array(z['d']);R=np.array([-d[1],d[0]]);u=np.linspace(-.5,.5,9)*z['w'];q=np.array([c[:2]+R*a+d*b for a in u for b in(0,.3)]);g=ground(q[:,0],q[:,1]);k=(c[2]-z['h']/2)-g
    if z['k']!='plate' and k.min()<.15 or z['bot']>2.7:print(z['k'],z['s'],'lowest gap to ground',round(float(k.min()),2),'bottom above road',round(z['bot'],2))
    H=c[2]-z['h']/2-z['bot']
    if z['k']!='plate' and H-g.min()>3:print('  over a drop:',z['k'],z['s'],round(float(H-g.min()),1))
