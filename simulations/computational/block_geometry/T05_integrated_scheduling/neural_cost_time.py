"""N-SN cost/time policy: local spatial/temporal proposals, adaptive routing,
cost-gated shortcuts. Financial validity is inherited, never learned.

All objective units are synthetic normalized packet-hop / tick equivalents.
The controller's observations are causal. No future workload labels.
"""
import math,time
from collections import Counter,defaultdict,deque
from neural_parents import NeuralParents,clip
from neural_open_modes import OpenModes,OpenGrowthGate
from three_modes import USER,SYSTEM,BLOCK,NAMES
from gate_controller import EPOCH,NODE_CAP,EDGE_CAP,ue,rp
from t01_multipath import COORD

class Tradeoff:
    def __init__(self,weight):
        assert 0<weight<1
        self.w=weight
    def loss(self,cost,delay):
        assert cost>=0 and delay>=0
        return (1-self.w)*cost+self.w*delay

class ContextPolicy:
    """Small per-node contextual learner: observed action cost/time EWMA.
    Deliberate exploration, conservative switching, no shared weights."""
    def __init__(self,actions,objective,learn=True):
        self.actions=tuple(actions);self.objective=objective;self.learn=learn
        self.history={};self.n=Counter();self.chosen=Counter();self.changes=0;self.last={}
    def choose(self,ctx,estimates):
        opts=sorted(estimates)
        assert opts
        def score(a):
            est=estimates[a]
            k=ctx,a
            old=self.history.get(k,est)
            # Avoid indefinite exploitation of an unobserved action.
            bonus=.08/math.sqrt(1+self.n[k]) if self.learn else 0
            return self.objective.loss(*old)-bonus
        a=min(opts,key=lambda x:(score(x),x)) if self.learn else min(opts,key=lambda x:(self.objective.loss(*estimates[x]),x))
        previous=self.last.get(ctx)
        exploratory=self.learn and (any(self.chosen[ctx,x]==0 for x in opts) or sum(self.chosen[ctx,x] for x in opts)%32==0)
        if exploratory:a=min(opts,key=lambda x:(self.chosen[ctx,x],score(x),x))
        elif previous in opts and self.learn and score(previous)<=score(a)+.03:a=previous
        self.changes+=previous is not None and previous!=a
        self.last[ctx]=a;self.chosen[ctx,a]+=1
        return a
    def update(self,ctx,a,cost,delay):
        if not self.learn:return
        k=ctx,a;old=self.history.get(k,(cost,delay))
        self.history[k]=(.8*old[0]+.2*cost,.8*old[1]+.2*delay)
        self.n[k]+=1

