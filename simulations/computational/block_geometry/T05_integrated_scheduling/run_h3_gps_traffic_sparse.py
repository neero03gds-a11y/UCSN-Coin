#!/usr/bin/env python3
"""GPS.2: isolate telemetry cost, sparse local-first correction, route
dispersion and causal history. Preserve GPS.1 traffic, topology, capacities,
fault trace, byte accounting and exact-once delivery. No consensus or M1.
"""
import argparse, collections, json, math
from pathlib import Path
import run_h3_gps_traffic as old

MODES=("local","dense_only","sparse_only","bounded","diverse_local","diverse_shared","forecast")
SPARSE={"sparse_only","bounded","diverse_shared","forecast"}
DIVERSE={"diverse_local","diverse_shared","forecast"}
CORRECT={"bounded","diverse_shared","forecast"}
INTERVAL=8;REFRESH=24;DELTA=2;CORRECTION_CAP=2.;HISTORY_CAP=1.
MARGIN=.65

def local_score(m,j,s,d,g):
    q=sum(item[0] for item in m.queues[s,g])/old.EDGE
    obs=m.own.get((s,d,g))
    recent=obs[1] if obs and m.t-obs[0]<old.TTL else 4
    tie=((j*2654435761+g*2246822519)&65535)/65536
    return q+recent*.35+tie*.65

class DenseOnly(old.Model):
    """Same reporting and processing as GPS.1 shared, never use reports
    for route choice. Isolates overhead from old shared routing policy."""
    def __init__(self,scenario,rows):
        super().__init__("shared",scenario,rows)
    def choose(self,j,s,d):
        return min(old.GATES,key=lambda g:local_score(self,j,s,d,g))
    def run(self):
        r=super().run();r["mode"]="dense_only";return r

