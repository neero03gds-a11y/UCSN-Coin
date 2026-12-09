#!/usr/bin/env python3
"""UCSN v0.19 paired stress-load sweep; no changes to v0.18 decisions.
Run python build_v018.py before running this script.
"""
import argparse,csv,itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import relaxed_sim as sim
MODELS=('3D_relax2','dag2')
BASE=tuple(sim.PROFILES['stress']); CHURN=sim.CHURN
FACTORS=(.25,.5,.75,1.,1.5,2.)

def job(args):
    model,factor,seed=args
    sim.PHASE=24.;sim.HORIZON=72.;sim.END=96.
    sim.CHURN=tuple((2*t,i,on) for t,i,on in CHURN)
    loads=tuple(round(load*factor) for load,_,_ in BASE)
    sim.PROFILES['stress']=[(load,rate,bw) for load,(_,rate,bw) in zip(loads,BASE)]
    r,history=sim.run(model,'stress','self',seed,connection='adaptive8',routing='original',port_factor=4.,dedup=True,propagation='pull',request_timeout=30.,window=30.)
    r.update(load_factor=factor,load0=loads[0],load1=loads[1],load2=loads[2],offered_tps=r['offered']/r['horizon_s'],
        chronological_at_horizon=r['chronological_tx_per_s']/(r['offered']/r['horizon_s']),
        unfinished_at_horizon=r['offered']-round(r['chronological_tx_per_s']*r['horizon_s']),
        unfinished_at_end=r['offered']-r['unique_tx'],
        local_queue_at_horizon=history[72][2],local_queue_at_end=history[96][2],
        selection_ms_per_block=1000*r['selection_cpu_s']/max(1,r['selection_count']))
    assert r['made']==r['accepted'] and r['converged_peers']==r['peers'] and r['missing_block_copies']==0
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,nargs='+',default=[101,102,103]);p.add_argument('--factors',type=float,nargs='+',default=list(FACTORS));p.add_argument('--models',nargs='+',default=list(MODELS));p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('capacity_results.csv'));a=p.parse_args()
    assert set(a.models)<=set(MODELS) and all(f>0 for f in a.factors)
    args=[(m,f,s) for f,s,m in itertools.product(a.factors,a.seeds,a.models)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool,a.out.open('w',newline='',encoding='utf-8') as f:
        w=None
        for future in as_completed([pool.submit(job,x) for x in args]):
            r=future.result()
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush();print(r['model'],r['seed'],r['load_factor'],round(r['chronological_tx_per_s'],2),round(r['completion']*100,2),round(r['chronological_p95'],2),round(r['cpu_s'],1),flush=True)
if __name__=='__main__':main()
