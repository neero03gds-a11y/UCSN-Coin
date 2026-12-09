#!/usr/bin/env python3
"""Summarize T01 and compare deterministic fields against pilot/repeat rows."""
import argparse, csv, itertools, statistics
from pathlib import Path

def read(path):
    with open(path) as f:return list(csv.DictReader(f))
def write(path,rows):
    with open(path,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=Path('results.csv'));ap.add_argument('--summary',type=Path,default=Path('summary.csv'));ap.add_argument('--verification',type=Path,default=Path('verification.csv'));ap.add_argument('--checks',nargs='*',type=Path,default=[Path('pilot.csv'),Path('repeat.csv')]);a=ap.parse_args()
    rows=read(a.input);key=lambda r:(r['seed'],r['model'],r['policy'],r['profile']);main={key(r):r for r in rows}
    assert len(rows)==len(main)==54
    assert all(int(r['completed'])==int(r['offered']) for r in rows)
    checks=[]
    for f in a.checks:
        for r in read(f):
            old=main[key(r)];cols=[k for k in r if k!='runtime_s'];diffs=[k for k in cols if old[k]!=r[k]]
            checks.append(dict(seed=r['seed'],model=r['model'],policy=r['policy'],profile=r['profile'],compared=len(cols),mismatches=len(diffs),pass_check=int(not diffs)));assert not diffs,diffs
    summary=[]
    for m,p,pol in itertools.product(('fcc','regional_free','free'),('local75','remote75'),('single','ecmp','adaptive')):
        group=[r for r in rows if (r['model'],r['profile'],r['policy'])==(m,p,pol)];assert len(group)==3
        r=dict(model=m,profile=p,policy=pol,seeds=len(group))
        for k in ('goodput_mbps','completion_by_cutoff','completion','p95_ms','drain_ms','peak_queue','mean_chosen_hops','detour_fraction','mean_shortest','hop_bytes'):
            v=[float(x[k]) for x in group];r[k+'_mean']=statistics.mean(v);r[k+'_sd']=statistics.stdev(v)
        summary.append(r)
    write(a.summary,summary)
    if checks:write(a.verification,checks)
if __name__=='__main__':main()
