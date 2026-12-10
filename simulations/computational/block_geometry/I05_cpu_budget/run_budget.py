"""I05: calibrate CPU cost, then debit it from matched I01 node budgets.
Results are exploratory oracle-settlement/recording measurements, not finality.
"""
import argparse,hashlib,itertools,json,math,os,statistics,sys,time,zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'engine'))
from integrated_sim import run, CPU_SCALE, BASE_CPU
from t01_multipath import TICK_MS
from ledger_stage import Ledger
from exact_rank import LightBitmapIndex,select_light
from fast_selection import BucketIndex,select as select_i02
ORIGINAL=Ledger.select;METRICS=Ledger.metrics
MODELS=('fcc','regional_free','free');PROFILES=('local75','hotspot','corridor')

def key(seed,model,profile,ledger):return f'{seed}_{model}_{profile}_{ledger}'
def save(p,r):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(r,allow_nan=False));os.replace(tmp,p)
def engine_run(seed,model,profile,ledger,charge=0,audit=False):
    live=[];indices={};audit_indices={};d=hashlib.sha256();count=0
    def select(self,n,t):
        nonlocal count
        if not live:live.append(self)
        if self.mode=='r2':
            if n not in indices:indices[n]=LightBitmapIndex()
            if audit:before=self.rng[n].getstate()
            start=time.process_time_ns();r=select_light(self,n,t,indices[n]);elapsed=time.process_time_ns()-start
            # Audit the rule on the identical local view, separately from charged work.
            if audit:
                after=self.rng[n].getstate();self.rng[n].setstate(before)
                if n not in audit_indices:audit_indices[n]=BucketIndex()
                r0=select_i02(self,n,t,audit_indices[n]);assert r0==r and self.rng[n].getstate()==after
                count+=1
            self._pure_cpu=getattr(self,'_pure_cpu',0)+elapsed
        else:
            start=time.process_time_ns();r=ORIGINAL(self,n,t);self._pure_cpu=getattr(self,'_pure_cpu',0)+time.process_time_ns()-start
        d.update(repr((n,t,r)).encode());return r
    def metrics(self,*args):
        m=METRICS(self,*args);m['selection_cpu_ms_block']=self._pure_cpu/1e6/m['blocks'];m['selection_digest']=d.hexdigest();m['block_digest']=hashlib.sha256(b''.join(b.h for b in self.blocks[self.initial:])).hexdigest();m['exact_audit_count']=count;return m
    Ledger.select=select;Ledger.metrics=metrics
    try:return run(seed,model,'multi',profile,ledger,charge)
    finally:Ledger.select=ORIGINAL;Ledger.metrics=METRICS

def one(job,d,reference):
    seed,model,profile,ledger,factor=job;k=key(seed,model,profile,ledger);p=d/f'{k}_x{factor:g}.json'
    if p.exists():return json.loads(p.read_text())
    if factor==0:
        r=engine_run(seed,model,profile,ledger)
        old=json.loads((reference/f'{seed}_{model}_multi_{profile}_{ledger}.json').read_text())
        fields=set(old)-{'runtime_s','selection_cpu_ms_block'}
        mismatch=[k for k in sorted(fields) if r[k]!=old[k] and not(isinstance(r[k],float) and isinstance(old[k],(float,int)) and math.isclose(r[k],old[k],rel_tol=1e-12,abs_tol=1e-12))]
        assert not mismatch,(job,mismatch)
        r['archive_fields']=len(fields);r['calibration_ms']=r['selection_cpu_ms_block']
    else:
        base=json.loads((d/f'{k}_x0.json').read_text());ms=base['calibration_ms'];charge=max(1,round(ms*BASE_CPU*CPU_SCALE/TICK_MS*factor))
        r=engine_run(seed,model,profile,ledger,charge,audit=(ledger=='r2'))
        r['archive_fields']=0;r['calibration_ms']=ms
        assert r['state_hash']==base['state_hash'] and r['success']==base['success'] and r['final_held_units']==0
        assert r['exact_audit_count']==(r['blocks'] if ledger=='r2' else 0)
    r['factor']=factor;r['model_cpu_ms_per_unit']=TICK_MS/BASE_CPU;r['charged_cpu_ms']=r['selection_charge_msu']/CPU_SCALE*TICK_MS/BASE_CPU
    save(p,r);return r

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--seeds',type=int,nargs='+',default=[401,402,403]);ap.add_argument('--models',nargs='+',default=list(MODELS));ap.add_argument('--profiles',nargs='+',default=list(PROFILES));ap.add_argument('--ledgers',nargs='+',default=['r2','dag2']);ap.add_argument('--factors',type=float,nargs='+',default=[0,1]);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--dir',type=Path,default=ROOT/'cases');ap.add_argument('--reference',type=Path,default=ROOT/'reference');a=ap.parse_args()
    for f in a.factors:
        jobs=list(itertools.product(a.seeds,a.models,a.profiles,a.ledgers,[f]))
        with ProcessPoolExecutor(max_workers=a.workers) as pool:
            futures=[pool.submit(one,j,a.dir,a.reference) for j in jobs]
            for future in as_completed(futures):
                r=future.result();print(*(r[k] for k in ('seed','model','profile','ledger','factor','success_tps','selection_cpu_ms_block','selection_charge_msu','ledger_cpu_deferred','exact_directed_reach','archive_fields')),flush=True)
if __name__=='__main__':main()
