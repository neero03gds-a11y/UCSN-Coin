# Q17 · CPU-időkeret, elsőbbség és külön út a v2-ben

2026-12-16 · [English](#english) · [Előző terhelési próba](Q17_V2_LOAD.md) · [Ütemező](q17_cpu.py) · [Mérés](q17_cpu_trial.py) · [Adatok](q17_cpu_trial.json)

**Kérdés.** Melyik változat kézbesíti és ellenőrzi a friss részmunkát 120 időrésen belül a korábbi 296 L2 rendszerüzenet mellett, és mennyi időt vesz el a többi üzenettől?

## Bemenet és elszámolás

Az előző v2 nagy terhelésű futásból származik mind a 12 H3-észlelés, az eredeti Q17 kérés és a rendelkezésre álló munkaminták idősora. Magok: 402, 403 és 404, magonként négy ismétlés. A kérdező, a második szomszéd és a pool ugyanaz a három végpont. A CPU-kísérlet csak a kért v2-re vonatkozik. A 85 aláírt utalásbeadás (255 címzettoldali kézbesítés), 15 teljes 64 csomópontos blokkterjesztés és 296 L2 protokollüzenet sorrendje és indítási ideje minden karban egyezik. A terhelés 48 időréssel a Q17 előtt indul. Az elkésett válaszokat és az összes háttérüzenet beérkezését a sorok kiürüléséig követjük. Az eredeti FIFO kontroll minden korábban rögzített mezőjének egyeznie kell az előző mérés fájljával.

A natív csomóponti keret minden változatban 8000 modellezett CPU-munkaegység/időrés. Egy keret küldési vagy fogadási feladata 4000 egység. A kölcsönözhető változat terhelés alatt minden K-adik időrésben egy ilyen feladatot ad a Q17-nek, csomópontonként eltolva. A 3,125%, 6,25%, 12,5%, 25% és 50% rendre K=16, 8, 4, 2 és 1. Ha csak az egyik sorban van feladat, az megkapja az összes rendelkezésre álló időt. A fenntartás az oda- és visszaút minden Q17-keretének küldésére, továbbítására és fogadására egyaránt érvényes.

A szigorú Q17-elsőbbség a Q17 feladatait veszi előre. A teljes SYSTEM-elsőbbség a fizetési egyeztetést is előreveszi, a rendszerosztályon belül érkezési sorrenddel. A külön út próbája szándékosan kedvező ellenpróba: mindkét szakaszon közvetlen, külön portú, irányonként egy keret/időrés sebességű kapcsolatot ad a Q17-nek, a köztes relék elmaradnak. A végponti CPU az eredeti FIFO marad. Ez a változat többlet-hálózati erőforrást kap; költségazonos kiépítést nem modellez.

## Q17 és a többi üzenet

| Szabály | Időben | Q17 medián / max. | Utalási kézbesítés Δ | L2 kézbesítés Δ | Teljes blokkterjesztés Δ |
|---|---:|---:|---:|---:|---:|
| FIFO kontroll | 0/12 | – | +0,000 | +0,000 | +0,000 |
| 3,125% fenntartás | 0/12 | 148 / 164 | +0,964 | +1,090 | +0,117 |
| 6,25% fenntartás | 12/12 | 81 / 104 | +1,085 | +1,332 | +0,067 |
| 12,5% fenntartás | 12/12 | 58 / 96 | +1,140 | +1,354 | +0,133 |
| 25% fenntartás | 12/12 | 49 / 84 | +1,187 | +1,335 | +0,150 |
| 50% fenntartás | 12/12 | 41,5 / 79 | +1,170 | +1,324 | +0,050 |
| Csak Q17 elsőbbsége | 12/12 | 39,5 / 78 | +1,177 | +1,338 | +0,150 |
| Minden SYSTEM elsőbbsége | 12/12 | 43 / 87 | +46,409 | -83,292 | +17,467 |
| Saját közvetlen út, FIFO CPU | 0/12 | – | +0,010 | -0,009 | +0,117 |

A válaszidő az első kérés feladásától a válasz fogadói ellenőrzéséig tart. A medián és a maximum az összes beérkezett válaszra vonatkozik, az elkésettekre is. A háttérforgalom oszlopaiban az azonos azonosítású kézbesítések FIFO-hoz viszonyított átlagos késésváltozása szerepel időrésben. A negatív előjel gyorsulást jelent. A USER mérési pont az utalási kérelem kézbesítése a három címzett egyikén, az L2 mérés az egyes protokollüzenet kézbesítése, a blokk mérési pontja az utolsó keret beérkezése az egész 64 csomópontos terjesztésben. A USER késés nem teljes pénzügyi véglegességi idő. A p95, legrosszabb egyedi változás, mintaszám és a kiürülés a JSON-ban található. A sikeresen válaszoló karok a visszaút munkáját is végzik; a FIFO kontrollban ez a válasz a határidőig el sem indul.

**A 6,25% volt a legkisebb kipróbált keret, amellyel mind a 12 válasz beért.** A legkisebb tartalék 16 időrés. A 3,125%-os próbában mind a 12 válasz érvényesen, de késve érkezett. A 6,25%-os karnál az átlagos késésnövekedés az utalásoknál 1,47%, az L2-nél 1,50%, a teljes blokkterjesztésnél 0,015%. Az egyenként párosított késéskülönbségek 95. percentilise ugyanezekre 3, 5 és 1 időrés; maximuma 8, 11 és 1. Az összes sor kiürülése egyetlen futásban sem tolódott egy időrésnél többet.

A kizárólag Q17-nek adott szigorú elsőbbséggel a medián 39,5, a maximum 78 időrés lett. Egyetlen próbakérés mellett az L2 átlagos többletkésése 1,34 időrés, a 6,25%-os karnál 1,33. Az összes SYSTEM feladat közös elsőbbsége gyorsította a fizetési egyeztetést, viszont az utalási kérelem kézbesítésének átlagos ideje 63,0%-kal, a teljes blokkterjesztésé 3,86%-kal nőtt. A saját közvetlen út változatlan FIFO processzorral egyetlen időben kapott választ sem eredményezett. A Q17-hez a mért terhelésen elegendő a célzott CPU-keret; általános üzenetrangsorolást vagy új útvonalat ez az eredmény nem indokol.

**Hatókör.** Egy Q17 próba indult epizódonként. A sok egyidejű, különböző poolra vonatkozó gyanút, a tartós Q17-áradatot, a hardveres kriptográfia idejét és az éles hálózati késést a mérés nem tartalmazza. A háttér egy elfogadott blokk és hitelesített bemenetek szállítási visszajátszása. A külön CPU-szabály a kutatási futtató beállítása. A prototípus alapértelmezett szolgáltatása továbbra is az eredeti FIFO.

```bash
python -B ucsn.py q17_cpu > cpu-results.json
python -B -m unittest discover -s experiments/mining -p 'test_q17*.py'
```

<a id="english"></a>

## English

The v2 experiment reuses the 12 archived H3 triggers and the same mixed background of 296 payment-protocol messages, 85 signed transfer submissions to three receivers each, and 15 complete block multicasts. The native FIFO arm must reproduce the archived results before comparing alternatives. Node CPU capacity and per-frame debit stay fixed. Five borrowable reservations, Q17-first scheduling, all-SYSTEM-first scheduling and an optimistic private direct route are compared with FIFO. The private network adds direct link and port capacity while retaining the original endpoint CPU queues. End-to-end timing includes the wait for post-request mining work. The table gives on-time replies, arrival latency, and mean paired delivery-time changes for USER, L2, and whole-block dissemination. The JSON includes distribution tails. This is a fixed-topology simulation with one probe per episode. Strict priority's impact under sustained probe arrivals remains unmeasured.
