#!/usr/bin/env python3
import csv,statistics as st,math
from pathlib import Path
root=Path(__file__).parent
r=list(csv.DictReader((root/'cross_results.csv').open()))
old=list(csv.DictReader((root/'reference_v013.csv').open()))
cols=['tx_per_s','completion','inclusion_p95','bytes_per_unique','made','accepted','extra_blocks_same_site','mean_frontier','nonrepresentative_parent_blocks','nonrepresentative_parent_refs','mean_candidate_pairs','max_new_depth','converged_peers','missing_block_copies']
def write(name,rows):
    with (root/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)));w.writeheader();w.writerows(rows)
checks=[]
for x in csv.DictReader((root/'control_results.csv').open()):
    y=next(y for y in old if all(x[k]==y[k] for k in ('model','profile','seed')))
    keys=[k for k in y if k!='cpu_s']
    def equal(k):
        if x[k]==y[k]:return True
        try:return math.isclose(float(x[k]),float(y[k]),rel_tol=0,abs_tol=1e-12)
        except ValueError:return False
    diff=[k for k in keys if not equal(k)];assert not diff,diff
    checks.append(dict(model=x['model'],profile=x['profile'],seed=x['seed'],matching_fields=len(keys),result='PASS'))
rows=[]
for p in ('shift','stress'):
    for m in ('3D_multi2','3D_cross2','dag6'):
        group=[x for x in old+r if x['model']==m and x['profile']==p];assert len(group)==6
        row={'model':m,'profile':p,'runs':len(group)}
        for k in cols:
            if k in group[0]:row[k]=st.mean(float(x[k]) for x in group)
        rows.append(row)
assert all(x['made']==x['accepted'] and x['missing_block_copies']=='0' and x['converged_peers']=='16' for x in r)
write('summary.csv',rows);write('verification.csv',checks)
