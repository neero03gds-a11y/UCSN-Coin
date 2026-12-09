#!/usr/bin/env python3
"""Reproduce two old controls and two integrated main runs (excluding CPU time)."""
import csv,concurrent.futures
from pathlib import Path
from integrated_sim import run as integrated
from selfreg_sim import run as original
from experiment import write

def task(a):
 version,model,profile,seed=a
 if version=='v0.5':r,_=original(model,profile,'self',seed)
 else:
  r,_=integrated(model,profile,'self',seed,connection='adaptive8',routing='equal_load',dedup=True)
  r['arm']='equal_load'
 return a,r

def main():
 main=list(csv.DictReader(open('integrated_results.csv')))
 old=list(csv.DictReader(open('reference_v05_results.csv')))
 args=[('v0.5','3D','shift',11),('v0.5','dag6','stress',13),('v0.11','3D','shift',81),('v0.11','dag6','stress',83)]
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:results=list(pool.map(task,args))
 out=[]
 for (ver,m,p,s),actual in results:
  ref=next(x for x in (old if ver=='v0.5' else main) if x['model']==m and x['profile']==p and int(x['seed'])==s and (x['policy']=='self' if ver=='v0.5' else x['arm']=='equal_load'))
  errors=[];n=0
  for k,v in actual.items():
   if k=='cpu_s':continue
   n+=1;same=float(ref[k])==float(v) if isinstance(v,(int,float)) else ref[k]==str(v)
   if not same:errors.append((k,ref[k],v))
  assert not errors,errors
  out.append(dict(version=ver,model=m,profile=p,seed=s,deterministic_fields=n,differences=len(errors),result='PASS'))
 write('verification_reproduced.csv',out)
if __name__=='__main__':main()
