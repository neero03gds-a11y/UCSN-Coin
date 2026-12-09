import json,csv,statistics as st,math,collections
from pathlib import Path
p=Path(__file__).parent
first=json.loads((p/'plastic_traces.json').read_text());first['runs']+=json.loads((p/'need_traces.json').read_text())['runs']
rows=[r for f in ('overlay_results.csv','plastic_results.csv','need_results.csv') for r in csv.DictReader((p/f).open())]
assert len(rows)==48
cols=['tx_per_s','completion','p95_s','within1','within3','bytes_per_completed','background_completed','mean_extra_links','link_changes','retries']
out=[]
for profile in ['shift','stress']:
 for pol in dict.fromkeys(r['policy'] for r in rows):
  g=[r for r in rows if r['profile']==profile and r['policy']==pol];assert len(g)==3
  row={'profile':profile,'policy':pol,'runs':len(g)}
  for k in cols:
   v=[float(r[k]) for r in g];row[k]=st.mean(v);row[k+'_sd']=st.stdev(v)
  out.append(row)
with (p/'combined_summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
shape=[]
for r in first['runs']:
 prev=None
 for x in r['snapshots']:
  E={tuple(e) for e in x['edges']}; H={i for i,c in enumerate(x['capacity']) if c==max(x['capacity']) and x['online'][i]};on=sum(x['online']); k=len(H);adj=collections.defaultdict(set)
  for i,j in E:adj[i].add(j);adj[j].add(i)
  shape.append({'profile':r['profile'],'policy':r['policy'],'seed':r['seed'],'time':x['time'],'edges':len(E),'strength_mean':st.mean(x['strength']) if E else 0,'retired':x['retired'],'online':on,'completed':x['completed'],'high_endpoint_fraction':sum(i in H or j in H for i,j in E)/len(E) if E else '', 'uniform_pair_high_reference':1-((on-k)*(on-k-1))/(on*(on-1)), 'extra_triangles':sum(len(adj[i]&adj[j]) for i,j in E)//3,'extra_degree_max':max(map(len,adj.values()),default=0),'mean_extra_length':st.mean(math.dist(first['points'][i],first['points'][j]) for i,j in E) if E else 0,'jaccard_previous':len(E&prev)/len(E|prev) if prev is not None and E|prev else ''})
  prev=E
with (p/'evolution_metrics.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=shape[0]);w.writeheader();w.writerows(shape)
