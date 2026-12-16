# Q18 · Két blokk azonos koordinátán / Same-coordinate peer acceptance

2026-12-16 · [Mérőprogram](q18_peer_order.py) · [Két független fogadó eredményei](q18_peer_order.json) · [Könyvelési szabály](q18_shared_coordinate.py)

A két helyi R2-P9 v2 fogadó azonos bootstrapból indul, önálló SQLite-adatbázissal, génézishez kötött munkabizonyíték-ellenőrzéssel és rendszerindexszel. Az egyik A,B, a másik B,A sorrendben kapja ugyanazokat a szerializált blokkokat a LocalBlocks.accept belépési ponton. Mindkét előd már rendelkezésre áll. A közös koordináta minden sorban azonos, a blokkhashek különböznek. A blokkcsomagokat laborban építettük valós laborbeli, aláírt fizetési bizonyítékokkal, majd újra kiszámítottuk a hash-t, az előállítói aláírást és a PoW-ot. Az A közvetlen, a B szimulált AuxPoW-bizonyítékot használ. Mindkét munkabizonyíték minden esetben átment a külön munkaellenőrzésen.

| Bemenet | A,B után tárolva | B,A után tárolva |
|---|---|---|
| Külön előállító, külön utalás, külön tárolási sorszám | A és B | A és B |
| Ugyanaz a fizetés, laborbeli előállítója A | A | A |
| Ugyanaz a fizetés, laborbeli előállítója B | B | B |
| Külön fizetés, de azonos tárolási sorszám | A | B |
| Egy előállító két külön sorszámú blokkja ugyanazzal a fizetéssel | A | B |

A munkabizonyíték érvényessége önmagában nem elég. Az integrált laborban a tranzakció száma kijelöli az előállítót (`tx % 3`), és az elfogadó ezt a blokk előállítójával egyezteti. A közös fizetés a másik előállító blokkját már az üres fogadói állapotban is érvénytelenné teszi. A legutolsó két sorban mindkét jelölt önmagában átmegy az ellenőrzésen. Ott a meglévő blokk-sorszám, illetve a már rögzített tranzakció kizárja a második blokk mentését. Eltérő érkezési sorrend így eltérő tartós blokkállapotot adott. Minden adatbázist újranyitottunk, és az eltárolt blokkok ismételt beadása megőrizte az állapotot.

A próba a helyi blokkelfogadást vizsgálja, előre összeállított csomagokkal. Nem futtat DAG-véglegesítést, jutalomosztást vagy hálózati felzárkózást. A két külön érvényes blokk jutalmazására elfogadott elv változatlan. Az integrációs kérdés a blokkok azonosítása és az utalás egyszeri elszámolásának elválasztása a blokk befogadásától.

## English

Two independent R2-P9 v2 local stores received the same pair in opposite orders. Both retained both blocks when transaction IDs and storage indices differed. With a shared payment, both retained only its assigned producer's block. With a storage index collision, or with the same producer repeating a payment in a different block, each store retained its first arrival. All results survived reopen. These are local acceptance outcomes, not finalized economic balances.

Run with the prototype dependencies: `python experiments/mining/q18_peer_order.py`.
