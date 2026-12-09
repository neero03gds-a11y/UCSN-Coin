#!/usr/bin/env python3
from pathlib import Path
root=Path(__file__).parent
s=(root/'selection_sim.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
replace('from concurrent.futures import ProcessPoolExecutor','from center_links import CENTER_MODELS, CENTER_SHARE, is_center, distance, spatial_frontier, center_frontier, select_time, validate_centers\nfrom concurrent.futures import ProcessPoolExecutor')
replace("'3D_time1','3D_time_triangle')+NEW_MODELS", "'3D_time1','3D_time_triangle')+NEW_MODELS+CENTER_MODELS")
replace("CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS", "CROSS_MODELS = ('3D_cross2',)+TIME_MODELS+NEW_MODELS+CENTER_MODELS")
replace('masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]','masks=init_masks(blocks); mixed_opportunities=mixed_uses=mixed_fallback=0; gains=[]\n    center_apex={};center_opportunities=center_selected=center_siblings=center_fallback=0;center_gains=[];center_targets=0')
replace('            mixed=mixed_frontier(blocks,accepted,coords,t,initial,window) if model in MIXED_MODELS else {}\n            options=sorted(set(f)|set(mixed));frontier_sizes.append(len(options))', '''            mixed=mixed_frontier(blocks,accepted,coords,t,initial,window) if model in MIXED_MODELS else {}
            centers={}; use_center=False
            if model in CENTER_MODELS:
                f=spatial_frontier(accepted,coords,blocks,frontier_cross)
                # Separate deterministic role draw from the inherited position random draw.
                wants_center=H('center-role',nonce)%10000<int(CENTER_SHARE*10000)
                if wants_center:
                    center_opportunities+=1
                    centers=center_frontier(accepted,coords,blocks,masks)
                    use_center=bool(centers)
                    center_fallback+=int(not use_center)
            options=sorted(centers if use_center else set(f)|set(mixed));frontier_sizes.append(len(options))''')
replace('            f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)', '            f={} if model in CENTER_MODELS else frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks)')
replace('            if model in MIXED_MODELS and coord in mixed:', '''            if use_center:
                center_selected+=1
                geometric,v=centers[coord]
                center_apex[len(blocks)]=coords[v]
                temporal,gain=select_time(blocks,masks,accepted,coord,geometric,t,initial,window,center_only=True)
                geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                if temporal:
                    center_siblings+=1;center_gains.append(gain);gains.append(gain)
                    extra_ages.extend(t-blocks[p].t for p in temporal);extra_lengths.extend(distance(coord,blocks[p].coord) for p in temporal)
                    time_triangles+=int(any(0<t-blocks[g].t<=window and linked(blocks,g,temporal[0]) for g in geometric))
                parents=tuple(sorted(geometric+temporal))
            elif model in MIXED_MODELS and coord in mixed:''')
replace('                elif model in MIXED_MODELS:\n                    geom_record[len(blocks)]=parents;time_record[len(blocks)]=()', '''                elif model in CENTER_MODELS:
                    geometric=parents;temporal=();gain=0
                    if model=='3D_center_t1':
                        temporal,gain=select_time(blocks,masks,accepted,coord,geometric,t,initial,window)
                    geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                    if temporal:
                        center_targets+=int(is_center(blocks[temporal[0]].coord))
                        extra_ages.extend(t-blocks[p].t for p in temporal);extra_lengths.extend(distance(coord,blocks[p].coord) for p in temporal)
                        time_triangles+=int(any(0<t-blocks[g].t<=window and linked(blocks,g,temporal[0]) for g in geometric))
                        gains.append(gain)
                    parents=tuple(sorted(geometric+temporal))
                elif model in MIXED_MODELS:
                    geom_record[len(blocks)]=parents;time_record[len(blocks)]=()''')
replace('assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in geom_record.get(k,blocks[k].parents)) for k in final if k>=initial)','assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in geom_record.get(k,blocks[k].parents)) for k in final if k>=initial and not is_center(blocks[k].coord))')
replace('            if model in NEW_MODELS:validate_new(model,blocks,geom_record,time_record,initial,window)', '            if model in CENTER_MODELS:validate_centers(model,blocks,geom_record,time_record,center_apex,initial,window)\n            elif model in NEW_MODELS:validate_new(model,blocks,geom_record,time_record,initial,window)')
replace('    return r,history\n', '''    center_ids={k for k in new_nodes if is_center(blocks[k].coord)}
    centers_mask=sum(1<<k for k in center_ids)
    referenced_centers={p for k in new_nodes for p in blocks[k].parents if p in center_ids}
    spatial_ids=[k for k in new_nodes if k not in center_ids]
    r.update(center_role_opportunities=center_opportunities,center_blocks=center_selected,center_fallback=center_fallback,
        center_sites=len({blocks[k].coord for k in center_ids}),center_sibling_links=center_siblings,
        mean_center_gain=sum(center_gains)/max(1,len(center_gains)),ordinary_to_center_refs=center_targets,
        center_blocks_referenced=len(referenced_centers),ordinary_with_center_ancestor=sum(bool(masks[k]&centers_mask) for k in spatial_ids),
        center_fraction=len(center_ids)/max(1,len(new_nodes)))
    assert center_selected==len(center_ids)
    return r,history
''')
(root/'center_sim.py').write_text(s)
