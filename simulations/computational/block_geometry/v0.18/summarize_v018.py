#!/usr/bin/env python3
"""Combine measured v0.18 runs with explicitly identified v0.16 controls."""
import argparse,csv,statistics
from pathlib import Path
from collections import defaultdict
MODELS=['3D_time_coverage','3D_relax1','3D_relax2','3D_relax3','dag2','dag3','dag6','dag3_opt']
NEW={'3D_relax1','3D_relax2','3D_relax3','dag3_opt'}
METRICS=['tx_per_s','chronological_tx_per_s','completion','chronological_p95','inclusion_p95','within3','bytes_per_unique','mean_parents','mean_undirected_hops','directed_reach','exact_directed_reach','mean_prior_ancestor_fraction','made','accepted','skipped','mean_marginal_gain','triangle_fraction','mean_unit_spatial_refs','mean_independent_refs','selection_cpu_s','cpu_s','drain_s']
def read(p):
    with open(p,newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def write(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with open(p,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def ident(r):return r['model'],r['profile'],int(r['seed'])
def main():
    p=argparse.ArgumentParser();p.add_argument('--new',nargs='+',default=['seed101.csv','seed102103.csv']);p.add_argument('--reference',default='v016_reference.csv');p.add_argument('--verification',default='repeat.csv');a=p.parse_args()
    new=[r for f in a.new for r in read(f)];ref=[r for r in read(a.reference) if r['model'] in set(MODELS)-NEW]
    for r in new:r['provenance']='v0.18_measured'
    for r in ref:r['provenance']='v0.16_archived_control'
    rows=ref+new;index={ident(r):r for r in rows};assert len(index)==len(rows)==48
    assert set(index)=={(m,p,s) for m in MODELS for p in ('shift','stress') for s in (101,102,103)}
    assert all(r['made']==r['accepted'] and r['converged_peers']=='16' and r['missing_block_copies']=='0' for r in rows)
    rows.sort(key=lambda r:(MODELS.index(r['model']),r['profile'],int(r['seed'])))
    write('main_results.csv',rows)
    summary=[];deltas=[]
    for p in ('shift','stress'):
        for m in MODELS:
            rr=[index[m,p,s] for s in (101,102,103)];out={'profile':p,'model':m,'runs':len(rr),'provenance':rr[0]['provenance']}
            for k in METRICS:
                vals=[float(r[k]) for r in rr if r.get(k,'')!='']
                # Never mix a partial exact-coverage sample with complete means.
                if len(vals)==3:out[k]=statistics.mean(vals);out[k+'_sd']=statistics.stdev(vals)
            summary.append(out)
            for base in ('3D_time_coverage','dag2','dag3','dag6','dag3_opt'):
                for k in METRICS:
                    pairs=[(index[m,p,s].get(k,''),index[base,p,s].get(k,'')) for s in (101,102,103)]
                    if not all(x!='' and y!='' for x,y in pairs):continue
                    ds=[float(x)-float(y) for x,y in pairs]
                    deltas.append({'profile':p,'model':m,'baseline':base,'metric':k,'mean_delta':statistics.mean(ds),'min_delta':min(ds),'max_delta':max(ds),'positive_runs':sum(d>0 for d in ds),'negative_runs':sum(d<0 for d in ds),'n':len(ds)})
    write('summary.csv',summary);write('paired_deltas.csv',deltas)
    if Path(a.verification).exists():
        reps=read(a.verification);verification=[]
        for r in reps:
            base=index[ident(r)];keys=[k for k in base if base[k]!='' and k in r and k not in ('cpu_s','selection_cpu_s','provenance')];bad=[]
            for k in keys:
                try:ok=float(r[k])==float(base[k])
                except ValueError:ok=r[k]==base[k]
                if not ok:bad.append(k)
            verification.append({'model':r['model'],'profile':r['profile'],'seed':r['seed'],'compared_fields':len(keys),'match':not bad,'different_fields':';'.join(bad)})
        write('verification.csv',verification);assert all(r['match'] for r in verification)
    print('cases',len(rows),'new',len(new),'archived',len(ref),'arrivals',sum(int(r['offered']) for r in rows),'blocks',sum(int(r['made']) for r in rows))
    for r in summary:
        print(r['profile'],r['model'],*(f'{r[k]:.5f}' for k in ('tx_per_s','chronological_tx_per_s','completion','bytes_per_unique','mean_undirected_hops','directed_reach','mean_parents')))
if __name__=='__main__':main()
