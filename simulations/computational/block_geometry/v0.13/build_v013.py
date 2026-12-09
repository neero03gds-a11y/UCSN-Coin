#!/usr/bin/env python3
"""Controlled geometry variants; unchanged v0.12 transport."""
from pathlib import Path
root=Path(__file__).parent
s=(root/'pull_sim.py').read_text()
s=s.replace('UCSN v0.11 integrated FCC communication + v0.5 ledger experiment.', 'UCSN v0.13 multilayer FCC ledger comparison; v0.12 pull transport.')
def replace(old,new):
    global s
    assert s.count(old)==1, (old,s.count(old))
    s=s.replace(old,new)
replace('from network_sim import make_block,settle,frontier,ledger,p95','from network_sim import make_block,settle as original_settle,frontier,ledger,p95,neighbors')
replace('def run(model,profile,policy,seed,', '''GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2')

def settle(model,known,blocks):
    if model=='3D_strict':
        return original_settle('3D',known,blocks)
    if model not in ('3D_multi','3D_multi2'):
        return original_settle(model,known,blocks)
    # Multiple immutable blocks may share a coordinate. All parent-valid blocks
    # survive; lowest depth/hash represents the site when extending geometry.
    accepted=set(); coords={}; dependency=0
    for k in sorted(known,key=lambda k:(blocks[k].depth,blocks[k].h)):
        b=blocks[k]
        if any(p not in accepted for p in b.parents): dependency+=1; continue
        accepted.add(k);coords.setdefault(b.coord,k)
    return accepted,coords,0,dependency

def run(model,profile,policy,seed,''')
replace('blocks=list(initial_blocks(model));initial=len(blocks)','blocks=list(initial_blocks("3D" if model in GEO_MODELS else model));initial=len(blocks)')
replace('skipped=offline_props=retry_sent=lost_messages=position_fallback=0;last=0.;sizes=[]','skipped=offline_props=retry_sent=lost_messages=position_fallback=0;last=0.;sizes=[];owner_skips=0')
replace("        if model=='3D':\n            f=frontier", "        if model in GEO_MODELS:\n            f=frontier")
replace('            if dynamic:\n                rs=[estimate(i,k,t)[0] for k in range(n)]','''            if model=='3D_strict':
                # Identical immutable assignment for the fixed known roster.
                # No capacity-based ownership shifts or fallback.
                mine=[p for p in options if coordhash(p)%n==i]
                if not mine:
                    skipped+=1;owner_skips+=1;continue
            elif dynamic:
                rs=[estimate(i,k,t)[0] for k in range(n)]''')
replace('            coord=options[min(int(u*len(options)),len(options)-1)];parents=f[coord]\n            assert any(k in parents for p in parents for k in blocks[p].parents)','''            coord=options[min(int(u*len(options)),len(options)-1)];parents=f[coord]
            if model=='3D_multi2':
                # Retain exactly one actually linked pair, sufficient for a triangle.
                pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents]
                parents=tuple(sorted(max(pairs,key=lambda pair:tuple((blocks[x].depth,blocks[x].h) for x in pair))))
            assert all(blocks[p].coord in neighbors(coord) for p in parents)
            assert any(k in parents for p in parents for k in blocks[p].parents)''')
replace("    if model=='3D':\n        assert len({blocks[k].coord for k in final})==len(final)\n        assert all(any(j in blocks[k].parents for p in blocks[k].parents for j in blocks[p].parents) for k in final if k>=2)\n        assert len(final)-initial+coll+dep==len(blocks)-initial",'''    if model in GEO_MODELS:
        if model in ('3D','3D_strict'):
            assert len({blocks[k].coord for k in final})==len(final)
        assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in blocks[k].parents) for k in final if k>=initial)
        assert all(any(j in blocks[k].parents for p in blocks[k].parents for j in blocks[p].parents) for k in final if k>=2)
        assert len(final)-initial+coll+dep==len(blocks)-initial
        if model=='3D_strict': assert coll==dep==0
    else: assert coll==dep==0''')
replace('        mean_frontier=sum(frontier_sizes)/max(1,len(frontier_sizes)))','''        mean_frontier=sum(frontier_sizes)/max(1,len(frontier_sizes)),
        owner_skips=owner_skips,
        occupied_sites=len({blocks[k].coord for k in final}) if model in GEO_MODELS else 0,
        extra_blocks_same_site=len(final)-len({blocks[k].coord for k in final}) if model in GEO_MODELS else 0)''')
(root/'geometry_variants.py').write_text(s)
