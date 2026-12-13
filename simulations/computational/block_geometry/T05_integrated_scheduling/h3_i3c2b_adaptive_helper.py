"""I3c2b: local-backlog helper delegation with bounded paid fallback.

Replay-only, no financial authority transfer. A matched burst exercises
owner FIFO pressure. Transport fault injector drops selected task frames
and delays selected reply frames after native service; not physical node
outage or a new reliability protocol. All thresholds are research toggles.
"""
from collections import deque,Counter
from dataclasses import replace
import heapq
from h3_i3c2a_address_safe_helper import SafeHelperWire
from h3_i3c2a_stateless_helper import (SEND,WORK,RETURN,task,result,seal,sha,
    open_frame,valid_result,verify_request)
from h3_i3b2_shared_user_wire import UserWire,USER_INGRESS
from run_h3_l2_integrated_i2c1 import old

TIMEOUT=80
MAX_PENDING=4
MIN_BACKLOG=USER_INGRESS

def should_delegate(backlog,pending):
    return backlog>=MIN_BACKLOG and pending<MAX_PENDING

class AdaptiveHelperWire(SafeHelperWire):
    def __init__(self,*args,adaptive=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.adaptive=adaptive
        assert not adaptive or self.helper
        self.deadlines={};self.expiring=set();self.fault={};self.replies=set()
        # Identical added offered workload for all three arms. Reuse exact
        # original signed request zero; unique transport serial per replay.
        plan=list(self.user_due)
        first=[x[2] for x in plan if x[0]==0]
        assert len(first)==len(old.MEMBERS)
        serial=max(x[1] for x in plan)
        for t in (180,400):
            for _ in range(24):
                for q in first:
                    serial+=1
                    plan.append((t,serial,replace(q,serial=serial)))
        self.user_due=deque(sorted(plan,key=lambda x:(x[0],x[1])))
        self.user_expected=len(plan)

    def arrive_user(self,p,a,b):
        if not self.adaptive:
            return super().arrive_user(p,a,b)
        if p.index+1!=len(p.path)-1 or not self.durable_duplicate(b,p.raw):
            return UserWire.arrive_user(self,p,a,b)
        assert self.user_sent[p.serial]==(p.raw,p.path) and p.serial not in self.user_delivered
        assert p.path[p.index:p.index+2]==(a,b)
        backlog=sum(left for _,left,_ in self.cpu.q[b])
        outstanding=[h for j,(n,h,_) in self.helper_jobs.items() if n==b and j not in self.helper_done]
        self.stats["adaptive_eligible"]+=1
        if not should_delegate(backlog,len(outstanding)):
            self.stats["adaptive_local"]+=1
            return UserWire.arrive_user(self,p,a,b)
        # Owner-local queue and outstanding-task counts only. No remote
        # backlog oracle, extra telemetry or direct remote state access.
        h=min(self.helper_peers[b],key=lambda h:(outstanding.count(h),len(self.queues[b,h]),h))
        j=p.serial
        assert j not in self.helper_jobs
        self.helper_jobs[j]=(b,h,p.raw)
        self.deadlines[j]=self.now+TIMEOUT
        self.helper_by_owner[b]+=1
        self.fault[j]={1:"wrong",2:"drop",3:"late"}.get(self.helper_by_owner[b],"none")
        self.stats["helper_jobs"]+=1
        self.stats["adaptive_backlog_msu"]+=backlog
        self.stats["adaptive_peak_pending"]=max(self.stats["adaptive_peak_pending"],len(outstanding)+1)
        self.cpu.add(b,"helper_send",SEND,lambda:self.send_helper(task(b,h,j,p.raw)))

    def dispatch_helper(self,e,p,t):
        if not self.adaptive:
            return super().dispatch_helper(e,p,t)
        # Fixture transport fault applied only after charged native dispatch.
        v=open_frame(p.frame,*e)
        assert v is not None
        j=v["job"];kind=v["kind"]
        self.stats["helper_served_frames"]+=1
        self.stats["helper_hop_bytes"]+=len(p.frame)
        if kind=="task" and self.fault[j]=="drop":
            self.stats["helper_dropped_task"]+=1
            return
        delay=1
        if kind=="result" and self.fault[j]=="late":
            delay=max(1,self.deadlines[j]+1-t)
            self.stats["helper_delayed_result"]+=1
        self.helper_serial+=1
        heapq.heappush(self.helper_flight,(t+delay,self.helper_serial,e,p.frame))

    def finish(self,j,local):
        assert j not in self.helper_done and j not in self.user_delivered
        n,h,original=self.helper_jobs[j]
        if local:
            assert self.nodes[n].admit_user(original)=="duplicate"
            self.stats["helper_fallback"]+=1
        else:
            assert self.durable_duplicate(n,original)
            self.stats["helper_valid_results"]+=1
        self.user_delivered.add(j);self.helper_done.add(j)
        self.stats["user_duplicate"]+=1
        self.stats["user_arrivals"]+=1
        self.stats["user_arrival_bytes"]+=len(original)

    def expire(self,j):
        assert j in self.expiring and j not in self.helper_done
        self.finish(j,True)
        self.stats["helper_timeout_completed"]+=1

    def schedule_blocks(self,t):
        if self.adaptive:
            # Timer scans local pending tasks; fallback itself uses shared
            # owner CPU. No free local verification or double completion.
            for j in sorted(self.helper_jobs.keys()-self.helper_done-self.expiring):
                if t>=self.deadlines[j]:
                    self.expiring.add(j)
                    n,_,_=self.helper_jobs[j]
                    self.cpu.add(n,"helper_timeout",USER_INGRESS,lambda j=j:self.expire(j))
                    self.stats["helper_timeout_scheduled"]+=1
        super().schedule_blocks(t)

    def receive_helper(self,e,raw):
        if not self.adaptive:
            return super().receive_helper(e,raw)
        a,b=e;v=open_frame(raw,a,b);assert v is not None
        j=v["job"]
        if v["kind"]=="task":
            request=bytes.fromhex(v["input"])
            assert v==task(a,b,j,request) and j not in self.helper_worked
            valid=verify_request(request)
            self.helper_worked.add(j);self.stats["helper_verified"]+=1
            reply=result(a,b,j,sha(request),valid)
            if self.fault[j]=="wrong":
                reply["digest"]="0"*64
                self.stats["helper_injected_wrong_result"]+=1
            self.send_helper(reply)
            return
        assert v["kind"]=="result" and j in self.helper_jobs and j not in self.replies
        n,h,original=self.helper_jobs[j]
        assert (a,b)==(h,n)
        self.replies.add(j)
        if j in self.helper_done or j in self.expiring:
            self.stats["helper_late_ignored"]+=1
            return
        if self.now>=self.deadlines[j]:
            # Timer will enqueue the local fallback on the next tick.
            self.stats["helper_late_ignored"]+=1
            return
        if valid_result(raw,n,h,j,original) and self.durable_duplicate(n,original):
            self.finish(j,False)
        else:
            # RETURN is already a paid full verification callback.
            self.stats["helper_bad_result"]+=1
            self.finish(j,True)

    def report_helper(self,cpu):
        if not self.adaptive:
            return super().report_helper(cpu)
        s=self.stats;n=len(self.helper_jobs);w=len(self.helper_worked)
        assert n>0 and set(self.helper_jobs)==self.helper_done
        assert self.helper_worked==self.replies
        assert n==s["helper_jobs"]==w+s["helper_dropped_task"]
        assert w==s["helper_verified"]
        assert n==s["helper_valid_results"]+s["helper_fallback"]
        assert s["helper_fallback"]==s["helper_bad_result"]+s["helper_timeout_completed"]
        assert s["helper_timeout_scheduled"]==s["helper_timeout_completed"]==len(self.expiring)
        assert s["adaptive_eligible"]==s["adaptive_local"]+n
        assert s["adaptive_peak_pending"]<=MAX_PENDING
        assert s["adaptive_backlog_msu"]>=n*MIN_BACKLOG
        assert s["helper_served_frames"]==s["helper_native_service"]==n+w
        assert s["helper_hop_bytes"]==self.helper_expected_bytes
        for k,count,cost in (("send",n,SEND),("work",w,WORK),("return",w,RETURN),
                             ("timeout",len(self.expiring),USER_INGRESS)):
            assert cpu["cpu_completed_helper_"+k]==count
            assert cpu["cpu_used_helper_"+k+"_msu"]==count*cost

def adaptive_controls():
    assert not should_delegate(0,0)
    assert should_delegate(MIN_BACKLOG,0)
    assert not should_delegate(MIN_BACKLOG,MAX_PENDING)
    print("I3C2B_BACKLOG_CONTROL_PASS",flush=True)
