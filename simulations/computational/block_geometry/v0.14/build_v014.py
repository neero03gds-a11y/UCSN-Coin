#!/usr/bin/env python3
"""Remove representative-only parent selection; keep v0.13 two-parent rule and transport."""
from pathlib import Path
root=Path(__file__).parent
s=(root/'geometry_variants.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
replace("GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2')", "GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2','3D_cross2')")
replace("if model not in ('3D_multi','3D_multi2'):","if model not in ('3D_multi','3D_multi2','3D_cross2'):")
replace('def run(model,profile,policy,seed,', '''def frontier_cross(accepted,coords,blocks):
    """All locally accepted blocks at adjacent sites can be candidate parents.
    Only empty-as-known target sites; real hash edge required between parents.
    Coordinates still describe occupancy, not a representative-only parent filter.
    """
    possible={}
    for i in sorted(accepted):
        for q in neighbors(blocks[i].coord):
            if q not in coords: possible.setdefault(q,[]).append(i)
    eligible={}
    for q,ids in possible.items():
        linked=set(ids)
        if any(p in linked and blocks[p].coord!=blocks[i].coord for i in ids for p in blocks[i].parents):
            eligible[q]=tuple(ids)
    return eligible

def run(model,profile,policy,seed,''')
replace('block_receipts=[]; last_network=0.; frontier_sizes=[]; parent_counts=[]','block_receipts=[]; last_network=0.; frontier_sizes=[]; parent_counts=[]; cross_uses=0; cross_refs=0; candidate_pairs=[]; new_depths=[]')
replace('            f=frontier(coords,blocks);options=sorted(f);frontier_sizes.append(len(options))','            f=frontier_cross(accepted,coords,blocks) if model==\'3D_cross2\' else frontier(coords,blocks);options=sorted(f);frontier_sizes.append(len(options))')
replace("            if model=='3D_multi2':", "            if model in ('3D_multi2','3D_cross2'):")
replace('                pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents]\n                parents=tuple(sorted(max(pairs,key=lambda pair:tuple((blocks[x].depth,blocks[x].h) for x in pair))))', '''                pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents and blocks[p].coord!=blocks[k].coord]
                candidate_pairs.append(len(pairs))
                parents=tuple(sorted(max(pairs,key=lambda pair:tuple((blocks[x].depth,blocks[x].h) for x in pair))))
                nonrep=sum(coords[blocks[p].coord]!=p for p in parents)
                cross_uses+=bool(nonrep);cross_refs+=nonrep''')
replace('        b=make_block(blocks,t,coord,parents,tx,nonce);blocks.append(b);sizes.append(len(tx));last_block[i]=t;receive_block(t,i,b.id,-1)','        b=make_block(blocks,t,coord,parents,tx,nonce);blocks.append(b);sizes.append(len(tx));new_depths.append(b.depth);last_block[i]=t;receive_block(t,i,b.id,-1)')
replace("        if model=='3D_strict': assert coll==dep==0", "        if model=='3D_strict': assert coll==dep==0\n        if model in ('3D_multi2','3D_cross2'):\n            assert coll==dep==0 and len(final)==len(blocks)\n            assert all(len(blocks[k].parents)==2 and len({blocks[p].coord for p in blocks[k].parents})==2 for k in final if k>=initial)")
replace("    assert len(lost_only)+len(spent)+r['never_produced_unique']==offered", "    r.update(nonrepresentative_parent_blocks=cross_uses,nonrepresentative_parent_refs=cross_refs,mean_candidate_pairs=sum(candidate_pairs)/max(1,len(candidate_pairs)),max_new_depth=max(new_depths,default=0))\n    assert len(lost_only)+len(spent)+r['never_produced_unique']==offered")
(root/'cross_sim.py').write_text(s)
