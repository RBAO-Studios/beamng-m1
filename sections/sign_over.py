"""Signs that hide each other: same direction, close behind one another. Usage: REGION=n sign_over.py [show]"""
import sys
from common import *
def pairs(G,D=30.,ov=.15):
    C=np.array([g['c'] for g in G]);d=np.array([np.array(g['d'][:2])/np.hypot(*g['d'][:2]) for g in G]);out=[]
    from scipy.spatial import cKDTree
    for i,j in cKDTree(C[:,:2]).query_pairs(D+8):
        if d[i]@d[j]<.8:continue
        r=np.array([-d[i][1],d[i][0]]);v=C[j,:2]-C[i,:2];al=abs(v@d[i])
        if al<.05 and abs(v@r)>.2 and False:continue
        o=(G[i]['w']+G[j]['w'])/2-abs(v@r);z=(G[i]['h']+G[j]['h'])/2-abs(C[i,2]-C[j,2])
        if al<D and o>ov and z>ov:out.append((i,j,round(float(al),1),round(float(o),2)))
    return out
if __name__=='__main__':
    G=json.load(open(W+'placed.json'));L=pairs(G);print(RID,len(G),'signs, hidden pairs',len(L))
    for i,j,a,o in L[:int(sys.argv[1]) if len(sys.argv)>1 else 0]:print('  ',G[i]['k'],G[j]['k'],G[i]['chain'],G[j]['chain'],a,o,[round(x) for x in G[i]['c'][:2]])
