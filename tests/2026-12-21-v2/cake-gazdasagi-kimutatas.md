# Cake Wallet · Igazolt saját gazdasági adatok

2026. december 21. A próba két külön tárcatárral, három szavazó és egy teljes olvasó v2 node-dal futott. Mind a négy node külön folyamat volt ugyanazon a Linux-gépen. A node-ok minden lezárás után egymástól függetlenül szolgáltatták a két tárca adatait. A Cake Dart-ellenőrzőjének eredménye mindhárom magasságon megegyezett a négy node válaszán lefuttatott Python-ellenőrzés eredményével.

| Végleges magasság | Utalás (egyenként 1 000 atom) | Küldő összes kimenő referenciaforgalma (atom) | Fogadó összes bejövő referenciaforgalma (atom) | Küldő jogosult | Küldő hátralévő kizárása |
|---:|---|---:|---:|---|---:|
| 1 | Normál, 0,5% | 1 000 | 1 000 | Igen | 0 |
| 2 | Rögzített 50/50, 0,5% | 2 000 | 1 997 | Igen | 0 |
| 3 | Kedvezményes, 0,25% | 3 000 | 2 997 | Nem | 8 óra |

A második utalásnál az 5 atom jutalékból a küldőre 2, a fogadóra 3 atom jutott. A harmadik lezáráskor a küldő megszerzett és függő járandósága egyaránt 64 675 595 atom volt, a kifizetett összeg 0 atom. A fogadó mindhárom lezáráskor részt vett a közösségben, a kimutatás szerint még nem volt jogosult visszaosztásra. A teszt három lezárást fedett le. A 30 napos kifizetési ciklus végét és a natív alkalmazáscsomagokat külön kell próbálni.

A Cake a kiválasztott tárca adatait a hálózati profilhoz és az egyenleg végleges blokkjához köti. Ellenőrzi a blokk szavazatait, az utalás fázisainak igazolását és a tárca bejegyzését a blokk gazdasági adatainak Merkle-gyökeréhez vezető úton. A képernyőteszt a harmadik magasságot, a kimenő referenciaforgalmat, a kizárás idejét, a jogosultságot és a járandóságok mezőit ellenőrizte. A teszt elutasította a módosított jogosultságot, az eltérő blokkazonosítót, az idegen tárcát, a duplázott szavazatot, valamint a foglalás, a terhelés vagy a jóváírás hiányzó igazolásait.

## Megismétlés

A tárca fejlesztői ágának `integration/cake/keys` könyvtárában, a Flutter- és a v2 node Python-függőségeinek telepítése után futtatható. A két útvonalat a saját géphez kell igazítani. A nyers adatok teszttárcákhoz tartoznak. Új futáskor új nyilvános kulcsok és blokkazonosítók keletkeznek.

```sh
UCSN_WS07_REPORT=/tmp/ws07-economic-report.json flutter test --no-pub -j 1 --dart-define=UCSN_COIN_ROOT=/path/to/UCSN-Coin test/ws07_economy_test.dart
```

A teljes Cake-integrációs tesztcsomag 9/9 próbája átment. A Dart statikus elemzője nem jelzett hibát. [Wallet-forrás és teszt](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/60910b929c868d3e5369cd0e811a80ad85d78e0d/integration/cake/keys/test/ws07_economy_test.dart) · [V2 node forrása](https://github.com/neero03gds-a11y/UCSN-Coin/tree/3a8cc6451960ee68900ea437acd767442d03ebfc/simulations/computational/system_lab) · [Nyers mérési adatok](cake-gazdasagi-kimutatas.json)
