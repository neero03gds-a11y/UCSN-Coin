# New York–Sydney · igazolt foglalás és jóváírás hosszú v2 útvonalakon

2026. december 21. A mérést önálló v2 node-okkal végeztük egy Linux-gépen. Minden node külön folyamatot, adatbázist, TCP-végpontot és saját ellenőrzést kapott. Három valódi szavazó a küldő oldalán helyezkedett el. A beadó node és a fogadó teljes node között a táblázat szerinti számú UCSN-kapcsolat volt sorba kötve. Végpontonként az aláírt utalás beadásának kezdetétől mértük az eltelt időt. A teszt sorban, egyenként indította az utalásokat. Az elfogadást minden esetben a fogadó tényleges egyenlege, végleges nyugtája és a node-ok egyező állapota igazolta.

| UCSN-ugrás | Teljes node | Beállított teljes RTT (ms) | Utalás és végső lezárási magasság | Korai foglalási jelzések | Korai jelzés mediánja (s) | Első foglalási bizonyíték mediánja (s) | Végleges jóváírás mediánja (s) | Jóváírás p95 (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 7 | 0 | 5 | 5/5 | 0,411 | 0,404 | 0,613 | 0,812 |
| 4 | 7 | 188 | 5 | 3/5 | 0,852 | 0,846 | 1,124 | 1,354 |
| 16 | 19 | 188 | 5 | 2/5 | 2,356 | 2,430 | 2,457 | 2,666 |
| 32 | 35 | 188 | 5 | 4/5 | 4,096 | 4,146 | 4,580 | 5,935 |
| 64 | 67 | 188 | 5 | 3/5 | 7,466 | 7,452 | 8,134 | 9,532 |
| 1 | 4 | 188 | 24 | 4/24 | 0,169 | 0,560 | 0,565 | 0,772 |
| 64 | 67 | 188 | 24 | 14/24 | 8,017 | 8,032 | 8,433 | 9,961 |

A korai jelzés ideje csak azokat az eseteket tartalmazza, amelyekben a fogadó a jóváírás előtt külön ellenőrzött foglalási választ kapott. Az első foglalási bizonyíték minden utalásnál mérhető, akkor is, amikor először a végleges csomagban jelenik meg. A végleges jóváírás időpontját a fogadó node a főkönyv frissítése után rögzítette. A külön nyugtaellenőrzés ideje minden egyedi mintában megtalálható. Az ötös mintában a legközelebbi felső rang alapján számított p95 a maximum. A 24 mintás két sor külön futásból származik.

## A földrajzi útvonal modellje

A New Yorkból Sydney-be futott RIPE Atlas 23213129 mérés végponti válasza körülbelül 188 ms volt. Ebből választottuk a 188 ms-os teljes oda-vissza időköltséget, amelyet egyenletesen osztottunk el az UCSN-kapcsolatokon. Mindegyik kapcsolat a kérés és a válasz irányában is a teljes RTT osztva az ugrásszám kétszeresével késleltetést kapott. A nullás kontrollban is ugyanaz a TCP-közvetítő futott. A node-ok saját feldolgozása, lemezes naplózása és egymást követő lekérdezései ennek az időnek a tetejére kerülnek. A modell helyi szavazói kvórumot, egyetlen útvonalat és hibamentes átvitelt használ. A valós adatlánc torlódását, csomagvesztését, az internetkapcsolat felépítését vagy egy kontinensek között elosztott szavazás idejét külön kell mérni. [RIPE Atlas, nyers traceroute](https://atlas.ripe.net/api/v2/measurements/23213129/results/?probe_ids=6946&start=1797834820&stop=1797834822)

## Két távoli szavazóval megismételt 24 utalás

A további két próbában a küldő oldalán egy szavazó volt. Mindkét másik szavazó saját, 188 ms RTT-jű kapcsolaton érte el a küldő node-ot, így a foglaláshoz és a véglegesítéshez a távoli szavazók közül legalább egynek részt kellett vennie. A címzett útvonala mindkét esetben összesen 188 ms beállított RTT-t kapott. Mind a 48 utalás véglegesedett és a fogadó egyenlege a várt összeggel nőtt. Minden node azonos állapottal zárt a 24. magasságon.

| UCSN-ugrás | Teljes node | Korai jelzés | Korai jelzés mediánja (s) | Első bizonyíték mediánja (s) | Végleges jóváírás mediánja (s) | Jóváírás p95 (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 24/24 | 0,564 | 0,560 | 1,354 | 1,368 |
| 64 | 67 | 15/24 | 8,584 | 8,587 | 9,060 | 12,138 |

```sh
python -B experiments/testnet/reader_scale/long_route.py --cases 1:188 64:188 --remote-voter-rtt 188 --count 24 --out remote.json
```

[Mérőprogram távoli szavazókhoz](https://github.com/neero03gds-a11y/UCSN-Coin/blob/48e6ac266f717fd1e46d59e27a78098b514e236e/experiments/testnet/reader_scale/long_route.py) · [Távoli szavazós próba nyers adatai](new-york-sydney-remote-voters.json)

## Mastercard-összevetés

A vásárló szempontjából a terminál jóváhagyási válasza áll legközelebb egy igazolt UCSN-foglalási üzenethez. A végleges, elkölthető UCSN-jóváíráshoz a kereskedő számára elérhető pénzt érdemes mérni. A Mastercard az engedélyezést, a clearinget és az elszámolást külön műveletként kezeli. A tesztben nem futott Mastercard-fizetés. Az összevetéshez mindkét oldalon azonos indítási esemény, fogadói végpont, terhelési profil és késleltetési eloszlás szükséges. A mobil rendszerértesítés további, külön útvonal, melynek ideje nem része a fenti táblázatnak. [Mastercard Switching](https://www.mastercard.com/eea/switching-services/our-technology/transaction.html)

## Ismétlés

A node Python-függőségeinek telepítése után a prototípus repójából:

```sh
python -B experiments/testnet/reader_scale/long_route.py --out sweep.json
python -B experiments/testnet/reader_scale/long_route.py --cases 1:188 64:188 --count 24 --out repeat.json
```

[Mérőprogram](https://github.com/neero03gds-a11y/UCSN-Coin/blob/e3dc7f1661b4e7dd277ef407f876953923590915/experiments/testnet/reader_scale/long_route.py) · [Ötlépéses méréssor nyers adatai](new-york-sydney-sweep.json) · [A 24 utalásos mérések nyers adatai](new-york-sydney-24.json)
