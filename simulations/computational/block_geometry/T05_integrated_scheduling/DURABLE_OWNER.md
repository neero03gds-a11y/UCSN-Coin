# T05 — Tartós helyi pénzügyi állapot / Persistent owner-state integration

2026-12-10 · EXPERIMENTAL / KÍSÉRLETI · M1 + T05 Q1 + R2-P9 + add-only growth.

## Magyar

A következő integrációs kapu az eddig memóriában tartott tárcaegyenlegek és foglalások tartós pénzügyi projekciója. A [QUORUM_INTEGRATION.md](QUORUM_INTEGRATION.md) korábbi T05 Q1/Q2 pilotjában csak a szavazási és döntési rekord volt tartós; a pénzügyi állapot nem. Az új változat az [ADD_ONLY_GROWTH.md](ADD_ONLY_GROWTH.md) bővülő kapcsolatpolitikájával és az elfogadott M1 8+1+1 kommunikációval fut. A +8 felső keret megőrzött kísérleti választás, nem végleges hálózati szabály.

### Tartós állapot és helyi atomikusság

Minden kijelölt tulajdonosnak külön SQLite adatbázisa van, synchronous=FULL. A meglévő journal mellett wallet, holds, totals, posting, outbox táblák. A pénzügyi folyamat:
- A T04.1 forrásoldali foglalása tartós sorban is megjelenik; a helyi adatbázis önállóan ellenőrzi a szabad fedezetet, idempotens foglalásazonosítóval.
- A forrásoldali quorum után **egyetlen helyi SQLite tranzakcióban** törlődik a foglalás, csökken az egyenleg, nő a jutalék/üzemeltetési számláló, létrejön a tartós döntés, terhelési posting és az elküldendő fedezeti bizonyíték (outbox).
- A fogadói quorum után **egyetlen helyi SQLite tranzakcióban** nő a fogadó egyenlege, létrejön az idempotens jóváírási rekord, posting és nyugta-outbox. A két helyi tranzakció nem globálisan atomi; a közöttük lévő fedezet úton lévő értékként szerepel.
- A korábbi memóriabeli állapotgépet megtartjuk projekcióként és sorrendi vezérlésként. A terhelési és jóváírási callback után az érintett egyenleg egyezését ellenőrizzük a tartós értékkel. Független végellenőrzés: az induló egyenlegből és az adatbázisban rögzített postingokból újraszámoljuk minden tárca egyenlegét; egyezik az adatbázissal, a memóriával és a korábbi független soros referenciával. Az outbox bájtok egyeznek a ténylegesen szimulált wire-payloadokkal.

### Helyreállítási határok és kontrollok

P0 = korábbi Q1 + add-only, memóriabeli egyenleg. P1 = tartós foglalás és helyi atomi posting/outbox. P2 = P1 + determinisztikus, a tranzakció/leg/owner alapján kb. 1/23 helyi postingnál szimulált két hiba-határ: (1) SQL rollback a commit előtt, DB-kapcsolat bezárása/újranyitása és azonos művelet újrapróbálása; (2) commit után, de a memóriaprojekció előtt újbóli DB-megnyitás és idempotens újrajátszás. Az adatbázis épsége ellenőrzött; a második posting nem módosíthatja újra az egyenleget. A két fault ugyanazon kiválasztott postingnál történik. Az ismételt replay után a memóriacallback egyszer fut le. Ez **nem** teljes csomópontfolyamat újraindítása, nem távoli quorum-visszanyerés, nem elveszett üzenet automatikus újraküldése: a szimulátor üzenetsorai, quorum-gyűjtése, pending állapotai és memóriaprojekciója megmaradnak. Az outbox tartalma perzisztens, de nincs még önálló újrainduló outbox dispatcher. A forrás/fogadó replikák továbbra sem rendelkeznek független replikált tárcaállapottal.

### Mérés

4 célzott teszt; 3 rövid, 60 tickes hotspot konfiguráció pontos ismétléssel; 9 fő konfiguráció, egy mag, három profil, 180 tick. Azonos 64 csomópont, 268 eredeti él, változatlan 2/1/1 portkvóta, 8+1+1 útválasztás, P9 audit, T05 Q1 0,25 egység/üzenet, kísérleti add-only max +8. Az örökölt 2500 tick kiürítési határ megfigyelése, 6000 tick maximális diagnosztikai keret. Minden kar azonos szimulált CPU- és hálózati üzenetköltséggel fut: a helyi SQLite írás, rollback, újranyitás, replay valódi hostköltsége a futási időben jelenik meg, nem a virtuális tickben. Ezért a P0/P1/P2 szimulált idő, topológia, blokksorozat és pénzügyi állapot szigorú egyezése regressziós követelmény, **nem** teljesítményjavulás. A későbbi lemez/CPU/újraindítási késleltetés kalibráció a hangolási nyilvántartásba kerül. A teljes pénzmegmaradás minden ticknél, eredeti élek megőrzése és minden forrás-/fogadó quorum lezárása változatlan követelmény.

