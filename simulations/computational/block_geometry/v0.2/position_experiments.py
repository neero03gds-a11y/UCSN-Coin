#!/usr/bin/env python3
"""Sensitivity: local deterministic position preference and parent maturity.
No reservation service: same position remains contestable; fallback to all sites.
"""
import argparse,csv
from pathlib import Path
from network_sim import run
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path,default=Path('position_results.csv')); a=p.parse_args()
    rows=[]
    for peers,attempts,seeds in [(12,240,3),(48,600,2)]:
        for model in ['2D','3D']:
            for choice,guard in [('uniform',0),('bucket',0),('uniform',.6),('uniform',2.5),('bucket',.6),('bucket',2.5)]:
                for seed in range(seeds):
                    r=run(model,'high',seed,attempts,peers,'stripe',choice,guard); rows.append(r); print(peers,model,choice,guard,seed,round(r['acceptance'],3),round(r['tx_per_s'],2),flush=True)
    with a.csv.open('w',newline='') as f: wr=csv.DictWriter(f,fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
