# S05 v2 · Zárt teszthálózati indítócsomag

A három szavazó és az olvasó ugyanazt a forrásverziót használja. Az utalási próbához Python 3.12 és a repó Python-függőségei szükségesek. Az összegek érték nélküli tesztatomok. A csomaghoz tartozó GitHub Actions-folyamat Windows, macOS és Linux futtatón indít külön-külön helyi hálózatot. A natív bányászati próba x86-64 Linuxon fut. A sikeres feladatok után a folyamat a pontos commitot tartalmazó forráscsomagot teszi letölthetővé az adott futás Artifacts részében.

## Előkészítés

1. A repó vagy a kicsomagolt csomag gyökeréből minden gépen futtasd a `python -m pip install -r simulations/computational/system_lab/requirements.txt` parancsot egy Python-környezetben.
2. Mindhárom szavazó gépén futtasd a `python ucsn.py node key --dir voter` parancsot. A három kiírt nyilvános kulcsot gyűjtsd össze. A privát kulcs a gép saját adatkönyvtárában marad.
3. Anna és Béla külön próbatárcájából vedd a 32 bájtos, hexadecimális nyilvános kulcsot. Hozd létre egyszer a közös konfigurációt az alábbi paranccsal. A nagybetűs helyőrzőket cseréld a tényleges értékekre.

```sh
python ucsn.py testnet config --config network.json --voters KEY_A KEY_B KEY_C --anna ANNA_PUBLIC_HEX --bela BELA_PUBLIC_HEX
```

A parancs kiírja a hálózatazonosítót, és kizárólag új fájlt hoz létre. A három szavazó termelői sorrendjét a kulcsok rendezése adja. Az induló gazdasági beállítások a rendszerlabor forgatókönyvéből származnak. A három termelő nyitóegyenlege fejenként 90 000 000 atom, Anna és Béla számlája rendre 5 000 000 és 0 atommal indul. A próba az aktív 48 blokkos célállítást, a `network-v2` elszámolást és a `ws06-v2` közösségi szabályokat használja. Az üzemeltetési díj 5 atom. Másold át az azonos `network.json` fájlt a többi gépre.

Az új S05-hálózatokon a tartós fogadási QR alapértelmezésben engedélyezett (`receiver_requests: until-held-v2`). A fizetési kérés az első igazolt foglalásig nyitott. A hálózatazonosító a fizetési szabályokat is tartalmazza. A korábban indított hálózatot a saját változatlan konfigurációjával kell újraindítani. Régi szabályokkal végzett összehasonlító próbához az új konfiguráció létrehozásakor használható a `--no-receiver-requests` kapcsoló.

## Indítás, kiesés és összehasonlítás

Az első szavazót indítsd a saját elérhető helyi IP-címén. A második és a harmadik szavazón a saját IP-címet és az első társ címét add meg. A példában mindegyik külön gép ugyanazt a portszámot használja. Egygépes próbánál használj eltérő portokat és adatkönyvtárakat.

```sh
python ucsn.py node serve --config network.json --dir voter --listen IP_A:7401 --discover
python ucsn.py node serve --config network.json --dir voter --listen IP_B:7401 --discover --peer IP_A:7401
python ucsn.py node serve --config network.json --dir voter --listen IP_C:7401 --discover --peer IP_A:7401
```

Mindhárom kiírt `network` érték egyezzen az előkészítéskor kapott értékkel. A WS06 próbát támogató tárca kapcsolati profilja JSON, például `{"host":"IP_A","port":7401,"network":"NETWORK","member":"KEY_A"}`. A `member` az adott gép nyilvános kulcsa. Anna küldjön 1 000 000 atomot Bélának. A végleges nyugta megérkezése után állítsd le A-t. Béla B kapcsolati profilját használva küldjön vissza 250 000 atomot. A visszatérő A indításához elegendő a korábbi konfiguráció, adatkönyvtár és figyelési cím.

```sh
python ucsn.py node serve --config network.json --dir voter --listen IP_A:7401
python ucsn.py testnet compare --config network.json --connect IP_A:7401 IP_B:7401 IP_C:7401
```

A két aláírt megbízás birtokában add hozzá a `--order anna.json --order bela.json` argumentumokat. A fájl a node által fogadott `{"intent":…,"sig":…}` boríték vagy a tárca `payment` mezőt tartalmazó mentett tranzakciója. Az összehasonlítás csak olvas. Mindhárom külön szavazó aláírását, a magasságot, a lezárást, a végleges blokkot, a teljes egyenleglistát és a nyitott foglalásokat ellenőrzi. A megadott utalásokhoz a megbízás azonosítóját, az összegeket és a végleges nyugták egyezését is ellenőrzi. Eltérésnél hibakóddal lép ki. A fenti két normál utalással Anna záróegyenlege 4 244 995, Béláé 748 745 atom.

Egy tárca egyenlegét a saját nyilvános címével is lekérdezheted. Az alábbi példában Anna a korábban összegyűjtött hálózatazonosítót és az első szavazó ismert nyilvános kulcsát használja.

```sh
python ucsn.py node wallet-balance --connect IP_A:7401 --network NETWORK --node-key KEY_A --owner ANNA_PUBLIC_HEX
```

A `confirmed` a végleges egyenleg, a `reserved` az igazolt kimenő foglalás a díjakkal együtt, az `available` az elkölthető összeg. A `pending_incoming` az igazolt foglalásból várható bejövő összeg. A fenti próba végén Annánál a `confirmed` és az `available` egyaránt 4 244 995 atom, a két függő tétel nulla.

