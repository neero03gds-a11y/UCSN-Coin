#!/usr/bin/env python3
import argparse,csv,glob,statistics
from pathlib import Path
from collections import defaultdict

def read(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def key(r):return tuple(r[k] for k in ('seed','model','policy','profile'))
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',nargs='+',default=['results.csv']);p.add_argument('--repeat',default='repeat.csv');p.add_argument('--out',default='summary.csv');p.add_argument('--verify',default='verification.csv');a=p.parse_args()
    rows=[r for f in a.input for r in read(f)];assert len(rows)==108 and len({key(r) for r in rows})==108
    assert all(int(r['offered'])==9600 and r['completed']==r['offered'] for r in rows)
    groups=defaultdict(list)
    for r in rows:groups[r['model'],r['profile'],r['policy']].append(r)
    result=[]
    metrics=['completion_cutoff','job_per_s','p95_ms','mean_ms','drain_ms','p95_input_ms','p95_cpu_ms','p95_result_ms','offload_fraction','cross_region_fraction','far_candidate_fraction','hop_bytes_per_job','cpu_util_cutoff','peak_node_work','peak_net_queue','runtime_s']
    for (model,profile,policy),rs in sorted(groups.items()):
        assert len(rs)==3
        d=dict(model=model,profile=profile,policy=policy,runs=len(rs))
        for k in metrics:
            vals=[float(r[k]) for r in rs];d[k+'_mean']=statistics.mean(vals);d[k+'_sd']=statistics.stdev(vals)
        result.append(d)
    write(a.out,result)
    repeats=read(a.repeat);index={key(r):r for r in rows};ver=[]
    for r in repeats:
        ref=index[key(r)];fields=[k for k in r if k!='runtime_s'];diff=[k for k in fields if r[k]!=ref[k]]
        ver.append(dict(seed=r['seed'],model=r['model'],profile=r['profile'],policy=r['policy'],fields=len(fields),mismatches=len(diff),differences=';'.join(diff)))
    assert all(r['mismatches']==0 for r in ver)
    write(a.verify,ver)
    print('runs',len(rows),'jobs',sum(int(r['offered']) for r in rows),'complete',sum(int(r['completed']) for r in rows),'repeats',len(ver),'fields',sum(r['fields'] for r in ver))
if __name__=='__main__':main()
