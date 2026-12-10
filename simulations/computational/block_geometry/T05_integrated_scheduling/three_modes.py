"""Independent transaction, system and dissemination modes.
Experimental shared physical resources; no consensus or failure guarantees.
"""
from collections import Counter, defaultdict, deque
import hashlib, struct, time
import networkx as nx

USER,SYSTEM,BLOCK=0,1,2
NAMES=("user","system","block")
def packet_class(pkt,intents,phase_base):
    j,phase,_,_=pkt
    return BLOCK if phase>=phase_base else SYSTEM if intents[j]=="system" else USER

class ClassQueue:
    def __init__(self,classify):
        self.q=[deque(),deque(),deque()]
        self.classify=classify
    def append(self,item):self.q[self.classify(item[0])].append(item)
    def __len__(self):return sum(map(len,self.q))
    def __bool__(self):return any(self.q)
    def pop(self,c):return self.q[c].popleft()
    def has(self,c):return bool(self.q[c])

def serve_classes(queues,order,node_cap,edge_cap,t,send):
    """Native quotas 2/1/1 for 4 ports. One shared edge budget.
    Rotate class order. Only overflow queued after native passes borrows slack.
    No extra capacity; no strict end-to-end QoS claim."""
    n=max((max(e) for e in order),default=-1)+1
    tx=[0]*n;rx=[0]*n;ec=Counter()
    bytx=defaultdict(Counter);byrx=defaultdict(Counter)
    served=Counter();borrowed=Counter()
    quotas=(node_cap-2,1,1)
    assert node_cap>=3
    classes=[(i+t)%3 for i in range(3)]
    def one(e,c,native):
        a,b=e
        if not queues[e].has(c) or tx[a]>=node_cap or rx[b]>=node_cap or ec[e]>=edge_cap:return False
        if native and (bytx[a][c]>=quotas[c] or byrx[b][c]>=quotas[c]):return False
        if not native and (bytx[a][c]>=quotas[c] or byrx[b][c]>=quotas[c]):borrowed[c]+=1
        tx[a]+=1;rx[b]+=1;ec[e]+=1;bytx[a][c]+=1;byrx[b][c]+=1;served[c]+=1
        send(e,queues[e].pop(c),c)
        return True
    for _ in range(edge_cap):
        for c in classes:
            for e in order:one(e,c,True)
    # Native quotas are served first. Unused capacity can be borrowed by
    # a remaining congested class; rotate to avoid fixed priority.
    for _ in range(edge_cap):
        for c in classes:
            for e in order:one(e,c,False)
    return tx,rx,ec,served,borrowed

def physical_xyz(c):
    a,b,d=c
    return a+b,a+d,b+d

def distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))

def map_payload(node,base,coords):
    """Immutable compact producer's stable-neighbor map. Each entry is
    node ID (u16) + three signed 16-bit physical FCC coordinates."""
    ids=[node,*sorted(base[node])]
    return struct.pack(">BH",1,len(ids))+b"".join(struct.pack(">Hhhh",i,*coords[i]) for i in ids)

def parse_map(data):
    version,n=struct.unpack_from(">BH",data)
    assert version==1 and n>=1 and len(data)==3+8*n
    records=[struct.unpack_from(">Hhhh",data,3+8*i) for i in range(n)]
    assert len({r[0] for r in records})==n
    return records[0][0],{r[0]:tuple(r[1:]) for r in records}

