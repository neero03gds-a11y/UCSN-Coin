# POST-R001 – Kommunikáció és külső pénzügyi integráció

Dátum: 2026-12-14 | Állapot: PROPOSED – későbbi kutatás, halasztva a működőképes UCSN-verzió elkészüléséig.
[English](../en/2026-12-14_post_working_version_integrations.md)

## Döntés a sorrendről

A projektgazda kifejezett utasítása szerint e két kutatási irány csak a működőképes UCSN-verzió elkészülése után kerülhet napirendre. Nem része az aktuális teljes rendszerintegrációnak vagy az I7 egyszerűsítésnek, nem előfeltétele a működőképes verziónak, és nem indít új fejlesztési feladatot most.

## 1. Decentralizált kommunikáció

A külön logikai útvonalkezelésből kiindulva vizsgálandó egy önálló felhasználói kommunikációs csatorna a közös fizikai hálózaton. Alternatívák: közös fizikai infrastruktúra eltérő logikai útvonalakkal, illetve elkülönített kommunikációs infrastruktúra. A cél a pénzügyi tranzakcióktól és konszenzustól független üzenetküldés, lehetőleg láncon kívüli továbbítással, végpontok közötti titkosítással és elkülönített kommunikációs kulcsokkal. A pénzügyi konszenzus és blokkterjesztés teljesítménye, erőforráskerete és működési elsőbbsége megőrzendő. Nyitott: protokoll, címzés, kézbesítés, tárolás, kapacitás, prioritás és mérhető hálózati hatás.

## 2. Revolut és más pénzügyi szolgáltatók

Vizsgálandó egy nyílt, szolgáltatófüggetlen UCSN API/SDK, amely külső pénzügyi alkalmazásokban natív UCSN-tárca létrehozását vagy meglévő tárca csatlakoztatását és tulajdonosi jóváhagyással végzett tranzakciókat támogathat. A Revolut első lehetséges integrációs példa, nem igazolt támogatás vagy partnerség. Alternatívák: saját kulcskezelésű beágyazott tárca, külső tárca csatlakoztatása, fiat/kripto átváltási interfész. A felhasználó pénzügyi önrendelkezése, az egységes jogosultsági szabályok és az UCSN konszenzusának függetlensége megőrzendő. Nyitott: szolgáltatói együttműködés és tényleges API-támogatás, kulcskezelés, átváltás és likviditás, jogi megfelelés, interoperabilitás. A szolgáltató nem kap külön konszenzusjogot.

### 2.1. Önálló UCSN-tárca összekapcsolása külső bankszámlával

A natív Revolut-alkalmazáson belüli tárcatámogatás mellett külön integrációs irány az önálló UCSN-tárca API-alapú összekapcsolása a felhasználó meglévő Revolut-számlájával. Ez nem igényli szükségszerűen az UCSN-tárca Revolut alkalmazáson belüli megjelenítését. Az UCSN saját tárcaalkalmazásából kezdeményezhető lenne a felhasználó által jóváhagyott fiat fizetés, valamint megfelelő átváltási szolgáltatás esetén az UCSN vásárlása és visszaváltása.

Két eltérő funkció vizsgálandó:

| Interfész | Rendeltetés | Előfeltétel |
|---|---|---|
| Open Banking API | Bankszámla- és tranzakciós információk, felhasználó által jóváhagyott fizetéskezdeményezés | Az adott régió szerinti szabályozott TPP-hozzáférés vagy jogosult partner, megfelelő tanúsítvány és hozzájárulás |
| Crypto Ramp API | Fiat–kripto vásárlás és visszaváltás, árfolyamajánlat és megbízási állapot | Partneri jóváhagyás, támogatott eszköz és hálózat, megfelelő likviditás és regionális elérhetőség |

Az Open Banking önmagában nem vált át fiat pénzt UCSN-re. A közvetlen UCSN-vásárláshoz és visszaváltáshoz a szolgáltató UCSN-támogatása vagy külön, megfelelő jogosultságú köztes átváltási szolgáltató szükséges. A Revolut Crypto Ramp szolgáltatása nem jelent jelenlegi UCSN-támogatást vagy létrejött partnerséget.

### 2.2. Javasolt kapcsolati modell és tárcainterfész

