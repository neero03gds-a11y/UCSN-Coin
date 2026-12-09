#!/usr/bin/env python3
"""Generate the v0.18 simulator from the byte-preserved v0.16 source."""
from pathlib import Path
root=Path(__file__).parent
s=(root/'selection_sim.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
replace('from selection_links import MIXED_MODELS, COVERAGE_MODEL, NEW_MODELS, init_masks, new_mask, mixed_frontier, choose_mixed, choose_coverage, validate_new', 'from selection_links import MIXED_MODELS, COVERAGE_MODEL, NEW_MODELS, init_masks, new_mask, mixed_frontier, choose_mixed, choose_coverage, validate_new\nfrom relaxed_links import RELAXED, OPT, relaxed_frontier, spatial_pair, greedy, validate as validate_relaxed')
replace("'3D_time1','3D_time_triangle')+NEW_MODELS", "'3D_time1','3D_time_triangle')+NEW_MODELS+RELAXED")
replace("CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS", "CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS+RELAXED")
replace('    masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]', '    masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]\n    selection_cpu=0.; geometric_refs=0; triangle_blocks=0; independent_refs=0; selection_counts=0')
replace('        tx=available[:cap];coord=()', '        tx=available[:cap];coord=();selection_start=time.process_time()')
replace('            f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)', '            f=relaxed_frontier(accepted,coords,blocks) if model in RELAXED else frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)')
replace('            if model in MIXED_MODELS and coord in mixed:', '''            if model in RELAXED:
                if model==RELAXED[2]:
                    parents,pg=greedy(blocks,masks,accepted,coord=coord)
                    geom_record[len(blocks)]=parents;time_record[len(blocks)]=()
                    if len(pg)>2:gains.append(pg[2])
                else:
                    geometric=spatial_pair(model,blocks,masks,accepted,coord,f[coord])
                    assert len(geometric)==2
                    temporal,gain=choose_coverage(blocks,masks,accepted,coord,geometric,t,initial,window)
                    geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                    if temporal:
                        extra_ages.extend(t-blocks[p].t for p in temporal);extra_lengths.extend(fcc_distance(coord,blocks[p].coord) for p in temporal)
                        time_triangles+=int(any(0<t-blocks[g].t<=window and linked(blocks,g,temporal[0]) for g in geometric));gains.append(gain)
                    parents=geometric+temporal
                parents=tuple(sorted(parents))
            elif model in MIXED_MODELS and coord in mixed:''')
replace('        else:\n            used={p for k in accepted for p in blocks[k].parents};newest=order[::-1];parents=tuple(([k for k in newest if k not in used]+[k for k in newest if k in used])[:int(model[3:])])', '''        elif model==OPT:
            parents,pg=greedy(blocks,masks,accepted)
            if len(pg)>2:gains.append(pg[2])
            parents=tuple(sorted(parents))
        else:
            used={p for k in accepted for p in blocks[k].parents};newest=order[::-1];parents=tuple(([k for k in newest if k not in used]+[k for k in newest if k in used])[:int(model[3:])])
        selection_cpu+=time.process_time()-selection_start;selection_counts+=1
        assert set(parents)<=accepted and len(set(parents))==len(parents)
        if model in GEO_MODELS:geometric_refs+=sum(blocks[p].coord in neighbors(coord) for p in parents)
        triangle_blocks+=int(any(j in parents for p in parents for j in blocks[p].parents))
        independent_refs+=sum(not any(p!=k and (masks[k] & (1<<p)) for k in parents) for p in parents)''')
replace('    if model in GEO_MODELS:\n        if model in', '''    if model in RELAXED:
        assert coll==dep==0 and len(final)==len(blocks)
        validate_relaxed(model,blocks,geom_record,time_record,initial,window)
    elif model in GEO_MODELS:
        if model in''')
replace('    return r,history\n', '''    r.update(selection_cpu_s=selection_cpu,selection_count=selection_counts,
        mean_unit_spatial_refs=geometric_refs/max(1,made) if model in GEO_MODELS else 0.,
        triangle_fraction=triangle_blocks/max(1,made),mean_independent_refs=independent_refs/max(1,made))
    return r,history
''')
(root/'relaxed_sim.py').write_text(s)
