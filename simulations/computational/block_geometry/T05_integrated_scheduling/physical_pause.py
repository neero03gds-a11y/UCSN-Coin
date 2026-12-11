"""Retained-state physical availability gate for shared M1.

A failed node receives no CPU work, local dispatch, transit delivery,
ledger work or port/edge service. The experimental transport retains
queued work and already-dispatched packets outside the paused node until
recovery. This is a conservative pause/recovery control, NOT a lossy
crash, durable recovery, rerouting or autonomous election protocol.
The original ClassQueue/serve_classes capacity algorithm is preserved.
"""
from collections import Counter, deque
from three_modes import serve_classes

class PhysicalPause:
    def __init__(self,node,down,up,*,enabled=True):
        if type(node) is not int or node<0 or type(down) is not int or type(up) is not int or not 0<=down<up:
            raise ValueError("invalid physical failure trace")
        self.node=node
        self.down=down
        self.up=up
        self.enabled=bool(enabled)
        self.t=-1
        self.offline=False
        self.trace=[]
        self.stats=Counter()
        self.sends=deque()
        self.transit=deque()

    def advance(self,t):
        if type(t) is not int or t<0 or t<self.t:
            raise ValueError("nonmonotonic physical clock")
        # Engine calls every tick. Reject skipped boundaries rather than
        # silently changing the shared exogenous failure trace.
        if self.enabled and any(self.t<b<t for b in (self.down,self.up)):
            raise ValueError("skipped fault boundary")
        old=self.offline
        self.t=t
        self.offline=self.enabled and self.down<=t<self.up
        if self.offline!=old:
            self.trace.append([t,"physical_down" if self.offline else "physical_up",self.node])
        return self.offline!=old

    def available(self,n):
        return not self.offline or n!=self.node

    def cpu_budget(self,n,nominal):
        if nominal<0:raise ValueError("negative CPU budget")
        return nominal if self.available(n) else 0

    def ledger_allowed(self,n):
        return self.available(n)

    def serve(self,queues,order,node_cap,edge_cap,t,dispatch):
        assert t==self.t
        # Keep the original queued packets, reservations, edges and queue
        # order intact; no transfer is performed on a disabled port.
        allowed=[e for e in order if all(self.available(n) for n in e)]
        self.stats["blocked_edge_ticks"]+=len(order)-len(allowed)
        def checked(e,item,c):
            assert all(self.available(n) for n in e)
            dispatch(e,item,c)
        tx,rx,ec,served,borrowed=serve_classes(queues,allowed,node_cap,edge_cap,t,checked)
        n=max((max(e) for e in order),default=-1)+1
        tx.extend([0]*(n-len(tx)))
        rx.extend([0]*(n-len(rx)))
        if self.offline:
            assert self.node>=n or tx[self.node]==rx[self.node]==0
            assert not any(v for e,v in ec.items() if self.node in e)
        return tx,rx,ec,served,borrowed

    def send(self,s,d,j,phase,dispatch):
        # A logical engine event may request a send at an unavailable
        # source. Retain the request; do not perform local dispatch or
        # route selection on that node. No synthetic alternate path.
        if not self.available(s):
            self.sends.append((s,d,j,phase))
            self.stats["deferred_sends"]+=1
            return False
        dispatch(s,d,j,phase)
        return True

    def arrive(self,e,pkt,dispatch):
        # The existing M1 transit record identifies the already-served
        # hop and next edge. Retain an arrival outside a paused receiver;
        # do not deliver locally or enqueue next-hop work there.
        j,phase,path,h=pkt
        assert 1<=h<=len(path)
        receiver=path[h-1][1]
        assert e==(path[h] if h<len(path) else None)
        assert e is None or e[0]==receiver
        if not self.available(receiver):
            self.transit.append((e,pkt))
            self.stats["deferred_arrivals"]+=1
            return False
        dispatch(e,pkt)
        return True

    def release(self,send,arrive):
        # Call before new tick work. A buffered arrival is released once,
        # without charging the already-served hop a second time.
        if self.offline:return
        while self.transit:
            e,pkt=self.transit.popleft()
            assert self.arrive(e,pkt,arrive)
            self.stats["released_arrivals"]+=1
        while self.sends:
            s,d,j,phase=self.sends.popleft()
            assert self.send(s,d,j,phase,send)
            self.stats["released_sends"]+=1

    def drained(self):
        return not self.sends and not self.transit

    def report(self):
        assert self.drained()
        assert self.stats["deferred_sends"]==self.stats["released_sends"]
        assert self.stats["deferred_arrivals"]==self.stats["released_arrivals"]
        return dict(self.stats,physical_trace=self.trace)
