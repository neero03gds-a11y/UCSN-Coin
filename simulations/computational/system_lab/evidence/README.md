# Mérési jegyzőkönyv · 2026. december 15.

A jelenlegi [összesítés](summary.json) a december 15-i első és minden későbbi sikeres ciklusra rögzített 33/67 megosztással és mindkét ciklusban legalább 10%-os növekedési küszöbbel készült. A [korábbi mérés](https://github.com/neero03gds-a11y/UCSN-Coin/tree/ee2e4fcc8964d8e896ffb0ec1bff6d4747ec04c6/simulations/computational/system_lab/evidence) külön elérhető. A versengő foglalások, az I4b2a és a C5 alább hivatkozott fájljai korábbi hálózati kontrollok.

| Ellenőrzés | Tényleges eredmény |
|---|---|
| Négy tesztcsomag | 127 hálózati, 6 atomikus elszámolási, 31 napi szimulációs, 15 integrációs és gazdasági teszt. Mind a 179 sikeres. |
| [Integrált összevetés](summary.json) | 3 architektúra/hálózat párosítás × 2 forgalmi pálya × 2 hibabeállítás, továbbá 3 gyorsított teszt. Mind a 15 sikeres. |
| [Versengő foglalások](competition.jsonl) | 12 próbában egyetlen foglalás került az adott helyre. A három replika újranyitás után egyezett. |
| [Korábbi hálózati regresszió](i4b2a.jsonl) | Az eredeti I4b2a futtató 16/16 esetben átment, 224 hitelesített tárcalépéssel. Nyolc esetben késői csomópontkiesés is történt. A fájl a nyers sorok kiválasztott mezőit tartalmazza. |
| [C5 tanúsítványok](c5_reference.json) | Az eredeti archívumban változatonként 245 kör, 735 tanúsítvány, 720 kérelem. A referencia szerinti nettó elszámolás 649 elfogadást és 71 elutasítást ad. Ez külön kontroll. |

A normál próba 5 tárcával és 64 szimulált blokkfogadóval dolgozik 160 napos időtávon. Futásonként 14 blokk, 42 kérelem, 28 sikeres utalás, 14 fedezethiányos elutasítás, 98 hitelesített tárcalépés és 896 helyi blokkelfogadás történt. Azonos bemenetnél a hitelesített sorrend, a gazdasági műveletek és a végső egyenlegek minden hálózaton és mindkét hibabeállítással azonosak voltak. A különböző blokkszerkezetek saját lenyomatai eltérhetnek.

Az alapesetben az első 2375 beszedett alapegységből 783 jut a bányászoknak és 1592 a közösségnek. A közösségi kifizetések összege az aktivitási részt is beleszámítva 1 509 104 875 alapegység. Egy alapegység függőben maradt.

A [határértéktesztben](../threshold.json) 3 blokk egy kibocsátási ciklus. A két időszakot egymástól függetlenül számoljuk. A példában az első három időszak összes jutaléka szándékosan egyezik a két mérésben. A sikeres aktivitási lépcső 3 millió teszt-UCSN összegéből 990 000 a bányászati és 2 010 000 a közösségi rész. Az első lépcső ugyanígy oszlik meg.

| Jutalék alapegységben | M06 bányász | M06 közösség | M08 döntés |
|---:|---:|---:|---|
| 1000 | 330 | 670 | Első lépcső feltétel nélkül, referencia rögzítve |
| 1100 | 363 | 737 | Pontosan +10%, következő lépcső aktiválva |
| 1209 | 1209 | 0 | A küszöb 1210, a következő lépcső eltolva |

A kicsinyített, gyorsított próba végén a bányász 2380 alapegységnyi megújuló bevétele a feltételezett egymilliós blokkonkénti költség alatt maradt. Ez a költség tesztadat.

Az eredeti 720 kéréses C6 fizikai végrehajtás nem része a 15 futásnak. A [külön GitHub-futtatás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49424813633) eredménye csak saját teljes összehasonlítása után tekinthető igazoltnak. Az új labor méréséből nem következik teljes T10 megfelelés vagy éles üzemkészség.

A nulla forgalmat külön gazdasági tesztek vizsgálják. A teljes 210 000 blokkos első ciklus összesített, nulla jutalékú próbájában 33 785 758 692 537 alapegység szabadult fel az aktivitási keretből, ebből 11 149 300 368 537 bányászati és 22 636 458 324 000 közösségi rész. A második ciklusban újabb lépcső nem indult. A hálózati blokképítő a 15 futásban továbbra is sikeres utalást igényel.

## English

All 179 tests passed. The [suite](summary.json) covered 12 ordinary and 3 compressed runs. Each ordinary run had 14 blocks, 28 accepted and 14 unfunded transfers. Economic state matched across variants and fault controls within each scenario. Both sources use 33/67 at startup and on success. The threshold fixture starts at 1,000 fee atoms, qualifies at 1,100 (363/737), then misses 1,210 by one atom. The second activity stage issues 990,000 and 2,010,000 test UCSN to miners and the community respectively. Zero demand was tested separately in the economic engines. Network runs require successful transfers.

All 12 competing reservation trials and 16 original I4b2a regressions passed. The latter covered 224 certified slots, including eight late endpoint cases. The C5 archive audit separately verified 735 certificates per variant covering 720 requests. Reference arithmetic gave 649 successes and 71 refusals. The measurements do not certify the full C6 execution, T10 parity, real-world sustainability or deployment readiness.

### 720 kérelem • B1

A [helyben újraépített B1 sorrend](b1_reproduced.json) 245 körénél a teljes tanúsítványfájl és a bemeneti leíró SHA-256 lenyomata is egyezik az eredeti kódban rögzített értékkel. Az újraépített sorrend és a végső gyökér mindhárom archivált C5 tanúsítványlánccal egyezik. A fájl expected mezői referenciaértékek.

The locally regenerated B1 certificate file and workload manifest matched the pinned SHA-256 hashes. The 245-epoch order and terminal root matched all three archived C5 chains. The expected fields are reference values.