## Q19 pool és külső bányász

A termelő és a helyi Q19-poolszolgáltatás egy külön pool-adatbázison keresztül adja át a feladatot és a kiválasztott bizonyítékot. Egy ilyen adatbázis egy termelőhöz tartozik. A többi szavazó és az olvasó a hálózaton kapott blokkból ellenőriz. A bányász külön TCP-kliens. A termelő `serve` parancsához add hozzá a `--pool-db /absolute/path/pool.db` argumentumot. Indítsd el a poolszervert ugyanazzal a fájllal, majd a klienst:

```sh
python ucsn.py pool --db /absolute/path/pool.db --port 7419
python ucsn.py miner --state miner.db --port 7419 --miner 0 --follow aux
```

A két parancs külön terminálban fut. A bányász vár az első jelöltre, és utána minden új jelöltre automatikusan munkát kér. Az ág az `aux`, `kawpow` vagy `randomx` lehet. Párhuzamos bányászoknak külön állományt és külön azonosítót adj (0, 1, 2). A program a nyugtázatlan találatot a következő kapcsolódáskor ismét beadja. Az aláírt utalás blokkfeladatot hoz létre a kijelölt termelőnél. Üresjáratban a bányász várakozik. Kézi vezérléshez hagyd el a `--follow` kapcsolót, és a kliens bemenetén add ki a `block aux`, `block kawpow` vagy `block randomx` parancsot. A nyertes a konkrét jelöltre kiadott feladatból kerül a `payload.work` mezőbe. A blokk `input.work_mode` mezője a helyi előállítás alapértelmezett módja. Az ellenőrzés és a célérték frissítése a ténylegesen kiválasztott bizonyíték ágát használja. Ha a termelő 100 másodpercig nem kap bizonyítékot, az eredeti aláírt megbízással lehet újrapróbálni. A pool megőrzi a korábban beküldött találatokat. Az S05 a blokkjutalmat a blokk termelői számlájára könyveli. A Q19 részteljesítmény-nyugtája és a poolon belüli díjazás külön elszámolás.

A valódi Bitcoin Core 28.1 regtesthez a termelő és a pool környezetében is add meg az `UCSN_Q15_REGTEST_DIR` változót és a `bitcoin-cli` elérhetőségét. A KAWPOW és RandomX próbához a bányásznak, a poolnak és minden blokkellenőrzőnek a Q15 natív függvénykönyvtárai kellenek az `UCSN_Q15_NATIVE` könyvtárban. A rögzített verziók fordítását a [Q15 útmutató](../../experiments/mining/Q15_MULTI.md#reproduction) tartalmazza. A KAWPOW próba CPU-n futó referencia-megvalósítást használ.

## Megismételhető próbák

A `simulations/computational/system_lab` könyvtárból futtasd:

```sh
python -B -m unittest -v test_v2_node.Standalone.test_three_host_kit_roundtrip_and_compare_after_seed_restart
python -B -m unittest -v test_v2_node.Standalone.test_pool_aux_restart_and_finality
python -B -m unittest -v test_v2_node.Standalone.test_pool_regtest_kawpow_randomx_and_replay
```

Az utolsó próbához a natív könyvtárak mellett a `bitcoind` és a `bitcoin-cli` is szükséges. A próba saját regtestet indít ideiglenes könyvtárral. A kettős találat mentése után, a továbbítás előtt megszakítja a poolt. Megismételt beadáskor összeveti a nyugtákat, és visszaolvassa a Bitcoin-blokk teljes bájtsorát. A Bitcoin Core leállítása után a KAWPOW és a RandomX blokk is véglegesül. Minden ágon a három szavazó és a később indított olvasó által ellenőrzött tényleges bizonyíték, célérték és lezárás egyezik. A három blokk összesen 150 UCSN alapjutalmat ér.

## Opcionális M01–M03 tesztgenezis a tárcához

A `testnet config` parancshoz adott `--wallet-economy` külön hálózatazonosítót hoz létre. Új adatkönyvtár és mindhárom szavazón ezt a funkciót támogató csomag szükséges. A régi és az új hálózat nem keverhető. A [gazdasági tárca API magyar leírása](S05_NODE.md#wallet-economy) és [angol leírása](S05_NODE.en.md#wallet-economy) a díjválasztást és a hiteles kivonat ellenőrzését ismerteti.


## Közös Wallet–Coin bányászati próba

Az egységes Wallet `integration/cake/keys` könyvtárában futtasd a `flutter pub get` parancsot Flutter 3.41.9-cel. A Coin függőségeinek és a Bitcoin Core 28.1 programjainak telepítése után a Coin gyökeréből:

```sh
python -B experiments/mining/s05_wallet_mining.py --wallet /absolute/path/UCSN-Wallet --report wallet-mining.json
```

A próba saját regtestet, poolt és automatikus AuxPoW-bányászt indít. Egy termelő kap aláírt fizetést. A Wallet bolti felületén jóváhagyott fizetés a címzett kapcsolatának megszakítása után véglegesül. A JSON a bányász nyertes nyugtáját és a négy node tárcamegfigyelését tartalmazza. A háromágú Coin-próbánál az `UCSN_MINING_REPORT` változóban külön JSON-kimenetet adhatsz meg.
