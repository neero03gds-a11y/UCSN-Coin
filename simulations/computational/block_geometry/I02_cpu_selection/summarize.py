"""Aggregate per-case means; no CPU times imputed."""
import argparse,csv,json,itertools,statistics
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--cases',type=Path,default=Path('cases'));p.add_argument('--out',type=Path,default=Path('summary.csv'));a=p.parse_args()
 rows=[json.loads(f.read_text()) for f in sorted(a.cases.glob('*.json'))]
 models=['fcc','regional_free','free'];profiles=['local75','hotspot','corridor'];seeds=[401,402,403]
 assert len(rows)==27 and {(r['seed'],r['model'],r['profile']) for r in rows}==set(itertools.product(seeds,models,profiles))
 assert all(r['blocks']==r['exact_selection_matches'] and r['matching_archive_fields']==97 for r in rows)
 keys=['original_ms_block','stateless_ms_block','incremental_ms_block','bucketed_ms_block','archived_dag2_ms_block'];out=[]
 for m,p in [('all','all')]+list(itertools.product(models,profiles)):
  rs=[r for r in rows if (m=='all' or r['model']==m) and (p=='all' or r['profile']==p)]
  row=dict(model=m,profile=p,cases=len(rs),blocks=sum(r['blocks'] for r in rs),exact_selection_matches=sum(r['exact_selection_matches'] for r in rs),archive_fields_matched=sum(r['matching_archive_fields'] for r in rs))
  for k in keys:row[k+'_mean']=statistics.mean(r[k] for r in rs);row[k+'_sd']=statistics.stdev(r[k] for r in rs)
  row['bucket_reduction_pct']=100*(1-row['bucketed_ms_block_mean']/row['original_ms_block_mean']);row['bucket_speedup']=row['original_ms_block_mean']/row['bucketed_ms_block_mean'];row['bucket_vs_archived_dag2_ratio']=row['bucketed_ms_block_mean']/row['archived_dag2_ms_block_mean'];row['min_paired_bucket_reduction_pct']=min(100*(1-r['bucketed_ms_block']/r['original_ms_block']) for r in rs);row['max_paired_bucket_reduction_pct']=max(100*(1-r['bucketed_ms_block']/r['original_ms_block']) for r in rs)
  out.append(row)
 with a.out.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
 print(out[0])
if __name__=='__main__':main()
