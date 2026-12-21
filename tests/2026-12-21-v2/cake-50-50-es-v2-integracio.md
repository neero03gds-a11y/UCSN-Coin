# V2 integráció · Cake 50/50 és a nyitott feladatok

2026. december 21. · [Wallet forrás](https://github.com/neero03gds-a11y/UCSN-Wallet/commit/49e6d906d6610bb068059bdab64a6050a8605270) · [Coin v2](https://github.com/neero03gds-a11y/UCSN-Coin/blob/6a205030d58deb860788861e227d00566a3257b0/docs/prototype/S05_NODE.md) · [Két tárca tesztje](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/49e6d906d6610bb068059bdab64a6050a8605270/integration/cake/keys/test/ws05_shared_test.dart)

## A futás eredménye

Két független titkosított tárcatár és a Cake két fizetési képernyője vett részt a próbában. A fogadó az ajánlat ellenőrzése után aláírta a kérelmet. A fizető a JSON beillesztése után a saját beállított csomópontjával egyeztette a feltételeket, majd külön aláírta és beadta a fizetést. Mindkét tárca ugyanazt az ajánlatot kiadó szavazót használta. Az átadás módja kézi másolás. A teszt három szavazót és egy teljes olvasó node-ot indított külön folyamatként, egyetlen gépen.

| Összeg atomokban | Eredmény |
|---|---:|
| Bruttó kérés és a küldő referenciaforgalma | 1000 |
| Teljes közösségi jutalék (0,5%) | 5 |
| Küldő jutaléka | 2 |
| Fogadó jutaléka | 3 |
| Üzemeltetési díj a küldőnél | 5 |
| Küldő teljes terhelése | 1007 |
| Nettó jóváírás és a fogadó referenciaforgalma | 997 |

A hiányzó és az érvénytelen fogadói aláírást a tárca elutasította. A fizető aláírása előtt a foglalt összeg nulla volt. Az első szavazónál függő állapot, a többi csatlakozása után végleges nyugta jelent meg. Mind a négy node egyenlege, végleges nyugtája és a két gazdasági igazolás ellenőrzése egyezett. A Cake a küldő és a fogadó irányában is beolvasta az előzményeket. A mentett megbízás újrabeadása ugyanazt a nyugtát adta. Az elavult ajánlat ismételt jóváhagyását a tárca elutasította.

**8/8 Flutter-teszt** átment a Coin forrásával futtatva, közöttük a 0,25%-os utalás és a megosztott kérelem képernyőpróbája. A Dart elemző nem jelzett hibát. Külön átment a WS06 mentés-visszaállítási és közösségi regresszió, valamint mindkét célzott Coin-teszt. Az egyik Coin-eset **1000 UCSN** összegű. Ott a küldő referenciaforgalma 1000 UCSN, a fogadóé 997,50 UCSN. Az új képernyőkön ez a futás Flutter widgeteket gyakorolt Linuxon. Az új funkció natív csomag- és hardverpróbája külön feladat.

## Hol van még nyitott munka?

| Terület | Igazolt rész | Fennmaradó feladat |
|---|---|---|
| Cake gazdasági adatok | [Cake-ben ellenőrzött referenciaforgalom, jogosultság, kizárás és járandóságok](cake-gazdasagi-kimutatas.md). | Teljes 30 napos kifizetési ciklus és natív csomagpróba. |
| Cake üzenetek, QR, időzítés | [Foglalási értesítés, szakadás alatti kijelzés és egyszeri jóváírás a megnyitott Cake tárcában](cake-foglalasi-ertesites-szakadasproba.md). | [iPhone-szimulátoron igazolt rendszerértesítés](cake-bezart-tarca.md). Fizikai iPhone-os kézbesítés, QR-beolvasás a küldéshez, időzített megbízás és visszavonás. |
| V2 blokképítés | Két külön bányász azonos koordinátájú blokkjának együttes befogadása, mindkét alapjutalom és az átfedő utalás egyszeri könyvelése igazolt az önálló v2 node-on. [Négyfolyamatos próba](q18-nativ-blokkpar.md) | A szavazás után érkező testvérblokkot a következő lezárásban [külön négy node-on ellenőriztük](q18-kesoi-testverblokk.md). Az ablak egy lezárás. A szabad blokképítés a v3 feladata. |
| Útvonal és szakadás | Kilenc helyi node, ötugrásos út. A fogadóoldali leválasztás 18 esetében helyreállás után az utalás teljesült. A 100 000-es próbában az olvasói identitások száma volt 100 000. | Adaptív útvonal és gyorskapcsolatok tényleges építése és bontása terhelt, külön gépeken futó node-ok között. Ötugrásos végponti mérés, amikor a foglalás után a szavazói többség is megszűnik. |
| Gazdaság és bányászat | Részben működő gazdasági motor, ágankénti nehézség és háromféle munkabizonyíték tesztelve. | M04 adatvédelmi kérdések, S07/M10 fizikai energia- és költségmérés, a dinamikus üzemeltetési díj és az S08 önfenntartás ellenőrzése. |
| Kiadás és részvétel | Az S05 három előre kijelölt szavazóból kettővel véglegesít. Léteznek korábbi natív tárcacsomagok. | Az új Cake-kód ellenőrzése natív csomagokból, fizikai biometria, gépek közötti helyreállítás, külső tesztelő telepítési és frissítési próbája (S10). |

[Wallet részletes munkalista](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/49e6d906d6610bb068059bdab64a6050a8605270/docs/hu/05_SPRINTEK.md#wallet-tasks) · [Coin sprintterv](https://github.com/neero03gds-a11y/UCSN-Coin/blob/6a205030d58deb860788861e227d00566a3257b0/docs/prototype/SPRINTS.md) · [Terhelés és célponti idők](2026-12-21-meres.md) · [Szakadás időadatai](szakadas-foglalas-utan.md)

### Megismétlés

A Coin Python-függőségei a `simulations/computational/system_lab/requirements.txt` fájlban találhatók. A Wallet itt hivatkozott verziójának `integration/cake/keys` könyvtárában, Flutter 3.41.9-cel:

```sh
flutter pub get --enforce-lockfile
flutter test --no-pub -j 1 --dart-define=UCSN_COIN_ROOT=/path/to/UCSN-Coin
dart analyze lib test tool
dart tool/ws06_roundtrip.dart /path/to/UCSN-Coin
```

A két külön node-próba a Coin `simulations/computational/system_lab` könyvtárából:

```sh
python -m unittest -v test_v2_node.Standalone.test_shared_thousand_ucsn_reference test_v2_node.Standalone.test_shared_payment_and_reference
```
