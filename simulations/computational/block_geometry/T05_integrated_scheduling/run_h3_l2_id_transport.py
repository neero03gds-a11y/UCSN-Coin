#!/usr/bin/env python3
"""H3-L2 transport-only comparison: real L2 certificates, signed identities,
content-addressed cache, common store-and-forward byte/port/CPU model.
No new consensus decision, no state-root normalization, no M1 integration.
"""
import argparse, collections, copy, hashlib, hmac, json, math, tempfile
from pathlib import Path
from h3_wallet_replica import encode, digest
from h3_message_adapter import fragment
from h3_l2_replica import verify_certificate
from run_h3_l2_wallet import Fixture, MEMBERS, KEYS, verifier

MODES=("single","multipath","inventory","adaptive")
SCENARIOS=("normal","primary_pause","both_pause","congestion","loss")
TIMEOUT=180
PORT=16384
EDGE=8192
CPU=12
KEY={n:("l2-transport-test-"+str(n)).encode() for n in range(9)}

def signature(body,src):
    return hmac.digest(KEY[src],encode(["UCSN-L2-transport-v1",body]),"sha256").hex()
def sign(body):
    return dict(body,sig=signature(body,body["src"]))
def valid(p):
    try:
        body={k:v for k,v in p.items() if k!="sig"}
        return hmac.compare_digest(signature(body,p["src"]),p["sig"])
    except (KeyError,ValueError,TypeError):return False
def envelope(src,dst,i,obj):
    body=dict(src=src,dst=dst,role="certificate_relay",sequence=i,proof_id=digest(obj))
    return sign(body)
def mid(e):return digest(e)
def path(s,d,r):
    assert (s in (0,1,2) and d in (7,8)) or (d in (0,1,2) and s in (7,8))
    return (s,3+r,5,d) if s in (0,1,2) else (s,5,3+r,d)
def proof_ok(obj):
    try:
        c=obj["command"]
        return verify_certificate(obj,MEMBERS,KEYS) and verifier()(c)
    except (KeyError,TypeError,ValueError):return False
def p95(xs):return sorted(xs)[math.ceil(.95*len(xs))-1]

