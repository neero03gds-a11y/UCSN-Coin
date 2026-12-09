#!/usr/bin/env python3
"""Generate temporal FCC experiment from preserved v0.14 engine."""
from pathlib import Path
root=Path(__file__).parent
s=(root/'cross_sim.py').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
replace('from collections import defaultdict','from collections import defaultdict\nfrom temporal_links import choose_temporal, graph_metrics, validate_temporal')
replace("GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2','3D_cross2')", "GEO_MODELS = ('3D','3D_strict','3D_multi','3D_multi2','3D_cross2','3D_time1','3D_time_triangle')\nTIME_MODELS = ('3D_time1','3D_time_triangle')\nCROSS_MODELS = ('3D_cross2',)+TIME_MODELS")
replace("if model not in ('3D_multi','3D_multi2','3D_cross2'):","if model not in ('3D_multi','3D_multi2')+CROSS_MODELS:")
# A temporal edge must never be mistaken for a geometric edge.
replace('if any(p in linked and blocks[p].coord!=blocks[i].coord for i in ids for p in blocks[i].parents):','if any(p in linked and blocks[p].coord in neighbors(blocks[i].coord) for i in ids for p in blocks[i].parents):')
replace("f=frontier_cross(accepted,coords,blocks) if model=='3D_cross2' else frontier(coords,blocks);","f=frontier_cross(accepted,coords,blocks) if model in CROSS_MODELS else frontier(coords,blocks);")
replace("            if model in ('3D_multi2','3D_cross2'):","            if model in ('3D_multi2',)+CROSS_MODELS:")
replace('pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents and blocks[p].coord!=blocks[k].coord]','pairs=[(p,k) for p in parents for k in blocks[p].parents if k in parents and blocks[k].coord in neighbors(blocks[p].coord)]')
replace('    start_cpu=time.process_time();rng=random.Random(seed+17)','    start_cpu=time.process_time();rng=random.Random(seed+17)\n    geom_record={}; time_record={}; time_triangles=0; extra_ages=[]; extra_lengths=[]')
replace('            assert any(k in parents for p in parents for k in blocks[p].parents)\n        else:', '''            assert any(k in parents for p in parents for k in blocks[p].parents)
            if model in TIME_MODELS:
                geometric=parents
                temporal,triangle,ages,lengths=choose_temporal(model,blocks,accepted,coord,geometric,t,initial,window)
                geom_record[len(blocks)]=geometric;time_record[len(blocks)]=temporal
                time_triangles+=int(triangle);extra_ages.extend(ages);extra_lengths.extend(lengths)
                parents=tuple(sorted(geometric+temporal))
        else:''')
replace('[:6])\n        assert all(j in mem[i]', '[:int(model[3:])])\n        assert all(j in mem[i]')
replace('request_timeout=8.):','request_timeout=8.,window=30.):')
replace('        assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in blocks[k].parents) for k in final if k>=initial)','        assert all(all(blocks[p].coord in neighbors(blocks[k].coord) for p in geom_record.get(k,blocks[k].parents)) for k in final if k>=initial)')
replace("        if model in ('3D_multi2','3D_cross2'):\n            assert coll==dep==0 and len(final)==len(blocks)\n            assert all(len(blocks[k].parents)==2 and len({blocks[p].coord for p in blocks[k].parents})==2 for k in final if k>=initial)","""        if model in ('3D_multi2',)+CROSS_MODELS:
            assert coll==dep==0 and len(final)==len(blocks)
            assert all(len(geom_record.get(k,blocks[k].parents))==2 and len({blocks[p].coord for p in geom_record.get(k,blocks[k].parents)})==2 for k in final if k>=initial)
            if model in TIME_MODELS:validate_temporal(model,blocks,geom_record,time_record,initial,window)""")
replace('    return r,history\n', '''    first_inclusion={}
    for k in sorted(final):
        for j in blocks[k].tx:first_inclusion.setdefault(j,blocks[k].t)
    r.update(phase_seconds=PHASE,horizon_s=HORIZON,end_s=END,window_s=window,
        temporal_blocks=sum(bool(p) for p in time_record.values()),temporal_refs=len(extra_ages),
        temporal_triangles=time_triangles,mean_temporal_age=sum(extra_ages)/max(1,len(extra_ages)),
        mean_temporal_distance=sum(extra_lengths)/max(1,len(extra_lengths)),
        chronological_tx_per_s=sum(t<HORIZON for t in first_inclusion.values())/HORIZON,
        chronological_p95=p95([t-rel[j] for j,t in first_inclusion.items()]),
        **graph_metrics(blocks,final,initial,seed))
    return r,history
''')
(root/'temporal_sim.py').write_text(s)
