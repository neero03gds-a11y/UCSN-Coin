#!/usr/bin/env python3
from pathlib import Path
root=Path(__file__).parent
s=(root/'temporal_sim.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
replace('from temporal_links import choose_temporal, graph_metrics, validate_temporal','from temporal_links import choose_temporal, graph_metrics, validate_temporal, fcc_distance, linked\nfrom selection_links import MIXED_MODELS, COVERAGE_MODEL, NEW_MODELS, init_masks, new_mask, mixed_frontier, choose_mixed, choose_coverage, validate_new')
replace("'3D_time1','3D_time_triangle')\nTIME_MODELS", "'3D_time1','3D_time_triangle')+NEW_MODELS\nTIME_MODELS")
replace("CROSS_MODELS = ('3D_cross2',)+TIME_MODELS", "CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS")
replace('    blocks=list(initial_blocks("3D" if model in GEO_MODELS else model));initial=len(blocks)', '''    blocks=list(initial_blocks("3D" if model in GEO_MODELS else model));initial=len(blocks)
    masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]''')
replace('            f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks);options=sorted(f);frontier_sizes.append(len(options))', '''            f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)
            mixed=mixed_frontier(blocks,accepted,coords,t,initial,window) if model in MIXED_MODELS else {}
            options=sorted(set(f)|set(mixed));frontier_sizes.append(len(options))
            if not options:
                skipped+=1;continue''')
replace('            coord=options[min(int(u*len(options)),len(options)-1)];parents=f[coord]', '''            coord=options[min(int(u*len(options)),len(options)-1)]
            if model in MIXED_MODELS and coord in mixed:
                mixed_opportunities+=1; mixed_uses+=1
                a,b=choose_mixed(model,blocks,masks,coord,mixed[coord]);geometric=(a,);temporal=(b,)
                geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                time_triangles+=1;extra_ages.append(t-blocks[b].t);extra_lengths.append(fcc_distance(coord,blocks[b].coord))
                gains.append((masks[b]&~masks[a]).bit_count())
                parents=tuple(sorted((a,b)));cross_uses+=int(coords[blocks[a].coord]!=a);cross_refs+=int(coords[blocks[a].coord]!=a)
            else:
                if model in MIXED_MODELS:mixed_fallback+=1
                parents=f[coord]''')
# Indent the old pure-spatial selection under the fallback branch.
start=s.index("            if model in ('3D_multi2',)+CROSS_MODELS:",s.index('coord=options[min('));end=s.index('        else:\n            used=',start)
old=s[start:end]
new=''.join('    '+line if line.strip() else line for line in old.splitlines(keepends=True))
s=s[:start]+new+s[end:]
replace('                    parents=tuple(sorted(geometric+temporal))\n        else:', '''                    parents=tuple(sorted(geometric+temporal))
                elif model==COVERAGE_MODEL:
                    geometric=parents;temporal,gain=choose_coverage(blocks,masks,accepted,coord,geometric,t,initial,window)
                    geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                    if temporal:
                        extra_ages.extend(t-blocks[p].t for p in temporal);extra_lengths.extend(fcc_distance(coord,blocks[p].coord) for p in temporal)
                        time_triangles+=int(any(g in accepted and 0<t-blocks[g].t<=window and linked(blocks,g,temporal[0]) for g in geometric))
                        gains.append(gain)
                    parents=tuple(sorted(geometric+temporal))
                elif model in MIXED_MODELS:
                    geom_record[len(blocks)]=parents;time_record[len(blocks)]=()
        else:''')
replace('        b=make_block(blocks,t,coord,parents,tx,nonce);blocks.append(b);','        b=make_block(blocks,t,coord,parents,tx,nonce);new_mask(blocks,masks,parents,b.id);blocks.append(b);')
replace("            assert all(len(geom_record.get(k,blocks[k].parents))==2 and len({blocks[p].coord for p in geom_record.get(k,blocks[k].parents)})==2 for k in final if k>=initial)\n            if model in TIME_MODELS:validate_temporal(model,blocks,geom_record,time_record,initial,window)", """            if model in NEW_MODELS:validate_new(model,blocks,geom_record,time_record,initial,window)
            else:
                assert all(len(geom_record.get(k,blocks[k].parents))==2 and len({blocks[p].coord for p in geom_record.get(k,blocks[k].parents)})==2 for k in final if k>=initial)
                if model in TIME_MODELS:validate_temporal(model,blocks,geom_record,time_record,initial,window)""")
# C2 extra edge need not close a triangle; original geometric pair still closes it.
replace('    return r,history\n', '''    new_nodes=sorted(k for k in final if k>=initial)
    new_mask_final=sum(1<<k for k in new_nodes)
    exact_pairs=sum(((masks[k]^(1<<k))&new_mask_final).bit_count() for k in new_nodes)
    r.update(mixed_uses=mixed_uses,mixed_fallback=mixed_fallback,mixed_opportunities=mixed_opportunities,
        mean_marginal_gain=sum(gains)/max(1,len(gains)),exact_directed_reach=2*exact_pairs/max(1,len(new_nodes)*(len(new_nodes)-1)))
    return r,history
''')
(root/'selection_sim.py').write_text(s)
