#!/usr/bin/env python3
"""Independent load-awareness sensitivity (same budgets; selection only, not future data)."""
import simulate_klein as k
import json,itertools
from concurrent.futures import ProcessPoolExecutor
MODES=['adaptive_load','adaptive_load_hybrid']
if __name__=='__main__':
    static=[];traffic=[]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for x in pool.map(k.static_job,itertools.product(k.SIZES,MODES)):
            static.append(x);print('load static',x['n'],x['mode'],round(x['mean_hops'],3),x['diameter'],x['deltas'],flush=True)
        k.write_csv('load_topology.csv',static,omit=('candidates',))
        for x in pool.map(k.traffic_job,[(64,m,seed,64,fault) for m in MODES for seed in k.s.SEEDS for fault in [False,True]]):
            traffic.append(x);print('load traffic',x['mode'],x['seed'],x['fault'],x['p95_ms'],flush=True)
        k.write_csv('load_traffic.csv',traffic)
    (k.ROOT/'load_angle_decisions.json').write_text(json.dumps([{'n':r['n'],'mode':r['mode'],'angles':r['angles'],'deltas':r['deltas'],'choices':r['candidates']} for r in static],indent=2))
