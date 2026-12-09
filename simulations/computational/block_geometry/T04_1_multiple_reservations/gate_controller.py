"""T03.2: past-observation-only congestion gate and estimated net-benefit swap.
Costs are packet-ticks in one EWMA epoch, not measured physical resources.
"""
from collections import Counter, defaultdict
import networkx as nx
from t01_multipath import N,REG,GROUPS,NODE_CAP,EDGE_CAP

EPOCH=20; DWELL=30; SETUP=3
MIN_DEMAND=40; MIN_HOPS=40; MEAN_WAIT=.75; DELAYED_FRACTION=.20; STREAK=2
MIN_SPARE=.5; MIN_GAIN=4.; RETURN_TOL=2.; DONORS=3

def ue(a,b):return tuple(sorted((a,b)))
def rp(a,b):return ue(REG[a],REG[b])

class Gate:
    def __init__(self,mob):
        self.home={e:e for e in mob};self.streak=Counter();self.quiet=Counter()
        self.wait=Counter();self.hops=Counter();self.delayed=Counter();self.edge_use=Counter();self.edge_wait=Counter()
        self.tx=[0]*N;self.rx=[0]*N;self.records=[];self.return_count=0;self.reasons=Counter()
        self.active_candidates=0;self.gain_total=0.;self.home_count=0
    def observe(self,e,p,wait):
        k=rp(p[0][0],p[-1][1]);self.hops[k]+=1;self.wait[k]+=wait;self.delayed[k]+=wait>0
        self.edge_use[e]+=1;self.edge_wait[e]+=wait
    def ports(self,tx,rx):
        for n in range(N):self.tx[n]+=tx[n];self.rx[n]+=rx[n]
    def swap(self,g,mob,birth,t,dem_ema,flow_ema,dem,allow=True):
        # Only the preceding epoch is observable. No future traffic or state.
        qualified=set();counts=Counter(rp(a,b) for a,b in g.edges)
        for k in sorted(set(self.hops)|set(dem)|set(self.streak)|set(self.quiet)):
            h=self.hops[k];w=self.wait[k]/max(1,h);f=self.delayed[k]/max(1,h)
            q=k[0]!=k[1] and dem[k]>=MIN_DEMAND and h>=MIN_HOPS and w>=MEAN_WAIT and f>=DELAYED_FRACTION
            self.streak[k]=self.streak[k]+1 if q else 0
            # Quiet is measured even if old flows remain queued; no return during congestion.
            self.quiet[k]=self.quiet[k]+1 if w<MEAN_WAIT/2 and f<DELAYED_FRACTION/2 else 0
            if self.streak[k]>=STREAK:qualified.add(k)
        self.active_candidates+=len(qualified)
        self.records.append((t,[(k,dem[k],round(self.wait[k]/max(1,self.hops[k]),3),round(self.delayed[k]/max(1,self.hops[k]),3),self.streak[k]) for k in sorted(qualified)]))
        if not allow:
            self.reasons['pending_or_cutoff']+=1;return None
        # Cost estimates from measured directed hop waiting. No negative weights.
        graph=nx.DiGraph();graph.add_nodes_from(range(N))
        for a,b in g.edges:
            for e in ((a,b),(b,a)):
                graph.add_edge(*e,weight=1+self.edge_wait[e]/max(1,self.edge_use[e]))
        flows=[(s,d,w) for (s,d),w in sorted(flow_ema.items()) if w>.15]
        available=sorted((e for e in mob if t-birth[e]>=DWELL),key=lambda e:(self.edge_use[e]+self.edge_use[e[::-1]],dem_ema.get(rp(*e),0)/(1+counts[rp(*e)]),e))
        if not available:self.reasons['no_mature_donor']+=1;return None
        returns=[e for e in available if self.home[e]!=e and self.quiet[rp(*e)]>=STREAK and self.edge_use[e]+self.edge_use[e[::-1]]<=.1*2*EDGE_CAP*EPOCH]
        if not qualified and not returns:self.reasons['no_persistent_congestion']+=1;return None
        d0=dict(nx.all_pairs_dijkstra_path_length(graph,weight='weight'))
        best=None;best_return=None
        # All donors assessed for returns; only lowest-use 3 donors for new links.
        shortlist=list(dict.fromkeys(available[:DONORS]+returns))
        for old in shortlist:
            h=graph.copy();h.remove_edges_from([old,old[::-1]])
            dd=dict(nx.all_pairs_dijkstra_path_length(h,weight='weight'))
            loss=sum(w*max(0,dd[s][d]-d0[s][d]) for s,d,w in flows)
            used={x for e in mob if e!=old for x in e}
            def eligible(a,b):return a not in used and b not in used and not g.has_edge(a,b)
            def spare(a,b):
                ab=min(EDGE_CAP,NODE_CAP-self.tx[a]/EPOCH,NODE_CAP-self.rx[b]/EPOCH)
                ba=min(EDGE_CAP,NODE_CAP-self.tx[b]/EPOCH,NODE_CAP-self.rx[a]/EPOCH)
                return max(0,ab),max(0,ba)
            def score(a,b,fs):
                ab,ba=spare(a,b)
                if ab+ba<MIN_SPARE:return None
                gain_ab=gain_ba=weight_ab=weight_ba=0.
                for s,d,w in fs:
                    da=dd[s][a]+1+dd[b][d];db=dd[s][b]+1+dd[a][d]
                    gain=max(0,dd[s][d]-min(da,db))
                    if da<=db:gain_ab+=w*gain;weight_ab+=w
                    else:gain_ba+=w*gain;weight_ba+=w
                return gain_ab*min(1,ab*EPOCH/max(.01,weight_ab))+gain_ba*min(1,ba*EPOCH/max(.01,weight_ba))-loss-MIN_GAIN
            if old in available[:DONORS]:
                for pair in sorted(qualified,key=lambda k:(-self.wait[k],k))[:3]:
                    if rp(*old)==pair:continue
                    fs=[(s,d,w) for s,d,w in flows if rp(s,d)==pair]
                    for a in GROUPS[pair[0]]:
                        for b in GROUPS[pair[1]]:
                            if not eligible(a,b):continue
                            val=score(a,b,fs)
                            if val is not None and val>0:
                                candidate=(val,old,ue(a,b),'congestion')
                                if best is None or candidate>best:best=candidate
            if old in returns:
                a,b=self.home[old]
                if eligible(a,b):
                    val=score(a,b,flows)
                    if val is not None and val>=-RETURN_TOL-MIN_GAIN:
                        candidate=(val,old,ue(a,b),'return')
                        if best_return is None or candidate>best_return:best_return=candidate
        chosen=best or best_return
        if chosen is None:self.reasons['no_net_gain_or_ports']+=1;return None
        val,old,new,why=chosen
        self.gain_total+=val;self.reasons[why]+=1
        self.home[new]=self.home.pop(old)
        self.return_count+=why=='return'
        self.records.append((t,why,old,new,round(val,3)))
        return old,new
    def reset(self):
        self.wait.clear();self.hops.clear();self.delayed.clear();self.edge_use.clear();self.edge_wait.clear();self.tx=[0]*N;self.rx=[0]*N
    def metrics(self,mob):
        return dict(gated_pair_epochs=self.active_candidates,gate_reasons=repr(sorted(self.reasons.items())),return_requests=self.return_count,estimated_net_gain=self.gain_total,original_mobile_edges=sum(self.home[e]==e for e in mob),gate_log=repr(self.records))
