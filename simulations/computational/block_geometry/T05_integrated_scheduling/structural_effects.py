"""Analyze completed structural factorial cohorts only. Negative deltas
mean less cost/latency; positive reach deltas mean more causal coverage.
Do not infer statistical significance from a single seed."""
import argparse,json
from collections import defaultdict
from pathlib import Path
from cost_time_objective import pareto

ARM_NAMES=("r2","dag2","st_base","r2_growth","dag2_growth","st_growth",
           "st_open_off","st_open_remote","st_all_off")
METRICS=("model_cost_per_request","successful_payment_p95_ms","system_p95_ms",
         "ledger_p95_all_ms","exact_directed_reach","cpu_units","hop_kb_tx")
def analyze(rows):
    groups=defaultdict(list)
    for r in rows:
        if r["phase"]=="evaluation":
            groups[(r["profile"],r["recovery_mode"],r["seed"],r["ticks"],r["time_weight"],r["time_window_ticks"])].append(r)
    result=[]
    for key,rs in sorted(groups.items()):
        assert len(rs)==len(ARM_NAMES),"incomplete or duplicate cohort"
        a={r["candidate"]:r for r in rs}
        assert set(a)==set(ARM_NAMES)
        assert len({(r["input_hash"],r["state_hash"],r["offered"],r["success"]) for r in rs})==1
        def delta(new,old):
            return {k:a[new][k]-a[old][k] for k in METRICS}
        def compare(new,old):
            d=delta(new,old)
            return dict(delta=d,percent={k:100*d[k]/a[old][k] if a[old][k] else None for k in METRICS})
        growth={p:compare(g,b) for p,b,g in (("r2","r2","r2_growth"),("dag2","dag2","dag2_growth"),("st","st_base","st_growth"))}
        interactions={}
        for p in ("r2","dag2"):
            interactions["st_vs_"+p]={k:growth["st"]["delta"][k]-growth[p]["delta"][k] for k in METRICS}
        block={p:{"base":compare("st_base",p),"growth":compare("st_growth",p+"_growth")} for p in ("r2","dag2")}
        result.append(dict(group=key,block_effect=block,growth_effect=growth,
             difference_in_differences=interactions,
             open_transport=compare("st_open_off","st_growth"),
             remote_mlp=compare("st_open_remote","st_open_off"),
             parent_mlp=compare("st_open_off","st_all_off"),
             combined_vs_r2=compare("st_open_remote","r2"),
             combined_vs_dag2=compare("st_open_remote","dag2"),
             frontier=[r["candidate"] for r in pareto([dict(r,cost=r["model_cost_per_request"],delay=r["successful_payment_p95_ms"],feasible=True) for r in rs])]))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("files",type=Path,nargs="+");p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=[json.loads(line) for path in a.files for line in path.read_text().splitlines() if line.strip()]
    summary=analyze(rows)
    a.out.write_text(json.dumps(summary,indent=2)+"\n")
    for group in summary:print(json.dumps(group))
if __name__=="__main__":main()
