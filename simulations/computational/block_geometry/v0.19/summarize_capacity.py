#!/usr/bin/env python3
"""Summarize paired v0.19 load sweeps; verify full row coverage and optional archives."""
import argparse,csv,itertools,math,statistics as st
from pathlib import Path
MODELS=('3D_relax2','dag2'); FACTORS=(.25,.5,.75,1.,1.5,2.); SEEDS=(101,102,103)
METRICS=('offered_tps','chronological_tx_per_s','chronological_at_horizon','tx_per_s','completion','chronological_p95','unfinished_at_horizon','unfinished_at_end','bytes_per_unique','mean_parents','mean_undirected_hops','exact_directed_reach','selection_ms_per_block','selection_cpu_s','cpu_s','network_drain_s','receipt_p95_s','local_queue_at_end','within3','mean_block_fill','made','accepted','skipped','retries')
def read(p):
    with open(p,encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def key(x):return x['model'],float(x['load_factor']),int(x['seed'])
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('capacity_results.csv'));p.add_argument('--archive',type=Path,default=Path('reference_v018.csv'));p.add_argument('--log',type=Path,default=Path('sweep.log'));a=p.parse_args()
    r=read(a.input); rows={key(x):x for x in r}; target=set(itertools.product(MODELS,FACTORS,SEEDS))
    assert len(rows)==len(r)==36 and set(rows)==target
    for x in r:
        assert int(x['accepted'])==int(x['made']) and int(x['converged_peers'])==int(x['peers'])==16 and int(x['missing_block_copies'])==0
        assert int(x['unique_tx'])+int(x['unfinished_at_end'])==int(x['offered'])
        assert int(x['offered'])==24*sum(int(x['load'+str(i)]) for i in range(3))
    summary=[]; deltas=[]
    for f in FACTORS:
        for m in MODELS:
            g=[rows[m,f,s] for s in SEEDS]; d={'model':m,'load_factor':f,'runs':len(g),'load0':g[0]['load0'],'load1':g[0]['load1'],'load2':g[0]['load2']}
            for k in METRICS:
                v=[float(x[k]) for x in g];d[k]=st.mean(v);d[k+'_sd']=st.stdev(v)
            summary.append(d)
        d={'load_factor':f,'runs':len(SEEDS)}
        for k in METRICS:
            v=[float(rows['3D_relax2',f,s][k])-float(rows['dag2',f,s][k]) for s in SEEDS];d[k+'_delta_mean']=st.mean(v);d[k+'_delta_min']=min(v);d[k+'_delta_max']=max(v)
        deltas.append(d)
    write('summary.csv',summary);write('paired_deltas.csv',deltas)
    check=[]
    if a.log.exists():
        lines=[l.split() for l in a.log.read_text().splitlines() if l.strip()]
        assert len(lines)==36
        for m,s,f,tx,c,lat,cpu in lines:
            x=rows[m,float(f),int(s)]
            v=(float(x['chronological_tx_per_s']),100*float(x['completion']),float(x['chronological_p95']))
            ok=all(abs(round(u,2)-float(z))<1e-8 for u,z in zip(v,(tx,c,lat)))
            assert ok,(m,s,f,v,(tx,c,lat))
            check.append(dict(test='original_log_rounded',model=m,seed=s,load_factor=f,fields=3,match=1))
    if a.archive.exists():
        refs=read(a.archive);assert len(refs)==6
        for y in refs:
            x=rows[y['model'],1.,int(y['seed'])];ks=[k for k in x.keys()&y.keys() if k not in ('cpu_s','selection_cpu_s','selection_ms_per_block') and y[k]!='']
            assert all(x[k]==y[k] for k in ks),[(k,x[k],y[k]) for k in ks if x[k]!=y[k]]
            check.append(dict(test='v0.18_archive_exact',model=y['model'],seed=y['seed'],load_factor=1.,fields=len(ks),match=1))
    if check:write('verification.csv',check)
    print(len(r),'main rows; offered=',sum(int(x['offered']) for x in r),'accepted blocks=',sum(int(x['accepted']) for x in r),'unique=',sum(int(x['unique_tx']) for x in r),'checks=',len(check))
    for x in summary:print(x['load_factor'],x['model'],*[f'{x[k]:.4f}' for k in ('chronological_tx_per_s','completion','chronological_p95','bytes_per_unique','selection_ms_per_block','mean_undirected_hops','exact_directed_reach','network_drain_s')])
if __name__=='__main__':main()