class Sparse(old.Model):
    def __init__(self,mode,scenario,rows):
        super().__init__(mode,scenario,rows)
        self.sample_after={};self.last_emitted={};self.sent_to={}
        self.history_buckets={};self.recent_routes={}
        self.report_count=collections.Counter()
    def choose(self,j,s,d):
        base={g:local_score(self,j,s,d,g) for g in old.GATES}
        score=dict(base)
        for g in old.GATES:
            if self.mode not in CORRECT:continue
            k=s,d,g
            sample=self.community.get(k)
            if sample and 0<=self.t-sample[0]<old.TTL:
                age=self.t-sample[0]
                correction=min(CORRECTION_CAP,sample[1]*.15)*(1-age/old.TTL)
                score[g]+=correction
                self.stats["fresh_correction_candidates"]+=1
            if self.mode=="forecast":
                phase=(self.t%old.PERIOD)//old.BUCKET;cycle=self.t//old.PERIOD
                prior=[(c,v) for (ss,dd,gg,ph,c),v in self.history_buckets.items()
                       if (ss,dd,gg,ph)==(s,d,g,phase) and c<cycle]
                if prior:
                    _,(avg,count)=max(prior)
                    if count>=2:
                        score[g]+=min(HISTORY_CAP,avg*.08)
                        self.stats["historical_candidates"]+=1
        best=min(old.GATES,key=lambda g:score[g])
        if self.mode in DIVERSE:
            # Diversify only within a bounded local-score margin.
            # Recent choices decay locally; no shared assignment authority.
            k=s,d
            last,counts=self.recent_routes.get(k,(self.t,{g:0. for g in old.GATES}))
            decay=.90**(self.t-last)
            counts={g:counts[g]*decay for g in old.GATES}
            eligible=[g for g in old.GATES if score[g]<=score[best]+MARGIN
                      and base[g]<=min(base.values())+CORRECTION_CAP+HISTORY_CAP+MARGIN]
            choice=min(eligible,key=lambda g:(score[g]+min(1.,counts[g]*.12),
                ((j*1103515245+s*12345+g*2654435761)&65535),g))
            counts[choice]+=1;self.recent_routes[k]=(self.t,counts)
            if choice!=best:self.stats["diversity_choices"]+=1
            best=choice
        if best!=min(old.GATES,key=lambda g:base[g]):self.stats["local_choice_changes"]+=1
        return best
    def submit(self,n,p):
        cost=1
        if p["kind"]=="new":
            cost+=1
            if self.mode in CORRECT or self.mode in DIVERSE:cost+=1
        if self.mode in SPARSE:
            if p["kind"]=="data" and n in old.GATES:
                k=n,p["d"]
                if self.t>=self.sample_after.get(k,0):
                    # Reserve one sample job at a time; sampling cost is
                    # charged even if the change is too small to report.
                    self.sample_after[k]=self.t+INTERVAL
                    p=dict(p,sample=True,sample_arrival=self.t)
                    cost+=1;self.stats["sample_jobs"]+=1
            elif p["kind"]=="data" and "report" in p:cost+=1
            elif p["kind"]=="ack":
                cost+=len(p.get("reports",[]))
                if self.mode=="forecast" and n==p["s"]:cost+=len(p.get("reports",[]))
        self.cpu[n].append([cost,p])
    def apply(self,n,p):
        kind=p["kind"];j=p["id"];s=p["s"];d=p["d"]
        if kind=="report_ack":
            q=dict(p,kind="ack")
            self.queue(d,p["g"],q,old.ACK+old.REPORT*len(q["reports"]))
            return
        if self.mode not in SPARSE or kind=="new":
            return super().apply(n,p)
        if kind=="data" and n in old.GATES:
            assert n==p["g"]
            q=dict(p,stage=1)
            if q.pop("sample",False):
                arrival=q.pop("sample_arrival")
                # A local queue observation at CPU completion. No remote
                # service capacity or future failure trace is consulted.
                depth=sum(item[0] for item in self.queues[n,d])//old.DATA
                wait=self.t-arrival
                k=n,d;previous=self.last_emitted.get(k)
                val=wait+depth
                if previous is None or abs(val-previous[1])>=DELTA or self.t-previous[0]>=REFRESH:
                    q["report"]=(n,self.t,wait,depth)
                    self.last_emitted[k]=(self.t,val)
                    self.stats["reports_generated"]+=1
                else:self.stats["suppressed_samples"]+=1
            self.queue(n,d,q,old.DATA+(old.REPORT if "report" in q else 0))
            return
        if kind=="data":
            assert n==d and j not in self.delivered
            self.delivered[j]=self.t
            if "report" in p:
                sample=p["report"];g,t,wait,depth=sample
                assert g==p["g"] and t<=self.t
                prev=self.dest_cache.get((d,g))
                if prev is None or t>prev[1]:self.dest_cache[d,g]=sample
            # At most one new, fresh report per ACK and recipient.
            candidates=[v for (dd,gg),v in self.dest_cache.items()
                       if dd==d and 0<=self.t-v[1]<old.TTL
                       and v[1]>self.sent_to.get((d,s,gg),-1)]
            reports=[]
            if candidates:
                sample=max(candidates,key=lambda v:(v[0]!=p["g"],v[1],-v[0]))
                reports=[sample];self.sent_to[d,s,sample[0]]=sample[1]
                self.stats["reports_forwarded"]+=1
            q=dict(kind="ack",id=j,s=s,d=d,g=p["g"],stage=0,delivered=self.t,reports=reports)
            if reports:
                # A separate charged FIFO job, not a free report attachment.
                self.cpu[n].append([1,dict(q,kind="report_ack")])
            else:self.queue(d,p["g"],q,old.ACK)
            return
        if kind=="ack" and n in old.GATES:
            self.queue(n,s,dict(p,stage=1),old.ACK+old.REPORT*len(p["reports"]))
            return
        assert kind=="ack" and n==s and j in self.delivered and j not in self.acked
        self.acked.add(j);key=s,d,p["g"];prev=self.own.get(key)
        self.own[key]=(self.t,old.ewma(prev[1] if prev else None,p["delivered"]-self.born[j]))
        for g,t,wait,depth in p["reports"]:
            assert g in old.GATES and 0<=t<=self.t
            if self.t-t>=old.TTL:self.stats["stale_reports"]+=1;continue
            k=s,d,g;previous=self.community.get(k)
            if previous and t<=previous[0]:self.stats["repeat_reports"]+=1;continue
            val=wait+depth
            self.community[k]=(t,old.ewma(previous[1] if previous else None,val))
            self.stats["accepted_reports"]+=1
            if g!=p["g"]:self.stats["other_route_reports"]+=1
            if self.mode=="forecast":
                phase=(t%old.PERIOD)//old.BUCKET;cy=t//old.PERIOD
                hk=s,d,g,phase,cy;avg,count=self.history_buckets.get(hk,(0.,0))
                self.history_buckets[hk]=((avg*count+val)/(count+1),count+1)
    def run(self):
        r=super().run()
        if self.mode in SPARSE:
            assert r["report_hop_bytes"]==old.REPORT*(r.get("reports_generated",0)+2*r.get("reports_forwarded",0))
            assert r.get("sample_jobs",0)==r.get("reports_generated",0)+r.get("suppressed_samples",0)
        else:assert r["report_hop_bytes"]==0
        return r

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    archive=Path(__file__).with_name("h3_gps_traffic_verified_48996432893.jsonl")
    prior={(r["scenario"],r["seed"]):r for r in map(json.loads,archive.read_text().splitlines()) if r["mode"]=="local"}
    assert len(prior)==40
    rows=[]
    for scenario in old.SCENARIOS:
        for seed in old.SEEDS:
            work=old.workload(seed);group=[]
            for mode in MODES:
                m=old.Model("local",scenario,work) if mode=="local" else DenseOnly(scenario,work) if mode=="dense_only" else Sparse(mode,scenario,work)
                r=m.run();r["seed"]=seed;group.append(r);rows.append(r)
                if mode=="local":
                    previous=prior[scenario,seed]
                    assert all(r[k]==previous[k] for k in ("input_hash","delivery_hash","offered","delivered","p95","mean","drain","cpu","hop_bytes"))
                print("GPS2_ROW",json.dumps(r,sort_keys=True),flush=True)
                a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
            assert len({r["input_hash"] for r in group})==len({r["delivery_hash"] for r in group})==1
    assert len(rows)==280 and all(r["offered"]==r["delivered"] for r in rows)
    assert sum(r.get("fresh_correction_candidates",0) for r in rows if r["mode"]=="bounded")>0
    assert sum(r.get("diversity_choices",0) for r in rows if r["mode"]=="diverse_shared")>0
    assert sum(r.get("historical_candidates",0) for r in rows if r["mode"]=="forecast")>0
    for scenario in (*old.SCENARIOS,"ALL"):
        for mode in MODES:
            rs=[r for r in rows if r["mode"]==mode and (scenario=="ALL" or r["scenario"]==scenario)]
            print("GPS2_SUMMARY",json.dumps(dict(scenario=scenario,mode=mode,cases=len(rs),
                mean_p95=sum(r["p95"] for r in rs)/len(rs),
                mean_delay=sum(r["mean"] for r in rs)/len(rs),
                cpu=sum(r["cpu"] for r in rs),hop_bytes=sum(r["hop_bytes"] for r in rs),
                report_hop_bytes=sum(r["report_hop_bytes"] for r in rs),
                samples=sum(r.get("sample_jobs",0) for r in rs),
                changes=sum(r.get("local_choice_changes",0) for r in rs),
                diversity=sum(r.get("diversity_choices",0) for r in rs),
                history=sum(r.get("historical_candidates",0) for r in rs))),flush=True)
    print("GPS2_PASS",len(rows),"configurations",sum(r["delivered"] for r in rows),"unique deliveries",flush=True)
if __name__=="__main__":main()
