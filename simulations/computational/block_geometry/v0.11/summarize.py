#!/usr/bin/env python3
"""Merge paired batches, check invariants and produce the report's grouped CSV."""
import argparse,csv,statistics
from pathlib import Path
from experiment import KEYS,write

def main():
 p=argparse.ArgumentParser();p.add_argument('batches',nargs='+',type=Path);p.add_argument('--out',type=Path,default=Path('.'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 rows=[];hist=[]
 for b in a.batches:
  for name,dest in [('results.csv',rows),('history.csv',hist)]:
   with (b/name).open() as f:dest.extend(csv.DictReader(f))
 assert len({(x['profile'],x['model'],x['arm'],x['seed'],x['dedup'],x['port_factor']) for x in rows})==len(rows)
 for x in rows:
  assert x['original_hops']==x['selected_hops']
  assert int(x['made'])+int(x['skipped'])+int(x['offline_props'])==int(x['attempts'])
  assert int(x['accepted'])+int(x['collision'])+int(x['dependency_rejected'])==int(x['made'])
 for key in {(x['profile'],x['seed']) for x in rows}:
  assert len({(x['offered'],x['attempts'],x['offline_props']) for x in rows if (x['profile'],x['seed'])==key})==1
 summary=[]
 for k in sorted({(x['profile'],x['model'],x['arm']) for x in rows}):
  g=[x for x in rows if (x['profile'],x['model'],x['arm'])==k]
  d=dict(zip(('profile','model','arm'),k));d['runs']=len(g)
  for m in KEYS:
   v=[float(x[m]) for x in g];d[m]=statistics.mean(v);d[m+'_sd']=statistics.stdev(v) if len(v)>1 else 0.
  d['acceptance']=statistics.mean(float(x['accepted'])/max(1,float(x['made'])) for x in g)
  d['block_traffic_share']=statistics.mean(float(x['block_bytes'])/sum(float(x[m]) for m in ['block_bytes','tx_bytes','telemetry_bytes','inventory_bytes','handshake_bytes']) for x in g)
  summary.append(d)
 write(a.out/'integrated_results.csv',rows);write(a.out/'integrated_history.csv',hist);write(a.out/'summary.csv',summary)
if __name__=='__main__':main()
