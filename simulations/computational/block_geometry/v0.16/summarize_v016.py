#!/usr/bin/env python3
"""Merge paired archive controls and new full runs; verify reproducibility."""
import csv,statistics as st,math
from pathlib import Path
R=Path(__file__).parent
MODELS=['3D_cross2','3D_mixed_distance','3D_mixed_coverage','3D_time1','3D_time_coverage','dag2','dag3','dag6']
NEW={'3D_mixed_distance','3D_mixed_coverage','3D_time_coverage','dag2'}
METRICS=['tx_per_s','chronological_tx_per_s','completion','chronological_p95','bytes_per_unique','mean_parents','mean_undirected_hops','directed_reach','mean_prior_ancestor_fraction','exact_directed_reach','made','accepted','mixed_uses','mixed_fallback','temporal_refs','mean_marginal_gain','drain_s']
def read(name):
    with (R/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def write(name,rows,fields=None):
    with (R/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return r['model'],r['profile'],int(r['seed'])
def main():
    ref={key(r):r for r in read('archive_controls.csv')}
    new={key(r):r for r in read('executed_long.csv')}
    repeat={key(r):r for r in read('repeat_v016.csv')}
    assert len(ref)==24 and len(new)==28 and len(ref.keys()&new.keys())==4 and len(repeat)==2
    ver=[]
    for name,lhs,rhs in [('v0.15 control',ref,new),('v0.16 repeat',repeat,new)]:
        for k in sorted(lhs.keys()&rhs.keys()):
            fields=[f for f in lhs[k] if f!='cpu_s'];diff=[f for f in fields if lhs[k][f]!=rhs[k][f]]
            assert not diff,(name,k,diff)
            ver.append(dict(check=name,model=k[0],profile=k[1],seed=k[2],matched=len(fields),mismatches=len(diff)))
    write('verification.csv',ver)
    merged=ref|new; assert len(merged)==48
    all_fields=list(next(iter(new.values())))+['provenance']
    rows=[]
    for m in MODELS:
        for p in ['shift','stress']:
            for s in [101,102,103]:
                k=m,p,s;r=merged[k];assert int(r['made'])==int(r['accepted']) and int(r['converged_peers'])==16 and int(r['missing_block_copies'])==0 and int(r['collision'])==int(r['dependency_rejected'])==0
                rows.append(dict(r,provenance='new_long' if m in NEW else 'rerun_control' if k in new else 'v0.15_archive'))
    write('main_results.csv',rows,all_fields)
    summary=[]
    for m in MODELS:
        for p in ['shift','stress']:
            grp=[r for r in rows if r['model']==m and r['profile']==p];row=dict(model=m,profile=p,runs=len(grp),new_runs=sum(r['provenance']=='new_long' for r in grp),rerun_controls=sum(r['provenance']=='rerun_control' for r in grp),archived_controls=sum(r['provenance']=='v0.15_archive' for r in grp))
            for k in METRICS:
                vals=[float(r[k]) for r in grp if r.get(k,'')!=''];row[k+'_n']=len(vals);row[k+'_mean']=st.mean(vals) if len(vals)==3 else '';row[k+'_sd']=st.stdev(vals) if len(vals)==3 else ''
            summary.append(row)
    write('summary.csv',summary)
    deltas=[]
    for m,base in [('3D_mixed_distance','3D_cross2'),('3D_mixed_coverage','3D_mixed_distance'),('3D_time_coverage','3D_time1'),('3D_time_coverage','dag2'),('3D_time_coverage','dag3'),('3D_time_coverage','dag6')]:
        for p in ['shift','stress']:
            for k in METRICS:
                if all(merged[x,p,s].get(k,'')!='' for s in [101,102,103] for x in [m,base]):
                    ds=[float(merged[m,p,s][k])-float(merged[base,p,s][k]) for s in [101,102,103]]
                    deltas.append(dict(model=m,reference=base,profile=p,metric=k,runs=3,mean=st.mean(ds),min=min(ds),max=max(ds),positive=sum(v>0 for v in ds)))
    write('paired_deltas.csv',deltas)
    print('verified',ver,'total cases',len(rows),'arrivals',sum(int(r['offered']) for r in rows),'included',sum(int(r['unique_tx']) for r in rows),'blocks',sum(int(r['made']) for r in rows))
    for p in ['shift','stress']:
        for base in ['3D_time1','dag2','dag6']:
            print('C2',p,'vs',base,[(x['metric'],round(x['mean'],6),round(x['min'],6),round(x['max'],6)) for x in deltas if x['model']=='3D_time_coverage' and x['reference']==base and x['profile']==p and x['metric'] in ['tx_per_s','chronological_tx_per_s','directed_reach','mean_undirected_hops','completion','bytes_per_unique']])
if __name__=='__main__':main()
