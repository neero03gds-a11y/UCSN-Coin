"""Generate routing_sim.py from byte-verified, unmodified v0.7 source."""
from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
raw=(p/'overlay_sim.py').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='8d802698b2a5a690331c612c2e96007090327664'
s=raw.decode()
replacements=[
('import argparse, csv, heapq, itertools, math, random','import argparse, csv, heapq, itertools, math, random\nfrom equal_routes import EqualRoutes'),
('def run(profile,seed,policy):','def run(profile,seed,policy,routing="original"):\n    router=EqualRoutes(routing,seed,N)'),
('dist,pred=floyd_warshall(W,directed=True,return_predecessors=True)','dist,pred=floyd_warshall(W,directed=True,return_predecessors=True)\n        router.rebuild(t,adj,W,lat,bws[phase(t)],stale_wait)'),
('def route(s,d):','def route(s,d,size):'),
('if s==d:return (s,)','if s==d:return router.choose(s,d,(s,),size)'),
('return tuple(reversed(p))','return router.choose(s,d,tuple(reversed(p)),size)'),
('p=route(s,d);attempts[j]+=1','p=route(s,d,TX_BYTES);attempts[j]+=1'),
('p=route(s,d)\n                if p:','p=route(s,d,BG_BYTES)\n                if p:'),
('return dict(profile=profile,seed=seed,policy=policy,peers=N,','return dict(profile=profile,seed=seed,policy=policy,routing=routing,**router.metrics(),peers=N,')]
for a,b in replacements:
    assert s.count(a)==1,a;s=s.replace(a,b)
(p/'routing_sim.py').write_bytes(s.encode())
