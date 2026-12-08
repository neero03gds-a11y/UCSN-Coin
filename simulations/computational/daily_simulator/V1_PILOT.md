# SIM-013 V1 fedezetes pilot

```powershell
python -B -m unittest -v 2>&1 | Tee-Object -FilePath tests.log
python -B funded_pilot.py --data D:/UCSN/data/derived/BTC_daily_merged_v01_2026-12-08 --results D:/UCSN/results --run-id SIM013-V1-local --end 2010-09-10 --test-report tests.log
```

A `funded_pilot.json` adja meg a gazdaságokat és a közös reprezentatív populációt. A névleges vagy készletarányos normalizálás a gazdaságok konfigurációs paramétere. A blokk- és tranzakcióigény egyenletes időzítésű, azonos időpontnál a blokk kerül előre. A méretezett tárcaszám az egyenleggel rendelkező címek állományát követi. A korábban nyitott tárca vagyona a céllétszám csökkenésekor megmarad. A küldő és a fogadó SHA-256 alapú, maggal reprodukálható. A képviselt igény összege és tranzakciós súlya egész egységekben zár. Nulla napi értéknél nincs pozitív tranzakciós igény. Az aktivitás modellbeli, tulajdonosi küldés frissíti.

A prototípus átutalásonként ellenőrzi a fedezetet. Kizárás csak sikeres kedvezményes utalásnál van. Az egyenlő közösségi részesedés egész atomokban keletkezik. A nulla jogosult esetén és osztási maradéknál az összeg gyűjtőpufferben marad, majd a következő jogosult körben használható; ez kutatási változat. Az eltolt jóváírás elsődleges. A blokkonkénti jóváírás és a küldéskori igénybevétel választható. A megújuló bányászati jövedelem referenciaforgalmi besorolása konfigurálható. Az eltolt jóváírás a tárca létrehozásától számít 30 napot. Az eredeti jutalom a pilotban azonnal használható. Az élelmezési és fedezeti input hiányában az eredmény üres.

A pilot napi CSV-t, végállapotot, ellenőrzőösszegeket és tesztnaplót készít. A hosszú futásokhoz még szükséges a tárcaszintű checkpoint, az eseménynapló tartós tárolása, az aktív BTC-címekkel kalibrált szereplőkiválasztás, a BTC virtuális főkönyv kalibrálása és a teljes V1 P00 kapu. Lásd a V0 jelentést a történelmi napbesorolás eltéréséhez.
