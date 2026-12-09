"""Stencil and time-bin invariants, including multiple blocks at one coordinate."""
import random, unittest
from types import SimpleNamespace
from pattern_selection import PatternIndex,OFF1,OFF2,BIT,neighbor_pattern,spatial_pattern,spatial,temporal
from fast_selection import BucketIndex,temporal as reference_temporal
from relaxed_links import nearby,radius2,greedy
from temporal_links import fcc_distance

class PatternTests(unittest.TestCase):
    def test_translation(self):
        for q in [(0,0,0),(2,-3,1),(-9,2,7)]:
            self.assertEqual({v for v,_ in neighbor_pattern(q)},nearby(q))
            self.assertEqual({v for v,_ in spatial_pattern(q)},radius2(q))
            self.assertTrue(all(fcc_distance(q,v)==d for v,d in spatial_pattern(q)))
        self.assertEqual(len(OFF1),12);self.assertEqual(len(OFF2),54)
    def test_monotone_layers(self):
        rng=random.Random(813);blocks=[];accepted=set();pi=PatternIndex();bi=BucketIndex()
        coords=[(0,0,0)]
        for k in range(160):
            q=rng.choice(coords) if k%4==0 else rng.choice(tuple(sorted(nearby(rng.choice(coords)))))
            coords.append(q);blocks.append(SimpleNamespace(coord=q,t=float(k),h=k.to_bytes(4,'big')));accepted.add(k)
            pi.sync(accepted,blocks,float(k+1),0);bi.sync(accepted,blocks)
            self.assertEqual(pi.front,bi.front);self.assertEqual(set(pi.occupancy),bi.single)
            for v,mask in pi.occupancy.items():
                self.assertEqual(mask.bit_count(),1)
                self.assertEqual(mask,sum(BIT[d] for d in OFF1 if tuple(v[j]+d[j] for j in range(3)) in pi.coords))
            if pi.front:
                c=min(pi.front);masks=[(1<<(i+1))-1 for i in range(len(blocks))]
                ref=greedy(blocks,masks,[i for i in accepted if blocks[i].coord in radius2(c)],cap=2,coord=c,distinct=True)[0]
                self.assertEqual(spatial(blocks,masks,accepted,pi,c),ref)
    def test_rolling_time_boundary_and_late_arrival(self):
        # Source-known synthetic blocks. The future entry checks the time filter,
        # not a claim that causal simulation can accept future blocks.
        coords=[(1,1,0),(1,0,1),(4,0,0),(6,0,0),(8,0,0),(10,0,0),(12,0,0),(14,0,0)]
        times=[0.,0.,19.99,20.,49.99,50.,50.01,1.]
        blocks=[SimpleNamespace(coord=q,t=t,h=i.to_bytes(4,'big')) for i,(q,t) in enumerate(zip(coords,times))]
        masks=[1<<i for i in range(len(blocks))];masks[2]|=(1<<9)-1;masks[5]|=(1<<10)-1;masks[6]|=(1<<11)-1
        idx=PatternIndex();accepted=set(range(7));g=(0,1);coord=(0,0,0)
        idx.sync(accepted,blocks,50.,2)
        self.assertEqual(temporal(blocks,masks,accepted,idx,coord,g,50.),reference_temporal(blocks,masks,accepted,coord,g,50.,2))
        self.assertEqual(temporal(blocks,masks,accepted,idx,coord,g,50.),(4,))
        accepted.add(7);idx.sync(accepted,blocks,80.01,2)
        self.assertNotIn(1,idx.timebins);self.assertNotIn(20,idx.timebins)
        self.assertEqual(temporal(blocks,masks,accepted,idx,coord,g,80.01),reference_temporal(blocks,masks,accepted,coord,g,80.01,2))

if __name__=='__main__':unittest.main()
