#!/usr/bin/env python3
import argparse,csv,itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import selection_sim as sim
MODELS=['3D_cross2','3D_mixed_distance','3D_mixed_coverage','3D_time1','3D_time_coverage','dag2','dag3','dag6']
ORIGINAL_CHURN=sim.CHURN

def job(a):
    model,profile,seed,seconds=a
    scale=seconds/12
    sim.PHASE=float(seconds);sim.HORIZON=3.*seconds;sim.END=4.*seconds
    sim.CHURN=tuple((t*scale,i,on) for t,i,on in ORIGINAL_CHURN)
    r,_=sim.run(model,profile,'self',seed,connection='adaptive8',routing='original',port_factor=4.,dedup=True,propagation='pull',request_timeout=30.,window=30.)
    r['arm']='adaptive8'
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,nargs='+',default=[101,102,103]);p.add_argument('--models',nargs='+',default=MODELS);p.add_argument('--profiles',nargs='+',default=['shift','stress']);p.add_argument('--phase-seconds',type=int,default=24);p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('results.csv'));a=p.parse_args()
    assert a.phase_seconds>=12
    args=list(itertools.product(a.models,a.profiles,a.seeds,[a.phase_seconds]))
    with ProcessPoolExecutor(max_workers=a.workers) as pool, a.out.open('w',newline='',encoding='utf-8') as f:
        w=None
        for future in as_completed([pool.submit(job,x) for x in args]):
            r=future.result()
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush();print(r['model'],r['profile'],r['seed'],round(r['tx_per_s'],2),round(r['completion'],3),r['made'],r['accepted'],r['temporal_refs'],r['temporal_triangles'],round(r['cpu_s'],1),flush=True)
if __name__=='__main__':main()
