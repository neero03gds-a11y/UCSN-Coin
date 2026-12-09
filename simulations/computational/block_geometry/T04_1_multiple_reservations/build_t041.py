#!/usr/bin/env python3
"""Generate T04.1 from preserved T04 engine. Baseline, schedule-only, single and multi holds."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'t04_reserve.py').read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,(a[:80],s.count(a))
    s=s.replace(a,b)
replace('import argparse,csv,itertools,random,time,statistics','import argparse,csv,itertools,random,time,statistics,heapq\nfrom holdbook import HoldBook,reference_cancelled')
replace("POLICIES=('gated_links','reserve')","POLICIES=('gated_links','parallel','reserve','multi','reserve_fault','multi_fault','reserve_fault_long','multi_fault_long')")
replace("    staged=policy=='reserve'", "    staged=policy!='gated_links'; holding=staged and policy!='parallel'; multi=policy.startswith('multi'); fault='_fault' in policy\n    TTL=100 if policy.endswith('_long') else 40;FAIL_DELAY=2 # 400/1000 ms lease, 20 ms modeled external rejection after authorization")
replace('    held=[0]*W;held_total=peak_held=0;auth=[None]*total;auth_at=[None]*total;auth_lats=[];hold_lats=[];auth_cut=0;held_cut=0;peak_holds=active_holds=0', '''    book=HoldBook(bal);auth=[None]*total;auth_at=[None]*total;auth_lats=[];hold_lats=[];auth_cut=0;held_cut=0
    cancels={};timers=[];waiting=set();sender_next={};failed_late=late_receipts=0;released_lats=[];abort_lats=[];cancel_amount=0;cancel_ages=defaultdict(list)
    # Same exogenous target set for paired fault policies; the event occurs only after a funded authorization.
    fault_ids={j for j in range(total) if random.Random(seed*1000003+j*7919).random()<.05} if fault else set()''')
start=s.index('    def ready(j):');end=s.index('    def dispatch_inputs',start)
s=s[:start]+'''    def ready(j):
        if done[j]:return
        if staged:
            so,ro=dests[j]
            for k,n in enumerate((so,ro)):
                bit=1<<k;pred=prev[j][k]
                if not role_inputs[j]&bit or role_started[j]&bit:continue
                eligible=pred<0 or done[pred]
                if k==0 and multi and not eligible:
                    _,w,_,a,f,u,_=txs[j]
                    # No uncommitted incoming funds. Consecutive outgoing authorizations
                    # can overlap, in order, if currently free funds cover the next debit.
                    eligible=txs[pred][1]==w and auth[pred] is not None and book.available(w)>=a+f+u
                    if not eligible:waiting.add(j)
                if eligible:
                    if k==0:waiting.discard(j)
                    role_started[j]|=bit;add_cpu(n,j,3+k,4)
            started[j]=role_started[j]==3
            if started[j] and role_done[j]==3 and receipts[j]==0 and deps[j]==0:commit(j)
            return
        if deps[j] or inputs[j] or started[j]:return
        started[j]=True;so,ro=dests[j];debit=12-PRE if split else 12;credit=4
        if so==ro:add_cpu(so,j,1,debit+credit)
        else:add_cpu(so,j,1,debit);add_cpu(ro,j,1,credit)
'''+s[end:]
replace('    def receive(j,phase):\n        if phase==0:', '    def receive(j,phase):\n        nonlocal late_receipts\n        if phase==1 and j in cancels:late_receipts+=1\n        if phase==0:')
replace('            if receipts[j]==0:commit(j)', '            if receipts[j]==0:\n                if staged:ready(j)\n                else:commit(j)')
start=s.index('    def stage_finish');end=s.index('    def estimate',start)
s=s[:start]+'''    def release(j,reason):
        nonlocal cancel_amount
        row=book.release(j,reason)
        if row is not None:
            w,a,when=row;released_lats.append(t-when)
            if reason!='settled':\n                cancel_amount+=a;abort_lats.append(t-when);cancel_ages[reason].append(t-when)\n                assert t-when==(TTL if reason=='expired' else FAIL_DELAY)
        return row
    def cancel(j,reason):
        if j not in book.active:return
        assert not done[j] and j not in cancels
        cancels[j]=reason;assert release(j,reason) is not None
        ready(j)
    def stage_finish(n,j,kind):
        bit=1<<(kind-3);assert not role_done[j]&bit;role_done[j]|=bit
        if kind==3:
            born,w,d,a,f,u,_=txs[j];assert auth[j] is None
            k=a+f+u;pred=prev[j][0]
            if not multi:assert book.held[w]==0
            ok=book.available(w)>=k
            # Insufficient funds are only decided after all earlier wallet operations commit.
            if not ok:assert pred<0 or done[pred],(j,pred)
            auth[j]=ok;auth_at[j]=t;auth_lats.append(t-born)
            if holding and ok:
                assert book.reserve(j,w,k,t)
                if fault:
                    heapq.heappush(timers,(t+TTL,j,'expired'))
                    if j in fault_ids:heapq.heappush(timers,(t+FAIL_DELAY,j,'failed'))
            if multi and j in sender_next:ready(sender_next[j])
        if dests[j][0]!=dests[j][1] or role_done[j]==3:send(n,txs[j][6],j,1)
    def commit(j):
        nonlocal completed,success,fees,ops,vol,failed_late
        born,w,d,a,f,u,_=txs[j];assert started[j] and not done[j] and not deps[j] and not inputs[j]
        k=a+f+u;ok=j not in cancels and bal[w]>=k
        if not fault:assert ok==ref[1][j],(seed,model,policy,profile,j)
        if staged:
            assert role_done[j]==3 and auth[j] is not None and auth_at[j] is not None and receipts[j]==0
            if j in cancels:
                assert holding and auth[j] and j not in book.active and book.terminal[j]==cancels[j]
                failed_late+=1
            else:
                assert auth[j]==ok,(policy,j,auth[j],ok,book.available(w),bal[w],k)
                if holding and ok:
                    assert j in book.active and book.active[j][:2]==(w,k)
                    release(j,'settled');hold_lats.append(t-auth_at[j])
                else:assert j not in book.active
        if ok:bal[w]-=k;bal[d]+=a;fees+=f;ops+=u;vol+=a
        book.check_wallet(w);book.check_wallet(d)
        assert bal[w]>=0;outcomes[j]=ok;done[j]=True;completed+=1;lat.append(t-born)
        if ok:success+=1
        for c in children.pop(j,[]):deps[c]-=1;assert deps[c]>=0;ready(c)
'''+s[end:]
replace('        old_transit=transit;transit=[]','''        # Lease boundary wins a tie with an arriving commit receipt. A late receipt
        # drains normally, but can never revive a released reservation.
        while timers and timers[0][0]<=t:
            due,j,reason=heapq.heappop(timers);cancel(j,reason)
        old_transit=transit;transit=[]''')
replace('held_cut=held_total','held_cut=book.total')
replace('                prev[j]=(last[s],last[d]);ps=', '''                prev[j]=(last[s],last[d]);pred=last[s]
                if multi and pred>=0 and txs[pred][1]==s:sender_next[pred]=j
                ps=''')
replace('        for k in range(N):\n            n=(k+t)%N;budget=CPU','''        # Retry deferred authorizations when earlier holds settle or are released.
        for j in sorted(waiting):ready(j)
        for k in range(N):
            n=(k+t)%N;budget=CPU''')
replace('    assert sent==delivered and cpu_used==16*total and sum(bal)+fees+ops==sum(initial) and digest(bal,outcomes,fees,ops,vol)==expected\n    assert not any(held) and held_total==active_holds==0\n    if staged:assert all(a is not None for a in auth) and sum(auth)==success and len(hold_lats)==success', '''    if fault:expected=digest(*reference_cancelled(initial,txs,cancels))
    assert sent==delivered and cpu_used==16*total and sum(bal)+fees+ops==sum(initial) and digest(bal,outcomes,fees,ops,vol)==expected
    book.check_empty();assert not waiting
    if staged:assert all(a is not None for a in auth) and sum(auth)==success+len(cancels)
    if holding:assert len(hold_lats)==success and book.created==success+len(cancels) and failed_late==len(cancels)
    else:assert book.created==0 and not cancels
    assert book.released['failed']==sum(x=='failed' for x in cancels.values()) and book.released['expired']==sum(x=='expired' for x in cancels.values())''')
replace('peak_held_units=peak_held,held_cut_units=held_cut,peak_holds=peak_holds,final_held_units=held_total','''peak_held_units=book.peak_total,held_cut_units=held_cut,peak_holds=book.peak_count,final_held_units=book.total,holds_created=book.created,peak_holds_per_wallet=book.peak_wallet,multi_holds_created=book.multi_created,multi_wallets=len(book.multi_wallets),expired=book.released['expired'],failed=book.released['failed'],insufficient=total-success-len(cancels),cancel_released_units=cancel_amount,cancelled_finalization_attempts=failed_late,late_receipts=late_receipts,expired_release_max_ms=max(cancel_ages['expired'],default=0)*TICK_MS,failed_release_max_ms=max(cancel_ages['failed'],default=0)*TICK_MS,release_p95_ms=p95(released_lats)*TICK_MS if released_lats else '',abort_release_p95_ms=p95(abort_lats)*TICK_MS if abort_lats else '',fault_targets=len(fault_ids),fault_ttl_ms=TTL*TICK_MS if fault else 0,cancelled_ids=repr(sorted(cancels.items()))''')
(p/'t041_sim.py').write_text(s)
