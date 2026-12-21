# Foglalási értesítés a címzett Cake tárcájában

2026. december 21. · Önálló v2 node-ok, két külön Cake-tárcatár, helyi TCP-hálózat egy Linux-gépen. A fogadó Flutter-képernyőjén egy 0,01000000 UCSN összegű utalás foglalása jelent meg. A teszt ezt megvárta, majd bontotta a tárca kapcsolatát a fogadó node-dal és a fogadó node egyetlen kapcsolatát a küldő node-dal. A tárca végig nyitva maradt.

| Megfigyelés | Fogadói függő összeg | Fogadói végleges egyenleg | Végleges bejövő tételek |
|---|---:|---:|---:|
| A próba eleje | 0 UCSN | 0 UCSN | 0 |
| A foglalási jelzés után, megszakadt kapcsolat mellett | 0,01000000 UCSN | 0 UCSN | 0 |
| Helyreállás és végleges jóváírás után | 0 UCSN | 0,01000000 UCSN | 1 |
| Az eredeti aláírt megbízás ismételt beadása után | 0 UCSN | 0,01000000 UCSN | 1 |

A szakadás 4,10 másodpercig tartott. A Cake megtartotta a foglalás összegét, jelezte a kapcsolatvesztést és az automatikus újracsatlakozást. Mindkét működő szavazó a 0. végleges magasságon állt a helyreállítás előtt. A fogadó elkölthető egyenlege mindkettőn 0 atom volt. A megszakított kapcsolatokon 4 tárca- és 19 node-kapcsolódási kísérlet akadt meg.

A kapcsolatok visszakapcsolásakor egy harmadik szavazó és egy teljes olvasó node is csatlakozott. A már aláírt utalás újabb tárcajóváhagyás nélkül véglegesedett. A Cake automatikusan megjelenítette a jóváírást és frissítette az egyenleget. Ezután a küldő szándékosan újra beadta ugyanazt a megbízást. Ugyanazt a végleges nyugtát kapta vissza. Mind a négy node az 1. magasságon, azonos egyenleggel és egyetlen bejövő előzménytétellel zárt. A fogadó 1 000 000 atomot kapott, a küldő teljes terhelése 1 005 005 atom volt.

## A próba megismétlése

A fejlesztői tárcában az **Egyenleg és előzmények** szakasz megnyitása, a node kapcsolati profiljának megadása és az első frissítés indítja a figyelést. Az igazolt foglalás és a jóváírás összecsukott szakasznál is látható. A futás a Flutter felületét és a tényleges node-folyamatokat vizsgálta. Lezárt alkalmazásra küldött operációs rendszerbeli push és fizikai eszköz nem szerepelt a próbában.

A teszt hálózati közvetítője 1,2 másodperc késleltetést alkalmazott a két szavazó közötti kérések továbbításakor, hogy a foglalás és a véglegesítés közé időzíthesse a bontást. A késleltetés miatt ebből a futásból nem számolható szokásos utalási sebesség. A teszt a node-ok rendes szavazási és könyvelési útvonalát használja.

A tárca `integration/cake/keys` könyvtárában, a Flutter- és v2-függőségek telepítése után:

```sh
UCSN_WS08_REPORT=/tmp/ws08.json flutter test --no-pub -j 1 --dart-define=UCSN_COIN_ROOT=/path/to/UCSN-Coin test/ws08_notice_test.dart
```

[Flutter-próba](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/5edcc42f3abbc4e07ae791673087b872bb7001ae/integration/cake/keys/test/ws08_notice_test.dart) · [Tárcakód](https://github.com/neero03gds-a11y/UCSN-Wallet/commit/5edcc42f3abbc4e07ae791673087b872bb7001ae) · [Node forrása](https://github.com/neero03gds-a11y/UCSN-Coin/tree/3c407d9029f1c95e255661a6f37c6c5e3ec04ffc/simulations/computational/system_lab) · [Nyers adatok](cake-foglalasi-ertesites-szakadasproba.json)
