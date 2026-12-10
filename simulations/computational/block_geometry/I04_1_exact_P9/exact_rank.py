"""P7: exact cached-cardinality ranking and bounded temporal search.
The I02 choice, eligibility, geometry, ties and RNG order are unchanged.
All indexes contain only locally accepted blocks. Monotone I01 acceptance.
"""
from bisect import insort
from fast_selection import BucketIndex
from relaxed_links import nearby, radius2
from temporal_links import fcc_distance
from ledger_stage import WINDOW
from t01_multipath import TICK_MS

class RankIndex(BucketIndex):
    def __init__(self):
        super().__init__()
        self.sizes={}
        self.ranked=[]
        self.temporal_scanned=0
        self.temporal_evaluated=0
        self.temporal_bound_skipped=0
        self.spatial_evaluated=0

    def sync_rank(self,accepted,blocks,masks,initial):
        assert self.known<=accepted
        for i in accepted-self.known:
            self.add(i,blocks)
            count=masks[i].bit_count()
            self.sizes[i]=count
            if i>=initial:
                insort(self.ranked,(count,i))

def select(ledger,n,t,index):
    accepted=ledger.accepted[n];blocks=ledger.blocks;masks=ledger.masks
    index.sync_rank(accepted,blocks,masks,ledger.initial)
    opts=index.options(n)
    if not opts:return None
    coord=ledger.rng[n].choice(opts)
    near=nearby(coord)
    # Distinct coordinate buckets, each with a constant distance of 1 or 2.
    candidates=[(i,1 if q in near else 2) for q in radius2(coord) for i in index.coords.get(q,())]
    # First marginal gain is the cached complete ancestor cardinality.
    a,_=max(candidates,key=lambda x:(index.sizes[x[0]],-x[1],blocks[x[0]].t,blocks[x[0]].h))
    first_coord=blocks[a].coord;missing=~masks[a]
    best=None;key=None;gain=-1
    for i,d in candidates:
        if blocks[i].coord==first_coord or index.sizes[i]<gain:continue
        index.spatial_evaluated+=1
        v=(masks[i]&missing).bit_count()
        if v<gain:continue
        k=(v,-d,blocks[i].t,blocks[i].h)
        if key is None or k>key:best,key,gain=i,k,v
    assert best is not None
    geom=(a,best);missing=~(masks[a]|masks[best]);now=t*TICK_MS/1000
    best=None;key=None;gain=0
    # A marginal gain cannot exceed the full ancestor cardinality.
    # Strictly smaller upper bounds can be dropped, never equal ones.
    for pos in range(len(index.ranked)-1,-1,-1):
        count,i=index.ranked[pos]
        if count<gain:
            index.temporal_bound_skipped+=pos+1
            break
        index.temporal_scanned+=1
        b=blocks[i]
        if not 0<now-b.t<=WINDOW or i in geom or b.coord==coord or b.coord in near:continue
        index.temporal_evaluated+=1
        v=(masks[i]&missing).bit_count()
        if v<=0 or v<gain:continue
        k=(v,fcc_distance(coord,b.coord),b.t,b.h)
        if key is None or k>key:best,key,gain=i,k,v
    temp=() if best is None else (best,)
    return coord,tuple(sorted(geom+temp)),geom,temp

class BitmapIndex(BucketIndex):
    """P8. Exact coordinate maxima and uncovered accepted-block mask."""
    def __init__(self):
        super().__init__()
        self.sizes={}
        self.top={}
        self.known_mask=0
        self.temporal_scanned=0
        self.temporal_evaluated=0
        self.temporal_bound_skipped=0
        self.spatial_evaluated=0

    def sync_bitmap(self,accepted,blocks,masks):
        assert self.known<=accepted
        for i in accepted-self.known:
            self.add(i,blocks)
            self.known_mask|=1<<i
            size=masks[i].bit_count();self.sizes[i]=size
            b=blocks[i];q=b.coord
            old=self.top.get(q)
            if old is None or (size,b.t,b.h)>(self.sizes[old],blocks[old].t,blocks[old].h):
                self.top[q]=i

