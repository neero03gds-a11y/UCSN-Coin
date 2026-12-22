# Bolti QR és opcionális PING-01 · 2026. december 22.

## Együtt futtatható verzió

| Szerep | Rögzített commit |
|---|---|
| Wallet, összevont bolti kód | [fffb2a7302c514c232bfce8cde35e6ce9feae71b](https://github.com/neero03gds-a11y/UCSN-Wallet/commit/fffb2a7302c514c232bfce8cde35e6ce9feae71b) |
| Kétképernyős, tényleges jóváhagyást vizsgáló teszt az összevont kódon | [44f268617f525be660f50984ed24c4d4fae510f4](https://github.com/neero03gds-a11y/UCSN-Wallet/commit/44f268617f525be660f50984ed24c4d4fae510f4) |
| Változatlan Coin prototype, tartós QR és v2 kontroll | [4a6d0fc60bd0f14849664dce1c7941e77695ee7f](https://github.com/neero03gds-a11y/UCSN-Coin/commit/4a6d0fc60bd0f14849664dce1c7941e77695ee7f) |
| S06 szoftverintegráció, Wallet | [3f7d7bc9fc1ae6e9be98e78b18d4e8543c2b6794](https://github.com/neero03gds-a11y/UCSN-Wallet/commit/3f7d7bc9fc1ae6e9be98e78b18d4e8543c2b6794) |
| S06 szoftverintegráció, Coin | [bc6d1644f21281fb658ba921024512361f06c9fd](https://github.com/neero03gds-a11y/UCSN-Coin/commit/bc6d1644f21281fb658ba921024512361f06c9fd) |

A [Wallet #4](https://github.com/neero03gds-a11y/UCSN-Wallet/pull/4) az adaptív ágra vonta be a bolti ágat. A merge két szülője az 1f969e4 és a 651e0f7. Az eredeti [30477e6 futás](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/runs/50971950228), az [adaptív ág utolsó teljes próbája](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/runs/51016144702) és a [bolti ág teljes próbája](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/runs/50917679235) sikeres Windows → iPhone-szimulátor → Windows átadást tartalmaz. Az adaptív ág párhuzamos push-példányát lemondták. Mindkét ellenőrzött ág Linux Cake és WS03 tartós tárca próbája sikerült.

## A fizetés bizonyítéka

A Linux Flutter widgetpróba két valódi tárcafájl és a valódi Coin node-ok között futott. A fogadó képernyő 1 000 000 atomra hozott létre egy aláírt tartós QR-t. A scanner tesztadapter a megjelenítéshez átadott URI-t adta a fizető felületének. A jóváhagyógomb előtt a fizető foglalása nulla volt. A gomb megnyomása után a mentett aláírt megbízás receiver_request mezője a QR d3bcb497af8cdad52bc2f54871208742 azonosítóját tartalmazta. Az ebből származó fizetésazonosító 1f292f241232d094d28821385ceb1697bc5efc5c10bddfaba62f33dadc10c055 megjelent a fogadónál.

A loopback TCP-relé a foglalás után mindkét kapcsolat meglévő socketjeit lezárta. A 3,577 másodperces megszakítás alatt 4 tárca- és 18 csomóponti próbálkozást utasított el. A fogadónál 1 000 000 atom függőben maradt, a végleges egyenleg és a végleges tételek száma nulla volt. Helyreállás után az ismételt beadás mezőnként azonos végleges nyugtát adott. A három szavazó és az olvasó node egyező előzményében egy-egy bejövő tétel szerepelt. A fogadó 1 000 000 atommal zárt, a fizető 3 994 995 atommal. A WS08, a két versengő fizető és a mentett utalás újrapróbálása az eredeti merge-en is sikerült. [Nyers adatok](../../experiments/testnet/evidence/merchant-qr-20261222.json)

## S06 szoftveres összehasonlítás

A PING-01 bekapcsolásakor az ellenőrzött aláírású QR célnode-jának ismert végpontjára egy olvasási kérés megy. A v2 node a meglévő, hitelesített szomszédlekérdezések idejét méri. Válaszában legfeljebb két másodperces szomszédmintát és az egyéb nyitott kapcsolatok számát adja vissza. A tárca 1,5 másodpercig vár. A kiválasztott belépési ponton továbbra is lefut a rendes v2 ajánlatellenőrzés. A kapcsoló alapértéke kikapcsolt. A külön node-próba három nyitott tesztkapcsolat mellett pontosan hárommal nagyobb terhelést olvasott, az azonnali ismétlést a node elutasította, a kiesett szomszéd mintája elévült és a főkönyv változatlan maradt.

Mindegyik cellában egy 1 000 000 atomos fizetés, ugyanaz a kétképernyős folyamat, 1,2 s késleltetésű csomópontközi relé és négy végső node szerepelt. A kontroll az eredeti Coin prototype-ot futtatta, kikapcsolt előlekérdezéssel. A szakadás az igazolt foglalás megjelenése után kezdődött. Az idők a gomb megnyomásától a fogadói felület igazolt állapotáig tartanak. A CPU a node-folyamatok felhasználói és rendszer-CPU-idejének összege a beolvasástól az utolsó ellenőrzésig.

| Mód | Kapcsolat | Foglalás a képernyőn | Végleges jóváírás a képernyőn | Node CPU | Előlekérdezés a relén |
|---|---|---:|---:|---:|---:|
| v2 | ép | 2,572 s | 5,668 s | 2,17 s | 0 |
| PING-01 | ép | 1,757 s | 5,804 s | 4,52 s | 755 bájt, 11,877 ms |
| v2 | megszakított | 3,090 s | 9,984 s | 3,17 s | 0 |
| PING-01 | megszakított | 2,507 s | 9,466 s | 3,74 s | 755 bájt, 2,493 ms |

A bájtszám az alkalmazásszintű kérés és válasz együttes hossza. Mind a négy eset azonos könyvelési eredményt adott. A kontroll szakadás 4,003 s, a PING-01 szakadás 3,616 s volt. Ezek egyedi futások. Az eltérő helyreállási idő miatt az időkülönbségből nem becsülhető általános gyorsulás. Ebben a topológiában egy fizetői belépési végpont volt, így több használható út közötti nyereségre nincs mérés. A nyers adatok a fogadó és a szomszéd azonosítóját, a szomszédminta korát, a relék forgalmát, a megfigyelt kapcsolati maximumot és az ismételt nyugtát is tartalmazzák. [A négy próba és a terheléspróba JSON-ja](../../experiments/testnet/evidence/s06-merchant-ping01-20261222.json)

A külön útvonalválasztási próba két elérhető producerrel indult. A normál választás a fogadó csomópontjára esett. Terhelt fogadónál a hiteles előlekérdezés és az azt követő rendes végpontellenőrzés a másik producert választotta. A fogadó kapcsolatának megszakítása után az előlekérdezés elmaradt válasza mellett is az elérhető producer maradt használható. A főkönyvi egyenleg végig változatlan volt. Az integrált Wallet–Coin verzión mind az öt útvonal-, mentettkérés- és versenyhelyzet-ellenőrzés is átment. [Két végpont próbája](../../experiments/testnet/s06_route_choice_test.dart)

## Megismétlés

Linuxon Git, Python 3.12 és Flutter 3.41.9 szükséges. A következő parancsok a jegyzőkönyvet tartalmazó Coin checkout gyökeréből futnak. A futtató külön ideiglenes mappákba olvassa a pontos Wallet és Coin commitokat, majd a rögzített Dart-függőségekkel elindítja a négy összehasonlító próbát. A helyi mérés azonos verziójú, gyorsítótárazott függőségeket használt. A Linux CPU-mérés a /proc számlálóit olvasta. A hordozhatósági kiegészítés más rendszeren üresen hagyja ezt a mezőt.

```sh
python3 -m venv .venv-s06
. .venv-s06/bin/activate
python -m pip install -r simulations/computational/system_lab/requirements.txt
python experiments/testnet/s06_merchant_pair.py --verify-only experiments/testnet/evidence/s06-merchant-ping01-20261222.json
python experiments/testnet/s06_probe_checks.py
python experiments/testnet/s06_merchant_pair.py ./s06-merchant-new
```

A mentett mérés önálló ellenőrzéséhez a verify-only parancs elegendő. A négy bolti mérés Linuxon, helyi TCP-kapcsolatokon futott. A külön gépes S06, fizikai iPhone/APNs és hardveres S07/M10 a későbbi fizikai szakasz része.
