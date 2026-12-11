"""Stage 3: adaptive spatial and temporal parent proposal.

The spatial coordinates are the producer's logical overlay coordinates,
not an assertion that the ledger has an embedded physical dimension.
4D means 3D + a shared logical creation window, never a fourth spatial axis.
Only locally accepted immutable parents may be proposed.
"""
from collections import Counter
import time,math
from neural_parents import TinyMLP,clip
from cost_time_objective import Objective

class SpaceTimeParents:
    def __init__(self,seed,coords,window=40,time_weight=.5,learn=True):
        assert window>0
        self.coords=tuple(coords);self.window=window;self.learn=learn
        self.models=[TinyMLP(seed*100003+n*7919+123) for n in range(len(coords))]
        self.obj=Objective(1,1,time_weight)
        self.seen=[set() for _ in coords];self.history=[{} for _ in coords]
        self.stats=Counter()
    def features(self,n,ledger,k):
        producer=ledger.roots[k];b=ledger.blocks[k]
        mean,count=self.history[n].get(producer,(.5,0))
        return mean,clip(count/16),clip(len(b.tx)/40),clip(len(b.parents)/3)
    def select(self,ledger,n,t):
        accepted=ledger.accepted[n];blocks=ledger.blocks
        assert len(accepted)>=2
        model=self.models[n]
        fresh=sorted((k for k in accepted-self.seen[n] if k>=ledger.initial),
                     key=lambda k:(ledger.accept_times[k][n],k))
        self.seen[n].update(accepted)
        for k in fresh[-16:]:
            lag=clip((ledger.accept_times[k][n]-ledger.born[k])/200)
            assert ledger.accept_times[k][n]<=t
            if self.learn:model.train(self.features(n,ledger,k),lag)
            producer=ledger.roots[k]
            mean,count=self.history[n].get(producer,(.5,0))
            self.history[n][producer]=(.8*mean+.2*lag,count+1)
        self.stats["samples_skipped"]+=max(0,len(fresh)-16)
        # Limit the *search work*, not the number of network connections.
        used={p for k in accepted for p in blocks[k].parents}
        newest=sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h),reverse=True)
        cand=([k for k in newest if k not in used]+[k for k in newest if k in used])[:32]
        local=self.coords[n]
        def pos(k):return self.coords[ledger.roots[k]] if k>=ledger.initial else local
        def dist(k):return sum(abs(a-b) for a,b in zip(local,pos(k)))
        def same_window(k):return k>=ledger.initial and ledger.born[k]//self.window==t//self.window
        delay={}
        for k in cand:
            delay[k]=(model.forward(self.features(n,ledger,k))[1] if self.learn else self.features(n,ledger,k)[0]) if k>=ledger.initial else .5
        plane=[k for k in cand if pos(k)[2]==local[2]]
        space=[k for k in cand if dist(k)<=3]
        temporal=[k for k in cand if same_window(k) and dist(k)>3]
        options=[]
        # Coverage gap is a structural proxy for later synchronization work,
        # not actual currency or a measured end-to-end delay. Penalize
        # candidate search work and prefer lower-dimensional modes on ties.
        def evaluate(name,first,second,complexity):
            for a in first:
                for b in second:
                    if a==b:continue
                    coverage=(ledger.masks[a]|ledger.masks[b]).bit_count()/max(1,len(accepted))
                    cost=max(0,1-coverage)+complexity
                    tm=(delay[a]+delay[b])/2
                    score=self.obj.score(cost,tm)
                    options.append((score,name,tuple(sorted((a,b)))))
        evaluate("2d",plane,plane,.01)
        evaluate("3d",space,space,.02)
        evaluate("4d",space,temporal,.025)
        evaluate("free",cand,cand,.04)
        score,mode,parents=min(options,key=lambda x:(x[0],x[1],x[2]))
        assert len(set(parents))==2 and set(parents)<=accepted
        if mode=="4d":assert any(same_window(k) and dist(k)>3 for k in parents)
        self.stats[mode]+=1;self.stats["proposals"]+=1
        self.stats["candidate_pairs"]+=len(options)
        self.stats["temporal_available"]+=bool(temporal)
        return (),parents,(),()
    def report(self):
        return dict(st_parent_modes={k:self.stats[k] for k in ("2d","3d","4d","free")},
                    st_parent_proposals=self.stats["proposals"],
                    st_parent_updates=sum(m.updates for m in self.models),
                    st_parent_pairs=self.stats["candidate_pairs"],
                    st_temporal_available=self.stats["temporal_available"],
                    st_parent_skipped=self.stats["samples_skipped"])
