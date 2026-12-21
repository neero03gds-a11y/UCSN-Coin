# Tesztek / Tests

## 2026. december 21. · v2 hálózati mérés

Kilenc teljes node-on mértük az utalások véglegesítését és a tanúsítványok kézbesítését, legfeljebb 100 000 olvasóval. A külön ötugrásos próbában 48 utalásnál követtük a foglalási üzenet és a végleges jóváírás beérkezését. A forgatható 3D ábrán mindkét blokkgráf és a külön T05 útvonalpróba is megtekinthető.

| Anyag | Elérés |
|---|---|
| Mérési módszer és eredménytáblázatok | [Dátumozott jegyzőkönyv](2026-12-21-v2/2026-12-21-meres.md) |
| Interaktív 3D ábra | [A forgatható 3D modell megnyitása (tulajdonosi nézet)](https://ucsn-v2-3d-20261221.gabor02.chatgpt.site) · [Offline változat letöltése (ZIP)](2026-12-21-v2/ucsn-v2-3d-offline.zip?raw=1) |
| Nyers mérési adatok | [Első alapmérés](2026-12-21-v2/results.json) · [Végleges nyugtaidők](2026-12-21-v2/receipt-results.json) · [48 végponti utalás](2026-12-21-v2/diameter-results.json) |
| Gráfok és útvonalesemények | [111 blokk](2026-12-21-v2/receipt-blocks.json) · [129 blokk](2026-12-21-v2/diameter-blocks.json) · [Gyorskapcsolat építése és bontása](2026-12-21-v2/route-events.json) |

## 2026. december 21. · Szakadás a foglalási üzenet után

Az ötugrásos útvonalon 1, 5 és 15 másodpercre leválasztottuk a címzettet. A 18 értékelt utalás mindegyike automatikusan megjelent nála a kapcsolat helyreállása után. A kilenc szigorúan időzített esetben a szakítás minden szavazó véglegesítése előtt megtörtént.

[Jegyzőkönyv és foglalási idők](2026-12-21-v2/szakadas-foglalas-utan.md) · [Nyers adatok, egyenlegek és nyugták](2026-12-21-v2/szakadas-foglalas-utan.json).

## 2026. december 21. · Elforduló Möbius-kommunikációs szerkezet

63 topológiai konfiguráció, 159 forgalmi futás és 3 780 véletlen kiesésminta az FCC v2 kontrollal. Külön tiszta és hibrid Möbius-modellek, azonos él- és továbbítási kapacitással. [Kutatási jegyzőkönyv és nyers eredmények](2026-12-21-mobius/README.md) · [Forgatható offline nézet (ZIP)](2026-12-21-mobius/ucsn-mobius-3d.zip?raw=1).

## 2026. december 21. · Tömör Klein-palack adaptív térfogati hálózata

48 topológia-konfiguráció, 2 880 véletlen kiesésminta és 104 csomagforgalmi futás a v2 és a Möbius hibrid kontrollal. Tetraéderes térfogat, tükröző varrat és ciklusonkénti adaptív szögválasztás. [Kutatási jegyzőkönyv és nyers adatok](2026-12-21-klein/README.md) · [Forgatható 3D/4D vetület (ZIP)](2026-12-21-klein/ucsn-klein-3d.zip?raw=1).
