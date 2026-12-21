# Késői testvérblokk a natív v2 következő lezárásában

2026. december 21. · [A tesztelt node és beállításai](https://github.com/neero03gds-a11y/UCSN-Coin/blob/3a8cc6451960ee68900ea437acd767442d03ebfc/docs/prototype/S05_NODE.md#q18-late) · [Két megismételhető teszt](https://github.com/neero03gds-a11y/UCSN-Coin/blob/3a8cc6451960ee68900ea437acd767442d03ebfc/simulations/computational/system_lab/test_v2_node.py)

Mindkét futásban három szavazó és egy olvasó S05 node futott egy Linux-gépen, egymástól független folyamatban, külön kulcsokkal és SQLite-naplókkal. Az első magasságon a küldő 1000 atomot utalt. A késői bányász az eredeti feladathoz tartozó szülőkre, azonos koordinátára és azonos tranzakcióval épített egy második, külön lenyomatú blokkot.

| Próba | Mikor kapta meg a termelő a késői blokkot? | Mi indította a 2. lezárást? | Eredmény |
|---|---|---|---|
| A | Az első megfigyelt és mentett szavazat után, még a kvórum előtt | Díjmentes részvételi rendszerüzenet | A 2. lezárásban a második bányász megkapta a blokkjutalmát és a 2 atom díjrészt. A küldő és a fogadó egyenlege az első lezárás óta változatlan volt. |
| B | Az első lezárás véglegesítése és a küldő terhelése után | Új, 400 atomos visszautalás | Ugyanaz a késői elszámolás megtörtént. A rendszer az új visszautalás saját jutalékát és díját külön könyvelte. |

A teszt az eredeti termelő hitelesített munkakérését egy helyi TCP-kapcsolaton tartotta, amíg a node első szavazata lekérdezhetővé vált. Ezután a változatlan kérést továbbította a ténylegesen bányászó másik node-nak. Mindkét ágban a bányász saját munkabizonyítékát és aláírását küldte vissza. A második esetben a kapcsoló a választ az első lezárás véglegességéig is visszatartotta. A késői válasz átvételekor az első szavazat és annak blokklistája változatlan maradt.

A 2. lezárást egy harmadik szavazó építette. Az első termelő naplójából kérte le a késői bizonyítékot; a második bányászhoz nem volt közvetlenül beállított kapcsolata. A bányász újraindítása után a saját gépi naplójában is visszaolvasható volt a bizonyíték.

| Az eredeti utalás könyvelése, atom | 1. lezárás | 2. lezárás |
|---|---:|---:|
| Küldő terhelése ebből az utalásból | 1010 | 0 |
| Fogadó jóváírása ebből az utalásból | 1000 | 0 |
| Felszámított közösségi jutalék | 5 | 0 |
| Felszámított üzemeltetési díj | 5 | 0 |
| Üzemeltetési díjból az első bányásznak | 3 | 0 |
| Üzemeltetési díjból a késői bányásznak | 0 | 2 |
| Eredeti utaláshoz fennmaradó díjtartalék | 2 | 0 |
| Késői blokk alapjutalma | 0 | 5 000 000 000 |
| Késői blokk bányászának aktivitási jutalma | 0 | 53 091 907 |

Mindkét futásban a második bányász tényleges egyenlegnövekedése **5 053 091 909 atom** volt. A B próbában az új visszautalás további, saját 2 atomos díjtartaléka a második lezárás végén még fennállt. A 3. lezáráskor ez megszűnt. Az eredeti utalás után harmadik díjkifizetés egyik futásban sem történt.

A négy node azonos végleges állapotot adott. Az eredeti megbízás újrabeadásakor az első lezárás nyugtája érkezett vissza. A küldő kimenő és a fogadó bejövő történetében egyetlen eredeti tétel szerepelt. A második lezárást építő node újraindult, majd a 3. magasságon is egyeztek az egyenlegek. Mindkét közzétett sorozat három blokkcsomagját új, üres olvasóval is visszajátszottuk. Minden magasságon egyezett a lezárási lenyomat és az összes számlaegyenleg. Az azonos késői ajánlat két példányából a kiválasztás egyet adott vissza az első lezárás után, a második után egyet sem.

**Hatókör.** Az új, genezishez kötött `--q18-late` mód az eredeti fizetést közvetlenül követő lezárás összeállításáig megérkező és a javaslattevő számára elérhető blokkot fogadja be. A késői válasz önmagában nem indít új lezárást.

**Ellenőrzések.** Mindkét új natív eset, három további natív kontroll (egy lezárású testvérblokk, hagyományos hálózat újraindítással, megosztott jutalékú utalás), valamint az eredeti Q18 díj- és véglegesítési labor mind a tíz próbája átment.

**Nyers bizonyítékok.** A JSON-ok tartalmazzák a nyilvános konfigurációt, az első szavazatot, a kézbesítés előtti állapotot, a késői blokkot, a három végleges csomagot, az egyenlegeket és az utalási nyugtát. [A próba adatai](q18-kesoi-sys.json) · [B próba adatai](q18-kesoi-pay.json)

A `simulations/computational/system_lab` könyvtárból, a helyi `requirements.txt` szerinti függőségekkel:

```sh
UCSN_Q18_LATE_REPORT=a.json UCSN_Q18_LATE_PAYMENT_REPORT=b.json \
  python -m unittest -v test_v2_node.Standalone.test_native_late_q18_after_first_ballot \
                       test_v2_node.Standalone.test_native_late_q18_with_new_transfer
```
