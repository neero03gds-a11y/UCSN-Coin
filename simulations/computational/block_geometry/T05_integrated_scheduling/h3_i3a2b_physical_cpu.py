"""I3a2b: physical FIFO for endpoint and actual wire callbacks.
The cost proxies are provisional, not hardware timings. Old fixture source
address remains fixed; receives at the new alias share its physical CPU.
"""
from collections import deque
from h3_i3a2a_endpoint_cpu import EndpointCPU,CAP,SCALE
from h3_i2c2b_address_wire import SERVICE,NEW

class PhysicalCPU(EndpointCPU):
    def clear_endpoint(self,n):
        # Wallet process pause/rollback is not physical relay loss. Cancel
        # only volatile wallet work, not the shared wire/monitor queue.
        for p in (n,NEW) if n==SERVICE else (n,):
            keep=deque()
            q=self.q[p]
            while q:
                kind,left,fn=q.popleft()
                if kind not in ("poll","receive"):
                    keep.append([kind,left,fn]);continue
                self.stats["cpu_canceled"]+=1
                self.stats["cpu_canceled_"+kind]+=1
                self.stats["cpu_canceled_msu"]+=left
            self.q[p]=keep
    def report(self):
        s=self.stats
        assert not self.pending()
        assert s["cpu_enqueued"]==s["cpu_completed"]+s["cpu_canceled"]
        assert s["cpu_demand_msu"]==s["cpu_used_msu"]+s["cpu_canceled_msu"]
        assert s["cpu_used_msu"]==sum(v for k,v in s.items() if k.startswith("cpu_used_") and k!="cpu_used_msu")
        assert s["cpu_max_node_slot_msu"]<=CAP
        return dict(s)

def controls():
    q=PhysicalCPU();out=[]
    q.add(0,"wire_ingress",CAP+1,lambda:out.append("wire"))
    q.add(0,"poll",1,lambda:out.append("poll"))
    q.add(NEW,"receive",CAP+1,lambda:out.append("receive"))
    q.add(NEW,"binding",1,lambda:out.append("binding"))
    q.tick(0,1)
    assert not out
    q.clear_endpoint(SERVICE)
    q.tick(1,1)
    assert sorted(out)==["binding","wire"]
    s=q.report()
    assert s["cpu_canceled"]==2 and s["cpu_canceled_msu"]==2
    print("I3A2B_CPU_CONTROL",s,flush=True)
