#!/usr/bin/env python3
"""Merge the matched runs, verify exact replay, write group means and SDs."""
import csv,statistics,itertools
from pathlib import Path

def load(p):
    with open(p,newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return tuple(r[x] for x in ('seed','model','profile','policy'))
def main():
    rows=load('low.csv')+load('high.csv');assert len(rows)==len({key(r) for r in rows})==81
    base={key(r):r for r in rows};verify=[]
    for r in load('repeat_low.csv')+load('repeat_high.csv'):
        fields=[k for k in r if k!='runtime_s'];diff=[k for k in fields if r[k]!=base[key(r)][k]]
        assert not diff
        verify.append(dict(zip(('seed','model','profile','policy'),key(r)))|dict(fields=len(fields),exact=True))
    assert len(verify)==7
    # Cross-policy/model outcome and money supply equality for each workload.
    for k,g in itertools.groupby(sorted(rows,key=lambda r:(r['seed'],r['profile'])),key=lambda r:(r['seed'],r['profile'])):
        g=list(g);assert len({r['state_hash'] for r in g})==1
        for r in g:
            assert r['oracle_match']=='True' and r['completed']==r['offered']
            assert int(r['success'])+int(r['rejected'])==int(r['offered'])
            assert sum(int(r[x]) for x in ('final_wallet_units','commission_units','ops_units'))==int(r['initial_supply_units'])
    metrics=('completion_pct','decision_tps','success_tps','p95_ms','success_p95_ms','drain_ms','hop_kb_tx','cpu_util_cut','cross_owner_region_pct','logical_cross_pct','cpu_units','network_messages')
    summary=[]
    for k,g in itertools.groupby(sorted(rows,key=lambda r:(r['profile'],r['model'],r['policy'])),key=lambda r:(r['profile'],r['model'],r['policy'])):
        g=list(g);assert len(g)==3
        o=dict(zip(('profile','model','policy'),k))
        for m in metrics:
            xs=[float(r[m]) for r in g];o[m+'_mean']=round(statistics.mean(xs),6);o[m+'_sd']=round(statistics.stdev(xs),6)
        summary.append(o)
    write('results.csv',rows);write('summary.csv',summary);write('verification.csv',verify)
    print('main',len(rows),'offered',sum(int(r['offered']) for r in rows),'success',sum(int(r['success']) for r in rows),'rejected',sum(int(r['rejected']) for r in rows),'replica_transitions',sum(int(r['replicas'])*int(r['offered']) for r in rows),'repeat',len(verify),'fields',verify[0]['fields'])
if __name__=='__main__':main()
