# Két azonos koordinátájú blokk az önálló v2 node-ban

2026. december 21. · [A tesztelt prototípus](https://github.com/neero03gds-a11y/UCSN-Coin/blob/0c38195db8465512a8f360e6efc5662aa2a78de3/docs/prototype/S05_NODE.md#q18-native) · [Futtatható teszt](https://github.com/neero03gds-a11y/UCSN-Coin/blob/0c38195db8465512a8f360e6efc5662aa2a78de3/simulations/computational/system_lab/test_v2_node.py) · [A végleges blokkcsomag és a teszthálózat nyilvános konfigurációja](q18-nativ-adatok.json)

Négy önálló S05 node-folyamat futott egy gépen, TCP-kapcsolatokkal, külön kulcsokkal és adatbázisokkal. Kettő egymástól függetlenül bányászott ugyanazon tárca aláírt utalásán, egy harmadik szavazott, egy később indított olvasó a harmadik node-tól zárkózott fel. A termelők a megbízáshoz kiválasztott azonos koordinátán készítettek külön munkabizonyítékot. A csoport az első szavazás előtt állt össze.

| Megfigyelés | Első blokk a Q18 sorrendjében | Második blokk |
|---|---:|---:|
| Koordináta | (-1, -3, -2) | (-1, -3, -2) |
| Blokksorszám | 80 | 80 |
| Blokklenyomat eleje | `1090e0feaa8d` | `55628f8c7aab` |
| Bányász számlasorszáma | 0 | 1 |
| Alapjutalom, atom | 5 000 000 000 | 5 000 000 000 |
| Bányász aktivitási jutalma, atom | 53 091 906 | 53 091 907 |
| Részesedés az utalás üzemeltetési díjából, atom | 3 | 2 |

Az első lezárás két külön blokkot és egy közös tranzakcióazonosítót tartalmazott. A négy node azonos blokkcsoportot és azonos egyenlegeket szolgáltatott. Mindkét bányász nyitóegyenlege 90 000 000 atom, záróegyenlege 5 143 091 909 atom volt. A teszt számlánként egyeztette az alapjutalmat, az aktivitási jóváírást és a díjrészt.

| Az utalás könyvelése | Atom |
|---|---:|
| Küldő nyitóegyenlege | 5 000 000 |
| Közös utalás | 1 000 |
| Közösségi jutalék egyszer | 5 |
| Üzemeltetési díj egyszer | 5 |
| Küldő terhelése | 1 010 |
| Küldő záróegyenlege | 4 998 990 |
| Fogadó nyitóegyenlege → záróegyenlege | 0 → 1 000 |
| A lezárás után fennmaradó üzemeltetésidíj-foglalás | 0 |

Mind a négy node-on egy bejövő és egy kimenő előzménytétel tartozott a megfelelő tárcához. Az ismételt beadás mindegyik node-on az eredeti nyugtát adta. Az elsődleges termelő folyamatának leállítása és saját naplójából való újraindítása után ugyanazt a két blokkot olvastuk vissza. Egy új visszautalás a következő magasságon véglegesült. Ekkor a tesztben a kért második termelő egy olvasó volt, ezért az elsődleges termelő önálló blokkot zárt. Mind a négy node ugyanarra az állapotra jutott. A közzétett blokkcsomagot a teszt után egy üres adatkönyvtárú olvasóval is ellenőriztük: a végleges lezárás azonosítója és mind az öt egyenleg egyezett.

**Regressziók.** 4/4 célzott natív node-teszt és 10/10 eredeti Q18 díj- és véglegesítési laborteszt sikeres. A négy célzott eset a natív blokkpár, a hagyományos hálózat újraindítása és a két megosztott jutalékos kontroll volt. Az azonos koordinátájú pár külön megismételt próbája is sikerült. Az ezt követő [két natív próbában](q18-kesoi-testverblokk.md) a későn érkező blokk az eredeti fizetés utáni lezárásban kapott jutalmat. A Q18 laborban e késői esetű kifizetés külön tesztelt.

### Megismétlés

A hivatkozott prototípus `simulations/computational/system_lab` könyvtárában, a helyi `requirements.txt` szerinti függőségekkel:

```sh
UCSN_Q18_REPORT=q18-nativ-adatok.json python -m unittest -v test_v2_node.Standalone.test_native_q18_independent_sibling_miners
```

A futás friss kulcsokat hoz létre, így a lenyomatok és a kiválasztott koordináta eltérhetnek. A teszt a pénzügyi eredményt és a csomópontok közötti egyezést ellenőrzi.
