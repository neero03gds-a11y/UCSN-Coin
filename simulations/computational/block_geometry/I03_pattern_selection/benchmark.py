"""Matched I01 re-simulation: I02 bucketed and I03 stencil on same local views."""
import argparse,csv,hashlib,itertools,json,os,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from ledger_stage import Ledger
from integrated_sim import run
from fast_selection import BucketIndex,select as baseline,owner
from pattern_selection import PatternIndex,select as pattern,neighbor_pattern,spatial_pattern
from relaxed_links import nearby,radius2
from temporal_links import fcc_distance
from network_sim import neighbors
from selection_links import neighbor_set
ORIGINAL=Ledger.select

def containers(idx):
    """Shallow container bytes incl nested containers, not referenced blocks/coords/ints."""
    total=sys.getsizeof(idx)+sys.getsizeof(vars(idx))
    for value in vars(idx).values():
        if isinstance(value,(dict,list,set,tuple)):
            total+=sys.getsizeof(value)
            if isinstance(value,dict):total+=sum(sys.getsizeof(v) for v in value.values() if isinstance(v,(dict,list,set)))
    return total

def one(job,out,base,i02):
    seed,model,profile=job;p=out/f'{seed}_{model}_{profile}.json'
    if p.exists():return json.loads(p.read_text())
    for fn in (owner,nearby,radius2,fcc_distance,neighbors,neighbor_set,neighbor_pattern,spatial_pattern):fn.cache_clear()
    indices={};patterns={};times=[0,0];calls=0;digest=hashlib.sha256()
    def shadow(self,n,t):
        nonlocal calls
        if self.mode!='r2':return ORIGINAL(self,n,t)
        if n not in indices:indices[n]=BucketIndex();patterns[n]=PatternIndex()
        rng=self.rng[n].getstate();results=[None,None];states=[None,None]
        for j in (calls%2,1-calls%2):
            self.rng[n].setstate(rng);start=time.process_time_ns()
            results[j]=baseline(self,n,t,indices[n]) if j==0 else pattern(self,n,t,patterns[n])
            times[j]+=time.process_time_ns()-start;states[j]=self.rng[n].getstate()
        assert results[0]==results[1],(job,n,t,results)
        assert states[0]==states[1]
        calls+=1;digest.update(repr((n,t,results[0])).encode());self.rng[n].setstate(states[1])
        return results[1]
    Ledger.select=shadow
    try:r=run(seed,model,'multi',profile,'r2')
    finally:Ledger.select=ORIGINAL
    old=json.loads((base/f'{seed}_{model}_multi_{profile}_r2.json').read_text());prev=json.loads((i02/f'{seed}_{model}_{profile}.json').read_text())
    keys=set(old)-{'runtime_s','selection_cpu_ms_block'};assert set(r)-{'runtime_s','selection_cpu_ms_block'}==keys
    assert all(r[k]==old[k] for k in keys),{k:(r[k],old[k]) for k in keys if r[k]!=old[k]}
    assert calls==r['blocks']==prev['blocks'] and digest.hexdigest()==prev['selection_digest']
    row=dict(seed=seed,model=model,profile=profile,blocks=calls,exact_selection_matches=calls,matching_archive_fields=len(keys),selection_digest=digest.hexdigest(),i02_ms_block=times[0]/calls/1e6,i03_ms_block=times[1]/calls/1e6,archived_i02_ms_block=prev['bucketed_ms_block'],archived_dag2_ms_block=prev['archived_dag2_ms_block'],i02_index_container_bytes=sum(map(containers,indices.values())),i03_index_container_bytes=sum(map(containers,patterns.values())),i03_time_index_entries=sum(sum(map(len,x.timebins.values())) for x in patterns.values()),success_tps=r['success_tps'],exact_directed_reach=r['exact_directed_reach'],mean_undirected_hops=r['mean_undirected_hops'],state_hash=r['state_hash'])
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(row));os.replace(tmp,p)
    return row

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--i02',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('cases'));p.add_argument('--seeds',nargs='+',type=int,default=[401,402,403]);p.add_argument('--models',nargs='+',default=['fcc','regional_free','free']);p.add_argument('--profiles',nargs='+',default=['local75','hotspot','corridor']);p.add_argument('--workers',type=int,default=4);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,j,a.out,a.base,a.i02) for j in itertools.product(a.seeds,a.models,a.profiles)]
        rows=[]
        for f in as_completed(fs):
            r=f.result();rows.append(r);print(r['seed'],r['model'],r['profile'],r['blocks'],round(r['i02_ms_block'],4),round(r['i03_ms_block'],4),flush=True)
    with (a.out/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(sorted(rows,key=lambda r:(r['seed'],r['model'],r['profile'])))
