# S02 · Fizetések befogadása elszámolás közben / Payment admission during settlement

2026-12-15 · [Sprint](SPRINTS.md#s02) · [Q06](QUESTIONS.md#q06) · [Q07](QUESTIONS.md#q07) · [Q62](QUESTIONS.md#q62) · [Kód / Driver](../../experiments/system_address/payment_overlap.py) · [Adatok / Results](../../experiments/system_address/payment_overlap.json) · [Kontroll / Control](READ_REPLICA_CATCHUP.md)

## Mitől késett a jóváírás?

A sűrű névjegyforgalom mellett az alapfuttató a már igazolt terhelés után is megvárta az összes hálózati és processzorsor kiürülését. Az első jóváírást észlelő replikán a terhelési igazolástól a jóváírási kör indításáig a v1 és a DAG-2 686, a v2 707 időrést várt. Egy megfigyelt pénzügyi üzenettöredék legfeljebb 2, illetve 0 időrést töltött egy adott él sorában. A késés fő okát az ütemezésben találtuk. A következő köteg korai fogadása önmagában nem hozta előre az első jóváírást.

A kísérletben a replika a saját igazolt terhelése alapján indíthatja a jóváírást. Az ütemezett helyi művelet ellenőrzi a tranzakció és az igazolás azonosítóját. A második változatban a jóváírás vagy az elutasítás után a következő tételre is továbbléphet a már hitelesített sorrendben. Az alapfuttató ütemezése változatlan.

## Sűrű terhelés / Burst

Minden érték szimulációs időrés. A nulla a harmadik köteg első igazolt foglalása. Az első és második jóváírás az adott igazolás első helyi észlelése. A közzététel a harmadik blokk terjesztésének ellenőrzése után, a pénzügyi napló véglegesítése előtt mért időpont. Az utolsó oszlop azt mutatja, mikorra tárolta mindhárom replika a következő három kérelmet a korai befogadásos próbákban.

| Változat / Variant | Mód / Mode | Első / First | Második / Second | Közzététel / Publication | Tartós sor / Pending |
|---|---|---:|---:|---:|---:|
| R2-P9 v1 | `staged` | 812 | 1085 | 1140 | – |
| R2-P9 v1 | `admit` | 812 | 1085 | 1140 | 16 |
| R2-P9 v1 | `local_credit` | 107 | 1001 | 1106 | 16 |
| R2-P9 v1 | `local_chain` | 107 | 360 | 835 | 16 |
| R2-P9 v2 | `staged` | 775 | 900 | 949 | – |
| R2-P9 v2 | `admit` | 775 | 900 | 949 | 19 |
| R2-P9 v2 | `local_credit` | 56 | 865 | 914 | 19 |
| R2-P9 v2 | `local_chain` | 56 | 179 | 812 | 19 |
| DAG-2 | `staged` | 812 | 1085 | 1140 | – |
| DAG-2 | `admit` | 812 | 1085 | 1140 | 16 |
| DAG-2 | `local_credit` | 107 | 1001 | 1106 | 16 |
| DAG-2 | `local_chain` | 107 | 360 | 835 | 16 |

Az első jóváírás gyorsítása önmagában kevés volt. A második fizetés előtt egy elutasításon is tovább kellett lépni. Amikor ezt is helyben ütemeztük, a második jóváírás a v2-n a 179., a v1-en és a DAG-2-n a 360. időrésben jelent meg. A blokk közzétételéig innen még 633, illetve 475 időrés telt el. Ez a különbség magában foglalja a fennmaradó elszámolási munkát, a sorok kiürítését és a blokk terjesztését is.

A szakaszos kontrollhoz képest a helyi továbblépéssel és korai befogadással az olvasó felzárkózása a v1-en és a DAG-2-n 381-ről 400, a v2-n 436-ról 455 időrésre nőtt. A névjegylekérések 95. percentilise mind a 12 sűrű terhelésű esetben 495 időrés maradt.

## A mérés határai

- Mindhárom prototípus ugyanazt a 12 fizetési kérelmet kapta négy kötegben. A visszatérő olvasó két kihagyott blokkot pótolt. Az első három blokk mindegyikében egy tesztprofil-frissítés és két tesztszavazat volt. A negyedikben csak fizetések voltak. A W03.13 szavazási jogosultságát ez a mérés nem vizsgálja.
- A `quiet` kontrollban nincs lekérdezés. A `steady` 720 lekérdezést indít három időrésenként egyesével, a `burst` ugyanennyit az első 240 időrésben hármasával. A v2 húsz további irányított élt használ. Az összehasonlítást változaton belül kell értelmezni.
- A `staged` a szakaszos kontroll. Az `admit` a 30., 27. és 33. azonosítójú fizetést az 1., 5. és 9. időrésben adja fel. A `local_credit` ehhez hozzáadja a helyi jóváírásindítást. A `local_chain` a következő tételt is helyben indíthatja. A két helyi ütemezés csak a harmadik kötegben aktív.
- A kérelmek az eredeti aláírás-ellenőrzéssel, a USER útvonalakon jutnak a replikák tartós függő sorába. A negyedik köteg sorrendképzése előtt a futtató ellenőrzi az újraszámolt kérelmek és a tárolt azonosítók egyezését. A sorba kerüléskor még nincs foglalás vagy teljesítési garancia.
- A [közös futtatóban](../../simulations/computational/system_lab/network.py) külön hívható a sorrendképzés a már fogadott kérelmekre. Az [olvasó](../../experiments/system_address/catchup.py) megőrzi az utolsó hiteles profilt a fizetési blokk után is. Az első mérési kísérletekben ezt a blokkot tévesen profilfrissítésként olvastuk, illetve csak a helyben összegyűlt szavazatokból származó igazolást időzítettük. A javított mérés a társtól kapott, ellenőrzött igazolásokat is naplózza. A táblázat csak a teljes újrafuttatás adatait tartalmazza.

Mind a 36 futásban azonos volt a sorrend, a pénzügyi állapot és az egyenleg. Futásonként nyolc fizetés teljesült, négyet elutasított a rendszer. Mind a 27 korai befogadásos futásban az első jóváírás előtt mindhárom kérelem mindhárom replikán tartós sorba került, legkésőbb a 21. időrésben. A kilenc szakaszos kontroll mindkét jóváírási időpontja és az olvasó felzárkózása egyezett a korábbi Q62-méréssel.

Az eredeti 18 olvasói próba eredményfájlja bájtra pontosan egyezett. A közös tesztsor 197 tesztje sikerült. A négy gazdasági profil 24 normál és kieséses futásának összes összehasonlított mezője egyezett a [rögzített kontrollal](../../simulations/computational/system_lab/evidence/comparison.json). Ezek a hibapróbák az alapütemezést ellenőrzik.

A következő próbában külön mérjük, mikor indulhat el a blokk közzététele, majd a következő sorrendképzés, miközben még érkeznek válaszok. A tartós terhelés, az ütköző kérelmek, a hálózati szakadás és az újraindítás alatti átfedés külön ellenőrzést igényel. A 720 fizetéses S02-próba és a valós gépeken végzett mérés még nyitott.

## English

The staged runner drains the entire simulated network and CPU queues between polls. Under burst load the first observing replica waited 686 ticks on R2-P9 v1 and DAG-2, or 707 on v2, from certified debit to credit launch. The maximum measured wait of one settlement fragment at one directed edge was 2 or 0 ticks respectively. Earlier admission alone left first credit timing unchanged. Local polling after a certified debit removed most of this delay. The default schedule is unchanged.

Each trial uses four batches of three payments. The reader reconnects two blocks behind. The first three blocks contain synthetic profile and vote traffic, outside W03.13 eligibility testing. The fourth contains payments only. The quiet control has no queries. Steady and burst each have 720, one every third tick or three per tick for 240 ticks. Compare modes within each variant because v2 has 20 extra directed links.

The table reports simulation ticks since the first certified hold in batch three. Credit times are first local observations. Publication is the return from verified block dissemination before journal finalization. Pending is the latest durable admission across all nine request/replica pairs. The staged control submits batch four later. The other modes send signed requests 30, 27 and 33 at ticks 1, 5 and 9 through USER paths. Before voting, the runner checks the pending set and recomputed requests. Admission carries no settlement guarantee. The experimental modes additionally poll locally after debit (`local_credit`) or also after credit and rejection (`local_chain`), following the certified order in batch three.

The shared runner now exposes its existing voting step for already admitted requests. Early attempts exposed two instrumentation gaps. The reader now retains the last verified profile across payment-only blocks and the trace includes verified certificates learned from peers. Only the complete corrected run is reported. The JSON timeline uses relative ticks. `before_credit_poll` includes scheduler and CPU wait. `max_wallet_message` includes delivery across hops and CPU work. `wallet_frames` counts fragment hops and `total_edge_wait` sums their queue waits across parallel paths. That sum cannot be added to the elapsed time.

All 36 runs matched in order, economic state and balances, with eight successful transfers and four rejections each. In all 27 early-admission runs every replica stored all three requests by tick 21, before first credit. All nine staged controls reproduced both Q62 credit times and reader catch-up. Local progression through the intervening rejection advanced the second credit. Under burst load the remaining gap to publication was 633 ticks on v2 and 475 on v1 and DAG-2. This includes remaining settlement, draining and dissemination. Reader catch-up cost 19 extra ticks versus staged in all three variants. Query P95 remained 495 ticks.

The original 18 reader trials reproduced the archived JSON byte for byte. All 197 tests passed. All comparison fields from 24 default runs across four economic profiles with and without faults matched the archived reference. These fault trials exercise the default scheduler.

Next, test publication and ordering while replies are pending. Sustained arrivals, conflicts, partitions, restart during overlap, the full 720-payment workload and measurements on physical hosts remain open.

## Megismétlés / Reproduction

[Kiindulás / Base](https://github.com/neero03gds-a11y/UCSN-Coin/tree/123f1d095479343ca6dd6a78302869ee23966cf6) · Python 3.12 · NetworkX 3.4.2

A dokumentumot tartalmazó verzió gyökeréből, új kimeneti útvonalakkal futtasd. Use fresh output paths from the repository root at the revision containing this document.

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/payment_overlap.py payment-overlap-run.json
cmp experiments/system_address/payment_overlap.json payment-overlap-run.json
python -B experiments/system_address/catchup.py reader-control.json
cmp experiments/system_address/catchup.json reader-control.json
python -B ucsn.py suite --out s02-control
```
