"""Shadow exact reference/B/C selection on identical I01 runs; persist each case."""
import argparse, csv, itertools, json, os, time, hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import defaultdict
from ledger_stage import Ledger
from integrated_sim import run
from fast_selection import Index,BucketIndex,select,owner
from relaxed_links import nearby,radius2
from temporal_links import fcc_distance
from selection_links import neighbor_set
from network_sim import neighbors

ORIGINAL=Ledger.select

def one(job,out,base):
    seed,model,profile=job
    result_path=out/f'{seed}_{model}_{profile}.json'
    if result_path.exists():return json.loads(result_path.read_text())
    owner.cache_clear();nearby.cache_clear();radius2.cache_clear();fcc_distance.cache_clear();neighbor_set.cache_clear();neighbors.cache_clear()
    timings=defaultdict(int); calls=0;peak_entries=0;peak_coords=0;peak_front=0;peak_counts=0;peak_bucket_known=0;peak_bucket_sites=0; digest=hashlib.sha256()
    def shadow(self,n,t):
        nonlocal calls,peak_entries,peak_coords,peak_front,peak_counts,peak_bucket_known,peak_bucket_sites
        if self.mode!='r2':return ORIGINAL(self,n,t)
        if not hasattr(self,'_cpu_indices'):self._cpu_indices={};self._cpu_buckets={}
        if n not in self._cpu_indices:self._cpu_indices[n]=Index()
        if n not in self._cpu_buckets:self._cpu_buckets[n]=BucketIndex()
        index=self._cpu_indices[n];bucket=self._cpu_buckets[n];state=self.rng[n].getstate();results={};after={}
        # Alternate order to reduce shared cache/measurement order bias.
        modes=('original','stateless','incremental','bucketed');order=modes[calls%4:]+modes[:calls%4]
        for mode in order:
            self.rng[n].setstate(state);start=time.process_time_ns()
            r=ORIGINAL(self,n,t) if mode=='original' else select(self,n,t,None if mode=='stateless' else bucket if mode=='bucketed' else index)
            timings[mode]+=time.process_time_ns()-start;results[mode]=r;after[mode]=self.rng[n].getstate()
        assert results['original']==results['stateless']==results['incremental']==results['bucketed'],(job,n,t,results)
        assert after['original']==after['stateless']==after['incremental']==after['bucketed']
        self.rng[n].setstate(after['original']);calls+=1
        digest.update(repr((n,t,results['original'])).encode())
        peak_entries=max(peak_entries,sum(len(x.known) for x in self._cpu_indices.values()))
        peak_coords=max(peak_coords,sum(len(x.coords) for x in self._cpu_indices.values()))
        peak_front=max(peak_front,sum(len(x.front) for x in self._cpu_indices.values()))
        peak_counts=max(peak_counts,sum(len(x.count) for x in self._cpu_indices.values()))
        peak_bucket_known=max(peak_bucket_known,sum(len(x.known) for x in self._cpu_buckets.values()))
        peak_bucket_sites=max(peak_bucket_sites,sum(len(x.single)+2*len(x.front) for x in self._cpu_buckets.values()))
        return results['bucketed']
    Ledger.select=shadow
    try:r=run(seed,model,'multi',profile,'r2')
    finally:Ledger.select=ORIGINAL
    old=json.loads((base/f'{seed}_{model}_multi_{profile}_r2.json').read_text()); dag=json.loads((base/f'{seed}_{model}_multi_{profile}_dag2.json').read_text())
    exclude={'runtime_s','selection_cpu_ms_block'};keys=set(old)-exclude;assert set(r)-exclude==keys
    bad={k:(r[k],old[k]) for k in keys if r[k]!=old[k]};assert not bad,bad
    assert calls==r['blocks']
    row=dict(seed=seed,model=model,profile=profile,blocks=calls,exact_selection_matches=calls,matching_archive_fields=len(keys),selection_digest=digest.hexdigest(),original_ms_block=timings['original']/calls/1e6,stateless_ms_block=timings['stateless']/calls/1e6,incremental_ms_block=timings['incremental']/calls/1e6,bucketed_ms_block=timings['bucketed']/calls/1e6,peak_bucket_known=peak_bucket_known,peak_bucket_sites_including_owner_index=peak_bucket_sites,archived_r2_ms_block=old['selection_cpu_ms_block'],archived_dag2_ms_block=dag['selection_cpu_ms_block'],peak_index_block_entries=peak_entries,peak_index_coordinates=peak_coords,peak_index_frontier_sites=peak_front,peak_index_neighbor_counts=peak_counts,owner_cache_entries=owner.cache_info().currsize,success_tps=r['success_tps'],exact_directed_reach=r['exact_directed_reach'],mean_undirected_hops=r['mean_undirected_hops'],state_hash=r['state_hash'])
    tmp=result_path.with_suffix('.tmp');tmp.write_text(json.dumps(row));os.replace(tmp,result_path)
    return row

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('cases'));p.add_argument('--seeds',nargs='+',type=int,default=[401,402,403]);p.add_argument('--models',nargs='+',default=['fcc']);p.add_argument('--profiles',nargs='+',default=['local75','hotspot','corridor']);p.add_argument('--workers',type=int,default=4);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,j,a.out,a.base) for j in itertools.product(a.seeds,a.models,a.profiles)]
        rows=[]
        for f in as_completed(fs):
            r=f.result();rows.append(r);print(r['seed'],r['model'],r['profile'],r['blocks'],*[round(r[k],4) for k in ('original_ms_block','stateless_ms_block','incremental_ms_block','bucketed_ms_block')],flush=True)
    with (a.out/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(sorted(rows,key=lambda r:(r['seed'],r['model'],r['profile'])))
