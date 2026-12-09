#!/usr/bin/env python3
"""Paired reproduction and common pull-transport experiment."""
import argparse,csv,itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from pull_sim import run
ARMS={'base':('self','base'),'adaptive8':('self','adaptive8')}
def job(a):
    model,profile,seed,arm,propagation,timeout=a
    policy,conn=ARMS[arm]
    r,h=run(model,profile,policy,seed,connection=conn,routing='original',port_factor=4.,dedup=True,propagation=propagation,request_timeout=timeout)
    r['arm']=arm
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,nargs='+',default=[81,82,83]);p.add_argument('--models',nargs='+',default=['3D','dag6']);p.add_argument('--profiles',nargs='+',default=['shift','stress']);p.add_argument('--arms',nargs='+',choices=ARMS,default=list(ARMS));p.add_argument('--propagation',nargs='+',choices=['push','pull'],default=['pull']);p.add_argument('--timeout',type=float,default=8.);p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('results.csv'));a=p.parse_args()
    args=[(*x,a.timeout) for x in itertools.product(a.models,a.profiles,a.seeds,a.arms,a.propagation)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool, a.out.open('w',newline='',encoding='utf-8') as f:
        w=None
        for future in as_completed([pool.submit(job,x) for x in args]):
            r=future.result()
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush();print(r['model'],r['profile'],r['seed'],r['arm'],r['propagation'],round(r['tx_per_s'],2),round(r['completion'],3),round(r['block_bytes']/1e6,2),round(r['network_drain_s'],2),r['pull_timeouts'],flush=True)
if __name__=='__main__':main()
