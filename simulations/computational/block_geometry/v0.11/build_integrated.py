#!/usr/bin/env python3
"""Generate integrated engine from unmodified v0.5 reference; replacements must match exactly."""
from pathlib import Path
import hashlib
root=Path(__file__).parent
p=root/'selfreg_sim.py'
s=p.read_text()
print('v0.5 source sha256:',hashlib.sha256(p.read_bytes()).hexdigest())
def rep(old,new):
    global s
    assert s.count(old)==1, (old[:120],s.count(old))
    s=s.replace(old,new)
rep('UCSN v0.5 exploratory local feedback with link queues, churn, retries.','UCSN v0.11 integrated FCC communication + v0.5 ledger experiment.')
rep('from adaptive_sim import initial_blocks','from adaptive_sim import initial_blocks\nfrom integrated_links import Links, EqualHop\nfrom selfreg_sim import CHURN, rates, schedule, phase')
# Keep inherited constants, schedules & helpers intact, apart from removing unnecessary duplicate import later.
rep("def run(model,profile,policy,seed,n=16,churn_on=True):", "def run(model,profile,policy,seed,n=16,churn_on=True,connection='base',routing='original',port_factor=4.,dedup=False):")
rep("start_cpu=time.process_time();rng=random.Random(seed+17);net=overlay(n,'ring')\n    links={(i,j):.1*(.5+rng.random()) for i in range(n) for j in sorted(net[i])}","""start_cpu=time.process_time();rng=random.Random(seed+17)
    net=overlay(n,'3D')
    # Generate every pair's latency BEFORE selecting shortcuts, paired across all arms.
    links={(i,j):.1*(.5+rng.random()) for i in range(n) for j in range(n) if i!=j}
    overlay_ctl=Links(net,links,seed,enabled=connection=='adaptive8')
    routes_ctl=EqualHop(n,enabled=routing=='equal_load')
    port_out=[0.]*n;port_in=[0.]*n
    edge_versions=defaultdict(int)
    block_pending={};dedup_count=dedup_bytes=0""")
rep("def bw(t):return PROFILES[profile][phase(t)][2]", "def bw(t):return PROFILES[profile][phase(t)][2]*port_factor")
rep("""        if not online[u] or not online[v]:lost_messages+=1;return
        s=max(t,busy.get((u,v),0.));finish=s+size*8/bw(s);busy[u,v]=finish
        traffic[kind]+=size
        push(finish+links[u,v], 'packet',v,(kind,data,generation[u],generation[v]),u)""", """        if not online[u] or not online[v] or v not in net[u]:lost_messages+=1;return
        nonlocal dedup_count,dedup_bytes
        version=edge_versions[min(u,v),max(u,v)]
        # Optional common transport control: do not schedule the same block twice
        # concurrently over the same connection generation. No remote ledger oracle.
        key=(u,v,data,generation[u],generation[v],version) if dedup and kind=='block' else None
        if key is not None and block_pending.get(key,-1.)>t:
            dedup_count+=1;dedup_bytes+=size;return
        # All edges share one ingress and one egress port per peer. An extra
        # logical edge does not buy extra physical bandwidth. Same for both DAGs.
        s=max(t,port_out[u],port_in[v]);finish=s+size*8/bw(s)
        port_out[u]=port_in[v]=busy[u,v]=finish
        traffic[kind]+=size
        if key is not None:block_pending[key]=finish+links[u,v]
        push(finish+links[u,v], 'packet',v,(kind,data,generation[u],generation[v],version),u)""")
rep("""                    for v,back,b,up in edges:edge_est[u,v]=(ts+back,b,up)
        best={src:t};prev={};heap=[(t,src)]""", """                    for v,back,b,up in edges:edge_est[u,v]=(ts+back,b,up)
        # v0.7 simplification: current logical topology is globally known, while
        # load/queue estimates come from the v0.5 in-band reports, never an oracle.
        def edge_info(u,v):
            if live and u==src:return port_out[u],bw(t),online[v]
            if live:return edge_est.get((u,v),(0.,bw(0.),True))
            return 0.,bw(0.),True
        best={src:t};prev={};heap=[(t,src)]""")
