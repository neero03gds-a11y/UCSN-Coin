#!/usr/bin/env python3
"""Generate v0.12 from the unmodified v0.11 source. No consensus change."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent
s=(root/'integrated_sim.py').read_text()
assert hashlib.sha1(b'blob '+str(len(s.encode())).encode()+b'\0'+s.encode()).hexdigest()=='b4112ec3dd0b7c3ffef09534aca5c1733223fbe6'
def replace(a,b):
    global s
    assert s.count(a)==1, a[:80]
    s=s.replace(a,b,1)
replace('port_factor=4.,dedup=False):','port_factor=4.,dedup=False,propagation="pull",request_timeout=8.):')
replace('    assert n==16,','    assert propagation in ("push","pull") and request_timeout>0\n    assert n==16,')
replace('    block_pending={};dedup_count=dedup_bytes=0', '''    block_pending={};dedup_count=dedup_bytes=0
    # Per-receiver block acquisition: only locally received advertisements are used.
    # One outstanding logical request per block, with bounded exponential timeout.
    donors=[defaultdict(set) for _ in range(n)]
    requested=[{} for _ in range(n)]; request_tries=[defaultdict(int) for _ in range(n)]
    request_serial=0; pull_requests=pull_timeouts=0; redundant_blocks=0
    block_receipts=[]; last_network=0.; frontier_sizes=[]; parent_counts=[]''')
replace('    def receive_block(t,i,k,src):\n        if k in seen[i]:return\n        seen[i].add(k);cache[i]=None;b=blocks[k]\n        for v in sorted(net[i]):\n            if v!=src:transmit(t,\'block\',i,v,k,b.size)', '''    def ask(t,i,k,previous=-1):
        nonlocal request_serial,pull_requests
        if k in seen[i] or not online[i]:return
        old=requested[i].get(k)
        if old is not None:
            if online[old[0]] and old[0] in net[i]:return
            requested[i].pop(k,None)
        candidates=sorted(v for v in donors[i][k] if online[v] and v in net[i])
        if not candidates:return
        v=next((x for x in candidates if x!=previous),candidates[0])
        request_serial+=1;token=request_serial;request_tries[i][k]+=1
        requested[i][k]=(v,token);pull_requests+=1
        transmit(t,'request',i,v,k,40)
        delay=min(64.,request_timeout*2**min(3,request_tries[i][k]-1))
        push(t+delay,'pull_timeout',i,(k,token))
    def advertise_received(t,i,ids,src):
        for k in ids:
            if k not in seen[i]:
                donors[i][k].add(src);ask(t,i,k)
    def receive_block(t,i,k,src):
        nonlocal redundant_blocks
        if k in seen[i]:
            if src>=0:redundant_blocks+=1
            return
        seen[i].add(k);cache[i]=None;b=blocks[k]
        if src>=0:block_receipts.append(t-b.t)
        requested[i].pop(k,None);donors[i].pop(k,None);request_tries[i].pop(k,None)
        for v in sorted(net[i]):
            if v!=src:
                if propagation=='pull':transmit(t,'announce',i,v,k,40)
                else:transmit(t,'block',i,v,k,b.size)''')
replace("        if kind=='packet':\n            msg,payload,gu,gv,eg=data", """        if kind=='pull_timeout':
            k,token=data;old=requested[i].get(k)
            if old is not None and old[1]==token and k not in seen[i]:
                pull_timeouts+=1;requested[i].pop(k,None);ask(t,i,k,old[0])
            continue
        if kind=='packet':
            last_network=t
            msg,payload,gu,gv,eg=data""")
replace("            elif msg=='inventory':\n                # Request missing blocks via neighbor's inventory. Send known blocks absent there.\n                for b in sorted(seen[i]-set(payload),key=lambda b:(blocks[b].depth,b)):\n                    transmit(t,'block',i,src,b,blocks[b].size)", """            elif msg=='announce':advertise_received(t,i,(payload,),src)
            elif msg=='request':
                if payload in seen[i]:transmit(t,'block',i,src,payload,blocks[payload].size)
            elif msg=='inventory':
                if propagation=='pull':
                    advertise_received(t,i,payload,src)
                else:
                    for b in sorted(seen[i]-set(payload),key=lambda b:(blocks[b].depth,b)):
                        transmit(t,'block',i,src,b,blocks[b].size)""")
replace('                inventory(t,i)\n            continue','                inventory(t,i)\n                if propagation=="pull":\n                    for k in sorted(donors[i]):ask(t,i,k)\n            continue')
replace('            f=frontier(coords,blocks);options=sorted(f)', '            f=frontier(coords,blocks);options=sorted(f);frontier_sizes.append(len(options))')
replace('        b=make_block(blocks,t,coord,parents,tx,nonce);','        parent_counts.append(len(parents))\n        b=make_block(blocks,t,coord,parents,tx,nonce);')
replace('    return r,history','''    # Same produced blocks, relaxed acceptance ONLY as an offline diagnostic.
    # This never affects online behavior and is not a proposed protocol.
    all_order=sorted(union,key=lambda k:(blocks[k].depth,blocks[k].h))
    all_spent,all_dups=ledger(all_order,blocks)
    lost_only=set(all_spent)-set(spent)
    r.update(propagation=propagation,request_timeout=request_timeout,pull_requests=pull_requests,
        pull_timeouts=pull_timeouts,announce_bytes=traffic['announce'],request_bytes=traffic['request'],
        redundant_full_receipts=redundant_blocks,receipt_p95_s=p95(block_receipts),
        network_drain_s=max(0,last_network-END),all_produced_unique=len(all_spent),
        rejected_only_unique=len(lost_only),never_produced_unique=offered-len(all_spent),
        all_produced_tx_per_s=sum(blocks[k].t<HORIZON for k in all_spent.values())/HORIZON,
        mean_parents=sum(parent_counts)/max(1,len(parent_counts)),
        mean_frontier=sum(frontier_sizes)/max(1,len(frontier_sizes)))
    assert len(lost_only)+len(spent)+r['never_produced_unique']==offered
    return r,history''')
(root/'pull_sim.py').write_text(s)
