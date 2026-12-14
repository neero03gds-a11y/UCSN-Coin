"""I4b2b1: lossless adapter for the historical 720 distinct requests.

Keep source/destination wallet IDs, integer amounts, fees, operations,
arrival tick, intent, physical origin, initial balances and topology.
The owner signature covers the existing six-field L2 financial request;
arrival/intent/origin stay in a separate immutable workload manifest.
No live network or monetary policy change.
"""
from collections import Counter
import hashlib,tempfile
from pathlib import Path
from h3_wallet_replica import encode,decode,digest
from h3_transfer_proofs import ProofVerifier,request_proof
from h3_l2_canonical import request_ref
import run_h3_l2_wallet as old

SEED=402
TICKS=30
INPUT="74feb7beb5e336b50b3d358920975074117ea33d6c8116519ce3dd90e40a4147"
STATE="8d8564b4cab45aa5df32cab7c494cd8f98208364d03666e5b9818f198d52e5f8"

def generate():
    # The original builder contains the unchanged mixed_workload patch used
    # by run_h3_pump_long.py. Build a private temporary copy only.
    from run_three_modes import build
    with tempfile.TemporaryDirectory() as tmp:
        _,sim,_,_,_=build(Path(tmp))
        sim.TICKS=sim.old.TICKS=TICKS
        initial,txs,rate=sim.workload(SEED,"corridor")
        initial,txs,intents=sim.mixed_workload(SEED,initial,txs)
        graph,_,_=sim.topology(SEED,"fcc")
        edges=sorted(sim.ue(*e) for e in graph.edges)
        input_hash=hashlib.sha256(repr((initial,txs,intents,rate,edges)).encode()).hexdigest()
        assert input_hash==INPUT,(input_hash,INPUT)
        reference=sim.reference(initial,txs)
        assert sim.digest(*reference)==STATE
    assert len(initial)==1024 and len(txs)==len(intents)==720 and rate==24
    assert len(edges)==268
    requests={};metadata={}
    for j,(born,s,d,a,f,u,o) in enumerate(txs):
        assert s!=d and 0<=s<1024 and 0<=d<1024 and 0<=o<64
        assert type(a) is int and a>0 and min(f,u)>=0
        requests[j]=dict(tx=j,source=s,destination=d,amount=a,fee=f,ops=u)
        metadata[j]=dict(born=born,intent=intents[j],origin=o)
        assert born==j//rate
        if intents[j]=="system":assert f==u==0
    owners={w:f"l2-test-owner-{w}".encode() for w in range(len(initial))}
    roster={w:old.MEMBERS for w in range(len(initial))}
    proofs={j:decode(request_proof(owners[r["source"]],r)) for j,r in requests.items()}
    refs={j:request_ref(r) for j,r in requests.items()}
    assert len(set(refs.values()))==720
    return dict(initial=initial,txs=txs,intents=intents,rate=rate,edges=edges,
                requests=requests,metadata=metadata,owners=owners,roster=roster,
                proofs=proofs,refs=refs,reference=reference)

def verifier(w):
    return ProofVerifier(w["roster"],old.KEYS,w["owners"],lambda r:w["requests"].get(r["tx"])==r)

def groups(w,cap=3):
    # The original batch protocol sorts request references. Preserve the
    # exact historical per-wallet order by allowing sorting only within
    # contiguous, pairwise wallet-disjoint groups (maximum original CAP).
    out=[];group=[];used=set()
    for j,r in w["requests"].items():
        wallets={r["source"],r["destination"]}
        if len(group)>=cap or used&wallets:
            out.append(tuple(group));group=[];used=set()
        group.append(j);used|=wallets
    if group:out.append(tuple(group))
    assert [j for group in out for j in group]==list(range(720))
    return out

def oracle(w,order):
    # Independent serial arithmetic; no original transition, proof
    # verifier or consensus code is used to calculate the reference.
    assert sorted(order)==list(range(720))
    balances=w["initial"][:];outcomes=[None]*720
    fees=Counter();ops=Counter();volume=0
    terminals={i:{} for i in range(len(balances))}
    credits={i:{} for i in range(len(balances))}
    for j in order:
        r=w["requests"][j];s,d,a,f,u=(r[k] for k in ("source","destination","amount","fee","ops"))
        good=balances[s]>=a+f+u;outcomes[j]=good
        terminals[s][str(j)]="debit" if good else "reject"
        if good:
            balances[s]-=a+f+u;balances[d]+=a
            fees[s]+=f;ops[s]+=u;volume+=a;credits[d][str(j)]=a
        assert balances[s]>=0
    projection=(balances,outcomes,sum(fees.values()),sum(ops.values()),volume)
    assert projection==w["reference"]
    assert hashlib.sha256(repr(projection).encode()).hexdigest()==STATE
    assert sum(outcomes)==649 and len(outcomes)-sum(outcomes)==71
    assert sum(balances)+sum(fees.values())+sum(ops.values())==sum(w["initial"])==1483760000
    assert (sum(balances),sum(fees.values()),sum(ops.values()))==(1482600750,653250,506000)
    return dict(balances=balances,outcomes=outcomes,fees=dict(fees),ops=dict(ops),
                terminals=terminals,credits=credits,volume=volume,expected_slots=720+2*sum(outcomes))

def wallet_order(w,order):
    touched=[[] for _ in w["initial"]]
    for j in order:
        r=w["requests"][j]
        for k in ("source","destination"):touched[r[k]].append(j)
    return touched

def validate_requests(w):
    v=verifier(w);negative=0
    for j,r in w["requests"].items():
        p=w["proofs"][j]
        assert v.request(encode(p).decode())==r
        # Both malformed authentication and correctly signed but altered
        # economics are rejected by the unchanged L2 verifier.
        assert v.request(encode(dict(p,signature="0"*64)).decode()) is None
        bad=dict(r,amount=r["amount"]+1)
        assert v.request(request_proof(w["owners"][r["source"]],bad)) is None
        negative+=2
    return negative

def manifest(w):
    return dict(historical_input_hash=INPUT,historical_state_hash=STATE,seed=SEED,ticks=TICKS,
                initial=w["initial"],edges=w["edges"],rate=w["rate"],requests=w["requests"],
                metadata=w["metadata"],refs=w["refs"],proofs=w["proofs"],
                groups=groups(w))
