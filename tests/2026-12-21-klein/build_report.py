#!/usr/bin/env python3
from pathlib import Path
import csv,json,statistics as st,ast,zipfile,math
import numpy as np
import networkx as nx
import simulate_klein as k
P=Path(__file__).parent
def read(n):return list(csv.DictReader((P/n).open()))
static=read('topology.csv')+read('load_topology.csv');traffic=read('traffic.csv')+read('load_traffic.csv');scale=read('scale_traffic.csv')
def get(n,m):return next(r for r in static if int(r['n'])==n and r['mode']==m)
keys=['v2','mobius10','adaptive','adaptive_hybrid','adaptive_load','adaptive_load_hybrid','fixed_10','fixed_45','fixed_90','fixed_137.5','fixed_180','hybrid_10','hybrid_45','hybrid_90','hybrid_137.5','hybrid_180']
labels={'v2':'FCC v2','mobius10':'Möbius hibrid 10°','adaptive':'Klein adaptív geometriai','adaptive_hybrid':'Klein adaptív hibrid','adaptive_load':'Klein terhelésérzékeny geometriai','adaptive_load_hybrid':'Klein terhelésérzékeny hibrid'}
for m in keys:
 if m not in labels:labels[m]='Klein '+('hibrid ' if m.startswith('hybrid') else 'fix ')+m.split('_')[-1]+'°'
def med(m,f):return st.median(float(r['p95_ms']) for r in traffic if r['mode']==m and r['fault']==str(f))
txt=['# UCSN · Tömör Klein-palack adaptív térfogati növekedése','2026-12-21 · Külön kutatási modell; a futó v2-t és a blokkkonszenzust nem módosítja.','',
'## Topológiai modell',
'A tömör Klein-palack a D² × [0,1] hengertérfogat két záródiskjának tükrözéssel történő azonosítása; határfelülete Klein-palack, maga nemorientálható 3-sokaság. Forrás: [Carter, How Surfaces Intersect in Space — A Non-orientable Solid](https://webhomes.maths.ed.ac.uk/~v1ranick/papers/cartert.pdf#page=190), [Solid Klein bottle](https://en.wikipedia.org/wiki/Solid_Klein_bottle). A modell nem állítja, hogy a teljes test önmetszés nélkül beágyazható a hétköznapi háromdimenziós térbe.',
'A négy keresztmetszeti vertex egy négyzet (topológiai disk), a szomszédos szeletek prizmáit 6 tetraéderre bontjuk; a varratnál u,v koordinátát felcseréljük. A négyzet átlós triangulációját a tükrözés megőrzi. Az ellenőrzés minden natív lapot 1 vagy 2 cellához tartozónak talál, a tetraéderek affin rangja 3. 64 node: 96 tetraéder (128 határlap és 128 belső lap), 216: 324 tetraéder (432+432), 512: 768 tetraéder (1024+1024). A cellák térfogatot reprezentálnak, nem a blokk elődhivatkozásaira vagy kibocsátására vonatkoznak. Egy node egy logikai kommunikációs pont, nem egy blokk.',
'A modell négy dimenzióban tárolja a geometriai koordinátát (a félfordulással változó keresztirány a 4. koordinátát is használja); az offline nézet ennek vetülete. Az eltérő ciklusok geometriai közelségéből csak a szabály szerint választott élek jönnek létre. A genezis-kör geometriai horgony, nem egy központi peer.',
'',
'## Növekedés és adaptív választás',
'64/216/512 node esetén 4/9/16 ciklus, azonos 268/1044/2648 irányítatlan élkerettel. Az eredeti 64-node-os v2 kontroll és a skálázott FCC kontroll, továbbá a korábbi 10° Möbius hibrid a [korábbi próba](../2026-12-21-mobius/README.md) kódján alapul. A Klein-ciklusok a genezis körül növekednek, mindig csak egy új ciklust adunk hozzá; az előző ciklusok élei és koordinátái változatlanok. A geo- és shortcut-keretek a növekedési lépésekre egyenletesen, egészértékű maradékelosztással vannak felosztva. A hibrid verzió pontosan N/4 darab legalább 3 ugrással elválasztott végpontok közötti, előző és új ciklus közti távoli élnek tart fenn helyet azonos teljes élkeretből; egy növekedési lépésen belül a végpontok diszjunktak, a későbbi lépésekben újra használhatók. A geometriai élek kiválasztása legközelebbi 4D párok alapján, fokszámplafonnal történik. Az FCC maximális fokszámát nem lépjük túl. Az egyedi fokszámeloszlás nem kényszerített egyezés.',
'Az adaptív ciklus előtt a relatív szögjelöltek 10°,30°,45°,60°,90°,120°,137°,137.5°,180°. A már foglalt horgonyszögtől <2,5°-ra eső jelölteket kizárjuk (a fix kontrollok ismételhetnek horgonyt, így pl. a 180°-os fixed kontroll csak két irányban halmoz; ezt nem tekintjük azonos térbeli lefedettségű alternatívának). A választás egy lokális növekedési döntés, nem teljes globális optimalizáció, jövőbeli ciklusok ismerete nélkül. J=átlagos ugrás+0,25·P95 ugrás+0,1·átmérő+0,15·fokszám-szórás. A terhelésérzékeny változat ezen felül 3·csúcs-kihasználtsági becslést ad hozzá, fix független tanítási párok és legrövidebb utak alapján; a 64 node-ig minden rendezett párt, nagyobb gráfokon 8·N véletlen párkísérletet használ, a külön csomagforgalmi magokat nem ismeri. A modell nem a teljes T05 dinamikus gyorsél-vezérlés és nem S05 pénzügyi protokoll.',
'',
'## Átlagos ugrás / átmérő (minden pár, terhelés nélkül)',
'| Modell | 64 | 216 | 512 |','|---|---:|---:|---:|']
for m in keys:
 txt.append('| '+labels[m]+' | '+' | '.join(f"{float(get(n,m)['mean_hops']):.3f} / {get(n,m)['diameter']}" for n in [64,216,512])+' |')
