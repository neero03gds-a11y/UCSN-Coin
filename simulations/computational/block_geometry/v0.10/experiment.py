"""Run paired v0.7 equal-hop routing experiments."""
import argparse,csv,itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from overlay_sim import run as original_run
from routing_sim import run
MODES=('original','equal_random','equal_load','equal_split','equal_split_shared')
METRICS=('tx_per_s','completion','p95_s','within1','within3','bytes_per_completed','background_completed','tx_hops','link_changes','retries','route_requests','eligible_equal','alternative_available','alternative_selected','reference_planned_hops','selected_planned_hops','planned_message_bytes','alternative_available_bytes','alternative_selected_bytes','tx_alternative_available','bg_alternative_available','tx_alternative_selected','bg_alternative_selected')

def task(x):
    profile,seed,mode=x
    r=run(profile,seed,'adaptive_random8_slow',mode)
    if mode=='original':
        ref=original_run(profile,seed,'adaptive_random8_slow')
        assert all(r[k]==v for k,v in ref.items()),(profile,seed)
    print(profile,seed,mode,round(r['tx_per_s'],2),round(r['p95_s'],2),r['retries'],flush=True)
    return r

def write(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def summarize(rows,out):
    summaries=[];deltas=[]
    for profile in sorted(set(r['profile'] for r in rows)):
        group=[r for r in rows if r['profile']==profile];refs={r['seed']:r for r in group if r['routing']=='original'}
        for mode in MODES:
            g=[r for r in group if r['routing']==mode]
            if not g:continue
            row={'profile':profile,'routing':mode,'runs':len(g)}
            for k in METRICS:
                v=[r[k] for r in g];row[k]=float(np.mean(v));row[k+'_sd']=float(np.std(v,ddof=1)) if len(v)>1 else 0.
            summaries.append(row)
            if mode!='original' and all(r['seed'] in refs for r in g):
                for k in METRICS[:10]:
                    ds=[r[k]-refs[r['seed']][k] for r in g];deltas.append(dict(profile=profile,routing=mode,metric=k,mean_delta=float(np.mean(ds)),min_delta=min(ds),max_delta=max(ds),positive=sum(d>0 for d in ds),negative=sum(d<0 for d in ds),runs=len(ds)))
    write(out/'summary.csv',summaries)
    if deltas:write(out/'paired_deltas.csv',deltas)

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,nargs='+',default=[71,72,73,74,75]);p.add_argument('--profiles',nargs='+',default=['shift','stress']);p.add_argument('--modes',nargs='+',default=list(MODES),choices=MODES);p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('.'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    tasks=list(itertools.product(a.profiles,a.seeds,a.modes))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(task,tasks))
    write(a.out/'results.csv',rows);summarize(rows,a.out)
if __name__=='__main__':main()
