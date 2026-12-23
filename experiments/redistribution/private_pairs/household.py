"""Additional household-only challenge. No retuning or selection on these data."""
from optimize import candidates, dataset, scores, features, UNIT
from pathlib import Path
from random import Random
import csv
import json
import sys


def household(i, variant):
    r = Random(1200000+i)
    rows = []
    def add(t,a,b,value):
        rows.append((len(rows),t,a,b,value,"final"))
    for m in range(12):
        t = 43200*m
        add(t+50,"D","C",UNIT)  # grandparent to child
        add(t+20000,"A","C",UNIT)  # pocket money
        for j in range(3):
            s = t + j*14400 + r.randrange(720)
            x = r.randint(-350000,350000)
            minutes = r.randint(5,180)
            days = r.randint(1,7)
            if variant=="pool":
                # One partner manages the common account and sends funds as needed.
                if j==0:
                    add(s,"A","B",3*UNIT)
                    add(s+minutes,"B","A",500000)
                else:
                    add(s,"B","A",625000+x)
                    add(s+days*1440,"B","A",625000-x)
            elif variant=="alternating":
                # Partners take turns fronting costs and transferring their shares.
                a,b = ("A","B") if (j+m)%2 else ("B","A")
                add(s,a,b,UNIT+x)
                add(s+days*1440,b,a,UNIT-x)
            elif variant=="equal":
                # Two equal transfers for independent obligations near settlement time.
                add(s,"A","B",UNIT)
                add(s+minutes,"B","A",UNIT)
            else:
                raise ValueError(variant)
    assert len(rows)==96 and sum(r[4] for r in rows)==96*UNIT
    f = features(rows)
    for m in range(12):
        add(m*43200+10,"Employer","A",10*UNIT)
        add(m*43200+700,"B","Utility",UNIT)
        add(m*43200+900,"A","Shop",UNIT)
    assert f==features(rows)
    return f


if __name__=="__main__":
    path = Path(sys.argv[1])
    fixed = json.loads((path/"selection.json").read_text())
    models = candidates(*dataset("train"))
    import numpy as np
    with (path/"household.csv").open("w",newline="") as out:
        writer=csv.writer(out,lineterminator="\n")
        writer.writerow(["profile","n",*fixed])
        for variant in ("pool","alternating","equal"):
            s = scores(models,np.array([household(i,variant) for i in range(1000)]))
            row = [variant,1000]
            for spec in fixed.values():
                name = spec["winner"]
                row.append(int((s[name]>=spec["cuts"][name]).sum()))
            writer.writerow(row)
            print(row)
