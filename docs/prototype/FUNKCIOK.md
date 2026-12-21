# UCSN rendszer – funkciólista

2026. december 21. · Az UCSN-Coin `prototype` ágának áttekintése. Az önálló R2-P9 v2 csomópontok zárt S05 teszthálózaton futnak. A három rendszer összehasonlítása és a hosszú távú gazdasági modellek külön, megismételhető laborpróbák. Éles pénzforgalmi hálózat még nincs.

## Mit végez a zárt S05 hálózat?

| Funkció | Működés és feltétel | Forrás |
|---|---|---|
| Csomópontok és felderítés | Közös hálózati konfigurációval három külön kulcsú szavazó és további olvasó indítható. A csomópontok társakat fedezhetnek fel, ellenőrzik a hálózatazonosítót és pótolják a hiányzó végleges blokkokat. | [Indítócsomag](S05_TESTNET.md) |
| Sorrend és véglegesítés | A termelő összeállítja a javaslatot, a szavazók ellenőrzik és aláírják. A prototípus kezeli a három eltérő első szavazatot, a következő kört és a forgó termelői sorrendet. | [Csomópont és szavazás](S05_NODE.md) |
| Fedezetfoglalás, terhelés és jóváírás | A csomópont ellenőrzi a tulajdonos aláírását és a fedezetet. Mindhárom elszámolási lépéshez külön szavazói igazolás tartozik. Az ismét benyújtott azonos megbízáshoz visszaadható a már meglévő nyugta. | [Elszámolási folyamat](S05_NODE.md) |
| Gyors fizetési igazolás | A fogadó már a végleges jóváírás előtt ellenőrizheti két szavazó foglalási igazolását. A bejövő összeg végleges jóváírás után válik elkölthetővé. | [Foglalási értesítés](S05_NODE.md) |
| Egyszer teljesíthető fizetési kérés | Az új S05 hálózatok alapbeállítása. A kérés nyitva marad közben lezárt blokkok után is. A hálózat, a fogadó, az összeg és a fizetésazonosító együtt azonosítja. Az első igazolt foglalás lezárja, a csomópont újraindítás után is felismeri. | [Aktiválás és ellenőrzés](https://github.com/neero03gds-a11y/UCSN-Coin/pull/1) |
| Tárcalekérdezések | Azonosítható a végleges, foglalt, elkölthető és függő összeg. Lekérhetők a bejövő és kimenő előzmények, a fizetési nyugta és a két fél közötti korábbi teljesült utalás. | [Tárcakapcsolat](S05_NODE.md) |
| Díjajánlat és megosztott jutalék | A hálózat előre kiszámítja az összeget, a jutalékot, az üzemeltetési díjat és a teljes terhelést. A kedvezményes díj és a két jóváhagyású 50/50-es fizetés külön hálózati beállítást igényel. | [Ajánlat és aláírás](S05_NODE.md) |
| Gazdasági és közösségi állapot | A megfelelő konfigurációban igazolható a tárca referenciaforgalma, jogosultsága és járandósága. A hálózat kezeli a profilverziókat, a közzétételi díjat, az adat- és bizalmi szavazatokat, valamint az önkéntes kilépést. | [Gazdasági és közösségi műveletek](S05_NODE.md) |
| Kiesés, újraindítás és felzárkózás | A működő szavazópár a vizsgált szakadás alatt is tudott véglegesíteni. Három egymástól leválasztott szavazónál a fizetés függőben maradt. Visszacsatlakozás után a próbában egyeztek az állapotok és nyugták. | [S06 hálózati próba](S06_ROTATION.md) |
| Azonos koordinátájú blokkok | Bekapcsolt Q18 szabállyal két érvényes blokk is megőrizhető, és a közös fizetés egyszer számolódik el. Külön opcióval a késői második blokk még a következő lezárásba is bekerülhet. | [Blokkcsoport és késői befogadás](S05_NODE.md#q18-native) |
| Bányászat és pool | A külső bányászkliens munkát kérhet és bizonyítékot adhat be. A Bitcoin Core regtesthez kapcsolt AuxPoW, a KAWPOW és a RandomX ágak külön tesztfeltételekkel futnak. A KAWPOW csomagpróbája CPU-s referencia-megvalósítást használ. | [Pool és külső bányász](S05_TESTNET.md) |

## Mit vizsgál a kutatási rendszer?

| Funkció | Mit lehet ellenőrizni? | Forrás |
|---|---|---|
| Három prototípus összehasonlítása | Az R2-P9 v1, az elkülönített rendszerüzenet-útvonalat használó R2-P9 v2 és a DAG-2 azonos gazdasági forgatókönyvet futtat. A sorrend, a végeredmény, az erőforrásigény és a kiesés utáni állapot összevethető. | [Prototípusok és mérések](README.md) |
| Gazdasági motor | Atomokban, nyolc tizedesjeggyel számol. A modell vizsgálja a 365 napos gördülő referenciaforgalmat, az aktivitást, a kizárást, a 30 napos jutalékgyűjtést és a jogosult tárcák visszaosztását. | [M01–M06 a rendszerlaborban](../../simulations/computational/system_lab/README.md) |
| Kibocsátás és bányászati ösztönzők | A szimulátor külön követi a normál és az aktivitási keretet, az aktivitási lépcsők indítását vagy eltolását, a bányászok és a közösség részesedését, valamint a feltételezett bányászati költséget. | [M07–M10 és modellfeltételek](../../simulations/computational/system_lab/README.md) |
| Terhelés, üzenethiba és helyreállítás | Ismételhető az üzenetkiesés, a késleltetés, a sorok feltorlódása és az újraküldés. Az eredmény összevethető a hibamentes kontrollfutással. | [Tartós terhelés](SUSTAINED.md) · [Korlátos sorok](BOUNDED.md) |

A fizikai üzemeltetési költségek mérése, a végleges dinamikus díjképlet és a nyilvános teszthálózat előkészítése további projektfeladat. [Sprintterv](SPRINTS.md) · [Nyitott kérdések](QUESTIONS.md)
