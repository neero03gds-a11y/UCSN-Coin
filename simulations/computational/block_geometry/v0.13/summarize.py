#!/usr/bin/env python3
"""Summarize paired v0.13 observations and check archived controls."""
import argparse,csv,statistics as st,itertools
from pathlib import Path

def load(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def key(r):return tuple(r[k] for k in ('model','profile','seed','arm'))
def main():
    a=argparse.ArgumentParser();a.add_argument('--dir',type=Path,default=Path('.'));d=a.parse_args().dir
    paired=load(d/'results_paired.csv');holdout=load(d/'results_holdout_shift.csv')+load(d/'results_holdout_stress.csv');rows=paired+holdout
    assert len(paired)==24 and len(holdout)==18 and len({key(r) for r in rows})==42
    assert all(int(r['converged_peers'])==16 and int(r['missing_block_copies'])==0 for r in rows)
    assert all(int(r['made'])==int(r['accepted']) and int(r['collision'])==int(r['dependency_rejected'])==0 for r in rows if r['model']!='3D')
    assert all(float(r['mean_parents'])==2 for r in rows if r['model']=='3D_multi2')
    fields=['tx_per_s','completion','made','accepted','collision','dependency_rejected','inclusion_p95','within1','within3','bytes_per_unique','block_bytes','mean_parents','extra_blocks_same_site','occupied_sites','retries','network_drain_s','all_produced_unique','rejected_only_unique']
    summary=[];deltas=[]
    for label,group in [('paired',paired),('holdout',holdout),('combined',rows)]:
        by={key(r):r for r in group}
        for model,profile in itertools.product(('3D','3D_multi','3D_multi2','dag6'),('shift','stress')):
            vals=[r for r in group if r['model']==model and r['profile']==profile]
            if not vals:continue
            row={'group':label,'model':model,'profile':profile,'runs':len(vals)}
            for k in fields:
                x=[float(r[k]) for r in vals];row[k]=st.mean(x);row[k+'_sd']=st.stdev(x) if len(x)>1 else 0.
            row['accepted_fraction']=st.mean(int(r['accepted'])/max(1,int(r['made'])) for r in vals)
            summary.append(row)
            if model=='dag6':continue
            diff={'group':label,'model':model,'profile':profile,'runs':len(vals)}
            for k in ('tx_per_s','completion','inclusion_p95','within3','bytes_per_unique'):
                x=[float(r[k])-float(by['dag6',profile,r['seed'],r['arm']][k]) for r in vals]
                diff[k+'_delta_mean']=st.mean(x);diff[k+'_delta_min']=min(x);diff[k+'_delta_max']=max(x)
            deltas.append(diff)
    write(d/'summary.csv',summary);write(d/'paired_deltas.csv',deltas)
    verification=[];refs={key(r):r for r in load(d/'reference_v012.csv')}
    for r in paired:
        if r['model'] not in ('3D','dag6'):continue
        ref=refs[key(r)];fields_ref=[k for k in ref if k!='cpu_s'];assert all(ref[k]==r[k] for k in fields_ref)
        verification.append(dict(check='v0.12_original',model=r['model'],profile=r['profile'],seed=r['seed'],fields=len(fields_ref),match=True))
    by={key(r):r for r in rows}
    for r in load(d/'repeat_results.csv'):
        ref=by[key(r)];fields_ref=[k for k in ref if k!='cpu_s'];assert all(ref[k]==r[k] for k in fields_ref)
        verification.append(dict(check='v0.13_repeat',model=r['model'],profile=r['profile'],seed=r['seed'],fields=len(fields_ref),match=True))
    assert len(verification)==14
    write(d/'verification.csv',verification)
    print(len(rows),'main runs;',sum(int(r['offered']) for r in rows),'synthetic arrivals;',sum(int(r['unique_tx']) for r in rows),'included;',len(verification),'checks')
if __name__=='__main__':main()
