# ECO-R002 – Gazdasági reform

[Díjválasztás](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m01-fee) · [Egyenlegtől független jogosultság](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m05-eligibility) · [Jutalék, aktivitási kibocsátás és szezonhatár](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md#m06-m08-20261215)

Dátum: 2026-12-05 | Állapot: ACCEPTED – integrálásra vár.
[English](../en/2026-12-05_economic_reform.md)

## Gondolatmenet
A tartási díj, büntető díj, tárcakapacitás és rögzített aktivitási küszöb helyett a forgalomból képződő közösségi jövedelem és az időarányos jogosultság került előtérbe. A fizetési kérelem és minimum tranzakciós összeg elvetve: a küldő saját forgalmához mérjük a kedvezmény következményét.

## Elfogadott elvek
- Normál teljes díj 0,50%, benne fenntartás; kedvezményes közösségi jutalék 0,25% plusz fenntartási díj. Utóbbi pontos mértéke nyitott. A pufferből fenntartást nem finanszírozunk.
- Hitelesített jogi személy (vállalkozás, szervezet, állam) tranzakciónként szabadon választhat; kizárólag a kedvezményt választó küldő jogosultsága szünetel. Nincs fizetési kérelem vagy minimum tranzakciós összeg.
- Nincs tartási díj, kapacitáskorlát vagy határon átnyúló felár. Szabad tulajdon, csatlakozás, kilépés; a szabályos forgalom szándékát nem minősítjük.
- Egyenlő, időarányos, díjmentes visszaosztás 30 napos ciklusokban. A korábbi pufferérték-küszöbbel való kapcsolat tisztázandó.
- Kizárás napokban: T = K*N/F, K a kedvezményes utalás, N a tényleges referenciaidőszak (1–365 nap), F a beérkező forgalom, ennek hiányában kimenő forgalom (az aktuális kiadással együtt), UCSN-ben. A két forgalom nem összeadandó. Beérkezéskor az elsődleges referencia váltja fel a másodlagost.
- Új tárca: első jóváírástól, első nap = 1. Ha a 365 napos ablakból mindkét forgalom kifutott, az első új tranzakció új referenciaidőszakot indít. A kizárási idők összeadódnak, nem nullázódnak; korábbi kiosztás nem visszavonandó.
- Példa: 1000 UCSN beérkezés 30 nap alatt, 500 UCSN kedvezményes utalás: 15 nap kizárás.
- Nulla vagy minimális egyenleg és inaktivitás egyidejű, folyamatos 30 napja után a jogosultság szünetel. Újbóli gazdasági részvétellel helyreállhat, ha nincs hátralévő kedvezményes kizárás. A tulajdonjog változatlan. Automatikus visszaosztás nem tulajdonosi aktivitás; az abból származó egyenleg pontos elszámolása nyitott.
- Minimum: [ECO-R003](2026-12-05_kozossegi_referencia.md).

## Összefésülés az első tanulmánnyal – kötelező
Forrás: [01_FILOZOFIA.md](../../docs/hu/01_FILOZOFIA.md), kiinduló commit 0cf265a5a46ff9fa7c0d9848358599163634bb45.
| Fejezet | Kapcsolat | Integráció |
|---|---|---|
| 11. Gazdasági szabadság | Megőrzés és pontosítás | Tulajdon sértetlen; jogosultságszünet nem vagyonelvonás. |
| 12. Rendszerhasználati jutalék | Módosítás | Két díjválasztás; normál teljes díj és kedvezményes közösségi díj elkülönítése. |
| 15. Visszaosztás | Egyeztetendő | Korábbi értékküszöb és 30 napos ciklus kapcsolatának tisztázása. |
| 16. Egyenlő részesedés | Kiegészítés | Egyenlő időegységre azonos jogosultság; kizárási idő. |
| 17. Díjmentes visszaosztás | Megőrzés | Változatlan. |
| Tulajdonosi rendelkezés | Megőrzés | A küldő választ, külső rendelkezés nincs. |
| Kollektív kibocsátás | Egyeztetendő | Véges készlet elve megmarad, arány és görbe nyitott. |

## Nyitott
Fenntartási díj és fedezet; pufferküszöb; időmérés, kerekítés, forgalom elszámolása; adományozói és segélyezési mechanizmus; készlet és kibocsátási görbék. Korábbi kibocsátási változatok nem végleges döntések.
[Integráció](../../decisions/hu/2026-12-05_ECO-R002-R003.md). A docs/ állapotát ez az irat még nem írja felül.

## 2026-12-05 – G09 pontosítás
A korábban nyitottnak jelölt időzítés elfogadott: tárcalétrehozástól számított egyéni 30 napos esedékesség, arányos oszthatóság, maradvány továbbhalmozása. Lásd [konszenzusjegyzék](../../decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md). Az algoritmus részletei nyitottak.