def corpus():
    # Generate actual L2 certificates with the existing financial fixture.
    with tempfile.TemporaryDirectory() as tmp:
        f=Fixture(Path(tmp),0,"normal")
        try:
            r=f.run()
            certs=[f.nodes[s["wallet"],0].certificate(s["slot"]) for s in r["steps"]]
        finally:f.close()
    assert len(certs)==4 and all(proof_ok(c) for c in certs)
    # 48 signed distinct envelopes; repeat each certificate across
    # sources/destinations and two logical relay messages.
    work=[]
    for repeat in range(2):
        for k,obj in enumerate(certs):
            for src in (0,1,2):
                for dst in (7,8):
                    i=len(work);e=envelope(src,dst,i,obj)
                    work.append((i//3*4,e,obj))
    assert len(work)==len({mid(e) for _,e,_ in work})==48
    return work

class Sim:
    def __init__(self,mode,scenario,work):
        self.mode=mode;self.scenario=scenario;self.work=work
        self.t=0;self.queues=collections.defaultdict(collections.deque)
        self.cpu=collections.defaultdict(collections.deque)
        self.next=[];self.stats=collections.Counter()
        self.pending={};self.seen={7:{},8:{}}
        self.cache={7:{},8:{}};self.wait={7:{},8:{}}
        self.fetch={7:{},8:{}};self.preferred={}
        self.arrivals={};self.acked=set()
        self.objects={s:{} for s in (0,1,2)}
        self.sizes={}
        for _,e,obj in work:self.objects[e["src"]][e["proof_id"]]=obj
        self.expected={mid(e):(born,e,obj) for born,e,obj in work}
    def available(self,n):
        return not ((self.scenario=="primary_pause" and n==3 and self.t<120)
            or (self.scenario=="both_pause" and n in (3,4) and self.t<60))
    def packet(self,kind,s,d,r,**data):
        p=sign(dict(kind=kind,src=s,dst=d,**data))
        raw=encode(p);key=hashlib.sha256(raw).hexdigest()
        if key not in self.sizes:self.sizes[key]=sum(map(len,fragment(p)))
        size=self.sizes[key]
        self.stats["packets"]+=1;self.stats[kind+"_packets"]+=1
        self.stats["origin_bytes"]+=size
        # CPU charge includes originating/serializing the packet.
        self.cpu[s].append([1+math.ceil(size/4096),(p,path(s,d,r),0,size,r)])
    def emit(self,e,obj,attempt):
        s,d=e["src"],e["dst"];i=mid(e)
        if self.mode=="multipath":routes=(0,1)
        elif self.mode=="adaptive":
            pref=self.preferred.get((s,d),0)
            routes=(pref,) if attempt==0 else (1-pref,pref)
        else:routes=(0,)
        inv=self.mode=="inventory" or (self.mode=="adaptive" and len(encode(obj))>2048)
        for r in routes:
            if inv:self.packet("INV",s,d,r,e=e)
            else:self.packet("FULL",s,d,r,e=e,obj=obj)
        if attempt:self.stats["message_retries"]+=1
        self.pending[i]=(self.t,attempt)
    def ack(self,e,r):
        self.packet("ACK",e["dst"],e["src"],r,id=mid(e))
    def accept(self,e,obj,r):
        d=e["dst"];i=mid(e)
        if not valid(e) or digest(obj)!=e["proof_id"] or not proof_ok(obj):
            self.stats["invalid"]+=1;return
        if i in self.seen[d]:
            assert self.seen[d][i]==e
            self.stats["duplicate_arrivals"]+=1;self.ack(e,r);return
        self.seen[d][i]=e
        self.arrivals[i]=self.t
        self.stats["admitted"]+=1
        self.ack(e,r)
    def get(self,d,pid):
        pending=self.wait[d][pid]
        options=sorted(pending.values(),key=lambda z:(z[0]["src"],mid(z[0])))
        old=self.fetch[d].get(pid)
        attempt=0 if old is None else old[1]+1
        e,r=options[attempt%len(options)] if self.mode=="adaptive" else options[0]
        if self.mode=="adaptive" and attempt:r=(r+attempt)%2
        self.packet("GET",d,e["src"],r,pid=pid)
        self.fetch[d][pid]=(self.t,attempt)
        if attempt:self.stats["fetch_retries"]+=1
    def receive(self,p,r):
        if not valid(p):self.stats["invalid"]+=1;return
        s,d,kind=p["src"],p["dst"],p["kind"]
        if kind=="ACK":
            i=p["id"]
            original=self.expected.get(i)
            if original is None or (s,d)!=(original[1]["dst"],original[1]["src"]):
                self.stats["invalid"]+=1;return
            self.acked.add(i);self.pending.pop(i,None)
            if self.mode=="adaptive":self.preferred[d,s]=r
            return
        if kind=="GET":
            obj=self.objects[d].get(p["pid"])
            if obj is None:return
            self.packet("OBJECT",d,s,r,pid=p["pid"],obj=obj)
            return
        if kind=="OBJECT":
            pid=p["pid"];obj=p["obj"]
            if digest(obj)!=pid or not proof_ok(obj):
                self.stats["invalid"]+=1;return
            if pid in self.cache[d]:self.stats["duplicate_objects"]+=1
            self.cache[d][pid]=obj
            self.fetch[d].pop(pid,None)
            for e,route in self.wait[d].pop(pid,{}).values():self.accept(e,obj,route)
            return
        e=p["e"]
        if not valid(e) or (s,d)!=(e["src"],e["dst"]):
            self.stats["invalid"]+=1;return
        if kind=="FULL":
            self.accept(e,p["obj"],r);return
        assert kind=="INV"
        pid=e["proof_id"];i=mid(e)
        if i in self.seen[d]:
            self.stats["duplicate_arrivals"]+=1;self.ack(e,r);return
        if pid in self.cache[d]:
            self.stats["cache_hits"]+=1;self.accept(e,self.cache[d][pid],r);return
        group=self.wait[d].setdefault(pid,{})
        if i in group:self.stats["duplicate_inventory"]+=1
        group[i]=(e,r)
        if pid not in self.fetch[d]:self.get(d,pid)
        else:self.stats["coalesced_fetch"]+=1
    def tick(self):
        for p,route,h,size,r in self.next:
            n=route[h];self.cpu[n].append([1+math.ceil(size/4096),(p,route,h,size,r)])
        self.next=[]
        for n in sorted(self.cpu):
            if not self.available(n):continue
            budget=CPU;q=self.cpu[n]
            while q and budget:
                job=q[0];used=min(budget,job[0]);job[0]-=used;budget-=used
                self.stats["cpu_units"]+=used
                if job[0]:break
                _,(p,route,h,size,r)=q.popleft()
                if h==len(route)-1:self.receive(p,r)
                else:self.queues[route[h],route[h+1]].append([size,(p,route,h+1,size,r)])
        port_in=collections.Counter();port_out=collections.Counter()
        for edge in sorted(self.queues):
            a,b=edge
            if not self.available(a) or not self.available(b):continue
            cap=EDGE
            # Shared exogenous service reduction; not visible to routing.
            if self.scenario=="congestion" and 3 in edge and self.t<160:cap=EDGE//8
            q=self.queues[edge]
            budget=min(cap,PORT-port_out[a],PORT-port_in[b])
            while q and budget:
                item=q[0];used=min(item[0],budget);item[0]-=used;budget-=used
                port_out[a]+=used;port_in[b]+=used;self.stats["hop_bytes"]+=used
                if item[0]:break
                _,data=q.popleft()
                self.stats["hops"]+=1
                if self.scenario=="loss" and 3 in edge and self.t%7 in (0,1):
                    self.stats["lost_hops"]+=1
                else:self.next.append(data)
        assert all(v<=PORT for v in port_in.values()) and all(v<=PORT for v in port_out.values())
    def run(self):
        born=collections.defaultdict(list)
        for t,e,obj in self.work:born[t].append((e,obj))
        for t in range(12000):
            self.t=t
            for e,obj in born[t]:self.emit(e,obj,0)
            for i,(last,attempt) in list(self.pending.items()):
                if t-last>=TIMEOUT:
                    assert attempt<40,("retry bound",self.mode,self.scenario,i)
                    _,e,obj=self.expected[i];self.emit(e,obj,attempt+1)
            for d,groups in self.fetch.items():
                for pid,(last,attempt) in list(groups.items()):
                    if t-last>=TIMEOUT:
                        assert attempt<40
                        self.get(d,pid)
            self.tick()
            if (t>=max(born) and len(self.acked)==len(self.work) and not self.next
                    and not any(self.queues.values()) and not any(self.cpu.values())):break
        else:raise AssertionError(("drain timeout",self.mode,self.scenario))
        assert not self.pending and not any(self.wait.values()) and not any(self.fetch.values())
        assert len(self.acked)==len(self.arrivals)==self.stats["admitted"]==48
        assert {i:e for d in self.seen.values() for i,e in d.items()}=={i:e for i,(_,e,_) in self.expected.items()}
        assert self.stats["invalid"]==0
        # Same proof from different signers and to different recipients must
        # never be mistaken for one logical envelope.
        assert all(len(v)==24 for v in self.seen.values())
        return dict(mode=self.mode,scenario=self.scenario,input_hash=digest(self.work),
                    delivery_hash=digest(sorted(self.arrivals)),p95=p95([t-self.expected[i][0] for i,t in self.arrivals.items()]),
                    max_delay=max(t-self.expected[i][0] for i,t in self.arrivals.items()),drain_tick=self.t,
                    **self.stats)

def negative_controls(work):
    _,e,obj=work[0]
    assert valid(e) and proof_ok(obj)
    for k,value in (("dst",8 if e["dst"]==7 else 7),("src",1 if e["src"]==0 else 0),("proof_id","0"*64),("sequence",999)):
        bad=dict(e,**{k:value});assert not valid(bad)
    bad=copy.deepcopy(obj);bad["command"]["amount"]+=1
    assert not proof_ok(bad) and digest(bad)!=e["proof_id"]
    # Independent signed messages about the same object retain distinct IDs.
    assert len({mid(envelope(n,7,0,obj)) for n in (0,1,2)})==3
    assert mid(envelope(0,7,0,obj))!=mid(envelope(0,8,0,obj))
    # Transport route excluded from identity; retransmissions unchanged.
    assert mid(e)==mid(copy.deepcopy(e))
    print("L2_ID_NEGATIVE_PASS 8",flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    work=corpus();negative_controls(work)
    print("L2_ID_CORPUS",json.dumps(dict(messages=len(work),objects=len({e["proof_id"] for _,e,_ in work}),sizes=sorted({len(encode(o)) for _,_,o in work}))),flush=True)
    rows=[]
    for scenario in SCENARIOS:
        for mode in MODES:
            r=Sim(mode,scenario,work).run();rows.append(r)
            print("L2_ID_ROW",json.dumps(r,sort_keys=True),flush=True)
            a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    assert len(rows)==20 and len({r["input_hash"] for r in rows})==len({r["delivery_hash"] for r in rows})==1
    print("L2_ID_PASS",len(rows),"transport configurations",sum(r["admitted"] for r in rows),"unique admissions",flush=True)
if __name__=="__main__":main()
