# A bányászható Coin és az egységes Wallet

A közös szoftverpróba rögzített változatai a [Coin d1b59c5](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d1b59c5f65c08ed9f0b9c5d4ad948ab6a414517e) és a [Wallet 5be6fdb](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/5be6fdb32ec1c2e450f6847b602553e6a8cd9c5d). A Coin tartalmazza a tartós bolti QR-t és az S06 útvonalpróba korábbi kódját is.

## Indítás és reprodukció

A [zárt hálózat indítási útmutatója](S05_TESTNET.md) tartalmazza a három szavazó és a tárcák előkészítését. A `ucsn.py node serve --pool-db` és a `ucsn.py pool --db` ugyanazt a helyi SQLite-fájlt kapja. A `ucsn.py miner --follow` külön folyamatban vár munkára. Az aláírt utalás blokkjelöltet hoz létre a kijelölt termelőnél. Üresjáratban a kliens új jelöltre vár. Minden poolhoz és bányászhoz saját állomány tartozik.

A mérés x86-64 Linuxon futott Python 3.12.16, NetworkX 3.4.2, cryptography 50.0.0, Bitcoin Core 28.1 és Flutter 3.41.9 használatával. A [mérési workflow](../../.github/workflows/s05-closed-testnet.yml) rögzíti a natív könyvtárak forrásverzióit és a Bitcoin Core csomag ellenőrzőösszegét. A Coin függőségeinek telepítése és a két forrásverzió kivétele után:

```sh
cd UCSN-Coin/simulations/computational/system_lab
UCSN_MINING_REPORT="$PWD/mining.json" python -B -m unittest -v \
  test_v2_node.Standalone.test_pool_aux_restart_and_finality \
  test_v2_node.Standalone.test_pool_regtest_kawpow_randomx_and_replay
cd ../../..
python -B experiments/mining/s05_wallet_mining.py --wallet ../UCSN-Wallet --report wallet-mining.json
```

A háromágú teszt teljes futásához az `UCSN_Q15_NATIVE` mutasson a két natív könyvtárra, a `PATH` pedig tartalmazza a `bitcoind` és a `bitcoin-cli` programokat. A tesztnek két sikeres esetet kell jelentenie, kihagyás nélkül. A Wallet-próbához előbb az `integration/cake/keys` könyvtárban futtasd a `flutter pub get` parancsot.

## Mit igazolt a mérés?

- A három szavazó sorrendben Bitcoin Core regtesthez kötött AuxPoW-, KAWPOW- és RandomX-blokkot véglegesített. A később indított negyedik node mindhárom teljes blokkot egyezően olvasta vissza. A regtest az AuxPoW szülőblokk teljes bájtsorát visszaadta. A másik két ág a Bitcoin Core leállítása után működött.
- A pool megszakítása után az eredeti eredmény ismételt beadására ugyanaz a nyugta érkezett. A meglévő tesztprofil blokkonként 5 000 000 000 atom alapjutalmat könyvelt a termelőnek. A külső bányász külön poolnyugtát kapott. Az önálló bányásztárcára történő kifizetés külön funkció.
- A Wallet fogadófelületén létrehozott QR azonosítója `e880499621152755659c4b216907cc1a`. A fizető a felületen jóváhagyta az `079f1d42735adda9b43df071df90bf0b25059d65ffac4b9c303e3e915dd14e9f` azonosítójú fizetést. Az automatikus AuxPoW-bányász találatát a pool nyertesként rögzítette. A foglalás után mindkét TCP-kapcsolat megszakadt. A relék 4 tárca- és 18 node-kapcsolódást utasítottak el. Közben 1 000 000 atom függő és 0 atom végleges volt a címzettnél. Helyreállás után mind a négy node egy bejövő sort és 1 000 000 atom végleges egyenleget mutatott. Az ismételt beadás ugyanazt a végleges nyugtát adta.
- A fogadói versenyhelyzet és a mentett kérelem újrapróbálásának külön Wallet-tesztje is sikerült. Ezek a node saját blokk-előállításával futottak. A KAWPOW mérése CPU-s referenciakódot használt. A Wallet felületi teszt Linuxon futott.

A tárcapróba és a két Wallet-regresszió pontos Coin-commitja `a714ccc4513651f18b3209df2d88a79b30eb7a14`. A `d1b59c5` ehhez képest kizárólag két Python-tesztfájlt módosít. Egy terhelt futásban a második blokk még nem véglegesült a teszt nyolcmásodperces határán. A háromágú próbában a node-ok egyezésére most legfeljebb 120 másodperc jut. A blokk, a nyugta és az egyenleg egyezését ugyanúgy megköveteli a teszt.

[A két futás nyers adatai és pontos verziói](S05_MINING_WALLET.json)
