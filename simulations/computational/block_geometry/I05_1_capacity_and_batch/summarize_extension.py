"""Summarize and validate I05.1 matched cases. Standard library only."""
import csv,json,math,statistics,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(p):return json.loads(p.read_text())
def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    rows=[dict(load(p),case=p.stem,experiment='topology',cpu_capacity_factor=1,flush_ms=400) for p in sorted((ROOT/'cases').glob('*.json'))]
    extra=[dict(load(p),case=p.stem,experiment='cpu' if '_flush400' in p.stem else 'batch') for p in sorted((ROOT/'extra_cases').glob('*.json'))]
    assert len(rows)==108 and len(extra)==48
    allrows=rows+extra
    index={(r['seed'],r['model'],r['profile'],r['ledger'],r['factor']):r for r in rows}
    assert len(index)==108
    assert set(index)==set(itertools.product([401,402,403],['fcc','regional_free','free'],['local75','hotspot','corridor'],['r2','dag2'],[0,1]))
    assert len({r['case'] for r in extra})==48
    assert {(r['seed'],r['profile'],r['ledger'],r['cpu_capacity_factor'],r['flush_ms']) for r in extra}==(set(itertools.product([401,402,403],['hotspot'],['r2','dag2'],[.5,2],[400]))|set(itertools.product([401,402,403],['local75','hotspot','corridor'],['r2','dag2'],[1],[800,1600])))
    checks=[]
    for r in allrows:
        k=(r['seed'],r['model'],r['profile'],r['ledger'],0)
        zero=index[k]
        ok=(r['completed']==r['offered']==4320 and r['oracle_match'] and not r['final_held_units'] and r['initial_supply_units']==r['final_wallet_units']+r['commission_units']+r['ops_units'] and r['state_hash']==zero['state_hash'] and r['success']==zero['success'])
        assert ok,r['case']
        checks.append(dict(case=r['case'],check='money_and_state',fields=1,passed=True))
        if r['factor']==0:
            old=load(ROOT/'reference'/f"{r['seed']}_{r['model']}_multi_{r['profile']}_{r['ledger']}.json")
            keys=set(old)-{'runtime_s','selection_cpu_ms_block'}
            assert all(old[k]==r[k] or (isinstance(old[k],(int,float)) and isinstance(r[k],(int,float)) and math.isclose(old[k],r[k],rel_tol=1e-12,abs_tol=1e-12)) for k in keys)
            assert len(keys)==97
            checks.append(dict(case=r['case'],check='I01_archive',fields=len(keys),passed=True))
        if r['factor']==1:
            assert r['selection_charge_msu']>0 and math.isclose(r['ledger_cpu_units'],r['blocks']*r['selection_charge_msu']/1000) and r['ledger_cpu_jobs']==r['blocks']
            assert r['exact_audit_count']==(r['blocks'] if r['ledger']=='r2' else 0)
            checks.append(dict(case=r['case'],check='CPU_charge',fields=1,passed=True))
            if r['ledger']=='r2':checks.append(dict(case=r['case'],check='exact_local_selector',fields=r['exact_audit_count'],passed=True))
    groups={}
    for r in allrows:
        key=(r['experiment'],r['model'],r['profile'],r['ledger'],r['factor'],r['cpu_capacity_factor'],r['flush_ms'])
        groups.setdefault(key,[]).append(r)
    summary=[]
    metrics=('success_tps','ledger_all_tps','p95_ms','ledger_p95_all_ms','ledger_drain_ms','hop_kb_tx','mean_block_tx','blocks','block_payload_bytes','ledger_hop_packets','exact_directed_reach','mean_undirected_hops','cpu_util_cut','selection_cpu_ms_block','charged_cpu_ms','ledger_cpu_deferred')
    for key,rs in sorted(groups.items()):
        assert len(rs)==3
        d=dict(zip(('experiment','model','profile','ledger','factor','cpu_capacity_factor','flush_ms'),key));d['n']=len(rs)
        for k in metrics:
            v=[r[k] for r in rs];d[k+'_mean']=statistics.mean(v);d[k+'_sd']=statistics.stdev(v)
        summary.append(d)
    paired=[]
    for k in sorted(groups):
        if k[3]!='r2':continue
        rr=groups[k];dd={r['seed']:r for r in groups[k[:3]+('dag2',)+k[4:]]}
        for r in rr:
            a=dd[r['seed']];assert r['state_hash']==a['state_hash']
            d={key:r[key] for key in ('experiment','model','profile','seed','factor','cpu_capacity_factor','flush_ms')}
            d.update(tps_delta=r['success_tps']-a['success_tps'],reach_delta=r['exact_directed_reach']-a['exact_directed_reach'],path_delta=r['mean_undirected_hops']-a['mean_undirected_hops'],all_peer_tps_delta=r['ledger_all_tps']-a['ledger_all_tps'])
            paired.append(d)
    write(ROOT/'summary_extension.csv',summary);write(ROOT/'paired_extension.csv',paired);write(ROOT/'verification_extension.csv',checks)
    print(len(allrows),'cases;',len(checks),'checks;',sum(r['exact_audit_count'] for r in allrows),'selector audits')
if __name__=='__main__':main()
