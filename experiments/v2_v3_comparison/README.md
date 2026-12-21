# S05 v2 és v3 összehasonlítása · 2026-12-21

A három külön folyamatban futó szavazó és a tárcakliens ugyanazon a Linux-gépen kommunikált TCP-n. Mindkét változat ugyanazt a gazdasági konfigurációt, kezdőegyenlegeket, összegeket, kulcsokat és utalási sorrendet kapta egy próbapáron belül. A v3-ban az adaptív szabad blokképítés volt bekapcsolva. A mérés egy bemelegítő utalás után kezdődött. Egy új utalás indult egyszerre. Az irány váltakozott, minden harmadik magasságon a két fél megosztotta a jutalékot.

| Minta | v2 medián | v3 medián | v2 utalás/mp | v3 utalás/mp | v2 és v3 CPU-mp/utalás |
|---|---:|---:|---:|---:|---:|
| 3 × 6 utalás | 709 ms | 910 ms | 1,55 | 1,12 | 0,206 / 0,802 |
| 3 × 6 utalás, párhuzamos egyenleglekérések | 353 ms | 854 ms | 2,41 | 1,18 | 0,136 / 0,725 |
| 3 × 24 utalás, első hat | 476 ms | 704 ms | | | |
| Második hat | 555 ms | 1179 ms | | | |
| Harmadik hat | 840 ms | 1807 ms | | | |
| Utolsó hat | 854 ms | 2635 ms | | | |
| 3 × 24 utalás, teljes futás | | | 1,49 | 0,60 | 0,212 / 1,617 |

A véglegesítési idő a beadástól a három egyező lezárás észleléséig tartott, 50 ms-os lekérdezési szünettel. A CPU-idő a három szavazó folyamatának felhasználói és rendszermódban eltöltött ideje együtt. Az RSS-minták 50 ms-onként készültek, a rövid sorozatban a három folyamat együttes csúcsa mindkét változatnál körülbelül 126 MiB volt. Párhuzamos olvasáskor mindhárom kliens másodpercenként négy egyenleglekérést célzott. A futások sorrendje váltakozott. Minden magasságon egyezett mind az öt egyenleg, a terhelés, jóváírás és díj. Mindhárom szavazó azonos nyugtát adott a saját hálózatán. A mérés zárt hálózati próba, egy termelővel, rövid előzményen.

## Hol keletkezett a CPU-különbség?

A két további 24-es próbapárban minden szavazó eredeti kódja futott. Szálankénti CPU-órával külön mértük az elődválasztás idejét a blokk feldolgozásán belül. A kategóriák kölcsönösen kizárják egymást. A maradék tartalmazza a hálózatot, a tárolást és a blokkfeldolgozó függvényen kívüli munkát is.

| Művelet | v2 CPU-mp/utalás | v3 CPU-mp/utalás | Különbség | Többlet aránya |
|---|---:|---:|---:|---:|
| Elődválasztás, korábbi blokk | 0,0035 | 0,6823 | +0,6788 | 60,1% |
| Korábbi blokk feldolgozásának többi művelete | 0,0375 | 0,0285 | −0,0090 | −0,8% |
| Elődválasztás, aktuális blokk | 0,0021 | 0,3935 | +0,3914 | 34,7% |
| Aktuális blokk feldolgozásának többi művelete | 0,0131 | 0,0142 | +0,0011 | 0,1% |
| Egyéb csomóponti munka | 0,1557 | 0,2228 | +0,0671 | 5,9% |
| **Összesen** | **0,2119** | **1,3412** | **+1,1294** | **100%** |

A termelő minden új blokknál visszajátssza a lezárt előzményt. Egyetlen 24-es futásban ez mindkét rendszernél 300 korábbi blokkfeldolgozást és a három szavazón összesen 96 aktuális feldolgozást adott. A v3 költségalapú választója minden lehetséges elődpárt végigvesz a lezárt gráfban. A korábbi blokkoknál 1 144 650, az aktuális építésben és ellenőrzésben további 408 560 párt vizsgált. Ezek ténylegesen lefutott választások. A profilozott futások önálló sorozatot alkotnak, ezért saját CPU-különbségük adja a százalékok nevezőjét.

## Reproduction

Use Linux with the node requirements installed. Check out v2 at `fbb1ecef6ac47855f469be2dae627572f395dea7` and v3 at `867a8bd58168adac69eacde9a8e86af532b29afe`. Run the following driver from this report's checkout, passing both source trees.

```sh
python compare.py --v2 /path/v2 --v3 /path/v3 --output short.json
python compare.py --v2 /path/v2 --v3 /path/v3 --count 24 --pairs 3 --idle-only --output long.json
python compare.py --v2 /path/v2 --v3 /path/v3 --count 24 --pairs 2 --idle-only --profile-cpu --output profile.json
```

[Measured samples and per-trial totals](results.json) · [Load generator](compare.py) · [CPU instrumentation](profile_node.py)
