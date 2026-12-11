"""Report cost/time Pareto frontiers only for matched evaluation cohorts."""
import argparse,json
from collections import defaultdict
from pathlib import Path

def front(rows,cost="cost_per_success",delay="system_p95_ms"):
    assert rows and len({(r["input_hash"],r["state_hash"],r["success"]) for r in rows})==1
    assert all(r[cost]>=0 and r[delay]>=0 for r in rows)
    return [r for r in rows if not any(
        q[cost]<=r[cost] and q[delay]<=r[delay] and
        (q[cost]<r[cost] or q[delay]<r[delay]) for q in rows)]

def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        if r["phase"]=="evaluation":
            groups[(r["seed"],r["profile"],r["recovery_mode"],r["ticks"])].append(r)
    result=[]
    for key,rs in sorted(groups.items()):
        assert len({(r["candidate"],r["weight"]) for r in rs})==len(rs)
        assert len(rs)>=2
        for metric in ("system_p95_ms","immediate_p95_ms","ledger_p95_all_ms","mean_ms"):
            f=front(rs,delay=metric)
            result.append(dict(group=key,delay_metric=metric,compared=len(rs),
                frontier=[dict(candidate=r["candidate"],weight=r["weight"],cost_per_success=r["cost_per_success"],
                    delay=r[metric],resource_cost_proxy=r["resource_cost_proxy"]) for r in sorted(f,key=lambda r:(r["cost_per_success"],r[metric]))]))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("files",type=Path,nargs="+");p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=[json.loads(line) for path in a.files for line in path.read_text().splitlines() if line.strip()]
    summary=summarize(rows)
    a.out.write_text(json.dumps(summary,indent=2)+"\n")
    for group in summary:print(json.dumps(group))
if __name__=="__main__":main()
