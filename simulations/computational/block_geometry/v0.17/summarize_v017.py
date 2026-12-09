#!/usr/bin/env python3
import csv,statistics,itertools
from pathlib import Path
D=Path(__file__).parent
MODELS=('3D_time_coverage','3D_center_t1','3D_center_t2','dag2','dag6')
METRICS=('tx_per_s','chronological_tx_per_s','completion','mean_undirected_hops','directed_reach','exact_directed_reach','mean_prior_ancestor_fraction','mean_parents','bytes_per_unique','chronological_p95','accepted','made','center_blocks','center_sibling_links','ordinary_to_center_refs','ordinary_with_center_ancestor','mean_center_gain','center_blocks_referenced','center_fallback','center_fraction')
def read(name):
    with (D/name).open() as f:return list(csv.DictReader(f))
def write(name,rows,keys=None):
    with (D/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys or list(rows[0]));w.writeheader();w.writerows(rows)
def key(r):return r['model'],r['profile'],r['seed']
def main():
    fresh=read('results_new.csv');archive=read('archive_controls.csv');checks=read('checked_repeat.csv')
    assert len(fresh)==12 and len(archive)==18 and len(checks)==4
    merged=[dict(r,provenance='v0.17_new') for r in fresh]+[dict(r,provenance='v0.16_archive') for r in archive]
    lookup={key(r):r for r in merged};assert len(lookup)==30
    assert set(lookup)==set(itertools.product(MODELS,('shift','stress'),('101','102','103')))
    merged=sorted(merged,key=lambda r:(r['profile'],MODELS.index(r['model']),int(r['seed'])))
    fields=list(dict.fromkeys(k for r in merged for k in r));write('main_results.csv',merged,fields)
    verification=[]
    for r in checks:
        other=lookup[key(r)];ks=[k for k in r if k in other and other[k]!='' and k not in ('cpu_s','provenance')]
        bad=[k for k in ks if r[k]!=other[k]]
        verification.append(dict(model=r['model'],profile=r['profile'],seed=r['seed'],fields=len(ks),mismatches=len(bad),status='PASS' if not bad else 'FAIL'))
        assert not bad,bad
    write('verification.csv',verification)
    out=[];deltas=[]
    for profile,m in itertools.product(('shift','stress'),MODELS):
        g=[r for r in merged if (r['profile'],r['model'])==(profile,m)]
        assert all(r['accepted']==r['made'] and int(r['converged_peers'])==16 and int(r['missing_block_copies'])==0 for r in g)
        row=dict(profile=profile,model=m,runs=len(g))
        for k in METRICS:
            vals=[float(r[k]) for r in g if r.get(k) not in ('',None)]
            row[k]=statistics.mean(vals) if vals else '';row[k+'_sd']=statistics.stdev(vals) if len(vals)>1 else ''
        out.append(row)
        if m!='3D_time_coverage':
            for k in METRICS[:12]:
                ds=[float(r[k])-float(lookup['3D_time_coverage',profile,r['seed']][k]) for r in g if r.get(k) not in ('',None) and lookup['3D_time_coverage',profile,r['seed']].get(k) not in ('',None)]
                if ds:deltas.append(dict(profile=profile,model=m,metric=k,mean_delta=statistics.mean(ds),min_delta=min(ds),max_delta=max(ds)))
    write('summary.csv',out);write('paired_deltas.csv',deltas)
if __name__=='__main__':main()
