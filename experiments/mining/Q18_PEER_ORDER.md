# Q18 · Két blokk egy koordinátán

A v2 fogadó a blokkot a saját hashével tárolja. Ha Anna és Béla külön érvényes blokkja ugyanazon a koordinátán ugyanazt az igazolt utalást tartalmazza, mindkét blokk megmarad. A fogadó az utalást a tranzakcióazonosító alapján keresi vissza, és összeveti a hitelesített kérés és a jóváírás hivatkozását is. A második példány így nem hoz létre új pénzügyi bejegyzést. A blokkban lévő további, önálló utalások feldolgozása folytatódik.

| Beérkezési sorrend | Tárolt blokkok | Az utalás első helyi előfordulása | Rögzített utalások |
|---|---|---|---:|
| Anna, Béla | Anna és Béla | Anna blokkja | 1 |
| Béla, Anna | Anna és Béla | Béla blokkja | 1 |

A próba hét blokkpárt adott be mindkét sorrendben, külön SQLite-adatbázisokra. Az ellenőrzés kiterjedt az azonos sorszámra, eltérő fizetésekre, egy közös és egy új fizetést tartalmazó blokkra, ismételt beadásra és újranyitásra. A 64 szimulált fogadónak közvetlenül beadott blokktöredékek próbájában 32 fogadónál Anna, 32-nél Béla blokkja állt össze előbb. A közös aláírt kérés 10 UCSN összeget és 0,05 UCSN jutalékot tartalmazott. A szülőre váró blokk a megfelelő hashű szülő beérkezésekor vált elfogadhatóvá.

A fogadói próba már teljesült L2-utalás blokkba foglalását vizsgálja. A külön könyvelési próba elfogadott blokkpárra ellenőrzi a két ütemezett blokkjutalmat és az egyszeri fizetést. A helyi beérkezési sorrend nem határozza meg a díj hálózati elosztását. A DAG véglegesítése külön vizsgálat.

[Próbakód](q18_peer_order.py) · [Mind a 14 eredmény](q18_peer_order.json) · [Fogadói és adatbázis-migrációs tesztek](test_q18_peers.py) · [Könyvelési próba](q18_shared_coordinate.py) · [Módosítás előtti eredmények](https://github.com/neero03gds-a11y/UCSN-Coin/blob/f03b594050f62849b1df4edf84d5b5b894fa99dd/experiments/mining/Q18_PEER_ORDER.md)

## English

The v2 receiver keeps each distinct, valid block by hash. Each receiver records the first valid inclusion of a transaction ID and verifies the certified request and credit references on later inclusions. Identical payments in sibling blocks have one inclusion record while both blocks survive.

Seven block pairs were replayed in both arrival orders on independent stores. Cases cover the same numeric slot, separate payments, mixed shared and fresh payments, duplicate delivery, and restart. In the 64-receiver frame-injection test, half received Anna’s complete block first and half received Béla’s. Both blocks contain the same certified 10 UCSN request and its 0.05 UCSN commission. A child waiting on a specific sibling is released only when that parent hash arrives. The tests also exercise migration from the earlier one-block-per-index store.

Receiver tests cover local inclusion of a previously settled L2 payment. The separate accounting fixture checks both scheduled subsidies for an accepted pair. End-to-end DAG finalization and fee allocation between producers are outside these tests.

```sh
python experiments/mining/q18_peer_order.py
python -m unittest discover -s experiments/mining -p test_q18_peers.py
python experiments/mining/q18_shared_coordinate.py
```
