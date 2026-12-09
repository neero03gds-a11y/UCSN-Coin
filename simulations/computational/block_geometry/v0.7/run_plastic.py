import json,csv,itertools
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import plastic_sim as s
P=Path(__file__).parent

def task(cfg):
    profile,seed,policy=cfg; trace=[]; row=s.run(profile,seed,policy,trace=trace)
    return row,trace
if __name__=='__main__':
    configs=list(itertools.product(s.PROFILES,[31,32,33],s.POLICIES))
    results=[]; traces=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row,trace in pool.map(task,configs):
            results.append(row);traces.append({'profile':row['profile'],'seed':row['seed'],'policy':row['policy'],'snapshots':trace});print(row['profile'],row['seed'],row['policy'],round(row['tx_per_s'],2),round(row['completion'],3),row['link_changes'],flush=True)
    s.write(P/'plastic_results.csv',results)
    (P/'plastic_traces.json').write_text(json.dumps({'points':s.P.tolist(),'base_edges':sorted(s.BASE),'runs':traces},separators=(',',':')))
