"""ECO-R005. Standalone synthetic experiment. No network, accounts or real funds."""
from collections import Counter, defaultdict
from bisect import bisect_right
from random import Random
from pathlib import Path
import csv
import json
import sys

SEED, N, END = 20261224, 1000, 360 * 1440
PRIVATE = "ABCDE"
ADDRESSES = frozenset(PRIVATE)
PROFILES = ("family", "expenses", "bounce", "ring", "delayed", "twin", "shop")
HOURS, MINIMA = (1, 6, 24), (6, 12, 24)
UNIT = 1_000_000


def generate(i, profile):
    # All times in minutes. Hidden intent is never passed to the detector.
    base = "expenses" if profile == "twin" else profile
    rng = Random(SEED + 100*i + PROFILES.index(base))
    bg = Random(SEED + 100*i + 70)
    prompt = rng.randint(10, 80) if base == "expenses" else rng.randint(30, 100)
    rows = []
    def add(t, a, b, amount):
        rows.append((len(rows), t, a, b, amount, "final"))

    def lag():
        if base == "delayed":
            return rng.randint(1500, 4320)
        return rng.randint(1, 180) if rng.randrange(100) < prompt else rng.randint(181, 2880)

    for m in range(12):
        start = m * 30 * 1440
        if base == "ring":
            for j in range(2):
                t = start + j*15*1440 + rng.randrange(1440)
                x, y = rng.randint(-200000, 200000), rng.randint(-200000, 200000)
                add(t, "A", "B", UNIT+x)
                t += lag()
                add(t, "B", "C", UNIT+y)
                add(t+lag(), "C", "A", UNIT-x-y)
        else:
            for j in range(3):
                t = start + j*10*1440 + rng.randrange(1440)
                x = rng.randint(-400000, 400000)
                if base == "family":
                    add(t, "A", "B", UNIT+x)
                    add(t+lag(), "A", "C", UNIT-x)
                elif base == "shop":
                    add(t, "A", "S", UNIT+x)
                    add(t+lag(), "B", "S", UNIT-x)
                else:
                    add(t, "A", "B", UNIT+x)
                    add(t+lag(), "B", "A", UNIT-x)
        for _ in range(2):
            a, b = bg.sample(PRIVATE, 2)
            add(start+bg.randrange(30*1440), a, b, UNIT)
    assert len(rows) == 96 and sum(r[4] for r in rows) == 96*UNIT
    assert all(0 <= r[1] < END and r[4] > 0 for r in rows)
    # Receipt retry, hold, pending, rejection, unknown and excluded endpoint.
    return rows + [rows[0], (*rows[0][:5], "hold"),
                   (96,1,"A","B",UNIT,"pending"), (97,2,"A","B",UNIT,"rejected"),
                   (98,3,"A","?",UNIT,"final"), (99,END,"A","B",UNIT,"final")]


def settle(rows):
    by_id = {}
    for r in rows:
        ident, t, a, b, amount, status = r
        if status != "final" or not 0 <= t < END:
            continue
        if by_id.setdefault(ident, r) != r:
            raise ValueError("conflicting final receipts")
    return sorted((r[1], r[0], r[2], r[3], r[4]) for r in by_id.values()
                  if r[2] in ADDRESSES and r[3] in ADDRESSES and r[2] != r[3])


