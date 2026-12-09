"""Summarize actual paired cases, verify historical controls and independent repeats."""
import argparse,csv,json,statistics,itertools
from pathlib import Path

def load(p):return [json.loads(f.read_text()) for f in sorted(p.glob('*.json'))]
def key(r):return int(r['seed']),r['model'],r['profile'],r['ledger']
def write(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=Path('..'));x=a.parse_args();root=x.root
    rows=load(root/'cases');idx={key(r):r for r in rows};assert len(rows)==len(idx)==81
    seeds=[401,402,403];models=['fcc','regional_free','free'];profiles=['local75','hotspot','corridor'];ledgers=['none','r2','dag2']
    assert set(idx)==set(itertools.product(seeds,models,profiles,ledgers))
    verification=[];paired=[];summary=[]
    archive=list(csv.DictReader((root/'reference_T041_multi.csv').open()));hist={(int(r['seed']),r['profile']):r for r in archive};assert len(hist)==9
    for s,p in itertools.product(seeds,profiles):
        r=idx[s,'fcc',p,'none'];old=hist[s,p];keys=[k for k in r if k in old and k!='runtime_s'];assert all(str(r[k])==old[k] for k in keys)
        verification.append(dict(check='archive_T041',seed=s,model='fcc',profile=p,ledger='none',fields=len(keys),pass_check=True))
    for r in load(root/'repeat_cases'):
        old=idx[key(r)];keys=[k for k in r if k not in ('runtime_s','selection_cpu_ms_block')];assert all(r[k]==old[k] for k in keys)
        verification.append(dict(check='repeat',seed=r['seed'],model=r['model'],profile=r['profile'],ledger=r['ledger'],fields=len(keys),pass_check=True))
    for s,p in itertools.product(seeds,profiles):
        cases=[idx[s,m,p,l] for m,l in itertools.product(models,ledgers)];assert len({r['state_hash'] for r in cases})==1
        verification.append(dict(check='same_oracle_state',seed=s,profile=p,fields=9,pass_check=True))
    for r in rows:
        assert r['oracle_match'] and r['final_held_units']==0 and r['success']+r['rejected']==r['offered'] and r['final_wallet_units']+r['commission_units']+r['ops_units']==r['initial_supply_units']
        verification.append(dict(check='account_invariants',seed=r['seed'],model=r['model'],profile=r['profile'],ledger=r['ledger'],fields=4,pass_check=True))
    metrics=['success_tps','decision_tps','completion_pct','p95_ms','state_drain_ms','drain_ms','hop_kb_tx','rewire_done','success','blocks','mean_block_tx','mean_parents','block_payload_bytes','ledger_messages','ledger_hop_packets','ledger_missing_parent_arrivals','selection_cpu_ms_block','ledger_created_tps','ledger_all_tps','ledger_p95_creation_ms','ledger_p95_all_ms','ledger_p95_propagation_ms','mean_undirected_hops','exact_directed_reach']
    equal=['success_tps','p95_ms','state_drain_ms','drain_ms','hop_kb_tx','blocks','block_origin_fragments','ledger_hop_packets','ledger_messages','ledger_created_tps','success','state_hash','rewire_done']
    for s,m,p in itertools.product(seeds,models,profiles):
        r=idx[s,m,p,'r2'];d=idx[s,m,p,'dag2'];assert all(r[k]==d[k] for k in equal)
        verification.append(dict(check='R2_DAG2_shared_performance',seed=s,model=m,profile=p,fields=len(equal),pass_check=True))
        paired.append(dict(seed=s,model=m,profile=p,**{k+'_delta_R2_minus_DAG2':r[k]-d[k] for k in metrics if k in r and k in d}))
    for m,p,l in itertools.product(models,profiles,ledgers):
        rs=[idx[s,m,p,l] for s in seeds];row=dict(model=m,profile=p,ledger=l,runs=len(rs))
        for k in metrics:
            if k in rs[0]:row[k+'_mean']=statistics.mean(r[k] for r in rs);row[k+'_sd']=statistics.stdev(r[k] for r in rs)
        if l!='none':row['block_hop_share_pct']=100*sum(r['ledger_hop_packets'] for r in rs)/sum(r['hop_kb_tx']*r['offered'] for r in rs)
        summary.append(row)
    write(root/'results.csv',sorted(rows,key=key));write(root/'summary.csv',summary);write(root/'paired_deltas.csv',paired);write(root/'verification.csv',verification)
    print(len(rows),'main cases;',len(verification),'verification rows;',sum(r['offered'] for r in rows),'requests;',sum(r['success'] for r in rows),'funded;',sum(r.get('blocks',0) for r in rows),'blocks')
if __name__=='__main__':main()