class SpaceTimeParents(NeuralParents):
    """Two explicit causal parents; choose local geometry proposal mode.
    Time is a discrete creation window in model ticks, not a fourth spatial
    coordinate. No claim that modeled time is consensus time."""
    def __init__(self,seed,nodes,weight=.5,window=40,learn=True):
        super().__init__(seed,nodes,learn)
        self.objective=Tradeoff(weight);self.window=window
        self.policy=[ContextPolicy(("2d","3d","4d","free"),self.objective,learn) for _ in range(nodes)]
        self.geo_stats=Counter()
    def select(self,ledger,n,t):
        # Reuse actual neural training and original free candidate as fallback.
        _,fallback,_,_=super().select(ledger,n,t)
        blocks=ledger.blocks;accepted=ledger.accepted[n]
        newest=sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h),reverse=True)
        coord=COORD[n];used={p for k in accepted for p in blocks[k].parents}
        def dist(k,dim):
            if k<ledger.initial:return 0
            c=COORD[ledger.roots[k]]
            return sum(abs(a-b) for a,b in zip(coord[:dim],c[:dim]))
        def pool(mode):
            if mode=="free":return list(fallback)
            if mode=="4d":
                # Only already accepted blocks in the SAME creation window.
                a=[k for k in newest if k>=ledger.initial and ledger.born[k]//self.window==t//self.window]
                return sorted(a,key=lambda k:(-dist(k,3),-blocks[k].depth,k))[:16]
            dim=2 if mode=="2d" else 3
            a=[k for k in newest if k>=ledger.initial]
            return sorted(a,key=lambda k:(dist(k,dim),k in used,-blocks[k].depth,k))[:16]
        estimates={};choices={}
        for mode in ("2d","3d","4d","free"):
            p=pool(mode)
            if len(p)<2:continue
            selected=[];covered=0
            for _ in range(2):
                k=max((k for k in p if k not in selected),key=lambda k:((ledger.masks[k]&~covered).bit_count(),blocks[k].depth,blocks[k].h))
                selected.append(k);covered|=ledger.masks[k]
            # Same two-parent byte budget; local observed lag and marginal
            # ancestry coverage estimate future validation/availability cost.
            lag=sum(clip((ledger.accept_times[k][n]-ledger.born[k])/200) for k in selected if k>=ledger.initial)/2
            missing=1-covered.bit_count()/max(1,len(accepted))
            estimates[mode]=(max(0.,missing),lag)
            choices[mode]=tuple(sorted(selected))
        ctx=int(len(newest)>64)
        pol=self.policy[n];mode=pol.choose(ctx,estimates)
        # Proxy feedback is from already observed local accepted parents;
        # not future proposal propagation. Actual block metrics measured separately.
        pol.update(ctx,mode,*estimates[mode])
        parents=choices[mode]
        assert len(set(parents))==2 and set(parents)<=accepted
        self.geo_stats[mode]+=1
        self.geo_stats["same_window_parents"]+=sum(k>=ledger.initial and ledger.born[k]//self.window==t//self.window for k in parents)
        self.geo_stats["remote_parents"]+=sum(dist(k,3)>=3 for k in parents)
        self.geo_stats["available_4d"]+="4d" in choices
        return (),parents,(),()
    def report(self):
        return dict(**super().report(),**{"geometry_"+k:self.geo_stats[k] for k in ("2d","3d","4d","free","same_window_parents","remote_parents","available_4d")},
                    geometry_switches=sum(p.changes for p in self.policy),geometry_window=self.window)

class CostModes(OpenModes):
    """Three traffic modes; choose cheapest satisfactory path vs full search.
    Observe actual end-to-end packet ticks at delivery; never infer finality."""
    def __init__(self,*args,weight=.5,learn=True,**kw):
        super().__init__(*args,learn=learn,**kw)
        self.objective=Tradeoff(weight);self.policies=[ContextPolicy(("simple","search"),self.objective,learn) for _ in self.models]
        self.pending_route=defaultdict(deque);self.coststats=Counter()
        self.feedback_ns=0
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        start=time.process_time_ns();ps=paths[s,d];name=NAMES[c]
        self.open_stats[name+"_max_candidates"]=max(self.open_stats[name+"_max_candidates"],len(ps))
        self.open_stats[name+"_more_than_8"]+=len(ps)>8
        self.open_stats[name+"_candidate_sum"]+=len(ps)
        # Cheap candidate: shortest path, direct tree edge for block.
        simple=((s,d),) if c==BLOCK else ps[0]
        ctx=(c,min(2,int(self.qout[s]/8)))
        pol=self.policies[s]
        # Use previously observed action cost and delay. Search estimate
        # adds a cost premium, but does not execute search unless chosen.
        estimates={"simple":(len(simple)/8,cost(simple)/20),
                   "search":((len(simple)+.5)/8,cost(simple)/25)}
        action=pol.choose(ctx,estimates)
        p=simple
        if action=="search":
            def objective(path):
                pred=self.models[s].forward(self.features(path[0],c))[1] if self.learn and c==USER else 0.
                if c==USER:self.learn_stats["predictions"]+=1
                return self.objective.loss(len(path)/8,(cost(path)+2*pred)/20)
            p=min(ps,key=objective)
        if c==USER:
            self.metrics["user_candidate_search"]+=action=="search"
            self.learn_stats["route_decisions"]+=1
            self.learn_stats["changed_choices"]+=p!=simple
        if c==SYSTEM:
            old=self.system.get((s,d))
            self.metrics["system_initial"]+=old is None
            self.metrics["system_crossover"]+=old is not None and old!=p
            self.system[s,d]=p
        if c==BLOCK:self.open_stats["block_detours"]+=len(p)>1
        assert p[0][0]==s and p[-1][1]==d and all(g.has_edge(*e) for e in p)
        assert len({s,*[e[1] for e in p]})==len(p)+1
        self.metrics[name+"_messages"]+=1;self.metrics[name+"_chosen_hops"]+=len(p)
        self.used[s,d,c].add(p)
        self.pending_route[j,phase,p].append((t,ctx,action))
        self.coststats[action]+=1
        self.route_cpu[name]+=time.process_time_ns()-start
        return p
    def delivered(self,pkt,t):
        start=time.process_time_ns()
        j,phase,p,h=pkt
        q=self.pending_route[j,phase,p];born,ctx,action=q.popleft()
        if not q:del self.pending_route[j,phase,p]
        self.policies[p[0][0]].update(ctx,action,len(p)/8+(action=="search")*.5/8,(t-born)/20)
        self.coststats["feedback"]+=1;self.feedback_ns+=time.process_time_ns()-start
    def cost_report(self):
        assert not self.pending_route
        return dict(route_simple=self.coststats["simple"],route_search=self.coststats["search"],
                    route_feedback=self.coststats["feedback"],route_feedback_ns=self.feedback_ns,
                    route_policy_switches=sum(p.changes for p in self.policies))

class CostGrowth(OpenGrowthGate):
    """Local source-to-region demand aggregation, exact destination proposal.
    Cost gate uses observed traffic, hop savings and setup/maintenance proxy.
    Existing extra edges can be retired only after no reservation remains."""
    def __init__(self,mob,weight=.5):
        super().__init__(mob);self.objective=Tradeoff(weight)
        self.quiet_extra=Counter();self.created={};self.retired=0;self.retired_edges=[]
        self.maintenance=0;self.setup_cost=0;self.use_epoch=Counter();self.edge_ticks=0
        self.growth_cost_stats=Counter()
    def observe_local(self,e,p,wait,c,h):
        super().observe_local(e,p,wait,c,h)
        if ue(*e) in self.added:self.use_epoch[ue(*e)]+=1
    def propose(self,g,mob,t,dem_ema,flow_ema,dem,allow=True):
        start=time.process_time_ns()
        try:
            self.maintenance+=len(self.added)
            groups=defaultdict(lambda:[0,0.,0.])
            from gate_controller import REG
            for (a,b),(n,h,w) in self.local.items():
                v=groups[a,REG[b]];v[0]+=n;v[1]+=h;v[2]+=w
            eligible=[]
            for key in sorted(set(groups)|set(self.weights)):
                a,reg=key;n,h,w=groups.get(key,(0,0.,0.))
                hops=h/max(1,n);wait=w/max(1,n)
                reward=n*max(0,hops-1)
                val=.6*reward+.4*self.weights.get(key,0.)
                self.weights[key]=val
                self.streak_local[key]=self.streak_local[key]+1 if n>=4 and hops>=2 else 0
                if self.streak_local[key]<2:continue
                for (src,b),(nn,hh,ww) in sorted(self.local.items()):
                    if src!=a or REG[b]!=reg or g.has_edge(a,b):continue
                    spare=min(EDGE_CAP,NODE_CAP-self.tx[a]/EPOCH,NODE_CAP-self.rx[b]/EPOCH)
                    if spare<.5:continue
                    self.local_qualified+=1;self.scored+=1
                    # Exact destination traffic avoids speculative savings
                    # from all other destinations in a region.
                    saved=max(0,hh-nn)*min(1,spare*EPOCH/max(1,nn))
                    speed=saved+min(ww,nn*8)
                    # Normalized setup=4, maintenance horizon=2 epochs.
                    net=self.objective.loss(saved,speed)-self.objective.loss(6,1)
                    if net>0:eligible.append((net,ue(a,b)))
            self.active_candidates+=len(eligible)
            for e in sorted(self.added):
                self.quiet_extra[e]=self.quiet_extra[e]+1 if self.use_epoch[e]==0 else 0
            self.use_epoch.clear()
            if not allow or not eligible:return None
            val,e=max(eligible)
            self.proposed+=1;self.gain_total+=val;self.records.append((t,"cost_growth",e,round(val,3)))
            return e
        finally:self.local_cpu_ns+=time.process_time_ns()-start
    def activate(self,g,mob,new):
        super().activate(g,mob,new);self.setup_cost+=4
        self.created[new]=self.activated
    def retire_ready(self,g,mob,reserved,queues,t):
        # No reserved in-flight/queued path can reference retired edge.
        e=next((e for e in sorted(self.added) if self.quiet_extra[e]>=3 and
            reserved[e]==reserved[e[::-1]]==0 and not queues[e] and not queues[e[::-1]]),None)
        if e is None:return None
        g.remove_edge(*e);mob.remove(e);self.added.remove(e);self.home.pop(e)
        self.quiet_extra.pop(e,None);self.created.pop(e,None)
        self.retired+=1;self.retired_edges.append(e)
        return e
    def growth_report(self):
        return dict(**super().growth_report(),growth_retired=self.retired,
                    growth_setup_cost=self.setup_cost,growth_maintenance_epochs=self.maintenance,
                    growth_retired_edges=repr(self.retired_edges),growth_extra_edge_ticks=self.edge_ticks)
