"""N-SN N0/N2: bounded local online neural parent proposal policy.
No AI authority over validity, money, identity or consensus.
Use only blocks accepted at this node and their local acceptance times.
The target is observed propagation lag, a proxy, not a proof of global utility.
"""
import math,random,hashlib
from collections import Counter,defaultdict

def clip(x,lo=0.,hi=1.):return min(hi,max(lo,x))

class TinyMLP:
    """4 inputs, 6 tanh units, sigmoid output; 37 parameters, SGD."""
    def __init__(self,seed):
        rng=random.Random(seed)
        self.w=[[rng.uniform(-.15,.15) for _ in range(5)] for _ in range(6)]
        self.v=[rng.uniform(-.15,.15) for _ in range(7)]
        self.updates=0;self.error=0.
    def forward(self,x):
        z=[math.tanh(sum(a*b for a,b in zip(w[:4],x))+w[4]) for w in self.w]
        y=1/(1+math.exp(-clip(sum(a*b for a,b in zip(self.v[:6],z))+self.v[6],-20,20)))
        return z,y
    def train(self,x,y,lr=.08):
        z,p=self.forward(x);e=p-y
        self.error+=abs(e);self.updates+=1
        g=e*p*(1-p);old=self.v[:]
        for i in range(6):self.v[i]=clip(self.v[i]-lr*g*z[i],-4,4)
        self.v[6]=clip(self.v[6]-lr*g,-4,4)
        for i in range(6):
            d=g*old[i]*(1-z[i]*z[i])
            for k,a in enumerate((*x,1.)):
                self.w[i][k]=clip(self.w[i][k]-lr*d*a,-4,4)
        return p
    def fingerprint(self):
        return hashlib.sha256(repr((self.w,self.v)).encode()).hexdigest()

class NeuralParents:
    def __init__(self,seed,nodes,learn=True):
        self.learn=learn
        self.models=[TinyMLP(seed*100003+n*7919) for n in range(nodes)]
        self.history=[{} for _ in range(nodes)]
        self.seen=[set() for _ in range(nodes)]
        self.stats=Counter()
    def features(self,n,producer,b):
        mean,count=self.history[n].get(producer,(.5,0))
        return (mean,clip(count/16),clip(len(b.tx)/40),clip(len(b.parents)/3))
    def select(self,ledger,n,t):
        blocks=ledger.blocks;accepted=ledger.accepted[n]
        assert len(accepted)>=2
        # The input is a local accepted view, never another peer's state.
        unseen=accepted-self.seen[n]
        fresh=sorted((k for k in unseen if k>=ledger.initial),
                     key=lambda k:(ledger.accept_times[k][n],k))
        self.seen[n].update(unseen)
        # Limit the SGD budget per proposal; intentionally discard older
        # samples in a burst, not an unbounded replay buffer.
        self.stats["samples_skipped"]+=max(0,len(fresh)-16)
        model=self.models[n]
        for k in fresh[-16:]:
            b=blocks[k];producer=ledger.roots[k]
            lag=clip((ledger.accept_times[k][n]-ledger.born[k])/200)
            assert ledger.accept_times[k][n]<=t
            x=self.features(n,producer,b)
            if self.learn:model.train(x,lag)
            mean,count=self.history[n].get(producer,(.5,0))
            self.history[n][producer]=(.8*mean+.2*lag,count+1)
            self.stats["local_samples"]+=1
        # 16 most recent/deep candidates; prefer tips but keep recent
        # non-tips to allow diverse causal coverage.
        used={p for k in accepted for p in blocks[k].parents}
        newest=sorted(accepted,key=lambda k:(blocks[k].depth,blocks[k].h),reverse=True)
        candidates=([k for k in newest if k not in used]+[k for k in newest if k in used])[:16]
        assert len(candidates)>=2
        maxdepth=max(blocks[k].depth for k in candidates)
        def predict(k):
            if k<ledger.initial:return .5
            b=blocks[k];x=self.features(n,ledger.roots[k],b)
            return model.forward(x)[1] if self.learn else .5
        pred={k:predict(k) for k in candidates}
        self.stats["predictions"]+=len(candidates)
        selected=[];covered=0
        for _ in range(2):
            def score(k):
                mask=ledger.masks[k]
                gain=(mask&~covered).bit_count()/max(1,len(accepted))
                depth=blocks[k].depth/max(1,maxdepth)
                # Proposal-only score: reward novel coverage, depth and tips;
                # use learned local producer lag as a bounded penalty.
                return (.55*gain+.25*depth+.10*(k not in used)-.10*pred[k],
                        blocks[k].h)
            k=max((k for k in candidates if k not in selected),key=score)
            selected.append(k);covered|=ledger.masks[k]
        parents=tuple(sorted(selected))
        assert len(parents)==2 and len(set(parents))==2 and set(parents)<=accepted
        self.stats["proposals"]+=1
        return (),parents,(),()
    def report(self):
        updates=sum(m.updates for m in self.models)
        return dict(nsn_learning=self.learn,nsn_updates=updates,
                    nsn_local_samples=self.stats["local_samples"],
                    nsn_skipped_samples=self.stats["samples_skipped"],
                    nsn_predictions=self.stats["predictions"],
                    nsn_proposals=self.stats["proposals"],
                    nsn_mae=sum(m.error for m in self.models)/max(1,updates),
                    nsn_model_hash=hashlib.sha256("".join(m.fingerprint() for m in self.models).encode()).hexdigest())
