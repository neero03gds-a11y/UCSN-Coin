#!/usr/bin/env python3
"""Summarize paired v0.11 and v0.12 measurements; retain all raw rows."""
import csv,statistics as st
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
read=lambda f:list(csv.DictReader((root/f).open()))
write=lambda f,rows: _write(root/f,rows)
def _write(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
keys=('tx_per_s','completion','inclusion_p95','within3','block_bytes','bytes_per_unique','made','accepted','collision','dependency_rejected','offered','unique_tx','mean_block_fill','retries','all_produced_unique','rejected_only_unique','never_produced_unique','all_produced_tx_per_s','mean_parents','mean_frontier','receipt_p95_s','network_drain_s','pull_timeouts','redundant_full_receipts','announce_bytes','request_bytes','converged_peers','missing_block_copies')
rows=read('shift_pull.csv')+read('stress_pull.csv')+read('push_diagnostics.csv')
# The archived base arm is unchanged; added offline diagnostics were not run on this arm.
rows += [dict(r,propagation='push') for r in read('v011_reference.csv') if r['arm']=='base']
groups=defaultdict(list)
for r in rows:groups[tuple(r[k] for k in ('propagation','profile','model','arm'))].append(r)
summary=[]
for group,rs in sorted(groups.items()):
    x=dict(zip(('propagation','profile','model','arm'),group),runs=len(rs))
    for key in keys:
        v=[float(r[key]) for r in rs if key in r and r[key]!='']
        x[key]=st.mean(v) if v else '';x[key+'_sd']=st.stdev(v) if len(v)>1 else ''
    summary.append(x)
write('summary.csv',summary)
ident=lambda r:tuple(r[k] for k in ('model','profile','seed','arm'))
old={ident(r):r for r in read('v011_reference.csv')};new={ident(r):r for r in read('shift_pull.csv')+read('stress_pull.csv')}
v=[]
for f,ref in [('push_diagnostics.csv',old),('repeated_pull.csv',new)]:
    for a in sorted(read(f),key=ident):
        b=ref[ident(a)];check=sorted((a.keys()&b.keys())-{'cpu_s'});diff=[k for k in check if a[k]!=b[k]]
        v.append(dict(source=f,model=a['model'],profile=a['profile'],seed=a['seed'],arm=a['arm'],fields=len(check),identical=not diff,differences=';'.join(diff)))
assert all(a['identical'] for a in v)
write('verification.csv',v)
assert all(int(r['converged_peers'])==16 and int(r['missing_block_copies'])==0 for r in rows)
assert all(int(r['unique_tx'])+int(r['rejected_only_unique'])+int(r['never_produced_unique'])==int(r['offered']) for r in rows if 'rejected_only_unique' in r)
print(f'{len(summary)} groups; {len(v)} exact verification rows; all runs converged after drain.')
