"""Synthetic exactness tests for the P8/P9 filter and rolling-window boundaries."""
import random,unittest
from types import SimpleNamespace
from fast_selection import BucketIndex,select as baseline,owner
from candidates import CandidateIndex,select as candidate
from exact_rank import RankIndex,select as rank,BitmapIndex,select_bitmap,LightBitmapIndex,select_light
from adaptive_sim import initial_blocks
from network_sim import make_block
from selection_links import init_masks,new_mask
from t01_multipath import N

class FixedChoice:
    def __init__(self,q):self.q=q
    def choice(self,options):
        assert self.q in options
        return self.q

def append(blocks,masks,q,t,parents):
    b=make_block(blocks,t,q,tuple(parents),(),len(blocks)+1000)
    new_mask(blocks,masks,b.parents,b.id);blocks.append(b)
    return b.id

def variants():
    return [(BucketIndex(),baseline),*((CandidateIndex(m),lambda l,n,t,i,m=m:candidate(l,n,t,i,m)) for m in ('p0','p1','p4','p14')),(RankIndex(),rank),(BitmapIndex(),select_bitmap),(LightBitmapIndex(),select_light)]

class ExactTests(unittest.TestCase):
    def tiny(self):
        bs=[];ms=[];append(bs,ms,(1,1,0),0,());append(bs,ms,(1,0,1),0,(0,))
        q=(0,0,0);n=owner(q)
        return bs,ms,q,n

    def check(self,bs,ms,q,n,initial,t,known=None):
        known=set(range(len(bs))) if known is None else known
        v=SimpleNamespace(blocks=bs,masks=ms,initial=initial,accepted=[None]*N,rng=[None]*N)
        v.accepted[n]=known;v.rng[n]=FixedChoice(q)
        result=[f(v,n,t,idx) for idx,f in variants()]
        self.assertTrue(all(x==result[0] for x in result))
        return result[0]

    def test_covered_remote_and_mandatory_second(self):
        bs,ms,q,n=self.tiny();c=append(bs,ms,(4,0,0),49.,(1,));a=append(bs,ms,(1,1,0),49.5,(c,))
        _,_,g,r=self.check(bs,ms,q,n,2,5000)
        self.assertEqual(g,(a,1));self.assertEqual(r,())
        self.assertEqual((ms[g[1]]&~ms[g[0]]).bit_count(),0)

    def test_rolling_time_boundary_and_local_visibility(self):
        bs,ms,q,n=self.tiny();old=append(bs,ms,(4,0,0),19.99,(1,));edge=append(bs,ms,(6,0,0),20.,(1,));equal=append(bs,ms,(8,0,0),50.,(old,));future=append(bs,ms,(10,0,0),50.01,(equal,));unknown=append(bs,ms,(12,0,0),49.,(edge,))
        # Equal-time/future entries deliberately exercise time gating, not valid future acceptance.
        _,_,_,r=self.check(bs,ms,q,n,2,5000,set(range(unknown)))
        self.assertEqual(r,(edge,))
        _,_,_,r=self.check(bs,ms,q,n,2,5000,set(range(len(bs))))
        self.assertEqual(r,(unknown,))

    def test_monotone_layers_longer_than_window(self):
        bs=list(initial_blocks('3D'));ms=init_masks(bs);initial=len(bs);known=set(range(initial));n=0
        l=SimpleNamespace(blocks=bs,masks=ms,initial=initial,accepted=[None]*N,rng=[None]*N)
        l.accepted[n]=known;l.rng[n]=random.Random(613)
        vv=variants();now=0
        for k in range(200):
            now+=40;start=l.rng[n].getstate();out=[];states=[]
            for idx,f in vv:
                l.rng[n].setstate(start);out.append(f(l,n,now,idx));states.append(l.rng[n].getstate())
            self.assertTrue(all(x==out[0] for x in out));self.assertTrue(all(x==states[0] for x in states));l.rng[n].setstate(states[0])
            q,p,_,_=out[0];i=append(bs,ms,q,now/100,p);known.add(i)
            if k%5==0:known.add(append(bs,ms,q,now/100+.01,p))
        self.assertGreater(now/100,30.)

if __name__=='__main__':unittest.main()
