"""Research-only, group-disjoint selection and frozen evaluation of alert rules."""
import os
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from random import Random
import csv
import json
import sys
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from simulate import PRIVATE, UNIT, settle

GOOD = ("support","bills","expenses","advance","relatives")
BAD = ("bounce","ring","delayed","twin")
NAMES = GOOD + BAD
SPLITS = {"train":(731000,1000), "validation":(821000,800),
          "test":(913000,1000), "stress":(1103000,500)}
# Per-group ranges in percent for short lags and tightly clustered amounts.
# Synthetic assumptions, not population estimates.
RANGES = {
    "support": ((5,50),(5,65)), "bills": ((10,65),(10,70)),
    "expenses": ((20,85),(10,80)), "advance": ((5,50),(35,100)),
    "relatives": ((10,65),(10,75)), "bounce": ((40,100),(40,100)),
    "ring": ((35,100),(35,100)), "delayed": ((0,20),(40,100))
}
HOURS = (1,6,24,96,168)
PCTS = (5,20,100)
FEATURES = ["frequency"] + [f"path{length}_{h}h_{p}pct"
    for length in (2,3) for h in HOURS for p in PCTS]


def sample(group, label, stress=False):
    name = "expenses" if label == "twin" else label
    r = Random(group*100 + NAMES.index(name))
    common = Random(group*100 + 93)
    a,b,c = common.sample(PRIVATE,3)
    speed, close = [r.randint(*limits) for limits in RANGES[name]]
    if stress:
        # Deliberately move benign and artificial timing/amount patterns closer.
        speed = (speed+r.randrange(101))//2
        close = (close+r.randrange(101))//2
    rows = []
    def pay(t,x,y,value):
        rows.append((len(rows),t,x,y,value,"final"))
    def lag():
        return r.randint(1,360) if r.randrange(100)<speed else r.randint(361,4320)
    def amounts(n,base):
        width = base//60 if r.randrange(100)<close else base//3
        dx = [r.randint(-width,width) for _ in range(n-1)]
        return [base+x for x in dx]+[base-sum(dx)]
    for month in range(12):
        start = month*43200
        # The same two background transfers in all nine members of a group.
        for _ in range(2):
            x,y = common.sample(PRIVATE,2)
            pay(start+common.randrange(43200),x,y,UNIT)
        if name in ("ring","relatives"):
            offset = r.randint(-400000,400000)
            for j,base in enumerate((UNIT+offset,UNIT-offset)):
                t = start+j*21600+r.randrange(1440)
                v,w,z = amounts(3,base)
                pay(t,a,b,v)
                t += lag()
                pay(t,b,c,w)
                pay(t+lag(),c,a,z)
        else:
            d,e = r.randint(-300000,300000),r.randint(-300000,300000)
            for j,base in enumerate((UNIT+d,UNIT+e,UNIT-d-e)):
                t = start+j*14400+r.randrange(1440)
                u,v = amounts(2,base)
                x,y = a,b
                if name=="support" and j==1:
                    y = c
                if name=="bills" and (month+j)%2:
                    x,y = y,x
                pay(t,x,y,u)
                if name=="support" and r.random()<0.8:
                    pay(t+lag(),x,y,v)
                else:
                    pay(t+lag(),y,x,v)
    assert len(rows)==96 and sum(t[4] for t in rows)==96*UNIT
    assert min(t[4] for t in rows)>0 and len(settle(rows))==96
    return rows


def features(rows):
    # No names, scenario labels, IDs, seed or wallet count as predictors.
    edges = defaultdict(list)
    for t,i,a,b,value in settle(rows):
        edges[a,b].append((t,i,value))
    def later(a,b,t):
        es = edges.get((a,b),())
        k = bisect_right(es,(t,float("inf")))
        return es[k] if k<len(es) else None
    paths = defaultdict(list)
    def record(key,start,end,ids,values):
        span = end-start
        if span <= HOURS[-1]*60:
            vmax = max(values)
            paths["".join(sorted(key))].append(
                (end,start,ids,span,100*(vmax-min(values)),vmax))
    for (a,b),entries in edges.items():
        for t,i,v in entries:
            rev = later(b,a,t)
            if rev:
                record(a+b,t,rev[0],(i,rev[1]),(v,rev[2]))
            for c in PRIVATE:
                if c in (a,b):
                    continue
                hop = later(b,c,t)
                if not hop or hop[0]-t>HOURS[-1]*60:
                    continue
                tail = later(c,a,hop[0])
                if tail:
                    record(a+b+c,t,tail[0],(i,hop[1],tail[1]),(v,hop[2],tail[2]))
    best = [0]*len(FEATURES)
    best[0] = max((len(es) for es in edges.values()),default=0)
    for key,options in paths.items():
        options.sort()
        pos = 1+(len(key)-2)*len(HOURS)*len(PCTS)
        for h in HOURS:
            for p in PCTS:
                used = set()
                count = 0
                for _,_,ids,span,delta,vmax in options:
                    if span<=h*60 and delta<=p*vmax and used.isdisjoint(ids):
                        used.update(ids)
                        count += 1
                best[pos] = max(best[pos],count)
                pos += 1
    return best


