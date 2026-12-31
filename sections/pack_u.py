"""Zips the unbroken level (one zip with the ground, one small zip with the rest and the scripts). Usage: pack_u.py ROOT OUTDIR"""
import sys,os
root,out=sys.argv[1:];sys.argv=['pack.py',root,out];from pack import pack
F=[(os.path.join(a,f),os.path.relpath(os.path.join(a,f),root)) for d in('levels/m1_unbroken','lua') for a,_,fs in os.walk(root+'/'+d) for f in fs]
pack('m1_unbroken_shapes',[g for g in F if '/shapes/' in g[1]]);pack('m1_unbroken',[g for g in F if '/shapes/' not in g[1]])
