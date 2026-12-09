#!/usr/bin/env python3
"""Generate first T04 staged-reservation pilot from byte-preserved T03.2."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'t03c_adaptive.py').read_text()
def replace(a,b):
    global s
    assert s.count(a)==1, a[:80]
    s=s.replace(a,b)
replace("POLICIES=('baseline','split_local','adaptive','learn','learn_links','gated_links')", "POLICIES=('gated_links','reserve')")
replace("def run(seed,model,policy,profile):\n    start=", "def run(seed,model,policy,profile):\n    staged=policy=='reserve'\n    start=")
replace("learned=policy in ('learn','learn_links','gated_links');rewire=policy in ('learn_links','gated_links');split=policy!='baseline';share=policy in ('adaptive','learn','learn_links','gated_links');gate=Gate(mob) if policy=='gated_links' else None", "learned=rewire=split=share=True;gate=Gate(mob)")
replace("    cpuq=[deque() for _ in range(N)]", "    prev=[None]*total;role_inputs=[0]*total;role_started=[0]*total;role_done=[0]*total\n    held=[0]*W;held_total=peak_held=0;auth=[None]*total;auth_at=[None]*total;auth_lats=[];hold_lats=[];auth_cut=0;held_cut=0;peak_holds=active_holds=0\n    cpuq=[deque() for _ in range(N)]")
replace("offset=(j*31+phase*7+s)%len(ps)","offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps)")
replace("    def ready(j):\n        if deps[j] or inputs[j] or started[j]:return", """    def ready(j):
        if staged:
            so,ro=dests[j]
            for k,n in enumerate((so,ro)):
                bit=1<<k;pred=prev[j][k]
                if role_inputs[j]&bit and not role_started[j]&bit and (pred<0 or done[pred]):
                    role_started[j]|=bit;add_cpu(n,j,3+k,4)
            started[j]=role_started[j]==3
            return
        if deps[j] or inputs[j] or started[j]:return""")
replace("        for d in sorted(set(dests[j])):send(n,d,j,0)","""        if staged:
            so,ro=dests[j]
            for d in sorted(set(dests[j])):send(n,d,j,3 if d==so else 4)
        else:
            for d in sorted(set(dests[j])):send(n,d,j,0)""")
replace("        elif phase==2:add_cpu(helper[j],j,2,PRE,True)","""        elif phase in (3,4):
            inputs[j]-=1;assert inputs[j]>=0
            role_inputs[j]|=(3 if dests[j][0]==dests[j][1] else 1<<(phase-3));ready(j)
        elif phase==2:add_cpu(helper[j],j,2,PRE,True)""")
replace("    def commit(j):\n        nonlocal completed,success,fees,ops,vol", """    def stage_finish(n,j,kind):
        nonlocal held_total,peak_held,peak_holds,active_holds
        bit=1<<(kind-3);assert not role_done[j]&bit;role_done[j]|=bit
        if kind==3:
            born,s,d,a,f,u,_=txs[j];assert auth[j] is None
            assert held[s]==0 # ordered predecessor must commit before next debit authorization
            k=a+f+u;ok=bal[s]-held[s]>=k;auth[j]=ok;auth_at[j]=t;auth_lats.append(t-born)
            if ok:
                held[s]+=k;held_total+=k;active_holds+=1
                assert 0<=held[s]<=bal[s]
                peak_held=max(peak_held,held_total);peak_holds=max(peak_holds,active_holds)
        if dests[j][0]!=dests[j][1] or role_done[j]==3:send(n,txs[j][6],j,1)
    def commit(j):
        nonlocal completed,success,fees,ops,vol,held_total,active_holds""")
replace("        ok=bal[s]>=a+f+u;assert ok==ref[1][j],(seed,model,policy,profile,j)","""        ok=bal[s]>=a+f+u;assert ok==ref[1][j],(seed,model,policy,profile,j)
        if staged:
            assert role_done[j]==3 and auth[j]==ok and auth_at[j] is not None
            if ok:
                k=a+f+u;assert held[s]==k
                held[s]-=k;held_total-=k;active_holds-=1;hold_lats.append(t-auth_at[j])
            else:assert held[s]==0""")
replace("        if t==horizon:completed_cut=completed;success_cut=success;cpu_cutoff=cpu_used", "        if t==horizon:\n            completed_cut=completed;success_cut=success;cpu_cutoff=cpu_used;auth_cut=sum(a is not None for a in auth);held_cut=held_total")
replace("                ps={last[s],last[d]}-{-1};ps={p for p in ps if not done[p]};deps[j]=len(ps)", "                prev[j]=(last[s],last[d]);ps={last[s],last[d]}-{-1};ps={p for p in ps if not done[p]};deps[j]=len(ps)")
replace("                    if kind==2:dispatch_inputs(j,n)\n                    else:send(n,txs[j][6],j,1)", "                    if kind==2:dispatch_inputs(j,n)\n                    elif kind in (3,4):stage_finish(n,j,kind)\n                    else:send(n,txs[j][6],j,1)")
replace("    region_cpu=[sum(cpu_busy[n] for n in ns) for ns in GROUPS]", "    assert not any(held) and held_total==active_holds==0\n    if staged:assert all(a is not None for a in auth) and sum(auth)==success and len(hold_lats)==success\n    region_cpu=[sum(cpu_busy[n] for n in ns) for ns in GROUPS]")
replace("return dict(**extra,seed=seed", "return dict(**extra,authorized_cut=auth_cut,authorization_p95_ms=p95(auth_lats)*TICK_MS if auth_lats else '',hold_p95_ms=p95(hold_lats)*TICK_MS if hold_lats else '',peak_held_units=peak_held,held_cut_units=held_cut,peak_holds=peak_holds,final_held_units=held_total,seed=seed")
(p/'t04_reserve.py').write_text(s)
