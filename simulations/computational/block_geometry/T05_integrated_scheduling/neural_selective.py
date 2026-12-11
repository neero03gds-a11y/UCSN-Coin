"""N-SN selective activation experiment, MIT.

All arms share the same open topology, spatial/temporal parent selector,
cost-gated growth, pruned routes, and deterministic payment engine.
Only USER route MLP inference and training activation differs.
Feedback is measured packet transit time, not payment finality.
"""
import time
from collections import Counter,defaultdict,deque
from neural_regulation import RegulatedModes
from three_modes import USER
from gate_controller import REG
from neural_parents import clip

class Activation:
    def __init__(self,mode,weight=.5):
        assert mode in ("off","always","remote","adaptive")
        self.mode=mode;self.w=weight
        self.count=Counter();self.observed=Counter();self.loss={}
    def choose(self,ctx):
        remote,pressure=ctx
        if self.mode=="off":return False
        if self.mode=="always":return True
        if self.mode=="remote":return remote
        # Both arms are sampled, then prefer OFF unless measured improvement
        # exceeds 3% of normalized loss. Periodic bounded exploration.
        a,b=self.observed[ctx,False],self.observed[ctx,True]
        n=self.count[ctx,False]+self.count[ctx,True]
        if min(a,b)<4:
            return self.count[ctx,True]<self.count[ctx,False] if not remote else self.count[ctx,True]<=self.count[ctx,False]
        if n%32==0:return self.count[ctx,True]<self.count[ctx,False]
        if n%32==1:return not (self.loss[ctx,True]<.97*self.loss[ctx,False])
        return self.loss[ctx,True]<.97*self.loss[ctx,False]
    def decide(self,ctx):
        on=self.choose(ctx);self.count[ctx,on]+=1;return on
    def feedback(self,ctx,on,cost,delay):
        value=(1-self.w)*cost+self.w*delay
        k=ctx,on
        self.loss[k]=.9*self.loss.get(k,value)+.1*value
        self.observed[k]+=1

class SelectiveModes(RegulatedModes):
    def __init__(self,*args,scope="adaptive",time_weight=.5,**kwargs):
        super().__init__(*args,time_weight=time_weight,**kwargs)
        self.scope=scope
        self.gates=[Activation(scope,time_weight) for _ in self.models]
        self.pending_scope=defaultdict(deque)
        self.scope_stats=Counter()
        self.scope_feedback_ns=0
        self.scope_latest=None
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        if c!=USER:return super().pick(s,d,g,paths,cost,t,c,j,phase,geometric)
        start=time.process_time_ns()
        ctx=(REG[s]!=REG[d],min(2,self.qout[s]//8))
        active=self.gates[s].decide(ctx) and s not in self.disabled
        self.scope_stats[("remote_" if ctx[0] else "local_")+("on" if active else "off")]+=1
        before=self.open_stats["user_evaluated"]
        prev=self.learn
        self.learn=active
        self.route_cpu["user"]+=time.process_time_ns()-start
        try:p=super().pick(s,d,g,paths,cost,t,c,j,phase,geometric)
        finally:self.learn=prev
        start=time.process_time_ns()
        work=self.open_stats["user_evaluated"]-before
        # Each decision is tracked in FIFO order until its delivery.
        self.pending_scope[j,phase,p].append((t,ctx,active,work))
        self.scope_latest=(j,phase,p,active)
        self.scope_stats["inferences"]+=work if active else 0
        self.route_cpu["user"]+=time.process_time_ns()-start
        return p
    def record_enqueue(self,e,pkt,c,t):
        j,phase,p,h=pkt
        if c!=USER or h!=0:return
        assert self.scope_latest[:3]==(j,phase,p)
        active=self.scope_latest[3]
        self.scope_latest=None
        if active:
            super().record_enqueue(e,pkt,c,t)
        else:
            self.samples[pkt].append((t,None))
    def delivered(self,pkt,t):
        j,phase,p,h=pkt
        key=(j,phase,p)
        if key not in self.pending_scope:return
        start=time.process_time_ns()
        q=self.pending_scope[key]
        born,ctx,active,work=q.popleft()
        if not q:del self.pending_scope[key]
        # Observed transit ticks and hops, plus explicit inference-work
        # proxy. The controller's actual CPU is calibrated separately.
        # Deliberately do not use host wall-clock measurements as decisions.
        cost=(len(p)+.01*work+.04*work*active)/8
        self.gates[p[0][0]].feedback(ctx,active,cost,(t-born)/20)
        self.scope_stats["feedback"]+=1
        self.scope_feedback_ns+=time.process_time_ns()-start
    def scope_report(self):
        assert not self.pending_scope and self.scope_latest is None
        return dict(**{k:self.scope_stats[k] for k in ("local_on","local_off","remote_on","remote_off","inferences","feedback")},
                    scope_feedback_ns=self.scope_feedback_ns)
