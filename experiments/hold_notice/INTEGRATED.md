# S01 · Foglalási értesítés a közös futtatóban / Integrated hold notices

2026-12-15 · [Sprint](../../docs/prototype/SPRINTS.md#s01) · [Próbák / Test driver](integrated.py) · [Mérési adatok / Results](integrated.json)

A `--notice-state` bekapcsolja az értesítést a rendes `ucsn.py run` parancsban. Az eredeti kontroll alapértelmezés marad. A közös futtató ugyanabból a tartós foglalási tanúsítványból indítja a közvetlen értesítést és a terhelést. Bármelyik replika továbbléphet a saját bizonyítékából. A fogadó külön ellenőrzi a kötegre és a foglalásra adott szavazatokat, a várt sorrendi gyökeret, a tulajdonosi aláírást, a címzettet és az összeget. A tárolási nyugta a fogadó adatbázisának sikeres írása után készül. Azonos foglaláshoz a különböző érvényes szavazatpárok ugyanazt a nyugtázandó azonosítót adják.

A megszakított folyamat új indításakor a futtató beolvassa a mentett köteget, folytatja a befejezetlen szavazási köröket, és a hiányzó lépéseket ütemezi. A hiteles nyugtát is visszaolvassa. Nyugtahiánykor a közös labor előbb közvetlen úton, utána élfüggetlen tartalékúton próbál kézbesíteni. Újraindításkor ellenőrzi a végleges jóváírást igazoló, határozatképes számú résztvevő által aláírt ellenőrzőpontot. Ha ez megvan, a foglalási értesítés újraküldése lezárul. A kész jóváírást a tárcareplika tartós állapotában felismeri. A parancs új auditkimenetet készít, a korábbi kimenet megmarad.

| Igazolt próba | Eredmény |
|---|---|
| Kikapcsolt kontroll, normál kézbesítés, első út elvesztése, nyugta elvesztése, mindkét út elvesztése | 5 × 3 konfiguráció. Mindegyikben egy jóváírás és egy fedezethiányos elutasítás. |
| Folyamat megszakítása öt helyen | 15/15. A foglalási tanúsítvány mentése után, a két feladat indításakor, a fogadói mentés után, jóváírási körben és a blokk kiadása előtt. A helyreállítási próbák tiltják az új tulajdonosi aláírást. |
| Első értesítő kiesése az igazolt indítás után | 3/3. Három kötegben változatonként hat teljesítés, három elutasítás. A replikák felzárkóztak. A tartós fogadói bizonyíték és a másik replika bizonyítéka versengve érkezett. |
| Kész pénzügyi állapot újbóli megnyitása | A közvetlenül nyugtázott és a két úton elveszett esetben változatonként két további visszajátszás. Mindkét esetben nulla újraküldés és egy igazolt jóváírás. A két úton elveszett értesítéshez nulla tárolási nyugta tartozik. Az egyenleg mindkét esetben egyezik a kontrollal. |

**Elfogadott döntés (Q03/Q05).** A visszatérő tárca a saját azonosítójával lekérheti az igazolt jóváírást akkor is, ha a foglalási értesítés sosem érkezett meg. A hálózat lezárhatja a korábbi értesítés újraküldését. A `confirmed_credits` a Coin-oldali lekérdezés. A lezárás nem igazol utólagos kézbesítést. A foglalási bizonyíték megőrzési ideje külön kérdés.

**Hatókör.** Egyfolyamatos, nyilvános tesztkulcsos modell, ép tartós adatbázisok, ismert előző sorrendi gyökér. A leállított programot a teszt indítja el újra. Az audit a korábbi blokkokat is újraépíti. A teszt nem szolgáltatásfelügyelő, nem vizsgál külső hálózaton ismételt blokkkiadást vagy elveszett tartós adatból történő visszaállítást. Folyamatos, átfedő 720 kéréses terhelés az S02 része. A Wallet alkalmazás külön fejlesztés.

## Reproduction

Python 3.12 · NetworkX 3.4.2 · from the repository root. Start in fresh directories. Repeat the last command to reopen the same signed settlement state and write another audit.

```bash
python -B experiments/hold_notice/integrated.py s01-evidence
python -B ucsn.py suite --out s01-control
python -B ucsn.py run --dag8 --notice-state s01-state --out s01-audit
```

The optional shared runner reuses the certified hold as the durable intent for notification and settlement. The recipient validates the signed request, certified batch and hold using the expected order chain, persists the receipt, then acknowledges it. All three variants matched their financial controls in five delivery cases, five process cuts and a notifier outage after launch. Reopening an acknowledged transfer suppressed retransmission. After loss on both paths, the returning recipient could read final credit by wallet ID, with zero hold retransmissions and zero hold receipts. This exercises intact stores and lab finality. Accepted policy: certified final credit retires the earlier hold notice. Proof retention is separate. Continuous-load recovery is tracked in S02.
