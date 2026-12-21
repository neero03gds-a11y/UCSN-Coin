# S05 v2 · 1 000–100 000 aláíró olvasó

[Bezárt Cake tárca · rendszerértesítés és az újranyitott tárca egyetlen jóváírása](cake-bezart-tarca.md)

[New York–Sydney távolságmodell · 1–64 UCSN-ugrás, a foglalás és a végleges jóváírás ideje](new-york-sydney.md)

[Cake foglalási értesítés és szakadáspróba · egyszeri jóváírás](cake-foglalasi-ertesites-szakadasproba.md)

[Igazolt gazdasági adatok a Cake-ben · két tárca, négy node, három lezárás](cake-gazdasagi-kimutatas.md)

[Késői Q18-testvérblokk befogadása a következő natív lezárásban · két négynode-os próba](q18-kesoi-testverblokk.md)

[Natív Q18 blokkpár · négy külön node-on ellenőrzött jutalmak és egyszeri utalás](q18-nativ-blokkpar.md)

[Új Cake 50/50-es próba és a v2 nyitott integrációi](cake-50-50-es-v2-integracio.md)

A megismétléshez szükséges forrás és a parancsok munkakönyvtára a [mért prototípus repójában](https://github.com/neero03gds-a11y/UCSN-Coin/tree/1d683806c664a55cc3d996c8b7e7b8e14b4f8689) található.

## 2026. december 21. · Forgatható 3D ábra és végleges nyugtaidők

[A forgatható 3D modell megnyitása (tulajdonosi nézet)](https://ucsn-v2-3d-20261221.gabor02.chatgpt.site) · [Offline változat letöltése (ZIP)](ucsn-v2-3d-offline.zip?raw=1) · [Dátumozott mérési jegyzőkönyv és az egyes utalások teljesítési ideje](2026-12-21-meres.md).

[![A v2 blokkgráfja és a külön útvonalpróba](terkep-elozetes.webp)](https://ucsn-v2-3d-20261221.gabor02.chatgpt.site)

A végponti próbában külön mérjük, hogy a két legtávolabbi pont között mikor kap a címzett foglalási üzenetet és végleges jóváírást. [Ötugrásos próba, 48 utalás egyedi időadataival](diameter-results.json).

## Első olvasóterhelési alapmérés

A mérésben kilenc önálló S05 v2 folyamat futott ugyanazon a Linux-gépen. A három szavazó kapcsolódott egymáshoz. Mindhárom szavazóhoz egy tartós adatbázisú olvasó node, majd mindegyik ilyen node-hoz egy további olvasó node csatlakozott. A hat teljes olvasó node saját maga ellenőrizte és naplózta a blokkokat. A v2 forrása [fbb1ece](https://github.com/neero03gds-a11y/UCSN-Coin/commit/fbb1ecef6ac47855f469be2dae627572f395dea7).

| Külön olvasók | Teljes node | Lezárt magasság (eleje → vége) | Gráfblokkok a végén | Utalás/mp | Ellenőrzött üzenet/mp | Üzenet p95 | Teljes kör | Utalás a 9 node-ig, medián |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 9 | 1 → 7 | 87 | 1.187 | 196.16 | 101.0 ms | 5.10 s | 817 ms |
| 3,000 | 9 | 7 → 13 | 93 | 1.167 | 250.40 | 92.5 ms | 11.98 s | 839 ms |
| 10,000 | 9 | 13 → 19 | 99 | 1.116 | 267.57 | 97.7 ms | 37.37 s | 887 ms |
| 30,000 | 9 | 19 → 25 | 105 | 1.216 | 332.49 | 70.2 ms | 90.23 s | 748 ms |
| 100,000 | 9 | 25 → 31 | 111 | 1.209 | 296.67 | 79.6 ms | 337.08 s | 774 ms |

A tesztgenezishez tartozó kezdő blokkgráf 80 előre létrehozott blokkból áll, lezárási magassága 0. Az első bemelegítő utalás az 1. magasságon véglegesült. A blokkmagasság az új S05-lezárásokat számlálja, a gráfblokkok száma a 80 induló blokkot is tartalmazza.

A bemelegítő utalás után minden lépcsőben hat külső aláírású utalást adtunk be, váltott irányban. Minden harmadik magasságon a két fél jóváhagyta az osztott jutalékot. A következő utalás az előző véglegesítése, a kilenc egyező állapot és nyugta ellenőrzése után indult. Az utalás/mp a hat fizetés száma osztva ennek a szakasznak az idejével. A node-állapotot 50 ms-os szünettel kérdeztük le. A kód függetlenül kiszámolta a két tárca várt egyenlegét, ellenőrizte a foglalások felszabadulását és a végleges nyugta egyezését mind a kilenc példányon.

Az üzenet egy már lezárt blokk teljes tanúsítványának lekérése és ellenőrzése. A kiszolgáló a hatodik, hetedik és nyolcadik indexű node volt a kilencből, vagyis a három külső olvasó replika. Minden kéréshez külön TCP-kapcsolat nyílt, friss kérést írt alá az olvasó, majd ellenőrizte a válaszadó kilétét, az adott blokk lenyomatát, a szavazatokat, a fizetési aláírást és az elszámolási bizonyítékot. A résztvevők négy kliensfolyamatban éltek, folyamatonként legfeljebb négy párhuzamos terhelési kéréssel. A már létrejött identitások tovább éltek a következő lépcsőben. A kulcsgenerálás a mért időablakon kívül történt.

A teljes kör ideje az indulási jeltől az utolsó külön olvasó válaszának ellenőrzéséig tart. Az üzenet/mp a sikeresen kiszolgált külön olvasók száma elosztva ezzel az idővel. A p95 egy már elindított kérés TCP-, kiszolgálási és ellenőrzési idejét tartalmazza. A sorára váró identitás ideje a teljes körben jelenik meg. A legkisebb lépcsőn a tranzakciók ideje alatt további olvasásokat is engedett a terhelő; az ismétlések nem növelik az egyedi kézbesítésszámot.

Minden lépcső egyszer futott le. A teljes node-ok száma és a kliensoldali párhuzamosság állandó volt, az előzmény hossza a lépcsőkkel együtt nőtt. Az eredmény egygépes, helyi TCP-alapmérés. A földrajzi késleltetés, a 100 000 teljes node közötti blokkterjesztés és a maximális tranzakciós kapacitás további, más felépítésű vizsgálatot igényel.

Az ötödik eredménysor mentése után a kliensfolyamatok leállításakor csőlezárási hiba jelent meg. A közzétett futtatóban a szülőfolyamat a kliensek leállítása után zárja be a vezérlőcsöveket.

## Reproduction

Install the node requirements on Linux and run from a checkout containing this benchmark. The harness launches loopback nodes in temporary directories, uses disposable keys, and records the actual node revision and timings. Use a new output file for each run.

```sh
python -B experiments/testnet/reader_scale/measure.py --output /tmp/s05-reader-scale.json
```

[Raw measurements](results.json) · [Test driver](https://github.com/neero03gds-a11y/UCSN-Coin/blob/1d683806c664a55cc3d996c8b7e7b8e14b4f8689/experiments/testnet/reader_scale/measure.py)
