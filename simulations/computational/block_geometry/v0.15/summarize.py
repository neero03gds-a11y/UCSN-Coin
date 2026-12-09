#!/usr/bin/env python3
"""Summarize paired v0.15 runs and verify archival/repeated deterministic fields."""
import argparse,csv,statistics as st
from collections import defaultdict
from pathlib import Path
METRICS=('tx_per_s','chronological_tx_per_s','completion','inclusion_p95','chronological_p95','within1','within3','bytes_per_unique','mean_parents','mean_undirected_hops','directed_reach','mean_directed_hops','mean_prior_ancestor_fraction','mean_temporal_distance','mean_temporal_age','temporal_blocks','temporal_refs','temporal_triangles','made','accepted','max_new_depth','network_drain_s','retries','receipt_p95_s')
def read(p):return list(csv.DictReader(p.open(newline='',encoding='utf-8')))
def write(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return r['model'],r['profile'],r['seed']
def compare(a,b):
    ks=sorted(k for k in set(a)&set(b) if k!='cpu_s' and a[k]!='' and b[k]!='')
    diffs=[k for k in ks if a[k]!=b[k]]
    assert not diffs,(key(a),diffs)
    return len(ks)
def main():
    p=argparse.ArgumentParser();p.add_argument('--dir',type=Path,default=Path('.'));a=p.parse_args();d=a.dir
    rows=read(d/'main_results.csv');assert len(rows)==36 and len({key(r) for r in rows})==36
    groups=defaultdict(list)
    for r in rows:
        assert r['made']==r['accepted'] and r['collision']==r['dependency_rejected']=='0' and r['converged_peers']=='16' and r['missing_block_copies']=='0'
        if r['model']=='3D_time_triangle':assert r['temporal_blocks']==r['temporal_triangles']
        groups[(r['profile'],r['model'])].append(r)
    summary=[];deltas=[]
    for (profile,model),g in sorted(groups.items()):
        assert len(g)==3
        o={'profile':profile,'model':model,'runs':len(g)}
        for k in METRICS:
            vals=[float(r[k]) for r in g];o[k]=st.mean(vals);o[k+'_sd']=st.stdev(vals)
        summary.append(o)
        if model!='3D_cross2':
            bas={r['seed']:r for r in groups[profile,'3D_cross2']}
            v={'profile':profile,'model':model,'reference':'3D_cross2','runs':len(g)}
            for k in METRICS:
                ds=[float(r[k])-float(bas[r['seed']][k]) for r in g];v[k+'_delta_mean']=st.mean(ds);v[k+'_delta_min']=min(ds);v[k+'_delta_max']=max(ds)
            deltas.append(v)
    write(d/'summary.csv',summary);write(d/'paired_deltas.csv',deltas)
    ver=[];pilot={key(r):r for r in read(d/'pilot.csv')};main_rows={key(r):r for r in rows}
    for r in read(d/'reference_short.csv'):
        n=compare(r,pilot[key(r)]);ver.append(dict(test='v0.14/v0.13 archived reference',model=r['model'],profile=r['profile'],seed=r['seed'],fields=n,passed=1))
    for r in read(d/'repeat_results.csv'):
        n=compare(r,main_rows[key(r)]);ver.append(dict(test='v0.15 long rerun',model=r['model'],profile=r['profile'],seed=r['seed'],fields=n,passed=1))
    write(d/'verification.csv',ver)
    print(len(rows),'main runs;',len(ver),'verified comparisons;',sum(int(r['offered']) for r in rows),'synthetic arrivals;',sum(int(r['unique_tx']) for r in rows),'included;',sum(int(r['made']) for r in rows),'blocks')
if __name__=='__main__':main()
