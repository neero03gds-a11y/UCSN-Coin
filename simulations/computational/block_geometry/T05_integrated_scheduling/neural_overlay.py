"""N-SN local neural routing and activity-driven add-only links.

Routing learns measured queue delay at the source's outgoing links. A
bounded source-route candidate set is inherited; no future/global labels.
Growth uses local per-source flow statistics and endpoint port summaries,
with a deterministic simulator arbiter. The latter is not yet a real
distributed negotiation protocol. Stable and initial shortcut edges stay.
"""
import time,math
from collections import Counter,defaultdict,deque
from neural_parents import TinyMLP,clip
from three_modes import Modes,USER,NAMES
from growth_gate import GrowthGate
from gate_controller import EPOCH,MIN_SPARE,MIN_GAIN,NODE_CAP,EDGE_CAP,ue,rp

class NeuralModes(Modes):
    def __init__(self,base,coords,seed,queues,qout,edge_hist,learn=True):
        super().__init__(base,coords)
        self.models=[TinyMLP(seed*200003+n*7919+67) for n in range(len(coords))]
        self.queues=queues;self.qout=qout;self.edge_hist=edge_hist
        self.learn=learn
        self.samples=defaultdict(deque)
        self.sample_count=Counter();self.learn_stats=Counter()
        self.actual_train_ns=0
    def features(self,e,c):
        a,b=e
        return (clip(len(self.queues[e])/16),clip(self.qout[a]/32),
                clip(self.edge_hist.get(e,0.)/20),float(c==USER))
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        if c!=USER:return super().pick(s,d,g,paths,cost,t,c,j,phase,geometric)
        start=time.process_time_ns()
        try:
            ps=paths[s,d]
            offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps)
            candidates=ps[offset:]+ps[:offset]
            model=self.models[s]
            # One prediction per distinct first hop, using local queues.
            scores={}
            for p in candidates:
                e=p[0]
                if e not in scores:
                    scores[e]=model.forward(self.features(e,c))[1] if self.learn else .5
                    self.learn_stats["predictions"]+=1
            base_choice=min(candidates,key=cost)
            # Retain deterministic observed path cost; learned term is a
            # bounded extra penalty (0..2 abstract hop cost units).
            p=min(candidates,key=lambda path:cost(path)+2*scores[path[0]])
            self.learn_stats["changed_choices"]+=p!=base_choice
            assert p and p[0][0]==s and p[-1][1]==d and all(g.has_edge(*e) for e in p)
            assert all(a[1]==b[0] for a,b in zip(p,p[1:]))
            assert len({s,*[e[1] for e in p]})==len(p)+1
            self.metrics["user_candidate_search"]+=1
            self.metrics["user_messages"]+=1
            self.metrics["user_chosen_hops"]+=len(p)
            self.used[(s,d,c)].add(p)
            self.learn_stats["route_decisions"]+=1
            return p
        finally:self.route_cpu["user"]+=time.process_time_ns()-start
    def record_enqueue(self,e,pkt,c,t):
        j,phase,p,h=pkt
        if c!=USER or h!=0:return
        n=e[0];self.sample_count[n]+=1
        # Deterministic bounded sampling. Every matching packet carries
        # a sample marker to handle identical retransmission envelopes.
        x=self.features(e,c) if self.sample_count[n]%16==0 else None
        self.samples[pkt].append((t,x))
    def record_hop(self,pkt,c,enqueued,t):
        j,phase,p,h=pkt
        if c!=USER or h!=0:return None
        q=self.samples[pkt]
        when,x=q.popleft()
        if not q:del self.samples[pkt]
        assert when==enqueued
        if x is None:return None
        self.learn_stats["observations"]+=1
        if not self.learn:return None
        return p[0][0],x,clip((t-enqueued)/20)
    def train(self,n,x,y):
        start=time.process_time_ns()
        try:self.models[n].train(x,y)
        finally:self.actual_train_ns+=time.process_time_ns()-start
        self.learn_stats["updates"]+=1
    def neural_report(self):
        assert not self.samples
        count=sum(m.updates for m in self.models)
        assert count==self.learn_stats["updates"]
        return dict(route_neural_predictions=self.learn_stats["predictions"],
                    route_neural_updates=count,
                    route_neural_observations=self.learn_stats["observations"],
                    route_neural_choices_changed=self.learn_stats["changed_choices"],
                    route_neural_decisions=self.learn_stats["route_decisions"],
                    route_neural_train_ns=self.actual_train_ns,
                    route_neural_mae=sum(m.error for m in self.models)/max(1,count))

