# A fogadó első fizetési üzenete / First verified payment notice

2026-12-16 · [S01 fizetési kötelezettség](../hold_notice/COMMITMENT.md) · [Mérőprogram](q17_hold_delivery.py) · [48 futás adatai](q17_hold_delivery.json) · [Fogadóoldali olvasó](../../simulations/computational/system_lab/recipient_inbox.py)

Az S01 már a hitelesített foglalásból indítja a fogadónak szóló értesítést és a terhelést. A normál útvonal közvetlen USER kézbesítés. Nyugta hiányában az élfüggetlen tartalékút v2 SYSTEM szakaszt és USER utolsó szakaszt használ. A fogadó a helyi bizonyíték ellenőrzése és tartós mentése után jelezheti a „Garantált, jóváírásra vár” állapotot. Az elkölthető egyenleg a tényleges jóváíráskor változik.

| Átlag, szimulált időrés | Normál blokktermelés | Bányászok visszatérése |
|---|---:|---:|
| Küldéstől a hitelesített foglalásig | 245,83 | 700,75 |
| Küldéstől a fogadónál ellenőrzött és eltárolt első üzenetig | 251,83 | 707,04 |
| Foglalástól a fogadói üzenetig | 6,00 | 6,29 |
| Küldéstől az első fogadói replika tartós jóváírásáig | 314,04 | 821,54 |
| Az üzenet előnye a helyi jóváíráshoz képest | 62,21 | 114,50 |

Ugyanaz a 24 páros blokkütemezés, egy Q17-kérés, 6,25% CPU-keret és fizetési háttér szerepelt, mint a [korábbi próba](Q17_RETURN_PAYMENTS.md) során. Itt a teljes S01 értesítési mód aktív, amely párhuzamosan ütemezi a terhelést. Mind a 48 utalás teljesült. Az értesítés mindegyikben megelőzte a helyi jóváírást, és az első foglalástól számítva legfeljebb 8 időrésbe telt. A futtató ellenőrizte a fogadót, a pontos összeget, az egyetlen listatételt és a végső egyenlegeket. A Q17-válasz 48/48 esetben határidőn belül érkezett.

## Tárcaillesztés a laborban

A fogadó olvasója az adott teszthálózathoz tartozó aláírt sorrendláncból ellenőrzi a köteggyökeret, és az összeghez és címzetthez kötött foglalási bizonyítékból állít elő üzenetet. Az összeg atomokban értendő. A forrás és a címzett laborbeli tárcaazonosító. Az ismétlések összevonásának kulcsa a hálózaton belül a root és hold mező együtt. A garantált, függő állapot kódja guaranteed_pending. A credited állapotot ez az olvasó az aláírt végleges ellenőrzőpontból adja vissza. Ez később lehet elérhető, mint a táblázatban mért első helyi jóváírás. Meglévő ellenőrzőpont esetén a jóváírás elsőbbséget élvez akkor is, ha a foglalási üzenet megkésik vagy elvész.

A már inicializált v2 S01 állapotmappán a következő parancs az aktuális beérkezéseket, majd a változásokat JSON-soronként adja ki. A --follow nélkül egyszeri lekérdezést végez. Egyedi bemeneti forgatókönyvhöz a futtatáskor használt --scenario fájlt kell megadni. A lekérdezés helyi, csak olvasó kapcsolatokat nyit. A 250 ms-os lekérdezési periódus az olvasó valós idejű beállítása, nincs szerepe a szimulált hálózati időskálában. A telefonos kézbesítés és az operációs rendszer értesítésének ideje külön integrációt igényel.

```bash
python simulations/computational/system_lab/recipient_inbox.py --state notices/r2_v2 --recipient 1 --follow
python experiments/mining/q17_hold_delivery.py
python -B -m unittest discover -s experiments/mining -p 'test_q17*.py'
```

## English

The existing S01 path emits a verified hold notice while debit proceeds. In 24 paired normal/return-wave trials, the first receipt reached durable recipient storage 6.00/6.29 simulated slots after the first certified hold (worst case 8 slots). Submission to receipt averaged 251.83/707.04 slots. All 48 receipts preceded first local credit. The wallet reader returns verified pending and checkpoint-backed credited entries, including a final credit when no receipt is available. Follow mode emits changed entries from local lab databases. Mobile delivery and real-time network latency remain unmeasured.
