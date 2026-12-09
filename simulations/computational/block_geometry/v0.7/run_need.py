import json,csv,itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from run_plastic import task
import plastic_sim as s
P=Path(__file__).parent
if __name__=='__main__':
    configs=list(itertools.product(s.PROFILES,[31,32,33],['plastic_need']))
    results=[];traces=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row,trace in pool.map(task,configs):
            results.append(row);traces.append({'profile':row['profile'],'seed':row['seed'],'policy':row['policy'],'snapshots':trace});print(row['profile'],row['seed'],row['policy'],round(row['tx_per_s'],2),round(row['completion'],3),row['link_changes'],flush=True)
    s.write(P/'need_results.csv',results)
    (P/'need_traces.json').write_text(json.dumps({'points':s.P.tolist(),'base_edges':sorted(s.BASE),'runs':traces},separators=(',',':')))