class LocalGrowthGate(GrowthGate):
    """Endpoint-local Hebbian-like reinforcement of useful flow pairs.

    The learned EWMA weight is updated from actual first-hop transmissions,
    not global shortest-path matrices. The shared arbiter enforces a global
    add-only cap and endpoint exclusivity; no actual negotiation packets yet.
    """
    def __init__(self,mob,limit):
        super().__init__(mob,limit)
        self.local=defaultdict(lambda:[0,0.,0.])
        self.weights={}
        self.streak_local=Counter()
        self.local_epoch_samples=0
        self.local_cpu_ns=0
        self.local_qualified=0
    def observe_local(self,e,p,wait,c,h):
        super().observe(e,p,wait)
        if c==2 or h!=0:return
        a,b=p[0][0],p[-1][1]
        if rp(a,b)[0]==rp(a,b)[1]:return
        v=self.local[a,b];v[0]+=1;v[1]+=len(p);v[2]+=wait
        self.local_epoch_samples+=1
    def propose(self,g,mob,t,dem_ema,flow_ema,dem,allow=True):
        start=time.process_time_ns()
        try:
            assert self.original<=mob and self.added==set(mob)-self.original
            eligible=[]
            used={n for edge in self.added for n in edge}
            for key in sorted(set(self.local)|set(self.weights)):
                a,b=key;n,h,w=self.local.get(key,(0,0.,0.))
                hops=h/max(1,n);wait=w/max(1,n)
                # Local observed gain signal, with stable decay.
                reward=n*max(0.,hops-1.)*(1+min(wait,8)/8)
                weight=.6*reward+.4*self.weights.get(key,0.)
                if weight<.05 and not n:
                    self.weights.pop(key,None);self.streak_local.pop(key,None);continue
                self.weights[key]=weight
                q=n>=4 and hops>=2 and wait>=.5
                self.streak_local[key]=self.streak_local[key]+1 if q else 0
                if self.streak_local[key]<2:continue
                self.local_qualified+=1
                if a in used or b in used or g.has_edge(a,b):continue
                spare=max(0.,min(EDGE_CAP,NODE_CAP-self.tx[a]/EPOCH,NODE_CAP-self.rx[b]/EPOCH))
                if spare<MIN_SPARE:continue
                val=weight*min(1.,spare*EPOCH/max(1,n))-MIN_GAIN
                self.scored+=1
                if val>0:eligible.append((val,ue(a,b)))
            self.active_candidates+=len(eligible)
            if not allow:self.reasons["pending_or_cutoff"]+=1;return None
            if len(self.added)>=self.limit:self.reasons["growth_cap"]+=1;return None
            if not eligible:self.reasons["no_local_candidate"]+=1;return None
            val,edge=max(eligible)
            self.proposed+=1;self.gain_total+=val;self.reasons["local_growth"]+=1
            self.records.append((t,"local_growth",edge,round(val,3)))
            return edge
        finally:self.local_cpu_ns+=time.process_time_ns()-start
    def reset(self):
        super().reset();self.local.clear()
    def growth_report(self):
        return dict(**super().growth_report(),local_growth_samples=self.local_epoch_samples,
                    local_growth_qualified=self.local_qualified,local_growth_cpu_ns=self.local_cpu_ns)
