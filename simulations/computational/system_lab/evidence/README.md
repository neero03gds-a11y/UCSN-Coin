# Mérési jegyzőkönyv · 2026. december 15.

A jelenlegi [összesítés](summary.json) a december 15-i induló 33/67 megosztással és mindkét ciklusban legalább 10%-os növekedési küszöbbel készült. A [korábbi mérés](https://github.com/neero03gds-a11y/UCSN-Coin/tree/9f88a9648e819163106f5be23908c1f51149fb79/simulations/computational/system_lab/evidence) külön elérhető. A versengő foglalások, az I4b2a és a C5 alább hivatkozott fájljai korábbi hálózati kontrollok.

| Ellenőrzés | Tényleges eredmény |
|---|---|
| Négy tesztcsomag | 127 hálózati, 6 atomikus elszámolási, 29 napi szimulációs, 15 integrációs és gazdasági teszt. Mind a 177 sikeres. |
| [Integrált összevetés](summary.json) | 3 architektúra/hálózat párosítás × 2 megosztás × 2 hibabeállítás, továbbá 3 gyorsított teszt. Mind a 15 sikeres. |
| [Versengő foglalások](competition.jsonl) | 12 próbában egyetlen foglalás került az adott helyre. A három replika újranyitás után egyezett. |
| [Korábbi hálózati regresszió](i4b2a.jsonl) | Az eredeti I4b2a futtató 16/16 esetben átment, 224 hitelesített tárcalépéssel. Nyolc esetben késői csomópontkiesés is történt. A fájl a nyers sorok kiválasztott mezőit tartalmazza. |
| [C5 tanúsítványok](c5_reference.json) | Az eredeti archívumban változatonként 245 kör, 735 tanúsítvány, 720 kérelem. A referencia szerinti nettó elszámolás 649 elfogadást és 71 elutasítást ad. Ez külön kontroll. |

A normál próba 5 tárcával és 64 szimulált blokkfogadóval dolgozik 160 napos időtávon. Futásonként 14 blokk, 42 kérelem, 28 sikeres utalás, 14 fedezethiányos elutasítás, 98 hitelesített tárcalépés és 896 helyi blokkelfogadás történt. Egy adott elosztási arányon belül a hitelesített sorrend, a gazdasági műveletek és a végső egyenlegek minden hálózaton és mindkét hibabeállítással azonosak voltak. A különböző blokkszerkezetek saját lenyomatai eltérhetnek.

Az első 2375 beszedett alapegységből 783 jut a bányászoknak és 1592 a közösségnek, mindkét változatban. A későbbi sikeres ciklusokban alkalmazott 50/50 esetén összesen 1 509 103 337, a 33/67 esetén 1 509 104 875 egész alapegységet írtunk jóvá a közösségnek. Mindkét esetben 1 alapegység maradt a kiosztásra elkülönített készletben. Az összeg az első aktivitási lépcső időarányos részét is tartalmazza. A 14 tesztblokk a 210 000 blokkos első ciklus töredéke. A kicsinyített, gyorsított próba végén a bányász 2380 alapegységnyi megújuló bevétele a feltételezett egymilliós blokkonkénti költség alatt maradt. Ez a költség tesztadat.

Az eredeti 720 kéréses C6 fizikai végrehajtás nem része a 15 futásnak. A [külön GitHub-futtatás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49424813633) eredménye csak saját teljes összehasonlítása után tekinthető igazoltnak. Az új labor méréséből nem következik teljes T10 megfelelés vagy éles üzemkészség.

A nulla forgalmat külön gazdasági tesztek vizsgálják. A teljes 210 000 blokkos első ciklus összesített, nulla jutalékú próbájában 33 785 758 692 537 alapegység szabadult fel az aktivitási keretből, ebből 11 149 300 368 537 bányászati és 22 636 458 324 000 közösségi rész. A második ciklusban újabb lépcső nem indult. A hálózati blokképítő a 15 futásban továbbra is sikeres utalást igényel.

## English

The same 42 requests were repeated across configurations. All 177 tests passed. Zero demand was tested separately in the economic engines, including a full-width aggregate opening cycle. The network runs require successful transfers. The [suite](summary.json) covered 12 ordinary and 3 compressed runs. Each ordinary run had 14 blocks, 28 accepted and 14 unfunded transfers, 98 certified wallet steps, and 896 local block admissions across 64 simulated receivers. The economic state matched across variants and fault controls within each split. Both profiles split the opening fee pool and first activity stage 33/67. Combined community payouts were 1,509,103,337 and 1,509,104,875 atoms for the subsequent 50/50 and 33/67 profiles respectively, leaving one atom reserved in each case. The accelerated terminal miner income of 2,380 atoms fell below the synthetic cost of 1,000,000.

All 12 competing reservation trials and 16 original I4b2a regressions passed. The latter covered 224 certified slots, including eight late endpoint cases. The C5 archive audit separately verified 735 certificates per variant covering 720 requests. Reference arithmetic gave 649 successes and 71 refusals. The measurements do not certify the full C6 execution, T10 parity, real-world sustainability or deployment readiness.

### 720 kérelem • B1

A [helyben újraépített B1 sorrend](b1_reproduced.json) 245 körénél a teljes tanúsítványfájl és a bemeneti leíró SHA-256 lenyomata is egyezik az eredeti kódban rögzített értékkel. Az újraépített sorrend és a végső gyökér mindhárom archivált C5 tanúsítványlánccal egyezik. A fájl expected mezői referenciaértékek.

The locally regenerated B1 certificate file and workload manifest matched the pinned SHA-256 hashes. The 245-epoch order and terminal root matched all three archived C5 chains. The expected fields are reference values.