Következő BLOCKER: a tartós állapotból teljesen rekonstruált tulajdonosi állapotgép és outbox replay, ténylegesen modellezett kiesés és üzenetvesztés, koordinátorátvétel, replikált független ellenőrzés. T06 csak a megfelelő T05 funkcionális kapuk után; a késleltetés és batching hangolását a teljes integrációhoz rögzítjük, nem töröljük a korábbi hibákat. [Kötelező hangolási nyilvántartás](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/simulations/computational/block_geometry/TUNING_REGISTER.md).

## English

P0 = Q1 + add-only growth baseline; P1 = persistent wallet/holds/totals/posting/outbox per owner; P2 = P1 plus deterministic precommit rollback and postcommit/pre-projection DB reopen/replay on the same selected local postings. Source debit, fee totals, hold deletion, journal and proof outbox are one SQLite transaction; receiver credit, journal, posting and ACK outbox are another. Keep the prior in-memory scheduler/projection and assert it matches local persistent balance after each posting; reconstruct all ending balances from persisted deltas and compare to the independent serial reference. Persistent outbox bytes must equal modeled wire payloads. P2 closes/reopens databases; it does not restart a process, reconstruct the full protocol, resend lost messages or recover a replaced coordinator. Owner decisions remain trusted; no independent replicated balances. The host I/O and reopen costs are not simulated as elapsed ticks; exact model execution equivalence is a regression criterion, not a speed claim. Four unit tests, three exact short cases, nine full cases; only verified results are to be appended. Preserve M1/P9/T04.1/add-only controls and the tuning register. Next blockers: full state reconstruction/dispatcher, timed faults/loss, takeover and replicated validation. No economic rule changes. Preserve first-study principles of ownership, sustainability, equal distribution and autonomy.


## Ellenőrzött eredmények / Verified results

[Actions 48652738984](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48652738984), head 93092e5a7b308e45b16e830b3b9bdc0c41878483. 4/4 célzott teszt, 3/3 rövid integrált konfiguráció és pontos újrafuttatás, 9/9 teljes integrált konfiguráció sikeres a hosszabb diagnosztikai kereten belül. [Rövid napló](durable_smoke_summary.jsonl), [teljes napló](durable_full_summary.jsonl). Minden párosított profil P0/P1/P2 pénzügyi állapothash-e, blokkhash-e, elődválasztási hash-e, forgalma, topológiai eseményei és szimulált időeredményei azonosak. P1/P2 esetén a tartós egyenleg és a postingokból rekonstruált egyenleg is egyezik.

| Profil / P2 | Sikeres kérelem | Tartós posting | Rollback | Commit utáni replay | DB reopen | Függő kérelem a régi határnál |
|---|---:|---:|---:|---:|---:|---:|
| local75 | 3841 | 7682 | 333 | 333 | 666 | 0 |
| hotspot | 3710 | 7420 | 364 | 364 | 728 | 0 |
| corridor | 3795 | 7590 | 367 | 367 | 734 | 289 |
| Összesen | 11346 | 22692 | 1064 | 1064 | 2128 | 289 |

A 9 fő konfiguráció 38 880 ismételt szintetikus kérelmet tartalmaz. P2 három fő futásban 12 960 kérelem, 11 346 egyszeri sikeres jóváírás és 1614 elutasítás; az összes tartós foglalás lezárult, 22 692 atomi posting és outbox rekord, 2128 DB újranyitás a két kiválasztott hibahatáron. Rövid P2: 1440 kérelem, 1291 siker, 2582 posting, 138 rollback + 138 commit utáni replay, 276 újranyitás; a rövid pontos ismétlések külön értendők. Egyetlen mag, három profil, nem teljes kieséses vagy többmagos bizonyítás. A corridor régi időhatár-hibája megmarad: 289 függő kérelem, végül 3174 ticknél kiürül; P0/P1/P2 rendszerszintű P95 27 690 ms, nem javult. A helyi hostköltség és a szimulált erőforrás-költség szétválasztása továbbra is szükséges.

**Státusz: részleges funkcionális integráció igazolt.** Az atomi helyi pénzügyi posting működik; a teljes csomópontfolyamat újraindítása, a memóriabeli protokollállapot tartós rekonstrukciója, outbox újraküldés, koordinátorátvétel, üzenetvesztés és független replikált állapot továbbra is T05 BLOCKER. A későbbi tuningot és kontrollokat külön jelöljük, nem módosítjuk a gazdasági szabályokat. A P2 nem válik éles véglegességi protokollá.

English: all nine full cases and three exact smoke repeats passed within the extended diagnostic window; four unit tests passed. P2 full cases: 11,346 successful transactions, 22,692 persistent postings/outbox entries, 1,064 rollbacks and 1,064 postcommit replays, 2,128 DB reopens. Exact modeled equivalence to P0; no simulated latency improvement. Corridor retains 289 outstanding at the legacy cutoff. A process restart, state reconstruction, outbox dispatch, loss/takeover and independently validated replica state remain functional blockers, not deferred performance tuning.
