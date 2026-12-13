"""I4a: retained-state financial actor fence, not physical node failure.

A local generation tags the original paid poll/receive callbacks.
Stopping a financial actor invalidates already queued work. USER, block,
relay and physical service remain live. Old work pays its original FIFO
charge but may not touch actor state or reassembly.
"""
from collections import Counter
from h3_i3b2_shared_user_wire import UserCPU
from h3_i3a2a_endpoint_cpu import RECEIVE

class ActorFence:
    def __init__(self,members,stats):
        self.generation={n:0 for n in members}
        self.paused=set()
        self.pending_receive=Counter()
        self.stats=stats

    def stop(self,n):
        assert n not in self.paused
        self.generation[n]+=1
        self.paused.add(n)

    def heal(self,n):
        assert n in self.paused
        self.generation[n]+=1
        self.paused.remove(n)

    def callback(self,n,kind,fn):
        assert n not in self.paused and kind in ("poll","receive")
        g=self.generation[n]
        if kind=="receive":self.pending_receive[n]+=1
        def execute():
            if kind=="receive":
                assert self.pending_receive[n]>0
                self.pending_receive[n]-=1
            if n in self.paused or g!=self.generation[n]:
                self.stats["h3_stale_"+kind]+=1
                return
            fn()
        return execute

def fence_controls():
    stats=Counter();guard=ActorFence((0,1),stats);cpu=UserCPU()
    calls=[]
    cpu.add(0,"receive",RECEIVE,guard.callback(0,"receive",lambda:calls.append("old")))
    assert guard.pending_receive[0]==1
    guard.stop(0);guard.heal(0)
    cpu.add(0,"receive",RECEIVE,guard.callback(0,"receive",lambda:calls.append("new")))
    cpu.tick(0)
    assert calls==["new"] and stats["h3_stale_receive"]==1
    assert guard.pending_receive[0]==0
    report=cpu.report()
    assert report["cpu_completed_receive"]==2
    assert report["cpu_used_receive_msu"]==2*RECEIVE
    print("I4A_ACTOR_FENCE_CONTROL_PASS",flush=True)
