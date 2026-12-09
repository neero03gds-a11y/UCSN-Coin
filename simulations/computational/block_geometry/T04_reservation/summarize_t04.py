#!/usr/bin/env python3
import csv,statistics as st
from pathlib import Path
P=Path(__file__).parent
key=lambda r:tuple(r[k] for k in ('seed','model','profile','policy'))
def read(name):
    with (P/name).open() as f:return list(csv.DictReader(f))
def write(name,rows):
    with (P/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
a=sorted(read('pilot.csv')+read('additional.csv'),key=key)
assert len(a)==18 and len(set(map(key,a)))==18
ref={key(r):r for r in read('reference_T03c.csv')}
v=[]
for x in a:
    assert x['oracle_match']=='True' and int(x['final_held_units'])==0 and int(x['completed'])==int(x['offered'])
    assert int(x['final_wallet_units'])+int(x['commission_units'])+int(x['ops_units'])==int(x['initial_supply_units'])
    assert int(x['cpu_units'])==16*int(x['offered'])
    if x['policy']=='gated_links':
        y=ref[key(x)];ks=set(x)&set(y)-{'runtime_s','source'};assert all(x[k]==y[k] for k in ks)
        v.append(dict(seed=x['seed'],model=x['model'],profile=x['profile'],policy=x['policy'],fields=len(ks),match=True))
    else:
        y=ref[(x['seed'],x['model'],x['profile'],'gated_links')];assert x['state_hash']==y['state_hash']
write('results.csv',a);write('verification.csv',v)
keys=['success_tps','completion_pct','p95_ms','authorization_p95_ms','hold_p95_ms','peak_holds','peak_held_units','held_cut_units','hop_kb_tx','rewire_done','cpu_util_cut']
summary=[]
for profile in ('local75','hotspot','corridor'):
    for policy in ('gated_links','reserve'):
        rows=[x for x in a if x['profile']==profile and x['policy']==policy];r=dict(profile=profile,policy=policy,n=len(rows))
        for k in keys:
            vals=[float(x[k]) for x in rows if x[k]!=''];r[k]=st.mean(vals) if vals else '';r[k+'_sd']=st.stdev(vals) if len(vals)>1 else ''
        summary.append(r)
write('summary.csv',summary)
print('Verified',len(a),'runs,',len(v),'matched archived controls; requests',sum(int(r['offered']) for r in a))
