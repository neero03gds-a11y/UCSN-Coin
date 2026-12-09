from pathlib import Path
p=Path(__file__).parent
s=(p/'t041_sim.py').read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
replace('from holdbook import HoldBook,reference_cancelled','from holdbook import HoldBook,reference_cancelled\nfrom ledger_stage import Ledger,PHASE_BASE')
replace('def run(seed,model,policy,profile):','def run(seed,model,policy,profile,ledger_mode="none"):')
replace('    plans=Counter();t=0','    plans=Counter();t=0\n    chain=Ledger(ledger_mode,seed,base,txs,lambda *a:send(*a)) if ledger_mode!="none" else None\n    state_complete_t=None')
replace('        sent+=1;detours+=len(p)>len(ps[0]);dem[rp(s,d)]+=1;flow[(s,d)]+=1','        sent+=1;detours+=len(p)>len(ps[0]);dem[rp(s,d)]+=1;flow[(s,d)]+=1\n        if phase>=PHASE_BASE:chain.block_messages+=1')
replace('        nonlocal late_receipts\n        if phase==1','        nonlocal late_receipts\n        if phase>=PHASE_BASE:chain.receive(j,phase,t);return\n        if phase==1')
replace('        if ok:success+=1','        if ok:\n            success+=1\n            if chain:chain.settled(j,t)')
replace('        if t>=horizon and completed==total and pending is None:break','        if completed==total and state_complete_t is None:state_complete_t=t\n        if t>=horizon and completed==total and pending is None and (not chain or chain.finished()):break')
replace('        peak_cpu=max(peak_cpu','        if chain:chain.propose(t,completed==total)\n        peak_cpu=max(peak_cpu')
replace('                assert reserved[e]>=0','                if phase>=PHASE_BASE:chain.hop_packets+=1\n                assert reserved[e]>=0')
replace('    return dict(**extra,','    ledger_metrics=chain.metrics(horizon,t,success) if chain else dict(ledger="none")\n    return dict(**ledger_metrics,state_drain_ms=max(0,state_complete_t-horizon)*TICK_MS,**extra,')
(p/'integrated_sim.py').write_text(s)
