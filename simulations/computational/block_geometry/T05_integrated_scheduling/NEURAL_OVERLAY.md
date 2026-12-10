# N-SN local learning overlay / Lokális tanuló hálózatvezérlés

2026-12-10 · EXPERIMENTAL · common H2 + N-SN v0.2 parent selector. This is not a full consensus or production payment network.

## Magyar

A projektgazda kérése szerint az N-SN saját tanuló hálózatvezérlését az R2-P9 és DAG-2 meglévő közös motorja mellett fejlesztjük. Az M1 három kommunikációs funkciója, a stabil eredeti kapcsolatok, a regionális munkamegosztás, T04.1 foglalás, Q1/P1 helyi tartós elszámolás, H2 actor-helyreállítás és azonos gazdasági pilot változatlan. Az N-SN tanulása nem jogosultsági vagy érvényességi szabály.

### Új mechanizmusok

* Saját lokális útvonalmodellek: a korábbi 4→6→1, 37 paraméteres MLP külön példánya csomópontonként. Bemenet a saját első él aktuális sorhossza, csomópont kimenő sorhossza, korábbi élvárakozási EWMA és a forgalmi osztály indikátora (ebben a kísérletben mindig user). Tényleges első-hop sorban állási késésből tanul, a 20 ticknél vágott célértékkel. Minden 16. első-hop user csomag mintája, az eredeti enqueue jellemzőkkel, CPU-sorban végrehajtott SGD. Megengedett max8 útvonalból választ: korábbi M1 útvonalköltség + legfeljebb 2 hop-költségegységnyi neurális késésbüntetés. Az eredeti útvonalválasztás és a szabályos útvonal-ellenőrzés megmarad. A rendszerfizetési és blokkterjesztési választás nem neurális.
* Lokális kapcsolatépítés: a forráscsomópont első-hop tapasztalatából (forgalmi gyakoriság, úthossz, várakozás) forrás–cél páronként decaying EWMA súly. Két egymást követő 20 tickes epoch, legalább 4 megfigyelt üzenet, átlag legalább 2 hop és 0,5 tick várakozás; pozitív becsült haszon és két végpont szabad portkapacitása. A közös determinisztikus szimulátor-arbiter dönt a javaslatok között. Legfeljebb 8 új él, egy új él/végpont; az eredeti 268 kapcsolat érintetlen. Új él aktiválása a vezérlési CPU-job befejeződése és 3 tick setup után. Ez Hebb-szerű helyi súlymegerősítés, nem a growth-döntés MLP-je. Nincs még elosztott peer-negotiation vagy dinamikus visszabontás. A jelöltek helyi statisztikái mellett a szimulátor összesíti a portadatokat és választja a nyertes élt. Nem állítunk teljes decentralizált tanulást.
* Költség: minden karban a user útvonaltervezés a forrás közös CPU-sorában fizetett munka, a tanuló karban a mintánkénti SGD külön munka, a growth-arbiter minden epochban külön munka (a modellben node0 sorában). Az epoch javaslat előre kiszámított, az aktiválás a CPU-idő után történik. M1 system/block routing költsége továbbra is azonos, külön mérve, de nincs beárazva. A telemetria, mintagyűjtés, sor/cache memória, SQLite I/O, tényleges setup üzenetek, kriptográfia és teljes fizikai kiesés költsége még nincs teljesen modellezve.

### Összehasonlítás

| Kar | Blokkpolitika | User útvonal | Gyorskapcsolat |
|---|---|---|---|
| R2 | P9 | M1 | korábbi GrowthGate |
| DAG2 | szabad DAG2 | M1 | korábbi GrowthGate |
| NSN_PARENT | neurális előd | M1 | korábbi GrowthGate |
| NSN_ROUTE | neurális előd | lokális MLP | korábbi GrowthGate |
| NSN_FULL | neurális előd | lokális MLP | lokális megerősítés |

Az NSN_FULL név az itt vizsgált három mechanizmus együttes bekapcsolását jelenti, nem a teljes N-SN rendszer elkészültét. A korábbi NSN_OFF kontroll külön megmarad. 60 konfiguráció: 3 profil × H0/H2 × 5 kar × 2 fázis; 60 tick, FCC overlay, 64 node, 1024 wallet, azonos fizikai CPU/port/él keret. Seed401 kalibráció, seed402 független értékelés, friss súlyok. Az elődválasztás, user route, SGD és growth-arbiter átlagos tényleges process CPU-jából külön meghatározott egész milli-unit díjakat alkalmazunk az értékelésben. A kalibráció nem worst-case és nem teljes hardvermérés; mért és beárazott értékeket külön őrzünk. Kötelező pénzügyi/input hash egyezés, minden lezárt hold, posting, quorum, nyugta, P9 audit, eredeti élek és teljes CPU/port/él elszámolás.

Négy célzott egységteszt: valódi súlyfrissítés, két védett osztály megőrzése, új kapcsolat eredeti él törlése nélkül, block traffic nem vált ki új lokális élt. [Actions 48670664205](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48670664205). A teljes mérés eredményét csak ellenőrzés után rögzítjük.

### Nyitott feladatok
TUNE: első-hop proxy és végponti kézbesítési reward, mintavétel, rejtett méret, learning rate, predikciós súly, hosszabb horizont, több seed, helyi growth küszöb, kapacitás, hiszterézis, karbantartás és visszabontás, önszabályozás, tényleges telemetria és modellmentés költsége. BLOCKER: tartós vagy rekonstruálható modell, determinisztikus fallback, H3–H5 közös integráció és tényleges fizikai node-kiesés, T06–T09, teljes M01–M10. A teljesítményalapú koordináció neurális változata még nincs beépítve. Az eredeti filozófiai tanulmány és MIT projektlicenc változatlan.

## English

Extend N-SN with independent local 37-parameter route models, learning from sampled observed first-hop queue waits, and an endpoint-pair reinforcement growth policy using local flow measurements. Preserve M1 system/block routing and every original edge; candidate paths are still precomputed by the inherited simulator, endpoint port data and arbitration are shared, so this is not yet a distributed topology negotiation protocol. Growth learning is an EWMA reinforcement rule rather than a neural model. All arms charge user-route planning, SGD where applicable and growth arbitration to the same CPU scheduler, with independently calibrated mean process CPU charges on a held-out seed. Five arms isolate R2/DAG2/NSN parent-only/NSN route/NSN route+growth. 60 configurations, H0/H2 and three profiles. No finality or complete architecture claim. Full model recovery, fallback, coordinator takeover, physical failure, economic integration and uncharged infrastructure costs remain open. Update tuning register with evidence.
