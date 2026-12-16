# Önálló R2-P9 v2 csomópont

[English](S05_NODE.en.md) · [Sprint](SPRINTS.md#s05) · [Futtatható próba](../../simulations/computational/system_lab/test_v2_node.py)

A csomópont önálló Python-folyamatban fut. Az első indításkor Ed25519-kulcsot hoz létre, és saját SQLite-naplót nyit. Induláskor csak a genezisparamétereket, három szavazó **nyilvános** kulcsát és a megadott társak hálózati címét ismeri. A következő lezárást TCP-n kéri le. A kérést a csomópont saját kulcsa hitelesíti, a válasz aláírása az adott kéréshez és annak egyszeri azonosítójához kötött.

Minden lezárásnál ellenőrzi a v2 forrásigazolását, az előző lezárás azonosítóját, a blokkbizonyítékot és a fizetési igazolásokat. Ugyanazzal a v2 könyveléssel újraszámolja a díjakat, jutalmakat és egyenlegeket. A három beállított szavazó közül két külön kulcs érvényes szavazata után a napló és az egyenlegek egy SQLite-tranzakcióban válnak véglegessé. Egy később indított, saját kulcsú csomópont ezt az igazolt előzményt egyetlen elérhető társtól is letöltheti. A nyilvános kulcsok listáján kívüli csomópont ellenőrizhet és továbbadhat lezárást.

## Indítás és reprodukció

Python 3.11 vagy újabb és a [függőségek](../../simulations/computational/system_lab/requirements.txt) szükségesek. A repó gyökeréből ez a parancs végigviszi a gép saját TCP-hálózatán a többszereplős próbát, a három szavazó és az új csomópont létrehozását is beleértve.

```sh
python -B -m unittest discover -s simulations/computational/system_lab -p test_v2_node.py -v
```

Kézi indításnál mindhárom szavazó saját gépén futtassa a `python ucsn.py node key --dir A` parancsot a saját adatkönyvtárával. A kiírt nyilvános kulcsokat kell megosztani. A közös `network.json` fájlban a `version` értéke `ucsn-s05-r2_v2-1`, a `voters` a három nyilvános kulcs listája. A `genesis` objektum tartalmazza a termelő `opening` és `policy` paramétereit, valamint használat esetén a `time_unit` és `work_profile` mezőket. A későbbi blokkokat a csomópont a társaitól kapja.

```sh
python ucsn.py node serve --config network.json --dir A --listen 127.0.0.1:7401 --peer 127.0.0.1:7402
python ucsn.py node serve --config network.json --dir B --listen 127.0.0.1:7402 --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir C --listen 127.0.0.1:7403 --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir Uj --listen 127.0.0.1:7404 --peer 127.0.0.1:7402
```

A folyamatokat külön terminálban kell indítani. A v2 termelő a `python ucsn.py run --v2 --clean --scenario scenario.json --out producer --export-checkpoints wire` paranccsal adhat át számozott, igazolt lezárásokat. A `NETWORK` helyére az indításkor kiírt hálózatazonosító kerül. Az első lezárás beadása és az új csomópont állapotának lekérdezése így működik.

```sh
python ucsn.py node offer --dir A --connect 127.0.0.1:7401 --network NETWORK wire/1.json
python ucsn.py node status --connect 127.0.0.1:7404 --network NETWORK
```

## Eredmény

A kontroll három lezárást állított elő a 48 blokkos nehézségállítással és helyi BTC-AuxPoW bizonyítékokkal. Az első szavazót a saját tartós szavazata után, a második szavazat előtt leállítottuk. Az egyenlegek ekkor még a genezisértéket mutatták. Újraindítás után a társakkal véglegesítette az első lezárást. Egy új, üres könyvtárból induló csomópont a másodikig felzárkózott, kiesett a harmadik idejére, majd ugyanazzal a kulccsal és a megmaradt társ segítségével behozta a lemaradást. Végül mindhárom szavazót leállítottuk. Egy másik üres csomópont a korábban felzárkózott társától letöltötte mindhárom lezárást.

| A három szavazó, az új csomópont és a kontroll eredménye | Érték |
|---|---|
| Utolsó lezárás | `794e236b7ae390a9011b4f175dac81d6574c450ea46dc90c89333c1a6e1d195c` |
| Végleges blokk | `5043a41bbc0ff31d537f93d3a824aa6ff9a91c16a33282ada7a18d312c99a580` |
| Egyenlegek címsorrendben, atomban | 5142991281, 5143091032, 5142991031, 100000, 100000 |

A hibás újraszámolt állapotot két érvényes csomóponti aláírás mellett is elutasította a fogadó. Az ismételt beadás változatlanul hagyta a végleges állapotot.

**Hatókör.** Ebben a próbában a fizetési és bányászati bemenetet a meglévő v2 laborfuttató állította elő, a belső fizetési igazolások a labor kulcsformátumát használják. Az önálló csomópontok hálózati hitelesítése és szavazása saját kulcsokkal működik. Az S05 következő része az új, külső kulccsal aláírt utalás fogadása és végigvitele az önálló csomópontokon. A próba egy gépen, kézzel megadott társcímekkel futott.
