"""H3.3c.2c.3c.2a: local queued-packet suffix repair on actual M1 queues.

A relay changes only its own queued packet, never a remote/in-flight copy.
Direct-neighbor observations and independently verified service bindings
are inputs, not global failure truth. Prefix work stays charged. Update
future edge reservations and current queue counters atomically. No new
financial admission or leader election. Full-engine feedback/CPU/address
integration is a subsequent gate.
"""
from collections import Counter
from dataclasses import replace
from h3_local_neighbor_policy import RouteHint, retarget

def redirect_queued(*, queues, active, qout, qin, reserved, edge, item,
                    env, bindings, policy, candidates, suspects, t):
    """Return (new_envelope,new_packet) or None without changing a queue.

    candidates: iterable of (suffix, estimated_tail_ticks), cached topology
    hints for this relay only. suspects: locally suspected neighbor IDs.
    The original queued object must occur exactly once. No direct delivery
    shortcut. The original tx/phase and traversed prefix are immutable.
    """
    pkt,enqueued=item
    j,phase,path,h=pkt
    assert 0<=h<len(path) and path[h]==edge
    assert env.tx==j and env.group==phase
    assert env.target==path[-1][1]
    n,old_next=edge
    prefix=path[:h]
    visited=(path[0][0],)+tuple(e[1] for e in prefix)
    assert env.visited==visited and visited[-1]==n
    assert env.hops_left>=0
    q=queues[edge]
    lanes=[lane for lane in q.q if item in lane]
    assert len(lanes)==1 and lanes[0].count(item)==1
    assert edge in active and qout[n]>0 and qin[old_next]>0
    assert all(reserved[e]>=count for e,count in Counter(path[h:]).items())
    updated=retarget(env,bindings)
    if old_next not in suspects and updated==env:
        return None
    options={}
    hints=[]
    for suffix,tail_ticks in candidates:
        suffix=tuple(suffix)
        if not suffix or len(suffix)>env.hops_left:continue
        if suffix[0][0]!=n or suffix[-1][1]!=updated.target:continue
        if any(a[1]!=b[0] for a,b in zip(suffix,suffix[1:])):continue
        nodes=tuple(e[1] for e in suffix)
        if len(set(nodes))!=len(nodes) or set(nodes)&set(visited):continue
        peer=nodes[0]
        if peer in suspects or peer not in policy.neighbors.peers:continue
        if type(tail_ticks) is not int or tail_ticks<0:continue
        hint=RouteHint(peer,updated.target,tail_ticks,len(suffix)-1)
        # Match the local policy objective for two candidates with same peer.
        rank=(policy.time_price*tail_ticks+policy.hop_price*len(suffix),suffix)
        if peer not in options or rank<options[peer][0]:
            options[peer]=(rank,suffix,hint)
    hints=[v[2] for v in options.values()]
    hop=policy.choose(updated,hints,t,preferred=old_next)
    if hop is None:return None
    suffix=options[hop][1]
    newedge=suffix[0]
    newpath=prefix+suffix
    newpkt=(j,phase,newpath,h)
    if newpkt==pkt and updated==env:return None
    # Prepare the destination queue/classification before mutation.
    newq=queues[newedge]
    lane=newq.classify(newpkt)
    assert 0<=lane<len(newq.q)
    # No spent reservation is touched. Only the unserved suffix changes.
    lanes[0].remove(item)
    qout[n]-=1;qin[old_next]-=1
    if not q:active.discard(edge)
    for e in path[h:]:reserved[e]-=1
    for e in suffix:reserved[e]+=1
    newq.append((newpkt,t));active.add(newedge)
    qout[n]+=1;qin[hop]+=1
    return updated,newpkt

def forwarded_envelope(env,pkt):
    """Advance the envelope only AFTER actual hop service."""
    _,_,path,h=pkt
    assert path[h][0]==env.visited[-1]
    return env.forward(path[h][1])