def measure(rows):
    ledger = settle(rows)
    edges = defaultdict(list)
    for t, ident, a, b, value in ledger:
        edges[a,b].append((t,ident,value))
    stats, candidates = {}, defaultdict(list)
    def later(a, b, t):
        es = edges.get((a,b), ())
        i = bisect_right(es, (t, float("inf")))
        return es[i] if i < len(es) else None

    for (a,b), entries in edges.items():
        gaps = []
        for t, ident, _ in entries:
            rev = later(b,a,t)
            gaps.append(rev[0]-t if rev else None)
            if rev and rev[0]-t <= max(HOURS)*60:
                candidates["".join(sorted((a,b)))].append((rev[0],t,(ident,rev[1])))
            for c in PRIVATE:
                if c in (a,b):
                    continue
                hop = later(b,c,t)
                if not hop or hop[0]-t > max(HOURS)*60:
                    continue
                end = later(c,a,hop[0])
                if end and end[0]-t <= max(HOURS)*60:
                    key = "".join(sorted((a,b,c)))
                    candidates[key].append((end[0],t,(ident,hop[1],end[1])))
        stats[a+b] = dict(count=len(entries), atoms=sum(e[2] for e in entries),
                          next_reverse_minutes=gaps, ids=[e[1] for e in entries])
    result = {"frequency":max((s["count"] for s in stats.values()),default=0)}
    for h in HOURS:
        best = {2:0,3:0}
        for key, paths in candidates.items():
            used, count = set(), 0
            for finish, start, ids in sorted(paths):
                if finish-start <= h*60 and used.isdisjoint(ids):
                    used.update(ids)
                    count += 1
            best[len(key)] = max(best[len(key)],count)
        result["pair_"+str(h)] = best[2]
        result["ring_"+str(h)] = best[3]
        result["either_"+str(h)] = max(best.values())
    return result, stats


def checks():
    def event(i,t,a,b):
        return (i,t,a,b,1,"final")
    x = [event(1,0,"A","B"),event(2,0,"B","A"),event(3,60,"B","A")]
    r,s = measure(x + [x[0]])
    assert s["AB"]["next_reverse_minutes"] == [60] and r["pair_1"] == 1
    assert measure(x[:2])[0]["pair_1"] == 0
    assert measure(x[:1]+[event(2,61,"B","A")])[0]["pair_1"] == 0
    assert measure(x[:1]+[event(4,1,"A","B"),x[2]])[0]["pair_1"] == 1
    y = [event(1,0,"A","B"),event(2,30,"B","C"),event(3,60,"C","A")]
    r,_ = measure(y)
    assert r["ring_1"] == 1 and r["pair_24"] == 0
    assert measure(y[:-1])[0]["ring_24"] == 0
    assert not settle([event(1,END,"A","B"),event(2,1,"A","S"),event(3,1,"A","A")])
    try:
        settle([x[0],event(1,2,"A","B")])
    except ValueError:
        pass
    else:
        raise AssertionError("conflict accepted")


def main(out):
    checks()
    out.mkdir(exist_ok=True,parents=True)
    flags = Counter()
    samples = {}
    with (out/"scores.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        for i in range(N):
            for profile in PROFILES:
                rows = generate(i,profile)
                scores, pairs = measure(rows)
                assert sum(p["count"] for p in pairs.values()) == (24 if profile=="shop" else 96)
                assert sum(p["atoms"] for p in pairs.values()) == (24 if profile=="shop" else 96)*UNIT
                if profile == "expenses":
                    original = rows, scores, pairs
                if profile == "twin":
                    assert (rows, scores, pairs) == original
                if i == 0:
                    samples[profile] = dict(scores=scores,pairs=pairs,ledger=settle(rows))
                if i < 10:
                    assert measure(rows[::-1]) == (scores,pairs)
                    assert measure(rows[:96]) == (scores,pairs)
                if not i and profile == PROFILES[0]:
                    writer.writerow(["trial","profile",*scores])
                writer.writerow([i,profile,*scores.values()])
                for metric, n in scores.items():
                    for k in MINIMA:
                        flags[metric,k,profile] += int(n >= k)
    with (out/"grid.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["metric","min","n_each",*PROFILES])
        for metric in scores:
            for k in MINIMA:
                writer.writerow([metric,k,N,*(flags[metric,k,p] for p in PROFILES)])
    (out/"examples.json").write_text(json.dumps(samples,sort_keys=True,separators=(",",":"))+"\n")
    print(N*len(PROFILES),"profiles,",N*len(PROFILES)*96,"settlements,",N,"matched twins")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
