# SIM-013 · Használat Cseti számára

Az alapértelmezett első kutatási futás a történeti R1 összehasonlítás. A rövid R2 pilot két fedezetes gazdaságot futtat ugyanezen a bemeneten. A bemeneti CSV-ket a futtató csak olvassa. Kérj egyedi futtatási azonosítót minden új kísérlethez.

## Futtatás Windows alatt

A parancsokat a `D:\UCSN\project\simulations\computational\daily_simulator` könyvtárban futtasd. Python 3.10+ szükséges.

```powershell
$python = 'D:\UCSN\.control\.venv\Scripts\python.exe'
$data = 'D:\UCSN\data\derived\BTC_daily_merged_v01_2026-12-08'
$results = 'D:\UCSN\results'
$testLog = Join-Path $env:TEMP ('ucsn-tests-' + [guid]::NewGuid().ToString('N') + '.log')
& $python -B -m unittest -v 2>&1 | Tee-Object -FilePath $testLog
if ($LASTEXITCODE -ne 0) { throw 'A teszt sikertelen' }
$env:UCSN_SIM_REVISION = git rev-parse HEAD
& $python -B simulate.py --data $data --validate
if ($LASTEXITCODE -ne 0) { throw 'A bemenet ellenőrzése sikertelen' }
& $python -B funded_pilot.py --data $data --results $results --run-id CSETI-PILOT-001 --end 2010-09-10 --test-report $testLog --stop-after-days 100
```

A 100 napnál megállított kutatás folytatása ugyanazokkal az argumentumokkal, `--stop-after-days 100` helyett `--resume` kapcsolóval. Új terminálban állítsd be ismét ugyanazt a kódverziót, a tesztnaplóhoz pedig az eredeti futtatás `tests.log` fájlját is megadhatod. A konfiguráció próbáihoz készíts másolatot a `funded_pilot.json` fájlról, add át a `--settings` argumentummal, és használj új futtatási azonosítót. Egy azonosítóhoz egyszerre egy futtatófolyamat tartozik.

Az R1 paraméterrácshoz használd a `simulate.py` parancsot a fenti adat- és eredményútvonalakkal, `--run-id` és `--test-report` argumentumokkal. Az R1 saját forgatókönyv-fájlja a `scenarios.json`, az egyedi fájl kapcsolója `--config`.

## Cseti a felhős UCSN-kapcsolaton

A felhős UCSN MCP-n keresztül Cseti megírhatja a kísérlet JSON-konfigurációját a `project/` vagy a `workspace/` területen. Az ott mentett JSON Windows-útvonalát, a futtatási azonosítót és a zárónapot adja át a helyi futtatónak. A futtató a meglévő helyi jóváhagyási rendet követi. A kapcsolat fájl- és lekérdezési műveleteket támogat, futtatási műveletet nem tesz közzé.

Egy konkrét futtatáson belül:

- `results/<azonosító>/status.json` mutatja az állapotot és a mentett napok számát.
- `results/<azonosító>/manifest.json` tartalmazza a bemeneti és kódverziót, valamint a teljes konfigurációt.
- `results/<azonosító>/summary.json` az összesített és a végső tárcaszintű eredmény.
- `results/<azonosító>/daily_r2.csv` a napi R2 értékeket, `funded.sqlite` a checkpointokat és a modellezett átutalási naplót adja.
- Az `events` tábla egy sorban tárol egy reprezentatív átutalási igényt. A `data` mező JSON, benne az összeg, a jutalék, a teljesítés és a képviselt tranzakciók száma. Az összegek 10⁻⁸ egységben értendők.
- A `checksums.json` és a `tests.log` a helyi visszaellenőrzéshez használható.

Példa az események lekérdezésére a felhős, csak olvasó SQLite művelettel:

```sql
SELECT day, scenario, timestamp, sender, recipient, data
FROM events
WHERE scenario = 'funded-70-30' AND sender = 0
ORDER BY day, sequence
LIMIT 20
```
