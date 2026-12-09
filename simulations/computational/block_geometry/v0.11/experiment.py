#!/usr/bin/env python3
"""Paired integrated experiment (no external resources)."""
import argparse,csv,itertools,statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from integrated_sim import run
ARMS={'fixed':('fixed40','base','original'),'base':('self','base','original'),'adaptive8':('self','adaptive8','original'),'equal_load':('self','adaptive8','equal_load')}
KEYS=('tx_per_s','completion','inclusion_p95','within3','bytes_per_unique','accepted','made','collision','dependency_rejected','retries','lost_messages','duplicate_tx','converged_peers','missing_block_copies','drain_s','block_bytes','tx_bytes','telemetry_bytes','inventory_bytes','handshake_bytes','shortcut_changes','shortcut_mean','alternative_available','alternative_selected','route_requests','dedup_suppressed','dedup_bytes')
def job(a):
    m,p,s,arm,fac,dedup=a;policy,conn,routing=ARMS[arm];r,h=run(m,p,policy,s,connection=conn,routing=routing,port_factor=fac,dedup=dedup);r['arm']=arm
    return r,h
def write(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def summarize(rows):
    out=[]
    for key in sorted({(x['profile'],x['model'],x['arm'],x['port_factor']) for x in rows}):
        g=[x for x in rows if (x['profile'],x['model'],x['arm'],x['port_factor'])==key]
        d=dict(zip(('profile','model','arm','port_factor'),key));d['runs']=len(g)
        for k in KEYS:
            vals=[x[k] for x in g];d[k]=statistics.mean(vals);d[k+'_sd']=statistics.stdev(vals) if len(vals)>1 else 0.
        out.append(d)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',nargs='+',type=int,default=[81,82,83]);p.add_argument('--profiles',nargs='+',default=['shift','stress']);p.add_argument('--models',nargs='+',default=['3D','dag6']);p.add_argument('--arms',nargs='+',choices=ARMS,default=list(ARMS));p.add_argument('--dedup',action='store_true');p.add_argument('--port-factor',type=float,default=4.);p.add_argument('--workers',type=int,default=4);p.add_argument('--out',type=Path,default=Path('main'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    args=[(*x,a.port_factor,a.dedup) for x in itertools.product(a.models,a.profiles,a.seeds,a.arms)]
    rows=[];hist=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool, (a.out/'results.csv').open('w',newline='',encoding='utf-8') as f:
        w=None
        for r,h in pool.map(job,args):
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush();rows.append(r)
            hist.extend(dict(model=r['model'],profile=r['profile'],seed=r['seed'],arm=r['arm'],t=t,online=n,queued=q,boost=b) for t,n,q,b in h)
            print(r['profile'],r['model'],r['seed'],r['arm'],round(r['tx_per_s'],2),round(r['completion'],3),round(r['drain_s'],1),r['converged_peers'],r['alternative_selected'],flush=True)
    write(a.out/'summary.csv',summarize(rows));write(a.out/'history.csv',hist)
if __name__=='__main__':main()
