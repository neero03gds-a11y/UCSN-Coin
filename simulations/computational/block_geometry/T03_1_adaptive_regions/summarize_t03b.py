#!/usr/bin/env python3
"""Rebuild T03.1 summaries and deterministic checks from archived run tables."""
import csv,statistics as st
from collections import defaultdict
from pathlib import Path
FILES=['pilot.csv','fcc_more.csv','regional_free.csv','free.csv','fcc_local.csv']
KEY=('seed','model','profile','policy')
METRICS=['completion_pct','success_tps','p95_ms','hop_kb_tx','cpu_jain','region_cpu_jain','port_jain','other_region_pre_pct','remote_pre_pct','rewire_done','cpu_util_cut','multipath_pair_pct','drain_ms','runtime_s']
def read(name):
    with open(name,newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def main():
    rows=sum(map(read,FILES),[]);key=lambda r:tuple(r[k] for k in KEY);idx={key(r):r for r in rows};assert len(rows)==len(idx)==105
    oldidx={(r['seed'],r['model'],r['profile']):r for r in read('reference_T03.csv') if r['policy']=='affinity'}
    checked=[]
    for r in read('repeat.csv'):
        a=idx[key(r)];cols=[k for k in a if k!='runtime_s'];assert all(r[k]==a[k] for k in cols)
        checked.append(dict(kind='repeat',seed=r['seed'],model=r['model'],profile=r['profile'],policy=r['policy'],fields=len(cols),match=True))
    groups=defaultdict(set);d=defaultdict(list)
    for r in rows:
        if r['policy']=='baseline' and r['profile']!='corridor':
            a=oldidx[(r['seed'],r['model'],r['profile'])];cols=[k for k in r if k in a and k not in ('runtime_s','policy')];assert all(r[k]==a[k] for k in cols)
            checked.append(dict(kind='archive',seed=r['seed'],model=r['model'],profile=r['profile'],policy=r['policy'],fields=len(cols),match=True))
        assert r['oracle_match']=='True' and int(r['completed'])==int(r['offered']) and int(r['cpu_units'])==16*int(r['offered'])
        assert int(r['initial_supply_units'])==sum(int(r[k]) for k in ('final_wallet_units','commission_units','ops_units')) and int(r['max_routable_edges'])==268
        groups[r['seed'],r['profile']].add(r['state_hash']);d[r['model'],r['profile'],r['policy']].append(r)
    assert len(checked)==16 and all(len(v)==1 for v in groups.values())
    summary=[]
    for k,v in sorted(d.items()):
        assert len(v)==3;r=dict(zip(('model','profile','policy'),k));r['n']=len(v)
        for c in METRICS:r[c]=st.mean(float(x[c]) for x in v);r[c+'_sd']=st.stdev(float(x[c]) for x in v)
        summary.append(r)
    write('results.csv',sorted(rows,key=key));write('summary.csv',summary);write('verification.csv',checked)
    print(len(rows),sum(int(r['offered']) for r in rows),sum(int(r['success']) for r in rows),sum(int(r['rewire_done']) for r in rows),len(checked))
if __name__=='__main__':main()