def select_bitmap(ledger,n,t,index):
    accepted=ledger.accepted[n];blocks=ledger.blocks;masks=ledger.masks
    index.sync_bitmap(accepted,blocks,masks)
    opts=index.options(n)
    if not opts:return None
    coord=ledger.rng[n].choice(opts);near=nearby(coord)
    cells=[(q,1 if q in near else 2) for q in radius2(coord) if q in index.top]
    # The first choice depends on full ancestry count and a coordinate-constant distance.
    a=None;key=None
    for q,d in cells:
        i=index.top[q];b=blocks[i];k=(index.sizes[i],-d,b.t,b.h)
        if key is None or k>key:a,key=i,k
    assert a is not None
    first_coord=blocks[a].coord;missing=~masks[a];best=None;key=None;gain=-1
    for q,d in cells:
        if q==first_coord or index.sizes[index.top[q]]<gain:continue
        for i in index.coords[q]:
            if index.sizes[i]<gain:continue
            index.spatial_evaluated+=1
            v=(masks[i]&missing).bit_count()
            if v<gain:continue
            b=blocks[i];k=(v,-d,b.t,b.h)
            if key is None or k>key:best,key,gain=i,k,v
    assert best is not None
    geom=(a,best);missing=~(masks[a]|masks[best]);now=t*TICK_MS/1000
    # The union of ancestor masks is ancestor-closed. If i is in that union,
    # all of its ancestors are also in the union, hence its marginal gain is zero.
    uncovered=index.known_mask&missing&~((1<<ledger.initial)-1)
    index.temporal_bound_skipped+=len(accepted)-ledger.initial-uncovered.bit_count()
    best=None;key=None;gain=0
    while uncovered:
        low=uncovered&-uncovered;uncovered^=low;i=low.bit_length()-1
        index.temporal_scanned+=1
        b=blocks[i]
        if not 0<now-b.t<=WINDOW or b.coord==coord or b.coord in near:continue
        if index.sizes[i]<gain:continue
        index.temporal_evaluated+=1
        v=(masks[i]&missing).bit_count()
        if v<gain:continue
        assert v>0
        k=(v,fcc_distance(coord,b.coord),b.t,b.h)
        if key is None or k>key:best,key,gain=i,k,v
    temp=() if best is None else (best,)
    return coord,tuple(sorted(geom+temp)),geom,temp

class LightBitmapIndex(BucketIndex):
    """P9. Minimal extra state: one accepted bitset per peer.
    No tip index, cardinality cache, or additional coordinate ranking index.
    """
    def __init__(self):
        super().__init__()
        self.known_mask=0
        self.temporal_scanned=0
        self.temporal_evaluated=0
        self.temporal_bound_skipped=0
        self.spatial_evaluated=0

    def sync_light(self,accepted,blocks):
        assert self.known<=accepted
        for i in accepted-self.known:
            self.add(i,blocks)
            self.known_mask|=1<<i

def select_light(ledger,n,t,index):
    accepted=ledger.accepted[n];blocks=ledger.blocks;masks=ledger.masks
    index.sync_light(accepted,blocks)
    opts=index.options(n)
    if not opts:return None
    coord=ledger.rng[n].choice(opts);near=nearby(coord)
    # Radius-two candidates have only two distances. Compute once per cell.
    candidates=[(i,1 if q in near else 2) for q in radius2(coord) for i in index.coords.get(q,())]
    a,_=max(candidates,key=lambda x:(masks[x[0]].bit_count(),-x[1],blocks[x[0]].t,blocks[x[0]].h))
    aq=blocks[a].coord;missing=~masks[a];best=None;key=None;gain=-1;count=0
    for i,d in candidates:
        b=blocks[i]
        if b.coord==aq:continue
        count+=1;v=(masks[i]&missing).bit_count()
        if v<gain:continue
        k=(v,-d,b.t,b.h)
        if key is None or k>key:best,key,gain=i,k,v
    assert best is not None
    index.spatial_evaluated+=count
    geom=(a,best);missing=~(masks[a]|masks[best]);now=t*TICK_MS/1000
    uncovered=index.known_mask&missing&~((1<<ledger.initial)-1)
    count=uncovered.bit_count();index.temporal_scanned+=count
    index.temporal_bound_skipped+=len(accepted)-ledger.initial-count
    best=None;key=None;gain=0;count=0
    while uncovered:
        low=uncovered&-uncovered;uncovered^=low;i=low.bit_length()-1
        b=blocks[i]
        if not 0<now-b.t<=WINDOW or b.coord==coord or b.coord in near:continue
        count+=1;v=(masks[i]&missing).bit_count()
        if v<gain:continue
        assert v>0
        k=(v,fcc_distance(coord,b.coord),b.t,b.h)
        if key is None or k>key:best,key,gain=i,k,v
    index.temporal_evaluated+=count
    temp=() if best is None else (best,)
    return coord,tuple(sorted(geom+temp)),geom,temp
