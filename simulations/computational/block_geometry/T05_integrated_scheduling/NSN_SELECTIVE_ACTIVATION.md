# N-SN selective activation / Szelektív neurális aktiválás
2026-12-11 · Experimental extension of N-SN COST, MIT.

## Magyar

A projektgazda az N-SN nyitott szerkezetének megtartása mellett vizsgálja, célszerű-e csak ott aktiválni a neurális optimalizációt, ahol idő- és költségelőny várható. A régióközi, költségorientált CT6 mérésben az N-SN COST a R2-P9-hez képest 4,64%-kal olcsóbb modellezett költséget és 19,58%-kal kisebb sikeres fizetési P95-öt mutatott, de a tanulás nélküli kontroll is hasonló eredményt adott. Helyi/H2 forgalomnál a COST drágább és lassabb volt az R2-nél. A korábbi corridor/H2 csoport megszakadt; nem tekintjük teljes összehasonlításnak.

### Első kontrollált lépcső

Az N-SN saját nyitott struktúrája, 2D/3D/4D/free parent policy (azonos blokk-létrehozási időablak), költségtudatos új élek és drain-safe retirement, három kommunikációs osztály, helper placement, közös H2 pénzügyi motor és fizikai CPU/port/él keret minden kísérleti karban azonos. Kizárólag a USER osztály útvonal-M﻿LP inference és SGD aktiválása különbözik:

| Kar | Aktiválás |
|---|---|
| NSN_ALWAYS | Minden USER útvonalnál neurális előrejelzés; szabályozott mintavétel |
| NSN_OFF | Egyetlen USER útvonalnál sincs neurális inference vagy SGD; determinisztikus cost/time routing |
| NSN_REMOTE | Csak régióhatáron átmenő USER üzeneteknél |
| NSN_ADAPTIVE | Forráscsomópont lokális megfigyelései alapján választ; helyi forgalomban is aktiválhat |

Az OFF név itt csak a USER routing MLP-re vonatkozik. A közös blokkelőd-policy mind a négy karban tanul; nem azonos a CT6 NSN_COST_OFF teljes ablationnel. System és block routing mindegyikben determinisztikus marad. A parent selection, growth és helper policy nem változik. Nem vizsgálunk új R2/DAG2-hibridet ebben a lépcsőben.

### Adaptív aktiválás

Saját csomóponti kontextus: régióközi jelző, helyi kimenő sor három nyomáskategóriája. ON/OFF akciók megfigyelt költség-idő loss EWMA-ja, kezdeti legalább 4 visszajelzés mindkét akcióra; 3% becsült relatív loss javulás szükséges az ON választásához, időszakos exploráció. Az adatgyűjtés a tényleges megérkezett USER csomagra épül: forrás útvonalválasztási ticktől végponti megérkezésig, hopok, kiértékelt jelöltek és neurális számítási munka proxyja. A megfigyelési ablak **nem tartalmazza** a route CPU-job sorbanállását, a teljes fizetési időt vagy véglegességet. A source feedback jelenleg szimulátor-observer visszajelzés, nem valós ACK-telemetria. Az akciók külön időpontokban, eltérő hálózati állapotokon történnek; az EWMA nem kontrollált kontrafaktuális bizonyítás. Fix súly .5, szintetikus normalizálás és 3%-os hiszterézis kísérleti paraméter, nem végleges protokollszabály.

### Ellenőrzés

Három unit teszt és local75/H0 smoke, utána 4 egymást követő hosszabb kohorsz (corridor/H0, local75/H2, corridor/H2, hotspot/H2), 60/120 tick, seed401 CPU calibration, seed402 held-out; friss modellek. Összesen 40 konfiguráció. Minden kar saját tényleges selector/route/feedback/SGD/growth/helper CPU átlagkalibrációja a közös sorba terhelve, a feedback CPU a USER route-job átlagos költségében. Az eredeti fizikai erőforrás és az eredeti élek megmaradnak. Egyező pénzügyi/input hash, supply/fees, hold, durable posting, ACK, port/hop/CPU invariáns. Mérjük az ON/OFF döntések helyi/régióközi számát, inference-work számlálót, SGD, költség/kérelem, successful payment P95 és system P95, gyorsél-építés/retirement. A normalizált költség proxy nem teljes valós működési költség; energia, lemez I/O, tényleges setup/keepalive csomagok, valós heap-memória és telemetria továbbra is hiányzik.

