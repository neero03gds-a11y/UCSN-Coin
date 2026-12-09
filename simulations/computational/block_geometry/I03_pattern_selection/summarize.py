import argparse,csv,json,statistics
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--cases',type=Path,default=Path('cases'));p.add_argument('--out',type=Path,default=Path('.'));a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
rows=[json.loads(f.read_text()) for f in sorted(a.cases.glob('*.json'))]
assert len(rows)==27 and len({(r['seed'],r['model'],r['profile']) for r in rows})==27
assert all(r['blocks']==r['exact_selection_matches'] and r['matching_archive_fields']==97 for r in rows)
def write(name,rs):
    with (a.out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
write('results.csv',rows)
summary=[]
for key,grp in [('all',rows)]+[(s,[r for r in rows if r['profile']==s]) for s in ('local75','hotspot','corridor')]+[(s,[r for r in rows if r['model']==s]) for s in ('fcc','regional_free','free')]:
    m=lambda k:statistics.mean(r[k] for r in grp)
    x,y=m('i02_ms_block'),m('i03_ms_block');bs=sum(r['blocks'] for r in grp)
    summary.append(dict(group=key,cases=len(grp),blocks=bs,i02_ms_block=x,i03_ms_block=y,saving_pct=100*(1-y/x),faster_cases=sum(r['i03_ms_block']<r['i02_ms_block'] for r in grp),min_saving_pct=min(100*(1-r['i03_ms_block']/r['i02_ms_block']) for r in grp),max_saving_pct=max(100*(1-r['i03_ms_block']/r['i02_ms_block']) for r in grp),weighted_i02_ms_block=sum(r['blocks']*r['i02_ms_block'] for r in grp)/bs,weighted_i03_ms_block=sum(r['blocks']*r['i03_ms_block'] for r in grp)/bs,archived_dag2_ms_block=m('archived_dag2_ms_block'),i02_last_index_container_bytes=m('i02_index_container_bytes'),i03_last_index_container_bytes=m('i03_index_container_bytes'),matching_fields=sum(r['matching_archive_fields'] for r in grp)))
write('summary.csv',summary)
write('verification.csv',[dict(seed=r['seed'],model=r['model'],profile=r['profile'],exact_selection_matches=r['exact_selection_matches'],archive_fields=r['matching_archive_fields'],selection_digest=r['selection_digest'],verified=True) for r in rows])
for r in summary:print(r['group'],r['cases'],round(r['i02_ms_block'],4),round(r['i03_ms_block'],4),round(r['saving_pct'],2),r['faster_cases'])
