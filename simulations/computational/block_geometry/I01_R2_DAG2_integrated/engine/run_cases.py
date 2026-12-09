import argparse, csv, itertools, json, os, time
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from integrated_sim import run

def one(job,d):
    seed,model,policy,profile,ledger=job
    p=d/f'{seed}_{model}_{policy}_{profile}_{ledger}.json'
    if p.exists():return json.loads(p.read_text())
    r=run(*job)
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(r,allow_nan=False));os.replace(tmp,p)
    return r
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);a.add_argument('--models',nargs='+',default=['fcc','regional_free','free']);a.add_argument('--policies',nargs='+',default=['multi']);a.add_argument('--profiles',nargs='+',default=['local75','hotspot','corridor']);a.add_argument('--ledgers',nargs='+',default=['none','r2','dag2']);a.add_argument('--workers',type=int,default=4);a.add_argument('--dir',type=Path,default=Path('cases'));x=a.parse_args();x.dir.mkdir(parents=True,exist_ok=True)
    jobs=list(itertools.product(x.seeds,x.models,x.policies,x.profiles,x.ledgers))
    with ProcessPoolExecutor(max_workers=x.workers) as pool:
        futures=[pool.submit(one,j,x.dir) for j in jobs]
        for f in as_completed(futures):
            r=f.result();print(*(r[k] for k in ('seed','model','profile','policy','ledger','success_tps','p95_ms','drain_ms')),r.get('ledger_p95_all_ms'),r['runtime_s'],flush=True)
