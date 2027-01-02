"""Only m1_unbroken.zip (scripts and lists), for quick changes. Usage: pack_main.py ROOT OUTDIR"""
import re;s=open('pack_u.py').read();s=re.sub(r"\n    pack\('m1_unbroken_signs'.*","",s);s=re.sub(r"\n    for a,b in\(\(1,2\).*","",s);s=re.sub(r"\n    pack\('m1_unbroken_piers'.*","",s);exec(s)
