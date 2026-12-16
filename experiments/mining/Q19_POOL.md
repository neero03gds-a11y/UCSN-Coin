# Q19 · Két bányász közös v2-munkán / Two miners sharing a v2 job

2026-12-16 · R2-P9 v2 · [Q17 célérték](Q17_RESTART.md#v2) · [English](#english)

A próba három blokkot épít a meglévő közvetlen SHA-256d munkabizonyítékkal. A pool a v2-től kapott munkafeladatot adja ki két bányásznak. Az első a páros, a második a páratlan nonce-okat keresi. Mindkét bányász az eredeti blokkfejlécet hash-eli. A pool ugyanezt a hash-t a blokknál könnyebb célértékkel is ellenőrzi. A próbában ez a blokkcél 16-szorosa, legfeljebb a 256 bites maximum. A blokkot a meglévő v2-ellenőrzés fogadja el.

A pool SQLite-ban tárolja a kiadott fejlécet és a hozzá tartozó két célértéket. A feladatazonosító a fejléc SHA-256 lenyomata. Egy feladat és egy nonce együtt pontosan egy jóváírható részteljesítményt azonosít. Az első blokkértékű találat kiválasztása és a részteljesítmény rögzítése egy tranzakció. A kiválasztott bizonyíték újraindítás után ismét elküldhető. Másik érvényes nonce ugyanahhoz a blokkjelölthöz további munkaként beszámítható. A két bányász beadási sorrendjét a próba szabályozza, így mindketten adnak be első blokkértékű találatot.

| Feladat | 1. bányász elfogadott munkái | 2. bányász elfogadott munkái | Alap-blokkjutalom |
|---|---:|---:|---:|
| 1. | 2 | 1 | 50 UCSN |
| 2., a késői beadásokkal együtt | 2 | 3 | 50 UCSN |
| 3., megváltozott célértékkel | 2 | 1 | 50 UCSN |
| Összesen | 6 | 5 | 150 UCSN |

A folyamatos kontroll mellett a második blokk után kiléptünk a poolból és a v2 futtatóból. A következő folyamat ugyanazokat az adatbázisokat nyitotta meg. Az újraindítás előtt és után is újra beadtuk a második feladat egyik részteljesítményét és nyertes bizonyítékát. A pool mindkettőt ismétlésként azonosította. Két eddig be nem adott régi nonce érvényes volt: egy szokásos részteljesítmény és a másik bányász blokkértékű találata ugyanarra a jelöltre. Mindkettő egy munkát ért. A csak az új, könnyebb küszöböt teljesítő régi nonce elutasítást kapott. Az eredeti blokk újbóli kézbesítése ismétlésnek minősült mindhárom szavazónál.

A teszt feladatazonosító, nonce és bányász szerint összeveti az összes tartós bejegyzést a keresési tartományok találataival. Ellenőrzi a három blokkjutalmat, a pool termelői címének záróegyenlegét az aktivitási jóváírásokkal együtt, valamint a három replika és a két naplóból felépített negyedik csomópont egyezését. A kontroll és az újraindított futás minden lezárási bejegyzése bájtra egyezett. Külön párhuzamos próba két külön blokkszintű nonce és mindkettő ismétlése esetén is két jóváírást és egyetlen kiválasztott bizonyítékot adott.

**[Q19-döntés](../../docs/prototype/QUESTIONS.md#q19) · 2026-12-16.** A v2 az elfogadott blokk jutalmát egyszer írja jóvá a termelő címére. A pool maga választja meg, hogyan osztja fel ezt a jutalmat a bányászai között. Egy poolon belül azonos elszámolási feltételek mellett egyenlő igazolt munkáért egyenlő díjazás jár. A táblázatban szereplő 6 és 5 bejegyzés a részteljesítmények darabszáma. A célváltás miatt a munkamennyiség összevetéséhez minden bejegyzésnél a kiadáskor érvényes részteljesítmény-célértéket kell figyelembe venni.

**Javasolt következő próba.** Két bányász kapcsolódjon a poolhoz a munkafeladatok lekérésére és az igazolt részteljesítmények beadására. Az egyik beadás visszaigazolása vesszen el célváltás előtt. Újracsatlakozáskor mindkét fél ugyanazt a nyugtát és az eredeti célérték szerint elszámolt munkát lássa. Eltérő nehézségű feladatoknál is ellenőrizzük az egyenértékű hozzájárulásokat.

## English

The pool assigned the even and odd nonce lanes of each direct SHA-256d job to two miners. It verified each nonce on the original v2 header using the block target and a pool share target of 16 times the block target, capped at the 256-bit maximum. SQLite stores immutable job thresholds, one receipt per job and nonce, and at most one selected block proof per job. Selecting the proof and crediting the share are atomic. Retrying delivery reads back the same proof.

The uninterrupted control and a fresh process started after the second block recorded identical share sets and byte-identical checkpoint records. After retargeting, a previously unseen old share and an alternative block solution on the old job each earned one receipt. An old nonce meeting only the new share threshold was rejected. Duplicate shares, a repeated winning nonce, and redelivery of the block produced no additional credit. Three replicas and a fourth node rebuilt from two journals recorded three base subsidies of 50 UCSN each. The two workers contributed six and five distinct shares. The test verifies the producer balance including separate activity credits.

**[Q19 decision](../../docs/prototype/QUESTIONS.en.md#q19) · 2026-12-16.** Each pool chooses how to distribute its block rewards. Equal amounts of verified work within a pool earn equal pay under the same settlement terms. The six and five receipts in this trial are counts. To compare contributions across the retarget, weight each receipt using the share target at issuance.

**Proposed next trial.** Connect two miners to the pool to request jobs and submit shares. Drop an acknowledgement before a retarget, then reconnect and retry. Both sides should see the same receipt and work credited at its original share target. Check equivalent contributions across different share difficulties.

[Pool](q19_pool.py) · [V2 trial](q19_trial.py) · [Receipt, reward and restart checks](test_q19_pool.py)

```sh
python -B -m unittest discover -s experiments/mining -p test_q19_pool.py -v
```
