# R2-P9 — 8+1+1 kommunikációs üzemmódok és blokktérkép / 8+1+1 routing modes and block map

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · R2-first integration.

## Magyar

A projektgazda kérése: a tranzakciók nyolc útvonaljelöltje, a rendszerfizetési útvonal és a blokkterjesztés önálló feladatként, külön várakozási sorral működjön. A 8+1+1 logikai megkülönböztetés, nem tíz független fizikai útvonal. Közös fizikai kapacitás; indokolt torlódás esetén dinamikus átcsoportosítás. A blokkban hordozott lokális térkép irányválasztási értékét is vizsgáljuk.

### Összehasonlított változatok
- M0: K1 kontroll, az eddigi közös nyolcjelöltes útválasztás és egy rendszerportegység.
- M1: három üzemmód, térkép nélkül.
- M2: M1, a blokkokban továbbított és hash-be kötött lokális térkép, változatlan M1 útválasztás; a térképadat többletköltségének kontrollja.
- M3: M2 + lokális, geometriai tranzakciós útkeresés, elégtelen információnál visszatérés az eredeti jelöltalgoritmushoz.

M1–M3: a rendszerfizetés saját, stabil FCC gráfon számított útvonalat használ. Érvénytelenné váláskor újraválasztás; 20 tick határon nagy torlódásnál (>2 költség/hop, legalább 25% arányelőny) a tranzakciós jelöltútvonalra válthat. A blokkterjesztés a meglévő stabil BFS terjesztési fa közvetlen éleit használja, nem futtat végpontközi tranzakciós keresést. A terjesztés nem egyetlen pont–pont út: minden forrás saját elágazó fán küld. Az I01 stabil gráfja nem veszít fizikai csomópontot ebben a kísérletben. A tranzakciók legfeljebb 8 jelöltből választanak (M3-ban a térképes első kísérlet ezt megelőzheti); e két külön üzemmód nem fogyaszt jelöltpozíciót a tranzakciós listából. Ugyanazt a fizikai élt ettől még mindhárom használhatja.

Az élenkénti három FIFO-sor közös, változatlan 2 csomag/irányított él/tick és 4 csomag/port/tick kereten verseng. Natív portkvóta: 2 tranzakciós, 1 rendszer, 1 blokk csomag/tick. A natív körök után a sorban maradt forgalom a fel nem használt kapacitást kölcsönözheti; forgó sorrend. Ez nem garantált végpontközi sávszélesség vagy független fizikai csatorna. A kvóták, költségküszöbök és 20 tick kísérleti választások; nem végleges szabályok.

### Lokális térkép
A blokk származási csomópontja és stabil szomszédai (FCC fizikai koordináta és csomópontazonosító) binárisan kódolt, 3+8*n bájtos adatrészben kerülnek a blokkhoz. Az adatot a blokkhash-be kötjük a nonce származtatásával; a teljes elfogadáskor a fogadó ellenőrzi és tanulja meg. A blokk meglévő logikai koordinátája és szülőhivatkozásai ettől különböznek. A változó torlódást, dinamikus gyorskapcsolatokat és elérhetőséget nem fagyasztjuk bele a blokkba. A térképadat valós bájtmérete növeli a modellezett blokk- és fragmentumméretet. A jelen modellben a szimulátor közös blokk-adatobjektumokat használ, nincs valódi hálózati szerializáció; a helyességi ellenőrzés kísérleti rosterre épül, nem kriptográfiailag hitelesített elosztott topológiai protokoll.

M3: a küldő a saját, elfogadott blokkokból tanult szomszédsági térképe alapján legfeljebb 12 lépéses, célhoz szigorúan közeledő, ciklusmentes útvonalat tervez. Nem olvassa más csomópontok térképtárát. Hiányos térkép vagy lokális minimum esetén az eredeti nyolcjelöltes algoritmust használja. Ez forrásoldali lokális ismereten alapuló úttervezés, nem hoponként újratervező elosztott protokoll. A célkoordináták ismert rosterből származnak. A P9 blokk-elődválasztás változatlan. Az útkeresés processzoridejét mérjük (a módok eltérő ellenőrzési kódköltséget is tartalmaznak), de ezt és a térképtanulás költségét még nem terheljük vissza a közös szimulált CPU-keretbe. A jelenlegi I05 elődválasztási CPU-díj és tranzakciófeldolgozás megmarad.

### Ellenőrzés és következő kapu
5 célzott teszt, 4 rövid integrált konfiguráció pontos ismétléssel, 36 teljes konfiguráció (3 mag, 3 profil, 4 mód). Pénzmegmaradás, azonos állapothash, lezárt foglalások, P9 egzakt audit, teljes blokkbefogadás, port/él limitek, térképes blokkhash és bájtelszámolás ellenőrzése. Mérendő: P95 fizetés és blokkterjesztés, hop-forgalom, üzemmódonkénti útvonal-CPU, kölcsönzött kapacitás, térkép-méret és fallback. Csak ténylegesen ellenőrzött futási eredmények kerülhetnek a jelentésbe.

Nem integrált: T05.3 valódi quorum/napló, M06 és teljes gazdasági motor, fizikai csomópontkiesés és decentralizált térképhitelesítés. A közös R2-P9 rendszer folyamatos integrációja a fejlesztési főirány. Első tanulmány: II/10,14–17,28–29 fenntarthatóság, egyenlő és díjmentes visszaosztás, egyszerűség/autonómia — megőrzés és technológiai kiegészítés.

## English

Compare M0 (K1), M1 (three independent modes), M2 (M1 + hash-bound local physical neighbor map in blocks, no routing change), M3 (M2 + local-map transaction path planning). Transaction candidates remain capped at eight; system payments have a separate stable FCC path, with congestion-triggered crossover, and block dissemination uses direct stable BFS tree edges. The three logical modes do not imply ten independent physical routes. Separate FIFO queues share the unchanged physical 4-port/2-edge packet budgets; native 2/1/1 port quotas and overflow borrowing with rotated class order. The block map contains producer and stable physical neighbor IDs/coordinates, 3+8*n bytes; bind to block hash and account for fragmentation, learn after acceptance. Distinguish ledger geometry from physical peers. Source-side greedy planning only uses learned local maps, known target coordinates and strictly decreasing geometric distance, bounded to 12 hops, with fallback to eight candidates. No hop-by-hop distributed replanning or live topology authentication yet. I05 shared CPU and R2-P9 exact audit retained; measure route CPU but do not yet debit it or map learning from virtual budgets. No real T05.3 quorum or M06 integration, physical node failure, or final protocol decision. Five unit tests, four reproducible short cases, 36 full cases. Preserve economics and first-study principles (§§10,14–17,28–29).
