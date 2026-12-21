"""Generate reproducible report and standalone offline graph viewer."""
from pathlib import Path
import csv,statistics as st,json,ast,zipfile
P=Path(__file__).parent
def read(n):return list(csv.DictReader((P/n).open()))
pure=read('topology_results.csv');hy=read('hybrid_topology.csv');traffic=read('traffic_results.csv');ht=read('hybrid_traffic.csv')
def fmt(a):return a or 'v2 FCC'
def get(rows,n,a):return next(r for r in rows if int(r['n'])==n and r['angle']==a)
def med(rows,a,l,f,key='p95_ms'):
    x=[float(r[key]) for r in rows if r['angle']==a and int(r['offered_per_tick'])==l and r['fault']==str(f)]
    return st.median(x) if x else None
def mfmt(x):return '—' if x is None else str(int(x))
angles=[r['angle'] for r in pure if r['n']=='64']
txt=['# UCSN · Möbius-ciklusok és FCC v2 kommunikációs összehasonlítása','2026-12-21 · Kutatási próba, nem elfogadott konszenzusmódosítás.','',
'## Modell és reprodukálhatóság',
'',
'A v2 64-node-os kontroll pontos forrása a [mai T05 export](../2026-12-21-v2/route-events.json) (401-es mag, 268 irányítatlan él); az eredeti T01 generátor eredményével élről élre egyezik. A 216 és 512 node-os kontroll az FCC primitív vektorainak és a diszjunkt távoli élek N/4 arányának extrapolációja, nem ténylegesen futó S05 node-hálózat. A kommunikációs node nem egyenlő egy blokkal.',
'',
'A Möbius-modell egy R=3 egység sugarú, logikai genezis-körből kiinduló, A=1,8 sugarú függőleges hurokközépvonalakat épít. Az egyes ciklusok k·α szöggel elforgatva, két keresztirányú sávot tartalmazó háromszögelt szalagokként zárnak vissza; a varratnál a sávok felcserélődnek. A genezis nem központi router: a varrat-node-ok az alapkör sorrendjében szomszédos élekkel kapcsolódnak. A szalag nem teljes 3D tetraéderes cellakomplexum. A térbeli közelség alapján választott ciklusközi élek az FCC-vel egyező összélkeretet töltik ki, az FCC maximális fokszámát nem lépik át. Nem követelmény az egyedi fokszámok azonossága. Az időirányú blokk-elődhivatkozásokat ez a kísérlet nem változtatja és nem is szimulálja.',
'',
'Az α=0° degenerált kontroll: minden szalag azonos pozícióba esik; nem javasolt fizikai felépítés. A 180° és más racionális szögek ismétlődő irányai szintén fedhetik egymást. A közelség topológiai kapcsolatok létrehozására szolgál; nem rendeltünk földrajzi távolságot vagy fizikai késleltetést a koordinátákhoz.',
'',
'A hibrid érzékenységi próba ugyanebből az összélkeretből N/4 kapcsolatot foglal le legalább 3 ugrással elválasztott párokra, diszjunkt végpontokkal. A geometriai részben fokszámhelyet tart fenn a gyorsélek számára (FCC maximum mínusz egy). A mag 401. Ha a seeded greedy kiválasztás kevesebb élt adna, a maximális párosítás biztosítja a keretet. Ezek statikus távoli élek, nem a teljes T05 dinamikus gyorsélvezérlő futtatása.',
'',
'A tényleges T05 OpenPaths szabályát követve minden elérhető első ugrásra egy legrövidebb egyszerű suffixet képezünk; a közös, T01 jellegű csomagszimulátor 10 ms szimulációs időrés, irányonként 2 csomag/él/időrés, ugyanazon node-on 4 küldés és 4 fogadás/időrés. Adaptív útvonal költsége: az él, küldő és fogadó várakozási aránya; az első él egress adata aktuális, a távoli állapot 3 tickkel késleltetett. A kísérlet felhasználói csomagforgalmat modellez. Egyenletes véletlen forgalom, 150 időrés, magok 701,702,703; 64 node-on 16 illetve 64 csomag/tick. A hibrid magas terhelésre és magas terhelés + 10% előre eltávolított él esetre fut. Nincs hálózati szintű szavazás, konszenzus, tényleges foglalás, elszámolás, végleges nyugta vagy dinamikus gyorsél-építés/bontás. A modellidő nem azonos a fizetés véglegesítési idejével.',
'',
'Az összes pár legrövidebb útja alapján mérjük az átlagot és az átmérőt. 30 véletlen 10%-os élkiesés és 30 véletlen 10%-os node-kiesés mintánként; a node-próba csak a túlélő végpontokat számolja. A célzott 10% élkiesés az eredeti élek betweenness-rangsorának tetejét veszi ki. Ilyenkor az elérhető párok százalékát és az azon belüli legnagyobb véges távolságot adjuk meg; a megszakadt párok nem tűnnek el az elérhetőségi nevezőből. A csomagpróbában a hibás gráf az indítás előtt alakul ki, nem egy már folyamatban lévő pénzügyi tranzakciót szakítunk meg.',
'',
'## Átlagos ugrásszám és átmérő (átlag / maximum)',
'| Változat | 64 | 216 | 512 |','|---|---:|---:|---:|']
for label,rows in [('Tiszta',pure),('Hibrid',hy)]:
    for a in angles if rows is pure else angles[1:]:
        rr=[get(rows,n,a) for n in [64,216,512]]
        txt.append('| '+(fmt(a) if not a else label+' '+a+'°')+' | '+' | '.join(f"{float(r['mean_hops']):.3f} / {r['diameter']}" for r in rr)+' |')
