# S06 · Forgó hálózati szakadás, tárcakapcsolat és fajlagos költség

[English](S06_ROTATION.en.md) · [Sprint](SPRINTS.md#s06) · [Q25](QUESTIONS.md#q25) · [Q27–Q28](QUESTIONS.md#q27) · [Q67](QUESTIONS.md#q67)

**2026-12-17, R2-P9 v2.** A három, külön kulcsú szavazó a kiadott `53cceef` S05 ZIP-ből, külön Linux hálózati névtérben futott, az M01–M03 tesztgenezissel. A külső tesztkliens ugyanazokat az aláírt megbízásokat és bizonyítékokat ellenőrizte. Mindkét GitHub-futás sikeres: [első](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092155792) · [bővített](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50093035381) · [naplókból megőrzött számsor](../../experiments/testnet/evidence/s06-rotation-20261217.json). A teljes mérési jelentés és a ZIP eredetigazolása a futások Artifacts részében található.

## Szakadás és tárca

- Egy 25 bázispontos fizetés mindhárom node-on véglegesült. Ezután A, B és C szavazót egymás után választottuk le: rendre 50, 125 és 25 bázispontos utalás véglegesült a másik kettőnél. A leválasztott node állapota és gazdasági kivonata nem változott, a hiányzó nyugta ismeretlen maradt. Visszacsatlakozáskor mindhárom node egyezett.
- Teljes 1+1+1 szakadásban az előre aláírt ötödik utalás függő maradt. Kontroll időablak az első futásban 6,93, a másodikban 7,42 s (a célzott 3 s várakozással és az ellenőrző RPC-kkel együtt). A lezárás, egyenleg és az igazolt gazdasági állapot nem változott. A és B összekapcsolásakor az eredeti megbízás új aláírás vagy újrabeadás nélkül teljesült. B ismételt leválasztása és C visszakapcsolása után C A-tól felzárkózott.
- Mind az öt eredeti nyugta, a blokkazonosító, az egyenleg és a korábbi gazdasági igazolás egyezett. Anna és Béla rendre 3 945 710 és 1 049 290 atommal zárt, foglalás nélkül. A három folyamat kernelazonossága változatlan. Az újrabeadás nem eredményezett új könyvelést.
- Q25: ugyanaz a tesztkliens, saját generált kulccsal és mentett megbízásokkal, mindhárom node-ról ellenőrizte az egyenlegeket, bejövő/kimenő történetet, nyugtákat és a Merkle-gyökeret, a blokk- és elszámolási szavazatokat. Függőként a lezárt gazdasági adat változatlan maradt. Ez nem Cake UI-teszt.

## Q67 · Fizikai csatoló számlálói Linux névterekben

Az első futás nyers, mindhárom node-ra összesített adatai. A hostoldali veth RX a node kimenő, TX a bejövő forgalma; a két irány NEM adandó össze, mert a peer-forgalom kétszer szerepelne. A minták magukba foglalják a háttérforgalmat, a TCP/IP és csatoló overheadet, valamint az ellenőrző lekérdezéseket. Elkülönített helyi namespace kliens loopback-forgalma nem része a veth-számlálóknak.

| Művelet | Idő (ms) | Node-ok kimenő (B) | Node-ok bejövő (B) | node.db növekmény (B) |
|---|---:|---:|---:|---:|
| Alapjárat előtte | 3000 | 159714 | 162170 | 0 |
| Összekapcsolt 25 bp utalás | 373 | 101215 | 97905 | 40960 |
| A leválasztva, utalás | 339 | 57974 | 55225 | 24576 |
| A felzárkózás | 625 | 32684 | 31063 | 0 |
| B leválasztva, utalás | 477 | 78131 | 75102 | 28672 |
| B felzárkózás | 871 | 62392 | 60658 | 0 |
| C leválasztva, utalás | 477 | 66520 | 63497 | 24576 |
| C felzárkózás | 464 | 68230 | 66756 | 0 |
| A/B pár újracsatlakozik | 480 | 81649 | 78868 | 16384 |
| A/C pár, ismételt szakadás | 160 | 11902 | 11060 | 8192 |
| Alapjárat utána | 3000 | 194872 | 195292 | 0 |

Az alapjárati kimenő forgalom ~53–65 kB/s volt a három node összesen, nem tranzakciónként. A mérés rögzíti a node CPU-tickjeit, RSS-lapszámát és SQLite-fájlméreteit is. Egy nulla fájlméret-növekmény nem jelent nulla diszkírást: SQLite meglévő lapokat használhat újra. Nincs automatikus alapjárat-levonás, nincs Wh-mérés.

## Q67 · Tényleges aláírt alkalmazásüzenetek

A bővített futásban 8 kérésváltozat × 3 párhuzamosság × 30 kérés = **720** sikeres kérés. A kliens az élő TCP-kapcsolaton küldött és fogadott kanonikus, újsorral lezárt bájtokat számlálta, a válaszadó kulcsát és nonce-hoz kötött aláírását ellenőrizte. Az alkalmazásméret nem tartalmaz TCP/IP overheadet, peer-forgalmat vagy az alapjáratot. Az 1 és 25 elem csak lapkorlát: a próba 2 bejövő, 3 kimenő végleges utalást tartalmazott, így a 25-ös válasz nem tele oldal.

| Kérés | Kérés mediánja (B) | Válasz mediánja (B) | Egyedi aláírt oda-vissza idő mediánja (ms), 1 / 5 / 15 párhuzamos |
|---|---:|---:|---:|
| Egyenleg | 219 | 559 | 0.89 / 2.82 / 7.22 |
| Beérkező előzmény, limit 1 | 237 | 1088 | 0.95 / 2.99 / 7.70 |
| Beérkező előzmény, limit 25 | 238 | 1492 | 1.17 / 3.25 / 7.35 |
| Kimenő előzmény, limit 1 | 234 | 1088 | 0.96 / 2.91 / 7.74 |
| Kimenő előzmény, limit 25 | 235 | 1906 | 1.34 / 3.39 / 8.53 |
| Nyugta | 748 | 557 | 1.15 / 3.25 / 8.05 |
| Gazdasági bizonyíték | 219 | 10494 | 1.25 / 3.67 / 9.27 |
| Ismételt beadás | 739 | 557 | 1.19 / 3.15 / 8.12 |

A bizonyítékot tartalmazó 10 494 bájtos válasz a legnagyobb; a lezárási tanúsítvány cache-elése és csak friss lezárásnál történő újraküldése vizsgálandó, de még nem módosítottunk protokollt. A párhuzamosság növelése rövidítheti a köteg idejét, miközben egy kérés késése nő.

**Korlátok:** Egy Linux GitHub-futtató, öt tesztfiók, öt végleges utalás, rövid kiválasztott terhelések, nem független fizikai gépek. R2-P9 v1 és DAG-2 nem futott ezen az önálló TCP-node próbán. Tartósság, óraeltérés, végleges adatvesztés, fizikai hálózat, nagy lapméret, további üzenettípusok és valós energia továbbra is nyitott. Nem igazol éles TPS-t és nem határoz meg üzemeltetési díjat.

Megismétlés: [workflow](../../.github/workflows/s06-rotation.yml) · [tesztprogram](../../experiments/testnet/s06_rotation.py).