rep("""                if live and u==src:free,b,up=busy.get((u,v),0.),bw(t),True
                elif live:free,b,up=edge_est.get((u,v),(0.,PROFILES[profile][0][2],True))
                else:free,b,up=0.,PROFILES[profile][0][2],True""", "                free,b,up=edge_info(u,v)")
rep("        return best,out\n    def estimate", "        return best,out,edge_info\n    def estimate")
rep("best,route=paths(i,t,dynamic)","best,route,edge_info=paths(i,t,dynamic)")
rep("        forward(t,route[dest],j,0)","""        original=route[dest]
        selected=routes_ctl.choose(i,dest,t,original,net,edge_info,links,TXSIZE)
        forward(t,selected,j,0)""")
rep("    for ts,i,on in churn:push(ts,'churn',i,on)","""    def adapt(t):
        # Same eight-candidate selection, dwell and improvement threshold as
        # v0.7. Score inputs use locally received report estimates, not true
        # remote queues. Full-roster discovery/slot acceptance still idealized.
        def info(i,j):
            r,q=estimate(i,j,t)
            return r,q/(max(.02,r)*MAXCAP)
        removed,added=overlay_ctl.adapt(t,online,info)
        for a,b in removed:
            edge_versions[a,b]+=1
            busy.pop((a,b),None);busy.pop((b,a),None)
        for a,b in added:
            # Charge v0.7 two 128-byte handshake messages against shared ports.
            # Link reservation is immediate; the setup is modeled as port work.
            for u,v in ((a,b),(b,a)):
                st=max(t,port_out[u],port_in[v]);en=st+128*8/bw(st)
                port_out[u]=port_in[v]=busy[u,v]=en;traffic['handshake']+=128
        if added:
            # A new neighbor exchanges real inventories (same format as v0.5).
            # No free block transfers upon connection establishment.
            for a,b in added:
                for u,v in ((a,b),(b,a)):
                    ids=tuple(sorted(seen[u]));transmit(t,'inventory',u,v,ids,32+32*len(ids))
    for ts,i,on in churn:push(ts,'churn',i,on)
    for t in range(0,int(END),2):push(float(t),'adapt',0)""")
rep("""            online[i]=data;generation[i]+=1
            for v in net[i]:busy.pop((i,v),None);busy.pop((v,i),None)""", """            online[i]=data;generation[i]+=1;port_out[i]=port_in[i]=t
            for v in net[i]:busy.pop((i,v),None);busy.pop((v,i),None)""")
rep("        if kind=='sample':", "        if kind=='adapt':adapt(t);continue\n        if kind=='sample':")
rep("""            msg,payload,gu,gv=data
            if not online[i] or generation[src]!=gu or generation[i]!=gv:lost_messages+=1;continue""", """            msg,payload,gu,gv,eg=data
            if dedup and msg=='block':block_pending.pop((src,i,payload,gu,gv,eg),None)
            if (not online[i] or not online[src] or generation[src]!=gu or generation[i]!=gv
                or i not in net[src] or edge_versions[min(i,src),max(i,src)]!=eg):lost_messages+=1;continue""")
rep("edges=tuple((v,max(0.,busy.get((i,v),0.)-t),bw(t),online[v]) for v in sorted(net[i]))", "edges=tuple((v,max(0.,port_out[i]-t),bw(t),online[v]) for v in sorted(net[i]))")
rep("    return r,history\n\ndef job", """    r.update(connection=connection,routing=routing,port_factor=port_factor,base_edges=overlay_ctl.base_edges,
        shortcut_changes=overlay_ctl.changes,shortcut_mean=overlay_ctl.mean_links(),handshake_bytes=traffic['handshake'],
        peer_capacity_bits_per_s_phase0=bw(0.),dedup=int(dedup),dedup_suppressed=dedup_count,dedup_bytes=dedup_bytes,**routes_ctl.metrics())
    return r,history

def job""")
# Use a dedicated runner. Leave reference CLI untouched in the original file.
s=s.split("\ndef job(a):return run(*a)")[0]+"\n"
(root/'integrated_sim.py').write_text(s)