txt+=['','## 64-node-os csomagterhelés · P95 ms (a három futás P95-ének mediánja)','| Szög | Tiszta 16/tick | Tiszta 64/tick | Tiszta 64/tick + élszakadás | Hibrid 64/tick | Hibrid 64/tick + élszakadás |','|---|---:|---:|---:|---:|---:|']
for a in angles:
    vals=[med(traffic,a,16,False),med(traffic,a,64,False),med(traffic,a,64,True),med(ht,a,64,False),med(ht,a,64,True)]
    txt.append('| '+fmt(a)+' | '+' | '.join(map(mfmt,vals))+' |')
txt+=['','## Célzott 10% élkiesés · elérhető párok (%)','| Szög | Tiszta 64 | Tiszta 216 | Tiszta 512 | Hibrid 64 | Hibrid 216 | Hibrid 512 |','|---|---:|---:|---:|---:|---:|---:|']
for a in angles:
    vals=[get(pure,n,a) for n in [64,216,512]]+([get(hy,n,a) for n in [64,216,512]] if a else [])
    txt.append('| '+fmt(a)+' | '+' | '.join(f"{100*float(r['target_reach']):.2f}" for r in vals)+(' | — | — | —' if not a else '')+' |')
txt+=['','## Értékelés','',
'A tiszta, geometriai szomszédokat előnyben részesítő Möbius-modell egyik méreten sem előzi meg az FCC kontrollt átlagos ugrásszámban. A rövid távolságokhoz koncentrált új élek és az ismétlődő irányok szűk keresztmetszetet okozhatnak. A hibrid távoli átkötések azonos élkeretben érdemben javítanak; a 10°-os hibrid 64 node-on kisebb átmérőt ad, de ezt nem sikerül minden méreten megismételni. A 0° degenerált kontrollt külön kezeljük. Nem igazolt általános v2-leváltás vagy éles hálózati késleltetés. A következő kísérlet a kapcsolatonkénti valós költség, több topológiai mag, teljes T05 gyorskapcsolat-vezérlés és S05 foglalás/jóváírás futtatását vizsgálhatja.','',
f"Összesen {len(pure)+len(hy)} topológia-konfiguráció, {(len(pure)+len(hy))*60} véletlen kiesésminta és {len(traffic)+len(ht)} csomagfutás. Felkínált csomagok: {sum(int(r['packets']) for r in traffic+ht):,}; kézbesítve: {sum(int(r['delivered']) for r in traffic+ht):,}; elérhetetlen: {sum(int(r['unreachable']) for r in traffic+ht):,}. A futások ellenőrzik a csomagmérleget és a node/élkapacitásokat. Az el nem ért csomagok nem szerepelnek a késleltetési percentilisben; a kézbesítési hányad a nyers CSV-ben külön megmarad.",'',
'## Fájlok','- [Offline forgatható 3D nézet ZIP](ucsn-mobius-3d.zip?raw=1) — kibontás után a HTML fájlt böngészővel nyisd meg.','- [Topológia eredmények](topology_results.csv), [hibrid topológia](hybrid_topology.csv)','- [Forgalom eredmények](traffic_results.csv), [hibrid forgalom](hybrid_traffic.csv)','- [Szimulátor](simulate.py), [hibrid kísérlet](hybrid.py), [T01 referencia](t01_reference.py), [v2 export](v2_route.json).','',
'Reprodukció: Python 3.12; networkx 3.7, numpy 2.3.5, scipy 1.17.0. Innen futtatva:','```sh','python -m pip install networkx==3.7 numpy==2.3.5 scipy==1.17.0','python simulate.py --workers 4','python hybrid.py','```','',
'Önálló kutatási eredmény: a v2 működő kódja, konszenzusa és gazdasági szabályai változatlanok.']
(P/'README.md').write_text('\n'.join(txt)+'\n')
data=json.loads((P/'graphs.json').read_text());data.update(json.loads((P/'hybrid_graphs.json').read_text()))
for k,g in data.items():
    a='' if k=='v2' else k[1:] if k.startswith('h') else k; h=k.startswith('h')
    r=get(hy if h else pure,64,a);g['worst_path']=ast.literal_eval(r['worst_path'])
    g['p95']=mfmt(med(ht if h else traffic,a,64,False));g['faultP95']=mfmt(med(ht if h else traffic,a,64,True))
    assert len(g['coords'])==64 and len(g['edges'])==268
    assert all(any({x[0],x[1]}=={u,v} for x in g['edges']) for u,v in zip(g['worst_path'],g['worst_path'][1:]))
out=(P/'viewer_template.html').read_text().replace('DATA_PLACEHOLDER',json.dumps(data,separators=(',',':')))
(P/'ucsn-mobius-3d.html').write_text(out)
with zipfile.ZipFile(P/'ucsn-mobius-3d.zip','w',zipfile.ZIP_DEFLATED) as z:z.write(P/'ucsn-mobius-3d.html','ucsn-mobius-3d.html')
assert zipfile.ZipFile(P/'ucsn-mobius-3d.zip').testzip() is None
