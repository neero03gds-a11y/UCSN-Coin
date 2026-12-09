import csv, statistics as st
from pathlib import Path
FILES=['fcc_local_hot.csv','fcc_corridor.csv','other_hot.csv','other_corridor.csv','recovery_learn.csv','recovery_links.csv','recovery_gated.csv']
def read(p):return list(csv.DictReader(open(p,newline='')))
def write(p,rows):
    with open(p,'w',newline='') as f:
        fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def key(r):return tuple(r[k] for k in ('seed','model','profile','policy'))
def main():
    new=[r for p in FILES for r in read(p)];assert len(new)==30 and len(set(map(key,new)))==30
    ref=read('reference_T03b.csv');assert len(ref)==42
    rows=sorted([dict(r,source='new') for r in new]+[dict(r,source='archive') for r in ref],key=key);index={key(r):r for r in rows};assert len(index)==72
    for r in rows:
        assert r['oracle_match']=='True' and int(r['offered'])==int(r['completed'])==int(r['success'])+int(r['rejected'])
        assert int(r['initial_supply_units'])==sum(int(r[k]) for k in ('final_wallet_units','commission_units','ops_units'))
    groups={}
    for r in rows:groups.setdefault(tuple(r[k] for k in ('model','profile','policy')),[]).append(r)
    summary=[]
    for k,g in sorted(groups.items()):
        assert len(g)==3
        o=dict(zip(('model','profile','policy'),k));o['n']=3
        for m in ['success_tps','completion_pct','p95_ms','hop_kb_tx','rewire_done','cpu_jain','region_cpu_jain','drain_ms']:
            vals=[float(r[m]) for r in g];o[m+'_mean']=st.mean(vals);o[m+'_sd']=st.stdev(vals)
        summary.append(o)
    ver=[]
    for r in read('repeat.csv'):
        ref=index[key(r)];fields=set(r)&set(ref)-{'runtime_s','source'};fields={f for f in fields if ref[f]!=''};mismatch=[f for f in sorted(fields) if r[f]!=ref[f]];assert not mismatch,(key(r),mismatch)
        ver.append(dict(zip(('seed','model','profile','policy'),key(r)),matched_fields=len(fields),ok=True))
    hashes={}
    for r in rows:hashes.setdefault((r['seed'],r['profile']),set()).add(r['state_hash'])
    assert all(len(v)==1 for v in hashes.values())
    write('results.csv',rows);write('summary.csv',summary);write('verification.csv',ver)
    print('main',len(rows),'new',len(new),'archive',sum(r['source']=='archive' for r in rows),'requests',sum(int(r['offered']) for r in rows),'success',sum(int(r['success']) for r in rows),'rewires',sum(int(r['rewire_done']) for r in rows),'new gated rewires',sum(int(r['rewire_done']) for r in new if r['policy']=='gated_links'),'repeat',ver)
if __name__=='__main__':main()
