#!/usr/bin/env python3
import csv,statistics as st,ast
from pathlib import Path
from itertools import product
p=Path(__file__).parent
read=lambda n:list(csv.DictReader((p/n).open()))
key=lambda r:tuple(r[k] for k in ('seed','model','profile','policy'))
def write(n,rows):
    with (p/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
rows=sum((read(n) for n in ('seed401.csv','seed402.csv','seed403.csv','long_hotspot.csv','long_corridor.csv')),[])
ix={key(r):r for r in rows};assert len(ix)==len(rows)==66
expected=set(product(('401','402','403'),('fcc',),('local75','hotspot','corridor'),('gated_links','parallel','reserve','multi','reserve_fault','multi_fault')))|set(product(('401','402','403'),('fcc',),('hotspot','corridor'),('reserve_fault_long','multi_fault_long')))
assert set(ix)==expected
verify=[]
def check(kind,k,fields):
    verify.append(dict(check=kind,seed=k[0],model=k[1],profile=k[2],policy=k[3],fields=len(fields),result='PASS'))
def exact(kind,old,new,fields):
    assert all(old[k]==new[k] for k in fields),(kind,key(old),[k for k in fields if old[k]!=new[k]])
    check(kind,key(old),fields)
for r in rows:
    a=lambda k:int(r[k]);assert r['oracle_match']=='True' and a('completed')==a('offered') and a('final_held_units')==0
    assert a('initial_supply_units')==a('final_wallet_units')+a('commission_units')+a('ops_units')
    assert a('offered')==a('success')+a('expired')+a('failed')+a('insufficient')
    c=ast.literal_eval(r['cancelled_ids']);assert len(c)==len(set(j for j,_ in c))==a('expired')+a('failed')==a('cancelled_finalization_attempts')
    assert a('expired_release_max_ms')==(a('fault_ttl_ms') if a('expired') else 0)
    assert a('failed_release_max_ms')==(20 if a('failed') else 0)
    if r['policy'] in ('reserve','multi','reserve_fault','multi_fault','reserve_fault_long','multi_fault_long'):assert a('holds_created')==a('success')+len(c)
    else:assert a('holds_created')==0
    if r['policy'].startswith('reserve'):assert a('peak_holds_per_wallet')==1
    check('financial_and_lifecycle',key(r),list(range(8)))
for r in read('reference_T04.csv'):exact('archived_T04',r,ix[key(r)],[k for k in r if k!='runtime_s'])
for r in read('initial_partial.csv'):exact('preserved_initial_row',r,ix[key(r)],[k for k in r if k!='runtime_s'])
for r in read('repeat.csv'):exact('repeat_new',r,ix[key(r)],[k for k in r if k!='runtime_s'])
seen=set()
for line in (p/'initial.log').read_text().splitlines():
    seed,model,profile,policy,pct,lat,rewire,rt=line.split();k=(seed,model,profile,policy);r=ix[k]
    assert (float(pct),int(lat),int(rewire))==(round(float(r['completion_pct']),2),int(r['p95_ms']),int(r['rewire_done']));check('initial_log',k,['completion_pct','p95_ms','rewire_done']);seen.add(k)
assert len(seen)==54
for r in rows:
    if r['policy']!='reserve':continue
    n=ix[(r['seed'],r['model'],r['profile'],'parallel')]
    fields=['success_tps','decision_tps','p95_ms','mean_ms','drain_ms','state_hash','network_messages','hop_kb_tx','cpu_units','link_events','authorization_p95_ms']
    exact('parallel_vs_reservation',r,n,fields)
    for m in ('gated_links','multi'):
        exact('same_no_fault_state',r,ix[(r['seed'],r['model'],r['profile'],m)],['state_hash','success','commission_units','ops_units','gross_volume_units'])
metrics=['success_tps','decision_tps','p95_ms','mean_ms','completion_pct','success','expired','failed','insufficient','peak_holds_per_wallet','multi_holds_created','late_receipts','peak_held_units','authorization_p95_ms','hold_p95_ms','release_p95_ms','hop_kb_tx','cpu_units','network_messages','rewire_done']
s=[]
for profile,policy in sorted(set((r['profile'],r['policy']) for r in rows)):
    rr=[r for r in rows if r['profile']==profile and r['policy']==policy];assert len(rr)==3
    d=dict(profile=profile,policy=policy,runs=len(rr))
    for m in metrics:
        vals=[float(r[m]) for r in rr if r[m]!=''];d[m+'_mean']=round(st.mean(vals),6) if vals else '';d[m+'_sd']=round(st.stdev(vals),6) if len(vals)>1 else ''
    s.append(d)
write('summary.csv',s);write('verification.csv',verify);write('results.csv',sorted(rows,key=key))
print('PASS',len(rows),'unique runs',len(verify),'checks; sums:',{k:sum(int(r[k]) for r in rows) for k in ('offered','success','expired','failed','insufficient','holds_created','multi_holds_created','late_receipts','cancel_released_units')})
