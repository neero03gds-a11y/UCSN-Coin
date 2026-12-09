#!/usr/bin/env python3
import argparse,csv,itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from geometry_variants import run

def job(a):
    model,profile,seed,arm=a
    r,_=run(model,profile,'self',seed,connection=arm,routing='original',port_factor=4.,dedup=True,propagation='pull',request_timeout=30.)
    r['arm']=arm
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,nargs='+',default=[81,82,83]);p.add_argument('--models',nargs='+',default=['3D','3D_multi','3D_multi2','dag6']);p.add_argument('--profiles',nargs='+',default=['shift','stress']);p.add_argument('--arms',nargs='+',default=['adaptive8']);p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('results.csv'));a=p.parse_args()
    args=list(itertools.product(a.models,a.profiles,a.seeds,a.arms))
    with ProcessPoolExecutor(max_workers=a.workers) as pool, a.out.open('w',newline='',encoding='utf-8') as f:
        w=None
        for future in as_completed([pool.submit(job,x) for x in args]):
            r=future.result()
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush();print(r['model'],r['profile'],r['seed'],r['arm'],round(r['tx_per_s'],2),round(r['completion'],3),r['made'],r['accepted'],r['owner_skips'],r['extra_blocks_same_site'],round(r['cpu_s'],1),flush=True)
if __name__=='__main__':main()