[Workflow 48754483827](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48754483827). A futás dokumentálásakor az eredmény nyitott. Az előző CT6 megszakadt csoport külön feladat marad, az új smoke nem zárja le azt.

### Következő kapu

Csak akkor bővítjük a szelektív aktiválást a blokk-elődválasztásra vagy a régióközi helper/koordinációs mechanizmusra, ha a USER routing ablation értelmezhető eredményt ad. Az N-SN lokális valódi topológiai átrendeződése, model recovery és H3–H5, T06–T09, teljes M01–M10 mindhárom architektúra közös függőségei maradnak. A pénzügyi motor determinisztikus, a tanulás nem jogosultság vagy érvényességi feltétel.

## English

Preserve the open N-SN architecture and all common H2 controls. Isolate activation of the USER routing MLP only: always, off, inter-region only, or contextual selective activation. Every arm retains the learned space-time parent policy and identical cost-aware shortcut lifecycle. Local sender context (cross-region flag and queue pressure), observed delivery ticks and hop/inference-work proxy update per-action EWMA; cold-start and periodic exploration, 3% preference margin. Feedback excludes pre-route CPU queue waiting and is a simulation observer, not actual network acknowledgement telemetry or payment finality. Charge measured average feedback CPU within USER route-job calibration. Three unit tests, short local smoke, then four sequential matched cohorts; no results claimed before verification. Do not equate this OFF with complete neural ablation, or treat a regional effect as causal without controls. Full costs, production finality, actual local topology reshaping and shared H3–H5/economic functionality remain open.


## Ellenőrzött első smoke / Verified first smoke

[Actions 48754483827](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48754483827), [8 nyers sor](selective_smoke_verified.jsonl), commit 459a07a5a4216d50cfd8abf4ed36d90a2d3f17b3. 3/3 unit, 8/8 kalibrációs/értékelési konfiguráció, local75/H0, 60 tick, w=.5. Held-out 1440 kérelem, 1282 siker minden karban, azonos input és pénzügyi hash.

| Held-out mutató | ALWAYS | OFF | REMOTE | ADAPTIVE |
|---|---:|---:|---:|---:|
| Sikeres fizetés P95 ms | 2200 | 2240 | 2230 | 2200 |
| Rendszer P95 ms | 2830 | 2910 | 2820 | 2870 |
| Modellezett cost/request | 61.559657 | 61.740550 | 60.959226 | 61.708198 |
| USER útvonal CPU ms (mért átlag, feedback nélkül) | .088410 | .038118 | .048433 | .058489 |
| USER feedback CPU ms | .003719 | .003310 | .003615 | .003325 |
| Neurális inference | 98154 | 0 | 8948 | 43895 |
| Route SGD | 1299 | 0 | 80 | 554 |
| Local ON/OFF | 13464/0 | 0/13472 | 0/13457 | 5870/7588 |
| Remote ON/OFF | 1224/0 | 0/1225 | 1230/0 | 614/615 |

A REMOTE 90.88%-kal, ADAPTIVE 55.28%-kal kevesebb inference, mint ALWAYS. A REMOTE költség/request kb. 0.98%-kal kisebb, sikeres P95 +1.36%; ADAPTIVE azonos P95, költség/request kb. +0.24%. Pareto: REMOTE és ALWAYS. ADAPTIVE még nem múlja felül a fix régióközi aktiválás költségét; a feedback/kapcsolgatás is CPU-t igényel. Minden karban 0 új él és retirement; ebből nincs új topológiai hatásra bizonyíték. Egy mag, rövid H0 smoke, lokális dominanciájú workload; nem végleges választás. A négy további hosszú csoport egymás után fut. / First matched local H0 smoke passed. REMOTE reduces neural work substantially; ADAPTIVE maintains ALWAYS P95 but has slightly higher modeled cost. No general superiority established; remaining cohorts and missing shared functional gates open.
