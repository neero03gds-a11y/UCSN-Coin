# Technológiai koncepciótanulmány – v0.1

Állapot: aktualizált koncepció; a kutatási kérdések és végleges paraméterek külön jelölve.

Elsődleges technológiai jelöltek és alternatívák, az elfogadott modell alapján.

[Angol változat](../en/05_TECHNOLOGICAL_CONCEPT.md)

## Technológiai kutatási irány – 2026. december 4.

A követelmény önálló, decentralizált, natív gazdasági protokoll, külső általános okosszerződések nélkül. A jelöltek nem igazoltan kompatibilis komponensek.

| Terület | Jelölt / módosítás |
|---|---|
| Kezdeti konszenzus | Bitcoin/Namecoin SHA-256d és AuxPoW; módosítás szükséges |
| Kapacitás | BCH ASERT és ABLA, BIP152; adaptáció és mérés |
| Állapot | UTXO + natív gazdasági állapot; egyedi fejlesztés |
| Párhuzamosság | OpenCBDC és Calvin determinisztikus feldolgozási elvei; decentralizált adaptáció |
| Tárca | HD kulcsok, Schnorr, címadatvédelem; BIP32/340/352 kutatása |
| Hálózat | P2P, BIP324, pruning, Utreexo és állapotszinkron vizsgálata |
| Kollektív kibocsátás | Natív konszenzusfüggvény, készletkorlát, mérföldkövek; egyedi fejlesztés |
| Visszaosztás | Kötegelt, determinisztikus és díjmentes kiosztás; egyedi fejlesztés |
| Hitelesítés | Hitelesített identitás, időszakos bizalmi státusz, rotáció; egyedi fejlesztés |
| Későbbi konszenzus | BFT/VRF és hibrid átmenet vizsgálata; nem elfogadott algoritmus |

A Visa/Mastercard feldolgozási elvei (párhuzamosság, kötegelés, hibatűrés) és az OpenCBDC nyílt kutatási implementációja vizsgálandó. A központi engedélyezés nem vehető át. Az OpenCBDC laboreredményei nem tekinthetők decentralizált UCSN teljesítménymérésnek.

A gazdasági motor külön kezeli a kibocsátást, a tranzakciós díjat, a közösségi jutalékot és puffert, a jogosultságokat és az auditot. A közösségi bizalom nem helyettesíti a független protokollellenőrzést. A hitelesítői kiválasztás és a konszenzusváltás külön biztonsági kutatást igényel.
