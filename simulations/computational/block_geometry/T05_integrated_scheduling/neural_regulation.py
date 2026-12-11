"""Stage 5: resource-aware learning and eligible coordination ranking.

No learning changes authority, vote weight, consensus or wallet state.
Snapshot/fallback applies to a local routing model only.
"""
import json,hashlib,math,time
from collections import Counter
from cost_modes import CostModes
from neural_parents import TinyMLP,clip
from cost_time_objective import Objective
from three_modes import USER

class RegulatedModes(CostModes):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.ema=[.5]*len(self.models)
        self.disabled=set();self.reg_stats=Counter()
    def sample_interval(self,n):
        pressure=clip(self.qout[n]/32)
        if pressure>=.75:return 64
        if pressure>=.5:return 32
        if self.ema[n]>.25:return 8
        if self.ema[n]<.08:return 32
        return 16
    def record_enqueue(self,e,pkt,c,t):
        j,phase,p,h=pkt
        if c!=USER or h!=0:return
        n=e[0];self.sample_count[n]+=1
        interval=self.sample_interval(n)
        self.reg_stats["interval_"+str(interval)]+=1
        x=self.features(e,c) if n not in self.disabled and self.sample_count[n]%interval==0 else None
        self.samples[pkt].append((t,x))
    def pick(self,s,*args,**kw):
        previous=self.learn
        if s in self.disabled:
            self.learn=False;self.reg_stats["fallback_routes"]+=1
        try:return super().pick(s,*args,**kw)
        finally:self.learn=previous
    def train(self,n,x,y):
        start=time.process_time_ns()
        try:
            p=self.models[n].train(x,y)
            self.ema[n]=.9*self.ema[n]+.1*abs(p-y)
            # If a pending observation arrived after invalidation, update
            # the quarantined model but do not use it until valid restore.
        finally:self.actual_train_ns+=time.process_time_ns()-start
        self.learn_stats["updates"]+=1
    def snapshot(self,n):
        m=self.models[n]
        body=json.dumps(dict(v=1,n=n,w=m.w,output=m.v,ema=self.ema[n],
                 updates=m.updates,error=m.error),sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        return hashlib.sha256(body).digest()+body
    def invalidate(self,n):
        self.disabled.add(n)
    def restore(self,n,blob):
        try:
            assert isinstance(blob,bytes) and hashlib.sha256(blob[32:]).digest()==blob[:32]
            d=json.loads(blob[32:]);assert d["v"]==1 and d["n"]==n
            assert len(d["w"])==6 and all(len(w)==5 for w in d["w"]) and len(d["output"])==7
            vals=[v for w in d["w"] for v in w]+d["output"]
            assert all(math.isfinite(v) and abs(v)<=4 for v in vals)
            assert 0<=d["ema"]<=1 and isinstance(d["updates"],int) and d["updates"]>=0
            assert math.isfinite(d["error"]) and d["error"]>=0
            m=self.models[n];m.w=d["w"];m.v=d["output"];m.updates=d["updates"];m.error=d["error"]
            self.ema[n]=d["ema"];self.disabled.discard(n);return True
        except (AssertionError,ValueError,TypeError,KeyError,OverflowError):
            self.invalidate(n);return False
    def regulation_report(self):
        return dict(**{k:self.reg_stats[k] for k in ("interval_8","interval_16","interval_32","interval_64","fallback_routes")})

class CoordinationRank:
    """Local observations inform ranking among already eligible candidates.
    This is not a leader election. Votes/epochs remain external.
    """
    def __init__(self,seed,time_weight=.5):
        self.model=TinyMLP(seed);self.obj=Objective(1,1,time_weight)
        self.observed={}
    def features(self,n,queue,rtt,cost):
        delay,count=self.observed.get(n,(.5,0))
        return clip(queue/20),clip(rtt/20),clip(cost/20),delay
    def observe(self,n,queue,rtt,cost,actual_ticks):
        x=self.features(n,queue,rtt,cost);y=clip(actual_ticks/40)
        self.model.train(x,y)
        prev,count=self.observed.get(n,(.5,0))
        self.observed[n]=(.8*prev+.2*y,count+1)
    def rank(self,eligible,measurements):
        assert eligible
        def score(n):
            queue,rtt,cost=measurements[n]
            pred=self.model.forward(self.features(n,queue,rtt,cost))[1]
            observed,_=self.observed.get(n,(.5,0))
            return self.obj.score(cost/20,(queue+rtt)/40+.5*pred+.5*observed),n
        return sorted(eligible,key=score)

def helper_choice(candidates,origin,src,dst,load,estimate,hops,time_weight):
    """Common H2 pre-processing placement, not consensus coordination."""
    obj=Objective(1,1,time_weight)
    def score(n):
        cost=hops(origin,n)+hops(n,src)+(0 if src==dst else hops(n,dst))
        delay=load(n)+estimate(origin,n)+max(estimate(n,src),estimate(n,dst))
        return obj.score(cost,delay),n!=origin,n
    return min(candidates,key=score)
