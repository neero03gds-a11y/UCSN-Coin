# Önálló R2-P9 v2 csomópont

[Indítócsomag, három szavazó összehasonlítása és a Q19 poolpróba](S05_TESTNET.md)

A jelenlegi S05 fizetési próba a [hálózati igazolásokat használó `network-v2` profillal](#native-settlement) fut.

[English](S05_NODE.en.md) · [Sprint](SPRINTS.md#s05) · [Futtatható próba](../../simulations/computational/system_lab/test_v2_node.py)

A csomópont önálló Python-folyamatban fut. Az első indításkor Ed25519-kulcsot hoz létre, és saját SQLite-naplót nyit. Induláskor csak a genezisparamétereket, három szavazó **nyilvános** kulcsát és a megadott társak hálózati címét ismeri. A következő lezárást TCP-n kéri le. A kérést a csomópont saját kulcsa hitelesíti, a válasz aláírása az adott kéréshez és annak egyszeri azonosítójához kötött.

Minden lezárásnál ellenőrzi a v2 forrásigazolását, az előző lezárás azonosítóját, a blokkbizonyítékot és a fizetési igazolásokat. Ugyanazzal a v2 könyveléssel újraszámolja a díjakat, jutalmakat és egyenlegeket. A három beállított szavazó közül két külön kulcs érvényes szavazata után a napló és az egyenlegek egy SQLite-tranzakcióban válnak véglegessé. Egy később indított, saját kulcsú csomópont ezt az igazolt előzményt egyetlen elérhető társtól is letöltheti. A nyilvános kulcsok listáján kívüli csomópont ellenőrizhet és továbbadhat lezárást.

## Automatikus társkeresés

Az első indításkor add meg a `--discover` kapcsolót a részt vevő szavazóknak és az olvasónak. Az első szavazó várhat bejövő kapcsolatra. A többieknek elég egy elérhető társ címe, például `--peer 127.0.0.1:7401`. A szavazó a figyelési címét hirdeti. Ha minden interfészen figyel, a `--advertise IP:PORT` kapcsolóval add meg a többi gépről elérhető, konkrét címet. A porttovábbítást a hálózaton kell beállítani.

A három konfigurált szavazó a saját címét, portját és a címváltozás sorszámát a hálózatazonosítóhoz kötve írja alá. A résztvevők ezeket az aláírt rekordokat cserélik és helyi SQLite-adatbázisba mentik. A régebbi címhirdetés nem írja felül az újabbat. A tanult címen érkező válaszhoz a megfelelő szavazó kulcsa szükséges. A társkeresés az érintett adatkönyvtárban újraindítás után is aktív.

Az olvasó első és következő indítása ugyanazzal a könyvtárral:

```sh
python ucsn.py node serve --config network.json --dir Olvaso --discover --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir Olvaso
```

A `test_discovered_voters_survive_seed_loss_and_reader_restart` próbában a két megmaradt szavazó az első társ és az olvasó leállítása után véglegesíti Anna utalását. Az olvasó mentett címről szinkronizál. A próba összeveti a blokkot, a teljes egyenleglistát, a nyugtát, valamint újrabeadás után mindkét fél előzményeit.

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

**Hatókör.** Ebben a próbában a fizetési és bányászati bemenetet a meglévő v2 laborfuttató állította elő, a belső fizetési igazolások a labor kulcsformátumát használják. Az önálló csomópontok hálózati hitelesítése és szavazása saját kulcsokkal működik. A következő próbában már közvetlenül egy önálló csomópont kapta meg a külső aláírást. A próba egy gépen, kézzel megadott társcímekkel futott.

<a id="direct-payment"></a>
## Közvetlenül beadott, tulajdonosi kulccsal aláírt utalás

A küldő a saját gépén Ed25519-kulccsal aláírja a hálózatazonosítót, az előző lezárást, a következő magasságot, a választott termelő sorszámát, a két számlát, az összeget, a jutalékkulcsot, az üzemeltetési díjat és az egyszeri azonosítót. A termelő megépíti a v2 blokkjelöltet a saját, véglegesített előzményeiből. A fizetési bizonyíték az eredeti tulajdonosi aláírást tartalmazza. Ezt a többi csomópont a könyvelés és a későbbi felzárkózás során is ellenőrzi.

Az első tartós szavazat után a nyugta állapota `pending`. Ekkor a végleges egyenlegek még változatlanok. Két külön csomóponti szavazattal a nyugta `finalized` lesz. Ugyanannak az aláírt utalásnak az újraküldése a véglegesítés után bármelyik felzárkózott csomóponton azonos pénzügyi nyugtát ad.

**Beállítás.** Külön tesztháló konfigurációjában a `genesis.work_profile` értéke `q15-active48-v2-lab-v1`. A felső szintű `payments.owners` lista a számlák sorrendjében tartalmazza a 32 bájtos Ed25519 nyilvános kulcsokat kisbetűs hexadecimális alakban. A `payments.ops` az egy utalásra vonatkozó tesztdíj atomban. Ez a beállítás a nyilvános kulcsokkal együtt része a hálózatazonosítónak. Új adatkönyvtárakkal indítsuk a hálózatot. A korábbi konfigurációval továbbra is fut az exportált lezárások próbája.

Az alábbi példában a 3-as számla 1 000 000 atomot küld a 4-esnek, az alapértelmezett 0,5%-os jutalékkal. A `NETWORK` helyére a csomópont által kiírt hálózatazonosító kerül. A külső aláíráshoz a küldő gépén lévő 32 bájtos bináris Ed25519-mag kell. A beadás csak a kész aláírt üzenetet továbbítja.

```sh
python ucsn.py node payment-info --connect 127.0.0.1:7401 --network NETWORK > quote.json
python ucsn.py node sign-payment --quote quote.json --key sender.seed --source 3 --destination 4 --amount 1000000 > signed.json
python ucsn.py node submit --connect 127.0.0.1:7401 --network NETWORK signed.json
```

**Mérés.** Három szavazó és egy üres adatkönyvtárból induló csomópont futott, külön folyamatokban, egy gépen. Az első utalásnál a kliens a válasz előtt lezárta a TCP-kapcsolatot. A termelőt az első tartós szavazat után leállítottuk. Újraindítás után két szavazó véglegesítette az utalást. A második, ellenkező irányú utalást egy másik szavazó kapta. Mindkét esetben 5 atom volt az üzemeltetési díj.

| Végleges állapot | 3-as számla, atom | 4-es számla, atom |
|---|---:|---:|
| Indulás | 5 000 000 | 0 |
| 1 000 000 atom átutalása a 4-esnek, 5 000 atom jutalék | 3 994 995 | 1 000 000 |
| 400 000 atom visszautalása, 2 000 atom jutalék | 4 394 995 | 597 995 |

Az új és az újraindított csomópont blokkazonosítója és összes egyenlege is egyezett. A módosított címzett, a másik számla aláírása és az elégtelen fedezet elutasítást kapott. Egy hibás tulajdonosi igazolást vagy könyvelési eredményt tartalmazó lezárást két érvényes csomóponti aláírással is elutasított a visszajátszás.

Két elkülönített szavazóhoz ugyanarra a lezárásra 3 000 000, illetve 4 000 000 atomos megbízás érkezett az 5 000 000 atomos számláról. Egyenként mindkettőnek volt fedezete. A harmadik szavazó a 4 000 000 atomos jelöltet kapta meg először. Újracsatlakozáskor mindhárom csomópont ennél az egy terhelésnél maradt. A másik megbízás újrabeadásakor a válasz `not-included` és a tényleges lezárás azonosítója volt.

**A próba határa.** Ez a fejlesztői változat egy normál utalást kezel lezárásonként, rögzített üzemeltetési díjjal, laborórával és helyi BTC-AuxPoW-munkával. A foglalási, terhelési és jóváírási belső igazolásokat a termelő a meglévő L2-laborlogikával építi. A küldő saját aláírása és a véglegesítő csomópontok szavazatai már független kulcsokról érkeznek.

<a id="runoff"></a>
## Második kör három különböző első szavazat után

A közvetlen utalásokat véglegesítő három szavazó közül továbbra is kettő egyetértése szükséges. Ha két első szavazat ugyanazt a jelöltet támogatja, az első körben véglegesíthető a blokk akkor is, ha a második aláírás késve érkezik.

Második körhöz mindhárom regisztrált szavazó aláírt első szavazata kell ugyanazon a hálózaton, azonos magassággal és előző lezárással, három különböző jelöltre. A három termelő ebben a prototípusban magasságonként egy saját jelöltet indíthat. A termelők sorszáma a hálózat konfigurációjában rögzített nyilvános kulcsok rendezett sorrendjéből adódik. Az első magasságon a 0-s, a másodikon az 1-es, a harmadikon a 2-es termelő jelöltje kerül a második körbe, utána a sorrend ismétlődik. Ha a harmadik igazolás még senkitől sem kérhető le, két eltérő első szavazat mellett a könyvelés vár.

A csomópont a beérkezett első szavazatokat és a jelölteket saját SQLite-adatbázisába írja. A kiválasztott blokkot helyben ellenőrzi. A második körös aláírás a kör számát, a hálózatot, a magasságot, az előző lezárást, a termelőt, a jelöltet és a három első szavazat bizonyítékát köti össze. A szavazat lemezre kerül a közzététel előtt. Két külön szavazó ugyanazon körben adott aláírása indítja el a végleges könyvelést. Felzárkózáskor a csomópont maga is ellenőrzi az első kör felosztását és a forgó sorrend szerinti választást.

| Külön folyamatokkal végzett próba egy gépen, TCP-n | Eredmény |
|---|---|
| Három egymást követő magasságon először mindegyik szavazó a saját, különböző jelöltjét látta. Visszakapcsoláskor mindegyik csak a következő társát kérdezte. | A 0-s, 1-es és 2-es termelő sorrendben egyszer nyert. Mindhárom szavazó azonos blokkot és egyenlegeket mutatott minden magasságon. Az újrabeadott vesztes megbízások állapota `not-included`. Az 5 000 000 atomos számlán 4 396 985 maradt, a címzett 600 000 atomot kapott. |
| A kisebbségben lévő szavazó először csak egy eltérő első szavazatot kapott. A harmadik szavazó később a másik jelöltre adta a döntő voksot. | A késői 2–1 első körös véglegesítést adott. Csak a 4 000 000 atomos átutalás teljesült. A küldőnél 979 995 atom maradt. |
| A harmadik első szavazat mentése után, a második körös szavazat előtt a folyamat kilépett. | Társak nélkül újraindítva már lemezről kiválasztotta a nyertest. Egy második újraindításkor is ugyanazt a szavazatot adta vissza. Egyetlen második körös szavazatnál az egyenlegek még a nyitóértéken álltak. A társ visszatérésekor pontosan egy blokk és egy terhelés véglegesült. Üres adatkönyvtárból ugyanez az eredmény épült fel. |

A próbák a rögzített három csomópont leállását, újraindítását és az üzenetek késését modellezik. A korábbi végleges naplók visszaolvashatók. Frissítéskor a csomópont a saját, még függő régi első szavazatához ugyanarra a jelöltre írja alá a kör adatait. A második kör használatához mindhárom első szavazat ilyen igazolása szükséges. [Futtatható próbák](../../simulations/computational/system_lab/test_v2_node.py)

<a id="network-settlement"></a>
## A foglalás, terhelés és jóváírás hálózati igazolása

A korábbi hálózati próba megismétléséhez kerüljön a konfigurációba a `"settlement": "network-v1"` mező a `payments` objektumon belül. A három szavazó és az olvasó ugyanazt a konfigurációt használja. A profil része a hálózatazonosítónak, ezért új adatkönyvtárakkal indítható. A korábbi hálózat a saját konfigurációjával és naplójával használható tovább. A kliens a fenti `sign-payment` és `submit` parancsokat használja.

A szavazók először kiválasztanak egy blokkjelöltet. A termelő által összeállított blokkban ellenőrzik az aláírt megbízást, a három műveletet és a várható egyenlegeket. Ezután a foglaláshoz, a terheléshez és a jóváíráshoz külön-külön legalább két szavazó saját Ed25519-aláírása szükséges. Mindegyik aláírás a hálózathoz, a blokkhoz, az adott művelethez és az előző lépéshez kötődik. A csomópont a saját aláírását továbbítás előtt lemezre írja. A `get` válasz `settlement` mezőjében a három művelet igazolásai visszaolvashatók.

Az igazolt foglalás az összeg, a jutalék és az üzemeltetési díj együttesével csökkenti a küldő elkölthető fedezetét. A `node status` számlánként mutatja a könyvelt (`balances`), foglalt (`reserved`) és elkölthető (`available`) összeget. A végleges blokkot és az egyenlegeket a csomópont az igazolt jóváíráskor egyetlen adatbázis-tranzakcióban írja ki. Ekkor megszűnik a foglalás. A három tesztszavazó mindegyike vezeti mindkét számlát.

| Egy gépen, külön folyamatok között, TCP-n végzett próba | Eredmény |
|---|---|
| A fogadó csomópont közvetlenül a kétaláírásos foglalás mentése után, a terhelés első aláírása előtt leállt. | 5 000 000 atomból 1 005 005 foglalásban volt, 3 994 995 maradt elkölthető. A másik csomópont elutasította a 4 000 000 atomos második megbízást. |
| A fogadó kapcsolat nélkül újraindult, majd ismét megkapta az eredeti aláírt megbízást. Ezután a kezdeményező csomópont is újraindult és visszakapcsolódott. | A foglalás lemezről helyreállt. Egyetlen blokk véglegesült. A küldő egyenlege 3 994 995 atom lett, a címzetté 1 000 000. Mindhárom szavazó és az üres adatbázissal induló olvasó ugyanazt a blokkot, egyenlegeket és végleges nyugtát adta. |
| Külön futásban a másik két szavazó egymással kapcsolatban maradt, amíg a fogadó állt. | A terhelést és a jóváírást ketten igazolták. A visszatérő fogadó felzárkózott, az újrabeadás ugyanazt a végleges nyugtát adta. |

A teszt egy utalást kezel blokkonként, három előre megadott szavazóval. A blokkjelölt belső műveleti bizonyítékait továbbra is az L2-labor állítja össze. A hálózati profilban a könyveléshez a külön csomópontoktól begyűjtött igazolásokat élő feldolgozáskor és napló-visszajátszáskor is ellenőrzi a rendszer. [Futtatható tesztek](../../simulations/computational/system_lab/test_v2_node.py)

<a id="debit-restart"></a>
### Mindhárom szavazó leáll az igazolt terhelés után

A kontroll és a megszakított futás ugyanazt a genezist, tesztkulcsokat és aláírt, 1 000 000 atomos megbízást használta. A két futás külön üres naplókból indult. A megszakítás előtt a teszt TCP-n szabályozta az aláírt üzenetek kézbesítését. Az A és B szavazónál már két érvényes terhelési aláírás volt, C-nél még csak a sajátja. Mindhárom ugyanazt a kétaláírásos foglalást látta, jóváírást még senki sem írt alá. Ezt a teszt mindhárom folyamattól visszaolvasta, majd mindhármat leállította.

| Újraindítás sorrendje | Ellenőrzött eredmény |
|---|---|
| C, az egy üzenettel lemaradt szavazó, egyedül | A lemezről visszaolvasott bizonyíték megegyezett a leállítás előttivel. A küldő 5 000 000 atomjából 1 005 005 foglalásban maradt, a címzett könyvelt egyenlege nulla volt. |
| A csatlakozott C-hez | A két szavazó önállóan befejezte a fizetést, új ügyfélkérés nélkül. Egy blokk véglegesült, a küldőnél 3 994 995 atom maradt, a címzett 1 000 000 atomot kapott, a foglalás megszűnt. |
| B, majd egy üres adatbázisú olvasó csatlakozott | Mind a négy csomóponton a teljes végleges blokk és minden számla könyvelt, foglalt és elkölthető egyenlege egyezett a kontrollal. Csak ezután ismételte meg a kliens a beadást. Mind a négyen a kontrollban kapott végleges nyugtát adták, változatlan egyenlegekkel. |

A kontrollnál egy egyirányú kapcsolat hibája is előjött. Ha egy társ máshonnan megkapta a végleges igazolást, már a következő magasságot kérhette attól a csomóponttól, amelyik még az előzőre várt. Az S05 most ilyenkor időszakonként lekéri a társ aláírt állapotát, és elküldi az első hiányzó lezárást. Egy külön próbában a kizárólag bejövő kapcsolatot fogadó szavazó két blokkot pótolt így. Minden próba egy gépen, külön folyamatokkal és saját adatbázisokkal futott. [Futtatható tesztek](../../simulations/computational/system_lab/test_v2_node.py)

<a id="native-settlement"></a>
## Blokképítés a küldő és a hálózat aláírásaiból

Új S05-teszthálóhoz a `payments` objektumban állítsuk be a `"settlement": "network-v2"` profilt. A hálózatazonosító a profilt is tartalmazza. Minden résztvevő ugyanazzal a konfigurációval, új adatkönyvtárból indul. A korábbi `network-v1` konfiguráció a saját hálózatával és naplójával tovább használható.

A termelő a küldő Ed25519-aláírásával ellátott megbízásból építi a jelöltet. Az R2-P9 szülőválasztás a helyi végleges előzményből és a megbízásból megismételhető. A szavazók ebből újraszámolják a blokk tartalmát, a díjakat és a várható könyvelést, valamint ellenőrzik a munkabizonyítékot az adott ág célértékével. A jelöltben nincs laborbeli sorrendi, foglalási, terhelési vagy jóváírási tanúsítvány.

A kiválasztott jelölt mellé kerülnek a külön csomópontoktól begyűjtött igazolások a végleges rekord `settlement` mezőjében. A foglalás és a terhelés a küldőhöz és a díjakkal növelt összeghez kötött, a jóváírás a címzetthez és a neki szánt összeghez. Minden lépés ugyanarra a hálózatra, megbízásra, jelöltre és az előző lépésre hivatkozik. A végleges könyveléshez mindhárom lépésnél két külön szavazó aláírása szükséges. Az igazolások többféle érvényes szavazópártól érkezhetnek, ezért a blokkazonosító a kiválasztott jelöltet azonosítja.

| Üres, saját kulcsú olvasó próbája | Megfigyelés |
|---|---|
| A laborbizonyítékot előállító útvonal letiltva, a társ a kétaláírásos foglalást és egyetlen terhelési aláírást ad át TCP-n. | A megismételt küldés és az olvasó újraindítása után 1 005 005 atom foglalásban marad. A címzett könyvelt egyenlege nulla. |
| Beérkezik a második terhelési aláírás, majd az első jóváírási aláírás. | A terhelés már igazolt. Az olvasó a második jóváírási aláírásig megtartja a foglalást. |
| Megérkezik a teljes igazolás, majd megismétlődik a kézbesítés és az ügyfélbeadás. | Egy végleges blokk, egy terhelés, egy jóváírás. A küldőnél 3 994 995 atom, a címzettnél 1 000 000 atom, nyitott foglalás nulla. Mindhárom szavazón és az olvasón egyezik a blokk, az összes számla és a nyugta. |

### Első közös próba a WS03 tárcával

A WS03 önálló Linux-kulcskezelő felületén két eldobható próbafiókot hoztunk létre. Mindkettőn lefutott a helyi próbaaláírás ellenőrzése. A felületről kimásolt két nyilvános azonosítóból kinyert Ed25519-kulcsot a teszt az S05 tesztháló két induló számlájához rendelte. Az S05 tesztküldő ezután 100 000 és 250 000 atomot utalt nekik. Az ismételt beadás és az olvasó kétblokkos felzárkózása után is ennyi volt a két számla egyenlege. A futtatható próba csak a nyilvános címzettazonosítókat tárolja.

### Utalás a feloldott WS03 tárcából

A WS03 küldési próbájában a tárca a `wallet-quote` kéréssel a saját és a címzett nyilvános kulcsához kért ajánlatot a megadott S05 szavazótól. A felület megmutatta a címzettet, az 1 000 000 atomos összeget, az 5 000 atom jutalékot és az 5 atom üzemeltetési díjat. Jóváhagyásig a küldő 5 000 000 atomja elkölthető maradt. A WS03 a jóváhagyás után mindkét nyilvános kulcsot, a számlasorszámokat, az összeget, a díjfeltételeket és a blokkhoz kötő adatokat aláírta. A szavazók a kulcsokat a hálózat induló számlakiosztásához ellenőrzik. A korábbi sorszámos megbízások visszajátszhatók.

A tárca ellenőrizte a válaszadó szavazó aláírását. A `payment-receipt` lekérdezéshez az eredeti aláírt megbízást használta. Egy szavazóval függő nyugtát kapott. Amikor a többi szavazó csatlakozott, a három szavazó és az üres adatbázisból induló olvasó ugyanazt a végleges blokkot és egyenlegeket mutatta. A küldőnél 3 994 995 atom maradt, a címzett 1 000 000 atomot kapott. A tárca bezárása és feloldása után az eredeti megbízás ismételt beadása azonos végleges nyugtát adott. A próba helyi TCP-hálózaton, külön csomópontfolyamatokkal futott.

[Futtatható S05-próbák](../../simulations/computational/system_lab/test_v2_node.py) · [Tárcaoldali futtatás](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/ws03/cake-native-trial-packages/integration/cake/README.md#s05)

<a id="prior-transfer"></a>
### Korábbi végleges utalás két tárca között

Az S05 `network-v2` szavazói és olvasói a `prior-transfer` kéréssel megadják az első végleges közvetlen utalás blokkhivatkozását két regisztrált tárca között. Bármelyik fél lehetett a küldő. A csomópont a páronkénti első találatot a végleges könyveléssel együtt veszi fel a memóriába, és induláskor az ellenőrzött naplóból építi vissza. A foglalás, a terhelés igazolása és egyetlen jóváírási aláírás idején a találat még üres.

```sh
python ucsn.py node prior-transfer --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --first OWNER_A --second OWNER_B
```

A két `OWNER` a tárcák genezisben szereplő hexadecimális nyilvános kulcsa. A válasz külső `height` és `checkpoint` mezője a válaszadó végleges láncvégét adja. A `transfer` mező az első utalás magasságát, lezárását és blokkazonosítóját tartalmazza, vagy `null`, ha az adott láncvégig még nincs ilyen utalás. Egy lemaradt olvasó válasza a saját magasságáig érvényes. A kliens ellenőrzi a kéréshez kötött válaszaláírást és a megadott csomópontkulcsot. A találat a teljes hálózati igazolást tartalmazó rekordra mutat, amely magasság szerint a `get` kéréssel kérhető le.

Az ismételt beadás és az ellenkező irányú második utalás megőrizte az első hivatkozást. A három szavazó és az üres adatbázisból felzárkóztatott, majd társak nélkül újraindított olvasó azonos eredményt adott. A W03.13 bizalmi szavazásához ez a korábbi teljesült utalás feltételét ellenőrzi. A szavazat befogadása és a célprofil ellenőrzése külön fejlesztési lépés. [Futtatható próbák](../../simulations/computational/system_lab/test_v2_node.py)

A visszafelé indított második utalást két szavazó véglegesítette, miközben kizárólag a második szavazó kezdeményezett TCP-kapcsolatot. Ha a társnál még nincs jelölt a kért magasságban, a csatlakozó szavazó továbbítja a saját naplójában őrzött első körös szavazatot. A fogadó ugyanazon az ellenőrzésen és elszámoláson vezeti át a jelöltet, mint lekéréskor.

<a id="data-vote-activity"></a>
### Adathitelesítési szavazat és 30 napos tulajdonosi aktivitás

A WS06-ot használó S05-hálózaton a `community-info` az ajánlatban szereplő következő blokkmagassághoz jelzi a szavazó aktivitását. A csomópont a végleges előzményből veszi az utolsó tulajdonosi gazdasági művelet időpontját. A jogosultság lekérdezése, a blokk építése és a társak általi ellenőrzés ugyanazt a protokollórát használja. A kiválasztott névjegy verziójára és a célszerepre külön szabályok vonatkoznak.

Az adatszavazat leadásának és módosításának feltétele, hogy az utolsó igazolt tulajdonosi művelet óta kevesebb mint 30 nap telt el. A határon a korábbi szavazat benne marad az összesítésben, és visszavonható. A másik féltől kapott utalás, a szavazás és egy függő kimenő utalás nem frissíti a szavazó aktivitását. Az első új, véglegesen teljesült saját utalás visszaállítja a jogosultságot. A bizalmi szavazás továbbra is a két tárca közötti végleges utalást vizsgálja.

A TCP-próbában az adatszavazat 30 nap mínusz egy másodpercnél véglegesült. A következő blokk pontosan a határra esett. A lekérdezés már inaktivitást jelzett, és a szavazat módosítását a csomópont elutasította. Ugyanekkor a bizalmi szavazat véglegesülhetett. Az új saját utalás véglegesítése után mindhárom szavazó engedélyezte a módosítást. Az új eredményt egy üres adatbázisból felzárkóztatott, majd társak nélkül újraindított olvasó is visszaadta. Az üres időszakot csak a tesztben ugrottuk át a protokollórán. A 30 napos küszöb végig változatlan volt. Külön próba az egy ezredmásodperccel korábbi állapotot is ellenőrzi. [Hálózati próba](../../simulations/computational/system_lab/test_v2_node.py) · [Szavazási szabályok próbái](../../simulations/computational/system_lab/test_v2_community.py)

<a id="mixed-runoff"></a>
### Vegyes 1–1–1 utalással, névjegyfrissítéssel és adatszavazattal

A negyedik blokkmagasságra három külön szavazó kapott egy-egy érvényes, azonos előzményre aláírt műveletet. Az egyik 1 000 000 atomos utalást, a másik egy segélyszervezet névjegyének frissítését, a harmadik a régi névjegyre adott „nem” szavazat „igen”-re módosítását. Három kiosztást próbáltunk ki, így a forgó sorrend által kijelölt termelő mindhárom művelettel sorra került.

Minden kiosztás külön kontrollt és megszakított futást kapott ugyanabból a lezárt előzményből, azonos kulcsokkal és aláírt megbízásokkal. A teszt TCP-n szabályozta az első kör kézbesítését. Mindhárom szavazónál visszaolvasta mindhárom különböző jelölt aláírt első szavazatát, és ellenőrizte, hogy az egyenlegek még változatlanok. A megszakított futásban ezután mindhárom folyamat leállt. A normál csomópontok az újraindításkor a lemezről folytatták a második kört.

| Végleges művelet | Ellenőrzött hatás |
| --- | --- |
| Utalás | Egyetlen 1 005 005 atomos terhelés és 1 000 000 atomos jóváírás. A foglalás megszűnt. Az első névjegyverzió és a „nem” adatszavazat megmaradt. |
| Névjegyfrissítés | A második verzió nulla adatszavazattal indult. A régi „nem” az első verzió előzményeiben maradt. A következő magasságra, de továbbra is az első verzióra aláírt szavazatot a csomópont elutasította. |
| Adatszavazat | Az első verzión egyetlen „igen” váltotta fel a korábbi „nem”-et. A küldő és a címzett egyenlege változatlan maradt. |

Minden futásban a három szavazó és az üres adatbázisból felzárkózó olvasó ugyanazt a végleges blokkot, teljes számlaállapotot, névjegyet és értékelést adta. Az ismételt beadás minden csomóponton az eredeti eredményt adta vissza: a győztes művelet állapota `finalized`, a másik kettőé `not-included`. A kontroll és az újraindítás összehasonlítása a lezárás tartalmára és az állapotra vonatkozik. A határozatot eltérő érvényes szavazópárok is aláírhatják. [Futtatható teszt](../../simulations/computational/system_lab/test_v2_node.py)

## WS06 · Közzétételi adatdíj és önkéntes kilépés

A `ws06-v2` hálózat konfigurációjában a `payments.profile_rates` első párja az 1. blokkmagasságon lép hatályba. A további párok magassága szigorúan nő. A második érték az egész atom/1024 bájt egységár. A díjtábla a hálózatazonosító része. A fejlesztői példában `[[1,17],[5,23]]` használható. Ezek mérési tarifák.

A csomópont a teljes, kanonikusan kódolt, aláírt közzététel vagy frissítés bájtjai alapján, felfelé kerekítve ellenőrzi a jóváhagyott `fee_atoms` értéket. A rendszercím az üzenetet fogadja. A terhelés a közzétevőtől a blokk üzemeltetési díjelszámolásába kerül. Hibás díj, elégtelen fedezet vagy elavult ajánlat nem eredményez új terhelést. A szavazás, a visszavonás és az olvasás díjmentes.

A saját címre aláírt `participation=false` után az újbóli csatlakozásig az új szavazat, a szavazatmódosítás és az új közösségi részesedés szünetel. A korábbi voksok megmaradnak a szokásos névjegyverzió- és tevékenységszabályok szerint. Visszavonásuk külön művelet. A normál utalás, a bejövő jóváírás és a már megszerzett járandóság elszámolása tovább működik. Az újbóli csatlakozás saját aláírt `participation=true` üzenettel történik.

### Utalási jutalék önkéntes kilépéskor

A `wallet-quote` a küldő legutolsó végleges részvételi állapotából számol. A végleges kilépés után `bps=0`, `commission=0` és `debit=amount+ops`. A címzett a teljes összeget kapja. Az aktív küldő szokásos jutaléka kilépett címzett esetén is érvényes. Végleges visszalépéstől ismét az aktív díjszabás jár. A csomópont a blokk ellenőrzésekor és újrajátszásakor is az aláírt megbízás előtti végleges állapotból ellenőrzi a kulcsot.

Az igazolt foglalás leköti az eredeti összeget és mindkét díjtételt. Az S05 ezen a magasságon előbb befejezi az utalást. Ha a kilépési kérelem eközben `occupied` választ kap, a következő magasságra frissített kérelem szükséges. Egy korábbi, csak kiajánlott utalás a kilépés véglegesítése után friss ajánlatot és aláírást igényel. A már teljesült megbízás ismételt beadása az eredeti nyugtát adja.

Új `ws06-v2` hálózaton a `payments.exit_commission` alapértéke `sender-participation-v1`, és része a hálózatazonosítónak. Korábbi `ws06-v2` napló folytatásához a három szavazó és az olvasó konfigurációjában állítsd ezt a mezőt `legacy` értékre. Ez az eredeti hálózatazonosítót és a korábban aláírt díjakat használja. Az új szabály teszthálózatához külön adatkönyvtár és a hozzá tartozó tárcakapcsolati profil kell.

### Egy tárca egyenlege (Q25)

A `wallet-balance` a regisztrált tulajdonos hexadecimális nyilvános kulcsához adja vissza a csomópont helyben ellenőrzött állapotát, atomokban. A válasz verziója 1. A `height` és a `checkpoint` a végleges előzmény végét jelöli. A `confirmed` a végleges egyenleg, a `reserved` a következő magasságon már két szavazó által igazolt kimenő foglalás a díjakkal együtt, az `available` a kettő különbsége. A `pending_incoming` ugyanilyen foglalásból a címzettnek várható nettó összeg. A második jóváírási aláírás és a végleges könyvelés után ez az összeg átkerül a végleges egyenlegbe. A függő összegek azonos végleges blokkmagasságon is változhatnak, ahogy a helyi csomópont további igazolásokat kap.

```sh
python ucsn.py node wallet-balance --connect 127.0.0.1:7401 --network NETWORK --owner OWNER --node-key NODE_KEY
```

<a id="incoming-transfers"></a>
### Végleges beérkező utalások visszakeresése

Az S05 `network-v2` szavazójától vagy olvasójától a címzett regisztrált, hexadecimális nyilvános kulcsával kérhetők le a közvetlenül neki teljesült utalások. A lekérdezéshez elegendő a címzett azonosítója. A válasz magasság szerint növekvő sorrendben tartalmazza a küldő nyilvános kulcsát és az utalás eredeti végleges nyugtájának mezőit. Az `amount` a címzettnek jóváírt összeg atomokban, a `debit` a küldő díjakkal növelt terhelése. Egy foglalás vagy részleges igazolás csak a végleges jóváírást követően jelenhet meg itt. A bányászjutalmak és a közösségi műveletek külön könyvelési események.

```sh
python ucsn.py node incoming-transfers --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --recipient OWNER --limit 25
```

A `receipts` az adott oldal, a `height` és a `checkpoint` a válaszadó végleges láncvége. A lapméret 1–100, alapértéke 25. Az oldal feldolgozása után mentsük el a teljes `cursor` objektumot JSON-ként, és a következő kérésben adjuk meg a `--cursor cursor.json` kapcsolóval. A `more: true` további elérhető nyugtát jelez. Az utolsó vagy üres oldal folytatási pontja már a megvizsgált láncvégre mutat, így később ugyanonnan lehet folytatni. Másik csomópont is használható. Ellenőrzi a hálózatot, a címzettet, a magasságot és az adott lezárást. Egy lemaradt olvasó `reader behind history cursor` hibát ad a felzárkózásáig.

A próbában a leállított olvasó két beérkező utalásról maradt le. A három szavazó és a felzárkózott olvasó egyező nyugtákat adott egyesével lapozva is. Az újrabeadás egyszer szerepelt az előzményekben. Egy külön verzióváltási próbában a korábbi `997e113` csomópontok véglegesítettek egy 50 000 atomos utalást. Az új kód ugyanazzal a kulccsal és adatbázissal, társak nélkül visszaadta a korábbi nyugtát. Az előző verzióra visszaállított csomóponton is egyezett a blokk, az egyenleg és a nyugta. [Futtatható hálózati próba](../../simulations/computational/system_lab/test_v2_node.py)

<a id="outgoing-transfers"></a>
### Végleges kimenő utalások

A `network-v2` szavazó és az olvasó a küldő regisztrált, hexadecimális nyilvános kulcsával adja vissza a közvetlenül általa indított, végleges utalásokat. Egy nyugta tartalmazza a címzett nyilvános kulcsát, a címzettnek jóváírt összeget (`amount`), a jutalékot (`commission`), az üzemeltetési díjat (`operations`) és a teljes terhelést (`debit`). A küldő és a címzett listáján a megbízás-, blokk- és lezárásazonosító egyezik.

```sh
python ucsn.py node outgoing-transfers --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --sender OWNER --limit 25
```

A lapozás és a folytatás a [beérkező utalásoknál](#incoming-transfers) leírt módon működik. A kimenő lista `cursor` objektuma a hálózathoz, a küldőhöz, az irányhoz és az ellenőrzött lezáráshoz kötődik. A foglalás és a részben igazolt terhelés csak a végleges jóváírás után jelenik meg utalásként. Újraindításkor a csomópont a helyben ellenőrzött naplóból építi vissza mindkét listát.

| Irány | Jóváírás (atom) | Jutalék | Üzemeltetési díj | Teljes terhelés |
| --- | ---: | ---: | ---: | ---: |
| Anna → Béla | 1 000 000 | 5 000 | 5 | 1 005 005 |
| Béla → Anna | 250 000 | 1 250 | 5 | 251 255 |

Az olvasó mindkét utalás előtt leállt. Ugyanazzal a kulccsal és adatbázissal indult újra, majd a hálózatról felzárkózott. Mindhárom szavazón és az olvasón kétszer újra beadtuk mindkét eredeti megbízást. Mindkét átutalás egyszer szerepelt a küldő kimenő listáján és egyszer a címzett beérkező listáján. Anna 5 000 000, Béla nulla atommal indult. A végleges egyenlegük 4 244 995 és 748 745 atom volt, nyitott foglalás nélkül. [Futtatható hálózati próbák](../../simulations/computational/system_lab/test_v2_node.py)

<a id="wallet-economy"></a>
### Kedvezményes utalás és hiteles gazdasági adatok (Q25, M01–M03)

A kísérleti S05 v2 profil **új, külön teszthálózaton** aktiválható: a `testnet config` parancshoz add meg a `--wallet-economy` kapcsolót. A genezishez kötött `payments.wallet_economy = "m02-m03-proof-v1"` paraméter engedélyezi a 25 bázispontos jutalékot és a gazdasági állapotgyökeret. A hálózatazonosító eltér a korábbi S05-étől: nem meglévő adatkönyvtárba történő gördülő frissítés, hanem friss tesztgenezis. Kapcsoló nélkül a korábbi viselkedés és hálózatazonosító változatlan. Az éles paraméterek nincsenek véglegesítve.

- `wallet-quote` kérésben opcionális egész `bps`: 25 (kedvezményes), 50–10000 (normál vagy emelt), illetve kilépett küldőnek 0. Hiányában a korábbi 50/0 alapérték marad. Az új profil válaszában a `commission_rates` mező jelzi a választható kulcsokat. A kedvezményhez az M03 időarányos kizárás jár, a korábbi fennmaradó kizárással összeadva. Az aláírt tranzakcióboríték és a nyugta nem változik. A fizetés küldője fizeti a jutalékot és a külön U-t; a címzett T összeget kap.
- `wallet-economy` olvasási kérés: `owner` = a tárca 32 bájtos, hexadecimális nyilvános kulcsa. A válasz `network`, `height`, `checkpoint`, `binding`, `view`, `proof` és `certificate` mezőket ad. A `view` csak lezárt állapotból származik, a már lefoglalt, de nem véglegesített utalás nem módosíthatja.
- A `view` atomokban tartalmazza a bejövő és kimenő referenciaforgalmat, a ténylegesen alkalmazott referenciát és annak forrását, a megszerzett, függő és már kifizetett közösségi járandóságot, illetve ugyanezek jutalékból származó részét. A `participating` nem ugyanaz, mint az `eligible`: az utóbbi a normál aktivitás és kizárás szerinti aktuális jogosultság; a legelső aktivitási lépcső külön kivétel. Minden másodpercben értelmezett időpont vagy időtartam pontos `[számláló, nevező]` tört, a tesztgenezis órájához viszonyítva; nem naptári időbélyeg és nem lebegőpontos szám. A jelenlegi laborkonfiguráció nem végleges gazdasági paraméterezés.

Lekérdezés:

```sh
python ucsn.py node wallet-economy --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --owner OWNER
```

**Tárcaoldali bizonyítás.** Ellenőrizd a válaszoló node aláírását és kötését az elvárt hálózathoz; ellenőrizd a `binding` lenyomatát és a tulajdonost. A `certificate` base64-kódolt, kanonikusan kódolt végleges blokkcsomag. Dekódolása után a blokk törzsének lenyomata egyezzen a `checkpoint` értékkel, a magasság egyezzen, és legyen két külön konfigurált szavazó érvényes szavazata; fizetési blokkban a foglalás, terhelés és jóváírás tanúsítványai is ellenőrzendők. A levél `digest(["UCSN-S05-wallet-economy-v1", "leaf", view])`; a `proof.path` oldalcímkézett testvérlenyomatai alapján a szülő `digest(["UCSN-S05-wallet-economy-v1", "branch", left, right])`. Az eredmény egyezzen a `proof.root` és a tanúsított blokk `economic_root` mezőjével. A nulladik magasságon a `certificate` null: ez még nem végleges blokkbizonyíték. Régi, de valódi tanúsítvány önmagában nem igazolja a frissességet; újracsatlakozáskor egyeztesd a lezárást. A proof jelenleg öt tesztfiókon mérhető, skálázása külön feladat.

[Automatikus próba](../../simulations/computational/system_lab/test_v2_node.py) · [Kiadási futás](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706362). A megosztott jutalékú fizetési kérelem (ECO-R004/Q68–Q69) nem része ennek a változtatásnak; az M01 alapmodell megmarad.

## Két jóváhagyású fizetés és foglalási értesítés

A `testnet config --shared-levy` új tesztgenezist hoz létre, amely a hiteles gazdasági nézetet is bekapcsolja. A két tulajdonos ugyanazon hálózathoz, előző lezáráshoz és következő magassághoz kötött megbízást hagyja jóvá. A normál fizetések a meglévő aláírási formátumot használják.

1. `node wallet-quote --shared --connect HOST:PORT --network ID --node-key NODE --sender A --recipient B --amount ATOM` kimenetét mentsd el. A válaszban a két jutalékrész, a nettó jóváírás és a teljes terhelés látható.
2. A címzett helyben futtatja: `node request-shared --input quote.json --key B.seed --counterparty A --network ID --amount ATOM --ops U`. A fizetőnek a kimeneti kérelem küldendő. Ez még nem terheli a tárcát.
3. A fizető ellenőrzi a kérelem adatait, majd helyben futtatja: `node approve-shared --input request.json --key A.seed --counterparty B --network ID --amount ATOM --ops U`. A két aláírást tartalmazó kimenettel használható a megszokott `node submit` parancs. Más lezárási magasság esetén új ajánlat kell.
4. A címzett az elszámolással párhuzamosan hívhatja a `node incoming-notice --owner B --after H --wait-ms 5000 --connect HOST:PORT --network ID --node-key NODE` parancsot. A `held` tétel igazolt foglalás. A kurzor csak `finalized` esetén lép az adott magasságra. Visszacsatlakozáskor ugyanaz a kurzor használható. A válasz az ellenőrizhető szavazatokat, a blokkot és az elszámolási bizonyítékot tartalmazza.

A helyi TCP-tesztben 1 000 200 atom bruttó összegből 5001 atom jutalék adódik, ebből 2500 a küldőé és 2501 a fogadóé. Öt atom U-val a terhelés 1 002 705, a jóváírás 997 699. A két referencia 1 000 200 és 997 699. Ez csomóponti és parancssori támogatás; a Cake alkalmazás képernyői külön integrációt igényelnek.

A fogadó CLI a saját hálózatazonosítójához köti a szavazókulcsokat, ellenőrzi a címzettet és az aláírt összegeket. Foglalás kijelzéséhez két foglalási szavazat, végleges jóváíráshoz mindhárom lépéshez külön két szavazat szükséges.

A kedvezményes ajánlat parancssori kapcsolója `wallet-quote --bps 25`. A `wallet-economy` kliens ellenőrzi a hálózathoz kötött szavazókat, a fizetési tanúsítványt és a tárca adatainak bizonyítási útját. Lezárt blokk esetén `verified-checkpoint`, a még blokk nélküli induló nézetnél `genesis-node-report` az eredmény. A 10 000 szintetikus rekordos helyi próbában mind a 10 000 bizonyítási út 14 lépésben visszaadta a közös gyökeret.

<a id="q18-native"></a>
## Azonos koordinátájú blokkok a natív S05-ben · 2026. december 21.

Új teszthálózathoz add meg a `testnet config --q18-siblings` kapcsolót a szokásos genezisparaméterekkel. Az egyik beállított szavazót indítsd `node serve --mine-siblings` opcióval. Az ajánlatot kiadó másik szavazónál a `node serve --q18-peer HOST:PORT` ennek a bányásznak a címére mutasson. A szokásos `--peer` kapcsolatok hordozzák a szavazatokat, a lezárást és a felzárkózást. A tárca a megszokott `submit` műveletet hívja. A Q18 opció a genezishez kötött, a korábbi konfigurációkkal a korábbi naplók visszajátszhatók.

A két külön folyamat a tárca azonos aláírt megbízásából, ugyanarról az előzményről és koordinátáról dolgozik. Mindkét bányász saját azonosítójához kötött munkabizonyítékot ad. A szavazók a szavazás előtt ellenőrzik a blokkcsoportot. A gráf mindkét blokkot megőrzi. Az azonos sorszámú blokkokat a lenyomat rendezi a Q18 főkönyvéhez. Az eredeti fizetéshez egyetlen foglalási, terhelési és jóváírási igazolássorozat tartozik. A konfigurált második bányász elérhetetlensége vagy visszautasítása esetén az első blokk önállóan zárható. A szavazás után beérkező blokkokhoz a [következő lezárási mód](#q18-late) is elérhető.

A próba három szavazót és egy később indított olvasó node-ot használ, külön kulcsokkal és adatkönyvtárakkal. Összeveti a két bányász tényleges egyenlegét, a felek előzményeit és a teljes blokkcsoportot, majd a termelő újraindítása után új utalást véglegesít. A `simulations/computational/system_lab` könyvtárból futtatható. A `UCSN_Q18_REPORT` opcionális fájlútvonalra a futás nyilvános bizonyítékait menti.

```sh
python -m unittest -v test_v2_node.Standalone.test_native_q18_independent_sibling_miners
```

<a id="q18-late"></a>
## Késői testvérblokk a következő lezárásban · 2026. december 21.

Új teszthálózaton a `testnet config --q18-late` bekapcsolja az azonos lezárású és a következő lezárású esetet. A bányásznál a `--mine-siblings`, az ajánlatot kiadó szavazónál a `--q18-peer HOST:PORT` kapcsoló használható. A `--q18-wait-ms` az első szavazatra váró termelő helyi várakozási ideje (1–8000 ms, alapérték 8000). A még futó munkakérés a szavazás után is befejeződhet. A bányász és a választ átvevő termelő külön SQLite-adatbázisba menti az aláírt blokkot. A következő termelő a saját tárolójából és a beállított vagy felfedezett társain keresztül keresi az előző végleges megbízáshoz tartozó blokkokat.

A következő lezárás szavazói ellenőrzik az eredeti utalást, az előzményt, a koordinátát, a szülőket, az eredeti célértékhez tartozó munkabizonyítékot és a második bányász aláírását. A korábban megjutalmazott termelő ugyanarra a feladatra újabb jutalmat nem kaphat. A Q18 főkönyv a még foglalt díjrészt a késői blokk bányászának írja jóvá. Az eredeti fizetés nyugtája az első lezáráshoz tartozik.

A befogadási ablak egy lezárás. A blokknak a következő javaslat összeállításakor elérhetőnek kell lennie. Ha az ablak eredménytelenül zárul, a Q18 szabálya a félretett részt az első bányásznak fizeti. A késői blokk önmagában nem indít új lezárást. Egy új fizetés vagy rendszerüzenet lezárása fogadhatja be. A korábbi teszthálózatok megőrzik a genezisükben rögzített szabályt.

```sh
python -m unittest -v test_v2_node.Standalone.test_native_late_q18_after_first_ballot test_v2_node.Standalone.test_native_late_q18_with_new_transfer
```
