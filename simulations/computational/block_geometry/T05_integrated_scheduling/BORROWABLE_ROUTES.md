# R2-P9 — kölcsönözhető rendszerútvonal / Borrowable system route

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · R2-first. A korábbi kizárólagos útvonalak regressziója után a szerepkör megmarad, de nem zárja ki indokolatlanul a többi forgalmat. Nem változtatja meg a gazdasági jogosultságot.

## Magyar

A 64 csomópontos FCC kezdőtopológiák (401, 402, 403 mag; 268 él) 12 096 irányított csomópontpárján a meglévő T01 jelöltalgoritmus kézi, változatlan szabályú újraszámolása: jelöltszám 1/2/3/4/5/6/7/8 gyakorisága 35/28/241/200/664/1904/2208/6816, átlag 7,13806. A jelöltekből a legrövidebb hosszúságúak számának gyakorisága 1–8: 4803/3387/1225/1457/708/297/155/64, átlag 2,31473. A matematikailag összes legrövidebb út átlaga 3,88029, maximum 121; 1706 párnál legalább 8. A jelöltlistán legalább három egymással élfüggetlen út 86,1028%-ban van. Ezek kezdőtopológiai, nem futás közbeni használati adatok. A 8 jelölt korlát, nem geometriai tulajdonság; első hop különböző, hossz legfeljebb legrövidebb+2, az útvonalak közös éleken/portokon osztozhatnak.

### Tesztváltozatok
K0 (eredeti), K1 (egy portegység fenntartása), B1 (K1+1 rendszerpreferencia+1 dinamikus), B2 (K1+1 rendszerpreferencia+2 dinamikus). A fix szerepkör csak olyan irányított páron jön létre, amelynél rendszerüzenet ténylegesen jelentkezett; fizikai útja átszervezhető. A blokkforgalom a korábbi útválasztást korlátozás nélkül használja. Az általános forgalom kölcsönözheti az összes útvonalat, aktív rendszerigény esetén is, ha az alternatíva több mint 10%-kal drágább. A rendszer preferált útjait is felülírhatja az eredeti adaptív útválasztás, ha a preferencia több mint 15%-kal drágább. A fizikai port/élkeret nem változik; a prioritás a korábbi egy portegység, nem end-to-end QoS-garancia. Aktív ablak: utolsó rendszerüzenettől 5 tick; szerepértékelés 20 tick; dinamikus útvonalak 20/60% előző aktív mérési ablak rendszerrészarányánál; remap érvénytelen jelöltnél vagy >1,5× és legalább 2 költségegységnyi javulásnál. Ezek kísérleti választások; nem határidő-optimalizált végső szabály. A meglévő 1 portegység prioritás változatlan, blokkok nem kapnak külön új kapacitást. A teljes útvonalak tényleges használata páronként és forgalmi osztályonként naplózott összesítésekkel mérhető B1/B2-ben. A kontrollok új teljesút-telemetriája még nincs bekötve.

A korábbi I05 motor, R2-P9 egzakt audit, T04.1 foglalás, teljes blokkreplikáció és azonos pénzügyi referencia megmarad. A szerepvezérlés többlet CPU/telemetria-költsége nincs külön beterhelve; nincs fizikai kiesés, T05.3 quorum vagy valódi M06 integráció. A 4 célzott teszt, 4 rövid eset pontos ismétléssel és 36 konfiguráció három mag/profil szerint futtatható. Eredmény csak ellenőrzött futás után rögzítendő. A teljes UCSN integráció elsőbbsége változatlan. Első tanulmány: II/10, 14–17, 28–29 megőrzés és technológiai kiegészítés.

## English

The three FCC initial topologies yield 12,096 directed pairs: mean 7.13806 candidates, mean 2.31473 minimum-hop candidates, mean 3.88029 actual shortest paths (max 121), at least three mutually edge-disjoint candidates on 86.1028% of pairs. These are initial graph statistics, not runtime usage. The 8 limit is algorithmic; different first hops do not guarantee equal length or independence.

Compare K0, K1, B1 (K1 + one system preference + one dynamic route), B2 (+ two dynamic routes). Roles arise only after actual system traffic for a pair. General and block traffic can borrow routes; block routing is unchanged; active user traffic yields only for alternatives within 10% cost, system preference yields to baseline beyond 15%. Five-tick activity window, 20-tick role update, 20/60% demand thresholds and 1.5x/+2 remap thresholds are experimental. Same physical resource limits and existing port priority, no end-to-end guarantee. Runtime complete-path usage telemetry for B1/B2 only. I05/T04.1 oracle engine, R2-P9 exact audit and full block propagation; no actual T05.3 quorum, M06 engine, physical fault testing or separately charged control CPU. Four unit tests, four short cases with exact repeats, 36 full cases. Retain all prior results and integrated development order. Preserve sustainability, equality, fee-free redistribution, simplicity and autonomy (first study II/10,14–17,28–29).

## Ellenőrzött rövid mérés / Verified smoke

Actions run 48639924233, smoke job 149486367066: 4/4 célzott teszt, 4/4 integrált eset és pontos újrafuttatás sikeres. 720 kérelem/eset, 650 sikeres elszámolás, azonos állapothash. R2-P9, 401 mag, hotspot, 30 tick. [Nyers naplósorok](borrowable_smoke_summary.jsonl).

| Kar | Rendszer P95 ms | Azonnali P95 ms | Minden peer P95 ms | Hop kB/kérelem |
|---|---:|---:|---:|---:|
| K0 | 630 | 330 | 1770 | 27,7722 |
| K1 | 320 | 250 | 1750 | 26,8361 |
| B1 | 350 | 270 | 1750 | 26,6847 |
| B2 | 320 | 250 | 1780 | 26,6306 |

B2: 1249 ténylegesen használt irányított pár, összesen 1480 különböző páronkénti teljes útvonal, átlag 1,185, max 5, több útvonalat használó pár 178. Rendszerforgalom: 362 pár, 381 különböző út, átlag 1,0525. 368 üres és 244 aktív kölcsönzés, 7 általános forgalmi kitérés, 803 szerepváltás (aktív dinamikus szerepek számának változásai), 2 torlódási remap, 0 érvénytelen remap. A 12915 blokküzenet útválasztása mind változatlan az adott pillanatnyi baseline szerint (nem a kontroll teljes futásának azonos üzenetsorozata). Nem igazolható általános javulás a K1-hez képest egyetlen rövid esetből. A 36 teljes eset az első ellenőrzéskor futott.

English: 4/4 unit tests, 4/4 integrated smoke cases with exact repeats, matched financial state. B2 restores near-K1 performance and reduces prior exclusive 1+2 route overhead. 1.185 distinct used complete paths per communicating directed pair, max 5; system class 1.0525 per pair. All block messages retain the baseline route choice under their own current congestion state. No global performance claim until full matrix; 36 cases running at first check.