class LocalMaps:
    def __init__(self,base,coords):
        self.coords=tuple(physical_xyz(c) for c in coords)
        self.base=base
        self.payloads=[map_payload(n,base,self.coords) for n in range(len(coords))]
        self.views=[{} for _ in coords]
        self.metrics=Counter()
        for n,b in enumerate(self.payloads):self.learn(n,b)
    def learn(self,receiver,data):
        n,records=parse_map(data)
        # Stable map declarations are checked against the experimental roster.
        # This is not a distributed authentication protocol.
        assert data==self.payloads[n]
        self.views[receiver][n]=records
    def route(self,s,d,limit,edge_cost):
        view=self.views[s];p=[];visited={s};u=s
        for _ in range(limit):
            if u==d:return tuple(p)
            if u not in view:return None
            opts=[v for v in view[u] if v!=u and v not in visited and distance(view[u][v],self.coords[d])<distance(self.coords[u],self.coords[d])]
            if not opts:return None
            v=min(opts,key=lambda v:(distance(view[u][v],self.coords[d]),edge_cost(((u,v),)),v))
            p.append((u,v));visited.add(v);u=v
        return tuple(p) if u==d else None

class Modes:
    def __init__(self,base,coords,local=None):
        self.base=base
        self.local=local
        self.system={}
        self.metrics=Counter()
        self.route_cpu=Counter()
        self.used=defaultdict(set)
    def pick(self,s,d,g,paths,cost,t,c,j,phase,geometric=False):
        start=time.process_time_ns()
        try:
            if c==BLOCK:
                # The inherited dissemination tree is composed of stable
                # physical edges; no general end-to-end route search needed.
                assert self.base.has_edge(s,d)
                p=((s,d),)
            elif c==SYSTEM:
                key=s,d
                p=self.system.get(key)
                invalid=p is None or any(not g.has_edge(*e) for e in p)
                if invalid:
                    # Separate stable shortest-path policy, not one of the
                    # general transaction candidates by construction.
                    ns=nx.shortest_path(self.base,s,d)
                    p=tuple(zip(ns,ns[1:]));self.system[key]=p
                    self.metrics["system_initial"]+=1
                elif t%20==0 and cost(p)>2*len(p):
                    # Congestion-only dynamic crossover into general candidates.
                    alt=min(paths[s,d],key=cost)
                    if cost(alt)*1.25<cost(p):
                        p=alt;self.system[key]=p
                        self.metrics["system_crossover"]+=1
                if any(not g.has_edge(*e) for e in p):
                    raise AssertionError("invalid active path")
            else:
                p=None
                if geometric:
                    self.metrics["map_attempts"]+=1
                    # No candidate lookup on successful geometric path. Limit
                    # to 2*grid diameter (12 hops here), using cached maps.
                    p=self.local.route(s,d,12,cost)
                    if p is not None:
                        self.metrics["map_success"]+=1
                    else:self.metrics["map_fallback"]+=1
                if p is None:
                    ps=paths[s,d]
                    offset=(j*31+(0 if phase in (3,4) else phase)*7+s)%len(ps)
                    p=min(ps[offset:]+ps[:offset],key=cost)
                    self.metrics["user_candidate_search"]+=1
            assert p and p[0][0]==s and p[-1][1]==d and all(g.has_edge(*e) for e in p)
            assert all(a[1]==b[0] for a,b in zip(p,p[1:]))
            assert len({s,*[e[1] for e in p]})==len(p)+1
            self.metrics[NAMES[c]+"_messages"]+=1
            self.metrics[NAMES[c]+"_chosen_hops"]+=len(p)
            self.used[(s,d,c)].add(p)
            return p
        finally:self.route_cpu[NAMES[c]]+=time.process_time_ns()-start
    def report(self):
        m={k:self.metrics[k] for k in ("system_initial","system_crossover","map_attempts","map_success","map_fallback","user_candidate_search")}
        for c,name in enumerate(NAMES):
            m[name+"_route_messages"]=self.metrics[name+"_messages"]
            m[name+"_chosen_hops"]=self.metrics[name+"_chosen_hops"]
            m[name+"_route_cpu_ns"]=self.route_cpu[name]
            v=[len(p) for (s,d,k),p in self.used.items() if k==c]
            m[name+"_used_pairs"]=len(v);m[name+"_used_route_sum"]=sum(v)
        return m
