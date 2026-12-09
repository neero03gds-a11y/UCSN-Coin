#!/usr/bin/env python3
"""Summarize paired v0.9 runs. No extra dependencies beyond the simulator."""
import argparse,csv,statistics as st
from collections import defaultdict
from pathlib import Path

def read(p):
    with open(p,encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def summarize(rows,hist,out):
    key=lambda r:(r['profile'],r['scenario'],int(r['seed']),r['policy'])
    rows=sorted(rows,key=key);hist=sorted(hist,key=lambda r:(*key(r),int(r['time'])))
    assert len({key(r) for r in rows})==len(rows)
    groups=defaultdict(list);prefix=defaultdict(set)
    for r in rows:groups[(r['profile'],r['scenario'],r['policy'])].append(r)
    for h in hist:
        if int(h['time'])<60:prefix[(h['profile'],h['seed'],h['time'])].add(tuple(h[k] for k in ('edges','old_edges','archive_size','recall_edges','completed','changes','utility_archive_size','utility_recall_edges')))
    assert all(len(v)==1 for v in prefix.values()),'Prefix count mismatch'
    metrics=('recall_links','new_links_test','memory_selected','archive_before_test','extra_before_test','extra_at_test','b3_first4_within3','b3_within1','b3_within3','b3_completed12','b3_completed18','b3_completion','b3_p95','retries','bytes_per_completed','background_completed','utility_selected','utility_reactivations','utility_negative_prunes','utility_archive_before_test','net_proxy_seconds_test','utility_observations_test','utility_failed_hops_test','link_changes')
    summary=[];paired=[]
    for (profile,scenario,policy),rs in sorted(groups.items()):
        x=dict(profile=profile,scenario=scenario,policy=policy,runs=len(rs))
        for k in metrics:
            vals=[float(r[k]) for r in rs];x[k]=st.mean(vals);x[k+'_sd']=st.stdev(vals) if len(vals)>1 else 0.
        summary.append(x)
        if policy=='forget':continue
        base={r['seed']:r for r in groups[(profile,scenario,'forget')]}
        p=dict(profile=profile,scenario=scenario,policy=policy,runs=len(rs))
        for k in metrics:
            ds=[float(r[k])-float(base[r['seed']][k]) for r in rs];p[k+'_delta']=st.mean(ds);p[k+'_delta_min']=min(ds);p[k+'_delta_max']=max(ds)
        paired.append(p)
    write(out/'utility_results.csv',rows);write(out/'utility_history.csv',hist);write(out/'summary.csv',summary);write(out/'paired_deltas.csv',paired)
    print(len(rows),'runs;',len(hist),'snapshots;',sum(int(r['arrivals']) for r in rows),'synthetic arrivals;',len(prefix),'matched prefix observation groups')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('dirs',nargs='+',type=Path);a.add_argument('--out',type=Path,default=Path('.'));a=a.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    summarize([r for d in a.dirs for r in read(d/'utility_results.csv')],[r for d in a.dirs for r in read(d/'utility_history.csv')],a.out)
