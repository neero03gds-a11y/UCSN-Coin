"""I04 exact candidate comparison. Re-simulate I01, replay actual local selection views.
No alternate geometry or financial/consensus rules. Timings include local index creation and sync.
"""
import argparse,csv,gc,hashlib,itertools,json,os,random,statistics,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import SimpleNamespace
from ledger_stage import Ledger
from integrated_sim import run
from fast_selection import BucketIndex,select as baseline,owner
from candidates import CandidateIndex,select as candidate
from exact_rank import RankIndex,select as ranked,BitmapIndex,select_bitmap,LightBitmapIndex,select_light
from relaxed_links import nearby,radius2
from temporal_links import fcc_distance
from network_sim import neighbors
from selection_links import neighbor_set
from t01_multipath import N

MODES=('i02','p0','p1','p4','p14','p7','p8','p9')
ORIGINAL=Ledger.select

def clear():
    for fn in (owner,nearby,radius2,fcc_distance,neighbors,neighbor_set):fn.cache_clear()

def containers(idx):
    total=sys.getsizeof(idx)+sys.getsizeof(vars(idx))
    for v in vars(idx).values():
        if isinstance(v,(dict,list,set,tuple)):
            total+=sys.getsizeof(v)
            if isinstance(v,dict):total+=sum(sys.getsizeof(x) for x in v.values() if isinstance(x,(dict,list,set,tuple)))
            elif isinstance(v,list):total+=sum(sys.getsizeof(x) for x in v if isinstance(x,tuple))
    total+=sys.getsizeof(getattr(idx,'known_mask',0))
    return total

def one(job,out,base,i02):
    seed,model,profile=job;p=out/f'{seed}_{model}_{profile}.json'
    if p.exists():return json.loads(p.read_text())
    clear();trace=[];indices={};digest=hashlib.sha256();live=[]
    def capture(self,n,t):
        if not live:live.append(self)
        if n not in indices:indices[n]=BucketIndex()
        chosen=baseline(self,n,t,indices[n]);trace.append((n,t,self.accepted[n].copy(),chosen))
        digest.update(repr((n,t,chosen)).encode());return chosen
    Ledger.select=capture
    try:result=run(seed,model,'multi',profile,'r2')
    finally:Ledger.select=ORIGINAL
    old=json.loads((base/f'{seed}_{model}_multi_{profile}_r2.json').read_text())
    prev=json.loads((i02/f'{seed}_{model}_{profile}.json').read_text())
    keys=set(old)-{'runtime_s','selection_cpu_ms_block'}
    assert set(result)-{'runtime_s','selection_cpu_ms_block'}==keys
    assert all(result[k]==old[k] for k in keys),[k for k in keys if result[k]!=old[k]]
    assert len(trace)==result['blocks']==prev['blocks'] and digest.hexdigest()==prev['selection_digest']
    ledger=live[0];rows=[]
    # Replays are separate, cold caches; rotate order across cases. No timing of trace capture.
    offset=(seed+len(profile)+len(model))%len(MODES);order=MODES[offset:]+MODES[:offset]
    timings={m:[] for m in MODES};last={};gc_initial=gc.isenabled()
    for repetition in range(3):
        rotation=order[repetition:]+order[:repetition]
        if repetition==1:rotation=rotation[::-1]
        for mode in rotation:
            clear();gc.collect();idx={};view=SimpleNamespace(blocks=ledger.blocks,masks=ledger.masks,initial=ledger.initial,accepted=[None]*N,rng=[random.Random(seed*100003+n*7919) for n in range(N)])
            elapsed=0;d=hashlib.sha256();gc.disable()
            try:
                for n,t,known,expected in trace:
                    view.accepted[n]=known
                    start=time.process_time_ns()
                    if mode=='i02':
                        if n not in idx:idx[n]=BucketIndex()
                        r=baseline(view,n,t,idx[n])
                    elif mode=='p7':
                        if n not in idx:idx[n]=RankIndex()
                        r=ranked(view,n,t,idx[n])
                    elif mode=='p8':
                        if n not in idx:idx[n]=BitmapIndex()
                        r=select_bitmap(view,n,t,idx[n])
                    elif mode=='p9':
                        if n not in idx:idx[n]=LightBitmapIndex()
                        r=select_light(view,n,t,idx[n])
                    else:
                        if n not in idx:idx[n]=CandidateIndex(mode)
                        r=candidate(view,n,t,idx[n],mode)
                    elapsed+=time.process_time_ns()-start
                    assert r==expected,(job,mode,n,t)
                    d.update(repr((n,t,r)).encode())
            finally:
                if gc_initial:gc.enable()
            assert d.digest()==digest.digest()
            assert all(a.getstate()==b.getstate() for a,b in zip(view.rng,ledger.rng))
            timings[mode].append(elapsed/len(trace)/1e6)
            last[mode]=dict(index_container_bytes=sum(map(containers,idx.values())),temporal_scanned=sum(getattr(x,'temporal_scanned',0) for x in idx.values()),temporal_evaluated=sum(getattr(x,'temporal_evaluated',0) for x in idx.values()),temporal_bound_skipped=sum(getattr(x,'temporal_bound_skipped',0) for x in idx.values()),spatial_evaluated=sum(getattr(x,'spatial_evaluated',0) for x in idx.values()))
            del idx,view
    for mode in MODES:
        ts=timings[mode]
        rows.append(dict(seed=seed,model=model,profile=profile,variant=mode,blocks=len(trace),cpu_ms_block=statistics.median(ts),cpu_ms_block_r1=ts[0],cpu_ms_block_r2=ts[1],cpu_ms_block_r3=ts[2],exact_matches=len(trace),repetitions=3,archive_fields=len(keys),selection_digest=digest.hexdigest(),state_hash=result['state_hash'],success_tps=result['success_tps'],exact_directed_reach=result['exact_directed_reach'],mean_undirected_hops=result['mean_undirected_hops'],mean_parents=result['mean_parents'],archived_dag2_ms_block=prev['archived_dag2_ms_block'],**last[mode]))
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(rows,allow_nan=False));os.replace(tmp,p)
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=Path('reference_i01'));p.add_argument('--i02',type=Path,default=Path('reference_i02'));p.add_argument('--out',type=Path,default=Path('cases'));p.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);p.add_argument('--models',nargs='+',default=['fcc','regional_free','free']);p.add_argument('--profiles',nargs='+',default=['local75','hotspot','corridor']);p.add_argument('--workers',type=int,default=4);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(one,j,a.out,a.base,a.i02) for j in itertools.product(a.seeds,a.models,a.profiles)]
        for f in as_completed(fs):
            rows=f.result();print(rows[0]['seed'],rows[0]['model'],rows[0]['profile'],rows[0]['blocks'],[(r['variant'],round(r['cpu_ms_block'],4)) for r in rows],flush=True)
    rows=[r for p in sorted(a.out.glob('*.json')) for r in json.loads(p.read_text())]
    with (a.out/'results.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
