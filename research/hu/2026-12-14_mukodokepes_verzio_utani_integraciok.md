# POST-R001 – Kommunikáció és külső pénzügyi integráció

Dátum: 2026-12-14 | Állapot: PROPOSED – későbbi kutatás, halasztva a működőképes UCSN-verzió elkészüléséig.
[English](../en/2026-12-14_post_working_version_integrations.md)

## Döntés a sorrendről

A projektgazda kifejezett utasítása szerint e két kutatási irány csak a működőképes UCSN-verzió elkészülése után kerülhet napirendre. Nem része az aktuális teljes rendszerintegrációnak vagy az I7 egyszerűsítésnek, nem előfeltétele a működőképes verziónak, és nem indít új fejlesztési feladatot most.

## 1. Decentralizált kommunikáció

A külön logikai útvonalkezelésből kiindulva vizsgálandó egy önálló felhasználói kommunikációs csatorna a közös fizikai hálózaton. Alternatívák: közös fizikai infrastruktúra eltérő logikai útvonalakkal, illetve elkülönített kommunikációs infrastruktúra. A cél a pénzügyi tranzakcióktól és konszenzustól független üzenetküldés, lehetőleg láncon kívüli továbbítással, végpontok közötti titkosítással és elkülönített kommunikációs kulcsokkal. A pénzügyi konszenzus és blokkterjesztés teljesítménye, erőforráskerete és működési elsőbbsége megőrzendő. Nyitott: protokoll, címzés, kézbesítés, tárolás, kapacitás, prioritás és mérhető hálózati hatás.

## 2. Revolut és más pénzügyi szolgáltatók

Vizsgálandó egy nyílt, szolgáltatófüggetlen UCSN API/SDK, amely külső pénzügyi alkalmazásokban natív UCSN-tárca létrehozását vagy meglévő tárca csatlakoztatását és tulajdonosi jóváhagyással végzett tranzakciókat támogathat. A Revolut első lehetséges integrációs példa, nem igazolt támogatás vagy partnerség. Alternatívák: saját kulcskezelésű beágyazott tárca, külső tárca csatlakoztatása, fiat/kripto átváltási interfész. A felhasználó pénzügyi önrendelkezése, az egységes jogosultsági szabályok és az UCSN konszenzusának függetlensége megőrzendő. Nyitott: szolgáltatói együttműködés és tényleges API-támogatás, kulcskezelés, átváltás és likviditás, jogi megfelelés, interoperabilitás. A szolgáltató nem kap külön konszenzusjogot.

## Összefésülés az első tanulmánnyal

[Filozófiai koncepció](../../docs/hu/01_FILOZOFIA.md)

| Fejezet | Művelet | Indoklás |
|---|---|---|
| 1–3, 21, 25–27 | Megőrzés | Szuverenitás, egyenlő részvétel, tulajdonosi rendelkezés és jóváhagyás. |
| 4–5, 24, 30 | Kiegészítés | Decentralizált kommunikáció és nyílt interoperabilitás kutatása. |
| 7, 20, 22, 36 | Egyeztetendő | Bizalom, önkéntes identitás, kommunikációs titkosság és pénzügyi átláthatóság elkülönítése. |
| 10, 28–29 | Megőrzés | Pénzügyi alapműködés, egyszerűség, autonómia és erőforrás-hatékonyság elsőbbsége. |

A két irány kutatási lehetőség, nem elfogadott protokollmódosítás. Az aktuális fejlesztési és mérési terv változatlan.