def dataset(split):
    start,n = SPLITS[split]
    rows = []
    for group in range(start,start+n):
        for label in NAMES:
            events = sample(group,label,split=="stress")
            f = features(events)
            if group==start:
                assert features(events[::-1]+[events[0]])==f
            if label=="expenses":
                control = events,f
            if label=="twin":
                assert control==(events,f)
            rows.append(f)
    print(split,n*len(NAMES),flush=True)
    return np.array(rows,dtype=int),np.tile([0]*len(GOOD)+[1]*len(BAD),n)


def candidates(x,y):
    models = {}
    for depth in (3,6):
        models[f"tree{depth}"] = DecisionTreeClassifier(max_depth=depth,
            min_samples_leaf=40,random_state=17,class_weight="balanced").fit(x,y)
    models["forest"] = RandomForestClassifier(n_estimators=80,max_depth=7,
        min_samples_leaf=20,random_state=17,n_jobs=1,class_weight="balanced").fit(x,y)
    return models


def scores(models,x):
    out = {"frequency":x[:,0]}
    for h in HOURS:
        out[f"time{h}"] = np.maximum(*[x[:,FEATURES.index(f"path{k}_{h}h_100pct")]
                                        for k in (2,3)])
    for name,m in models.items():
        out[name] = m.predict_proba(x)[:,1]
    return out


def evaluate(s,cut):
    return (s>=cut).reshape(-1,len(NAMES)).sum(axis=0).tolist()


def select(validation):
    # Choose cutoffs on validation only. Ties prefer fewer false alarms.
    chosen = {}
    for mode,limit in (("strict",0.01),("review",0.05),("balanced",None)):
        ranks = {}
        for name,s in validation.items():
            n = len(s)//len(NAMES)
            for cut in np.append(np.unique(s),s.max()+1):
                counts = evaluate(s,cut)
                fp = sum(counts[:len(GOOD)])/(n*len(GOOD))
                tp = sum(counts[len(GOOD):])/(n*len(BAD))
                if limit is not None and max(counts[:len(GOOD)])>limit*n:
                    continue
                rank = (tp if limit is not None else tp-fp,-fp,float(cut))
                if name not in ranks or rank>ranks[name][0]:
                    ranks[name] = rank,float(cut)
        name = max(ranks,key=lambda k:ranks[k][0][:2])
        chosen[mode] = {"winner":name,"cuts":{k:r[1] for k,r in ranks.items()}}
    return chosen


def run(out):
    out.mkdir(exist_ok=True,parents=True)
    models = candidates(*dataset("train"))
    val = scores(models,dataset("validation")[0])
    fixed = select(val)
    (out/"selection.json").write_text(json.dumps(fixed,indent=2)+"\n")
    print("locked",[(m,k["winner"]) for m,k in fixed.items()],flush=True)
    with (out/"evaluation.csv").open("w",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(["split","mode","model","selected","n_each",*NAMES,
                         "false_alarms","missed","balanced_accuracy"])
        for split in ("validation","test","stress"):
            outputs = val if split=="validation" else scores(models,dataset(split)[0])
            n = SPLITS[split][1]
            for mode,spec in fixed.items():
                for model,cut in spec["cuts"].items():
                    counts = evaluate(outputs[model],cut)
                    assert counts[NAMES.index("expenses")]==counts[NAMES.index("twin")]
                    fp = sum(counts[:len(GOOD)])
                    fn = len(BAD)*n-sum(counts[len(GOOD):])
                    ba = 1-(fp/len(GOOD)+fn/len(BAD))/(2*n)
                    line=[split,mode,model,int(model==spec["winner"]),n,*counts,fp,fn,round(ba,6)]
                    writer.writerow(line)
                    if model==spec["winner"]:
                        print(line,flush=True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