txt+=['','## Adaptív hibrid relatív szögek','']
for n in [64,216,512]:
 for m in ['adaptive_hybrid','adaptive_load_hybrid']:
  txt.append('- '+str(n)+' node · '+labels[m]+': '+', '.join(str(x)+'°' for x in ast.literal_eval(get(n,m)['deltas'])))
txt+=['','## Forgalom · 64 node, P95 ms','A három futás (701,702,703) P95 értékeinek mediánja, az eredeti csomagmodell 64 csomag/időrés, 150 időrés, 10 ms logikai tick, irányonként 2 csomag/él, 4 adás és 4 vétel/node/tick, három tick távoli megfigyelési késés. Az élkiesés a futás előtt véletlenszerű 10%-os eltávolítás. Ez modellidő, nem valós foglalás vagy végleges fizetés.','| Modell | Normál | Élvesztés |','|---|---:|---:|']
for m in keys:txt.append(f'| {labels[m]} | {med(m,False):.0f} | {med(m,True):.0f} |')
txt+=['','## 216 node · egy független, 704 magos érzékenységi próba','| Modell | P95 54/tick | P95 216/tick | Átlag 216/tick |','|---|---:|---:|---:|']
for m in ['v2','mobius10','adaptive_hybrid','adaptive_load_hybrid']:
 lo=next(r for r in scale if r['mode']==m and r['offered_per_tick']=='54');hi=next(r for r in scale if r['mode']==m and r['offered_per_tick']=='216')
 txt.append(f"| {labels[m]} | {float(lo['p95_ms']):.0f} | {float(hi['p95_ms']):.0f} | {float(hi['mean_ms']):.1f} |")
txt+=['','## Célzott élkiesés: a legnagyobb közvetítői centralitású 10% él eltávolítása','| Modell | 64 elérés / max ugrás | 216 elérés / max ugrás | 512 elérés / max ugrás |','|---|---:|---:|---:|']
for m in keys[:6]:
 txt.append('| '+labels[m]+' | '+' | '.join(f"{100*float(get(n,m)['target_reach']):.1f}% / {get(n,m)['target_diameter']}" for n in [64,216,512])+' |')
