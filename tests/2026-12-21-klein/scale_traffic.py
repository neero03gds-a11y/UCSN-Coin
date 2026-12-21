"""One independent larger-network traffic sensitivity with same offered packets per peer."""
import simulate_klein as k
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
    modes=['v2','mobius10','adaptive_hybrid','adaptive_load_hybrid']
    jobs=[(216,m,704,l,False) for m in modes for l in [54,216]]
    rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for x in pool.map(k.traffic_job,jobs):
            rows.append(x);print('scale',x['mode'],x['offered_per_tick'],x['p95_ms'],x['delivery'],flush=True)
    k.write_csv('scale_traffic.csv',rows)
