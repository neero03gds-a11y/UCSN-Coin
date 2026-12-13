"""I3c3a: deterministic regional USER shortcut lifecycle on shared M1.

Scoped first integration of the DNET growth idea, not the original
CostGrowthGate port or general open routing. Candidate links use the real
FCC REG assignment and previously observed paid source offers. Only new
USER paths can use shortcuts. Stable graph, BLOCK tree, SYSTEM generation
and helper authority stay unchanged. Setup/retirement CPU at both endpoints
is modeled, but setup handshake bytes and physical link availability are not.
"""
from collections import defaultdict,deque
from dataclasses import replace
from h3_i3c2b_adaptive_helper import AdaptiveHelperWire
from h3_i3b2_shared_user_wire import UserWire
from t01_multipath import REG,EDGE_CAP
from h3_i3a1_m1_wire import SUBTICKS,NODE_CAP

WINDOW=32
IDLE=32
SETUP=4000
RETIRE=2000
# Proxy hurdle expressed as saved native hops (cost + time), not currency.
HURDLE=8

def candidate(path,offers,local_depth):
    s,d=path[0],path[-1]
    return REG[s]!=REG[d] and len(path)>2 and offers*(len(path)-2)>HURDLE and local_depth<NODE_CAP*SUBTICKS

class RegionalWire(AdaptiveHelperWire):
    def __init__(self,*args,regional=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.regional=regional
        self.original_block_edges=frozenset(self.block_edges)
        self.original_system_edges=frozenset(self.edges)
        self.observed=defaultdict(deque)
        self.links={}
        self.reserved={}
        self.last_use={}
        self.regional_original_hops=0
        self.regional_original_bytes=0
        # Matched post-burst train: setup callbacks may finish only after
        # the initial burst has left the owner FIFO. Exercise actual use
        # with later offers, without selecting on future arrival knowledge.
        plan=list(self.user_due)
        first=[x[2] for x in plan if x[0]==0]
        serial=max(x[1] for x in plan)
        for t in (190,200,210,410,420,430):
            for _ in range(6):
                for q in first:
                    serial+=1
                    plan.append((t,serial,replace(q,serial=serial)))
        self.user_due=deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_expected=len(plan)

    def submit_block(self,s,d,raw):
        assert (s,d) in self.original_block_edges
        super().submit_block(s,d,raw)

    def complete_open(self,e):
        assert self.links[e]=="opening"
        assert e not in self.original_block_edges and e not in self.original_system_edges
        self.links[e]="open"
        # This set is the native scheduler's physical edge registry; the
        # original BLOCK tree still only sends on original graph edges.
        self.block_edges.add(e)
        self.last_use[e]=self.now
        self.stats["regional_opened"]+=1

    def start_open(self,e):
        assert self.links[e]=="opening"
        self.cpu.add(e[1],"regional_setup_rx",SETUP,lambda e=e:self.complete_open(e))

    def complete_retire(self,e):
        assert self.links[e]=="draining" and not self.reserved[e]
        assert not self.user_queue[e] and not self.queues[e] and not self.block_queue[e]
        assert e in self.block_edges and e not in self.original_block_edges
        self.block_edges.remove(e)
        del self.links[e];del self.last_use[e];del self.reserved[e]
        self.stats["regional_retired"]+=1

    def start_retire(self,e):
        assert self.links[e]=="draining" and not self.reserved[e]
        self.cpu.add(e[1],"regional_retire_rx",RETIRE,lambda e=e:self.complete_retire(e))

    def submit_user(self,p):
        s,d=p.path[0],p.path[-1];e=(s,d)
        self.regional_original_hops+=len(p.path)-1
        self.regional_original_bytes+=len(p.raw)*(len(p.path)-1)
        if self.regional and e not in self.original_block_edges and e not in self.original_system_edges:
            q=self.observed[e]
            while q and q[0]<self.now-WINDOW:q.popleft()
            q.append(self.now)
            local_depth=sum(len(self.user_queue[a,b]) for a,b in self.original_block_edges if a==s)
            if e not in self.links and candidate(p.path,len(q),local_depth):
                # No global remote backlog or future workload. Each
                # directed link competes for unchanged source/dest ports.
                self.links[e]="opening";self.reserved[e]=set()
                self.stats["regional_open_requested"]+=1
                self.cpu.add(s,"regional_setup_tx",SETUP,lambda e=e:self.start_open(e))
            if self.links.get(e)=="open" and len(self.user_queue[e])<EDGE_CAP*SUBTICKS:
                assert p.serial not in self.reserved[e] and len(p.path)>2
                self.reserved[e].add(p.serial)
                self.last_use[e]=self.now
                self.stats["regional_used"]+=1
                self.stats["regional_saved_hops"]+=len(p.path)-2
                self.stats["regional_saved_bytes"]+=len(p.raw)*(len(p.path)-2)
                self.stats["regional_peak_reserved"]=max(self.stats["regional_peak_reserved"],len(self.reserved[e]))
                p=replace(p,path=e)
        return super().submit_user(p)

    def arrive_user(self,p,a,b):
        e=(a,b)
        if e in self.links and p.serial in self.reserved[e]:
            assert p.path==e and p.index==0 and self.links[e] in ("open","draining")
            self.reserved[e].remove(p.serial)
            self.last_use[e]=self.now
            self.stats["regional_delivered"]+=1
        return super().arrive_user(p,a,b)

    def schedule_blocks(self,t):
        if self.regional:
            for e in sorted(self.links):
                if self.links[e]=="open" and t-self.last_use[e]>=IDLE:
                    if self.reserved[e] or self.user_queue[e]:
                        self.stats["regional_retire_deferred"]+=1
                        continue
                    self.links[e]="draining"
                    self.stats["regional_retire_requested"]+=1
                    self.cpu.add(e[0],"regional_retire_tx",RETIRE,lambda e=e:self.start_retire(e))
        super().schedule_blocks(t)

    def pending(self):
        return super().pending() or bool(self.links)

    def check_user(self,cpu):
        super().check_user(cpu)
        s=self.stats
        assert not self.links and not self.reserved
        assert set(self.block_edges)==self.original_block_edges
        assert set(self.edges)==self.original_system_edges
        assert s["user_expected_hops"]+s["regional_saved_hops"]==self.regional_original_hops
        assert s["user_expected_hop_bytes"]+s["regional_saved_bytes"]==self.regional_original_bytes
        s["regional_original_hops"]=self.regional_original_hops
        s["regional_original_bytes"]=self.regional_original_bytes
        if not self.regional:
            assert not s["regional_opened"] and not s["regional_used"]
            return
        assert s["regional_open_requested"]==s["regional_opened"]==s["regional_retire_requested"]==s["regional_retired"]
        assert s["regional_delivered"]==s["regional_used"]
        for k,cost in (("setup_tx",SETUP),("setup_rx",SETUP),("retire_tx",RETIRE),("retire_rx",RETIRE)):
            assert cpu.get("cpu_completed_regional_"+k,0)==s["regional_opened"]
            assert cpu.get("cpu_used_regional_"+k+"_msu",0)==s["regional_opened"]*cost

def regional_controls():
    assert REG[40]!=REG[0]
    assert not candidate((40,10,0),1,0)
    assert candidate((40,10,0),HURDLE+1,0)
    assert not candidate((40,10,0),HURDLE+1,NODE_CAP*SUBTICKS)
    assert not candidate((40,0),HURDLE+1,0)
    print("I3C3A_REGIONAL_POLICY_CONTROL_PASS",flush=True)