```mermaid
flowchart LR
    R["Revolut / más bankszámla"] <-->|"Jóváhagyott fiat fizetés"| A["Open Banking / fizetési interfész"]
    A <--> C["Átváltási szolgáltatás és likviditás"]
    C <-->|"Támogatott hálózati átutalás"| W["Saját UCSN-tárca"]
    W <-->|"Tulajdonosi aláírás"| N["Decentralizált UCSN-hálózat"]
```

A működőképes alapverzió elkészülése után vizsgálandó egy szolgáltatófüggetlen, dokumentált UCSN tárca-API és SDK kialakítása. Lehetséges funkciók: tárcacím kezelése, egyenleg és tranzakciós előzmények lekérése, tranzakció előkészítése, helyi tulajdonosi aláírás, beküldés és visszaigazolás, átváltási megbízás állapotának lekérése. A privát kulcs nem kerül át a külső pénzügyi szolgáltatóhoz; az integráció nem ad önálló rendelkezési vagy konszenzusjogot a szolgáltatónak. A közösségi jogosultságot az UCSN saját egységes szabályai határozzák meg.

Kutatandó a közvetlen és köztes szolgáltatón keresztüli átváltás, a fizetési és hálózati teljesítés összehangolása, az eltérő megbízási állapotok, az elszámolás, a regionális és jogi megfelelés, valamint a szolgáltatófüggetlen adapterek alkalmazhatósága. Az API-k pontos specifikációja és a partneri feltételek a későbbi kutatás során ellenőrizendők. Az integráció megvalósítása változatlanul a működőképes UCSN-verzió utáni feladat.

**Hivatalos kiinduló források (2026-12-14):** [Open Banking API](https://developer.revolut.com/docs/api/open-banking), [hozzáférési feltételek](https://developer.revolut.com/docs/guides/build-banking-apps/introduction-to-the-open-banking-api/who-can-access-the-api), [Crypto Ramp API](https://developer.revolut.com/docs/api/crypto-ramp), [partneri integráció](https://developer.revolut.com/docs/guides/crypto-ramp/get-started/integrate-with-revolut-ramp).

<a id="provider-api-extensibility"></a>

### 2.3. Szolgáltatófüggetlen API-bővíthetőség (2026-12-15)

ACCEPTED design requirement – projektgazdai pontosítás, összhangban az [UCSN-Wallet W09.1 követelménnyel](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w091--külső-szolgáltatói-api-k-és-interoperabilitás). A tárca és a kapcsolódó interfészek kialakítása tegye lehetővé más szolgáltatók opcionális, API-alapú csatlakozását, szolgáltatófüggetlenül. Javasolt a közös, verziózott UCSN API/SDK és elkülönített adapterek: a tárca elérhessen külső szolgáltatásokat, külső alkalmazások pedig külön engedélyezett UCSN-funkciókat. Például pénzügyi, kereskedői és könyvelési szolgáltatások. A felhasználói hozzáférés célhoz kötött, visszavonható; a privát kulcs és a rendelkezési jog a tulajdonosnál marad, szolgáltató nem kap konszenzusjogot. Az alapműködés és a konszenzus nem függhet ezektől az opcionális kapcsolatoktól.

Ez architekturális bővíthetőségi követelmény, nem konkrét API-szabvány, igazolt partnerkapcsolat vagy új implementációs feladat. A konkrét szolgáltatói integrációs kutatás és fejlesztés továbbra is csak a működőképes alapverzió után, a POST-R001 sorrend szerint történhet.

## Összefésülés az első tanulmánnyal

[Filozófiai koncepció](../../docs/hu/01_FILOZOFIA.md)

| Fejezet | Művelet | Indoklás |
|---|---|---|
| 1–3, 21, 25–27 | Megőrzés | Szuverenitás, egyenlő részvétel, tulajdonosi rendelkezés és jóváhagyás. |
| 4–5, 24, 30 | Kiegészítés | Decentralizált kommunikáció és nyílt interoperabilitás kutatása. |
| 7, 20, 22, 36 | Egyeztetendő | Bizalom, önkéntes identitás, kommunikációs titkosság és pénzügyi átláthatóság elkülönítése. |
| 10, 28–29 | Megőrzés | Pénzügyi alapműködés, egyszerűség, autonómia és erőforrás-hatékonyság elsőbbsége. |

A két irány kutatási lehetőség, nem elfogadott protokollmódosítás. Az aktuális fejlesztési és mérési terv változatlan.
