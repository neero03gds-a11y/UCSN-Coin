"""I05.1/I06: CPU capacity sensitivity and exact full-replication batching.
The I05 selector and transaction semantics are unchanged. Only the CPU budget
or the flush interval changes in each arm. Model CPU times are fixed to the
matching archived I05 calibration, not remeasured on each treatment.
"""
import argparse,itertools,json,math,sys
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from run_budget import ROOT,engine_run,save,key,BASE_CPU,CPU_SCALE,TICK_MS
import integrated_sim as sim
import ledger_stage as stage

def one(job,d):
    seed,profile,ledger,cap,flush=job
    model='fcc'; k=key(seed,model,profile,ledger)
    p=d/f'{k}_cpu{cap:g}_flush{flush}.json'
    if p.exists():return json.loads(p.read_text())
    base=json.loads((ROOT/'cases'/f'{k}_x1.json').read_text())
    sim.CPU=round(BASE_CPU*CPU_SCALE*cap)
    stage.FLUSH_TICKS=flush//TICK_MS
    try:r=engine_run(seed,model,profile,ledger,base['selection_charge_msu'],audit=ledger=='r2')
    finally:sim.CPU=BASE_CPU*CPU_SCALE;stage.FLUSH_TICKS=40
    assert r['state_hash']==base['state_hash'] and r['success']==base['success'] and r['final_held_units']==0
    assert r['oracle_match'] and r['exact_audit_count']==(r['blocks'] if ledger=='r2' else 0)
    r.update(cpu_capacity_factor=cap,flush_ms=flush,factor=1,calibration_ms=base['calibration_ms'],model_cpu_ms_per_unit=TICK_MS/BASE_CPU/cap,charged_cpu_ms=r['selection_charge_msu']/CPU_SCALE*TICK_MS/BASE_CPU/cap)
    save(p,r);return r

def main():
    a=argparse.ArgumentParser();a.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);a.add_argument('--profiles',nargs='+',default=['local75','hotspot','corridor']);a.add_argument('--kind',choices=['cpu','batch'],required=True);a.add_argument('--workers',type=int,default=4);a.add_argument('--out',type=Path,default=ROOT/'extra_cases');a=a.parse_args()
    treatments=[(.5,400),(2,400)] if a.kind=='cpu' else [(1,800),(1,1600)]
    jobs=[(s,p,l,c,f) for s,p,l in itertools.product(a.seeds,a.profiles,['r2','dag2']) for c,f in treatments]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,j,a.out) for j in jobs]
        for f in as_completed(fs):
            r=f.result();print(*(r[k] for k in ('seed','profile','ledger','cpu_capacity_factor','flush_ms','success_tps','ledger_all_tps','hop_kb_tx','ledger_p95_all_ms','blocks','mean_block_tx','cpu_util_cut')),flush=True)
if __name__=='__main__':main()