txt+=['','## Értékelés','Az útvonal-alapú adaptív hibrid Klein az átlagos legrövidebb ugrásszámban mindhárom vizsgált méreten kismértékben jobb a v2 kontrollnál. Nagy terhelés mellett azonban 64 node-on 130 vs 100 ms P95, 216 node-on egy mintában 480 vs 370 ms. A terhelésbecslésre érzékeny szögválasztás 216 node-on 380 ms P95-re javul, közel v2-höz, de 64 node-on 140 ms, és 512 node-on statikus átlagútban nem jobb a v2-nél. A hibrid szerkezetek emellett a célzott 10% élkiesésben 100% elérhetőséget tartanak és 512 node-on 12 ugrásra korlátozzák a véges legnagyobb távot a v2 21 ugrásával szemben. Ez előzetes topológiai eredmény, egy topológiai maggal; nem bizonyítana éles hálózati gyorsulást. A fix 180°-os kontroll szögismétléssel két horgonyba sűríti a ciklusokat, ezért a jó átlagút nem azonos a változatos térbeli lefedettséggel.',
f"Összesen {len(static)} topológia-konfiguráció, {len(static)*60} véletlen kiesésminta (node/él), {len(traffic)+len(scale)} csomagpróba, {sum(int(r['packets']) for r in traffic+scale):,} felkínált csomag, {sum(int(r['delivered']) for r in traffic+scale):,} kézbesítve. A 216 node-os forgalmi próba egy mag; 512 node-on topológiai és szakadáspróba, nem terheléses csomagpróba. A célzott törlés minden topológiában a saját kezdeti élrangsort használja. Az eredményeket nem kapcsoltuk be a v2-be.",
'','## Reprodukálhatóság és mellékletek',
'- [Offline 3D/4D vetület, elforgatható és növekedési csúszkával](ucsn-klein-3d.zip?raw=1). Kibontás után a HTML-t böngészővel nyisd meg.',
'- [Topológia](topology.csv), [forgalom](traffic.csv), [terhelésérzékeny topológia](load_topology.csv), [terhelésérzékeny forgalom](load_traffic.csv), [216-node-os forgalom](scale_traffic.csv).',
'- [Szögválasztási napló](angle_decisions.json), [terhelésérzékeny napló](load_angle_decisions.json).',
'- [Szimulátor](simulate_klein.py), [terhelésérzékeny futás](load_test.py), [nagyobb forgalmi futás](scale_traffic.py). A függőségek a [korábbi próba](../2026-12-21-mobius/README.md) szerint.',
'```sh','python simulate_klein.py','python load_test.py','python scale_traffic.py','python build_report.py','```']
(P/'README.md').write_text('\n'.join(txt)+'\n')
# Replay exact selected decisions instead of searching again. Verify output matches CSV.
def replay(n,m):
 r=get(n,m)
 if m in ('v2','mobius10'):
  g,xyz,cross,ring=k.topology(n,m);geo=set(cross);fast=set();theta=[];delta=[];tets=[]
 else:
  cycles,steps=k.SIZES[n];deltas=ast.literal_eval(r['deltas']);base,*_=k.s.fcc(n);cap=max(dict(base.degree).values());total=base.number_of_edges();es,tets=k.native(0,steps)
  g=nx.Graph();g.add_nodes_from(range(steps*4));g.add_edges_from(es);xyz=k.coords(0,steps,0)
  extra=total-cycles*len(es);ft=n//4 if 'hybrid' in m else 0
  theta=[0.];geo=[];fast=[];ring=[]
  for step,delta in enumerate(deltas,1):
   v=k.extend(g,xyz,theta,delta,step,steps,k.portion(extra-ft,step,cycles-1),k.portion(ft,step,cycles-1),cap,401)
   assert v
   g,xyz,gg,ff,rr,tt,a=v;theta.append(a);geo.extend(gg);fast.extend(ff);ring.extend(rr);tets.extend(tt)
  delta=deltas;geo=set(geo);fast=set(fast)
 paths=k.s.distances(g)
 assert abs(paths['mean_hops']-float(r['mean_hops']))<1e-10 and paths['diameter']==int(r['diameter'])
 return dict(label=str(n)+' · '+labels[m],coords=xyz.round(5).tolist(),edges=[[a,b,3 if k.edge(a,b) in fast else 2 if k.edge(a,b) in ring else 1 if k.edge(a,b) in geo else 0] for a,b in g.edges],tets=tets,angles=theta,deltas=delta,worst_path=ast.literal_eval(r['worst_path']),path=paths,p95=int(med(m,False)) if n==64 else None)
data={}
for n in [64,216,512]:
 for m in (keys if n==64 else ['v2','mobius10','adaptive','adaptive_hybrid','adaptive_load_hybrid']):
  data[f'{n}:{m}']=replay(n,m)
html=(P/'viewer_template.html').read_text().replace('DATA_PLACEHOLDER',json.dumps(data,separators=(',',':')))
(P/'ucsn-klein-3d.html').write_text(html)
with zipfile.ZipFile(P/'ucsn-klein-3d.zip','w',zipfile.ZIP_DEFLATED) as z:z.write(P/'ucsn-klein-3d.html','ucsn-klein-3d.html')
assert zipfile.ZipFile(P/'ucsn-klein-3d.zip').testzip() is None
