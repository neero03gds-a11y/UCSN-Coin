"""I3a2a: endpoint CPU admission before actual protocol and receive callbacks.
Reuse I01 FIFO debit semantics and I05 integer milli-units; 8 units/native
slot. Endpoint logical-to-physical mapping and proxy job prices are research
fixtures. Relay/binding/monitor CPU and batch/block jobs are not yet here.
"""
from collections import Counter, defaultdict, deque
from h3_i3a1_m1_wire import SUBTICKS
from t03_state import CPU as BASE_CPU
SCALE=1000
CAP=BASE_CPU*SCALE
POLL=4*SCALE
RECEIVE=4*SCALE
assert BASE_CPU==8

class EndpointCPU:
    def __init__(self):
        self.q=defaultdict(deque)
        self.stats=Counter()
    def add(self,n,kind,cost,fn):
        assert cost>0 and isinstance(cost,int)
        self.q[n].append([kind,cost,fn])
        self.stats["cpu_enqueued"]+=1
        self.stats["cpu_enqueued_"+kind]+=1
        self.stats["cpu_demand_msu"]+=cost
        self.stats["cpu_peak_queue"]=max(self.stats["cpu_peak_queue"],sum(map(len,self.q.values())))
    def has(self,n,kind):
        return any(job[0]==kind for job in self.q[n])
    def clear(self,n):
        q=self.q[n]
        while q:
            kind,left,_=q.popleft()
            self.stats["cpu_canceled"]+=1
            self.stats["cpu_canceled_"+kind]+=1
            self.stats["cpu_canceled_msu"]+=left
    def pending(self):
        return any(self.q.values())
    def tick(self,t,subticks=SUBTICKS):
        for sub in range(subticks):
            order=sorted(self.q)
            if order:
                offset=(t*subticks+sub)%len(order)
                order=order[offset:]+order[:offset]
            self.stats["cpu_native_ticks"]+=1
            for n in order:
                budget=CAP
                q=self.q[n]
                while budget and q:
                    job=q[0]
                    used=min(budget,job[1])
                    budget-=used;job[1]-=used
                    self.stats["cpu_used_msu"]+=used
                    self.stats["cpu_used_"+job[0]+"_msu"]+=used
                    if job[1]==0:
                        kind,_,fn=q.popleft()
                        self.stats["cpu_completed"]+=1
                        self.stats["cpu_completed_"+kind]+=1
                        fn()
                    else:
                        self.stats["cpu_partial_slots"]+=1
                self.stats["cpu_max_node_slot_msu"]=max(self.stats["cpu_max_node_slot_msu"],CAP-budget)
                assert 0<=budget<=CAP
                if q:self.stats["cpu_backlog_node_slots"]+=1
    def report(self):
        s=self.stats
        assert not self.pending()
        assert s["cpu_enqueued"]==s["cpu_completed"]+s["cpu_canceled"]
        assert s["cpu_demand_msu"]==s["cpu_used_msu"]+s["cpu_canceled_msu"]
        assert s["cpu_used_msu"]==s["cpu_used_poll_msu"]+s["cpu_used_receive_msu"]
        assert s["cpu_max_node_slot_msu"]<=CAP
        return dict(s)

def controls():
    q=EndpointCPU();out=[]
    q.add(0,"poll",CAP+1,lambda:out.append("poll"))
    q.add(0,"receive",1,lambda:out.append("receive"))
    q.add(1,"receive",CAP,lambda:out.append("other"))
    q.tick(0,1)
    assert out==["other"] and q.pending()
    q.tick(1,1)
    assert out==["other","poll","receive"]
    q.add(0,"poll",CAP+2,lambda:out.append("canceled"))
    q.tick(2,1);q.clear(0)
    s=q.report()
    assert out==["other","poll","receive"] and s["cpu_canceled_msu"]==2
    assert s["cpu_partial_slots"]==2 and s["cpu_max_node_slot_msu"]==CAP
    print("I3A2A_CPU_CONTROL",s,flush=True)
