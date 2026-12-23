# ECO-R005 – Önkéntes részvétel a visszaosztásban és egyéves felajánlás

**2026. december 23. · PROPOSED · UCSN Wallet és Coin** · [English](../en/2026-12-23_voluntary_redistribution_donation.md) · [Kutatási napló](../README.md)

## Kiinduló kérdés és döntési állapot

Hogyan támogathat a résztvevő rendszeresen egy általa választott segélyszervezetet a neki járó közösségi jutalékrészből? A saját jóváírást követő kézi utalás mellett a Walletben előre megadható rendelkezést javasoljuk. Ez ismételt utalások nélkül is lehetővé tenné a rendszeres segítségnyújtást.

A következő szabályok a 2026. december 23-án pontosított javaslatot írják le. A prototípus jelenlegi működése változatlan. A részvétel és az adott ciklusban ténylegesen járó összeg két külön kérdés.

## Részvétel és közösségi felülvizsgálat

| Tárca állapota | Hogyan jön létre? | Hatás a visszaosztásra |
|---|---|---|
| Semleges | Minden tárca ebből az állapotból indul. | A tárca nyilatkozat nélkül kimarad a visszaosztásból. |
| Résztvevő | A tulajdonos közzéteszi a tárcával digitálisan aláírt részvételi nyilatkozatot a nyilvános főkönyvben. | A közzététellel a tárca belép a visszaosztási rendszerbe. Felajánlás nélkül is részt vehet. |
| Kizárt | Csalás gyanúja miatt a közösség felülvizsgálja a részvételt, és szavazással a kizárás mellett dönt. | A tárca kiesik a visszaosztásból. A tulajdonos továbbra is rendelkezik a meglévő egyenlegével, fizethet és fogadhat utalásokat. |

A gyanú felülvizsgálatot indíthat. A kizáráshoz közösségi döntés szükséges. A nyilvános nyilvántartásban a tárca azonosítója, a nyilatkozat verziója, a közzététel időpontja és a digitális aláírás szerepelne.

## Egyéves felajánlás a Walletben

A résztvevő a neki járó közösségi visszaosztás egészét vagy egy részét egy vagy több, a közösség által hitelesített segélyszervezetnek ajánlhatja fel. A Walletben kiválaszthatja a kedvezményezetteket és az arányokat.

**A felajánlás egy évre szól.** Az érvényességi idő alatt a rendszer ciklusonként automatikusan felosztja az adott ciklusban járó összeget. A korábbi egyenleget érintetlenül hagyja. A felajánlás lejártával az adott rendelkezés alapján megszűnik a továbbítás. A tárca részvételét a lejárat önmagában nem érinti.

| Példa | Saját tárca | Segélyszervezetek együtt |
|---|---:|---:|
| Teljes összeg megtartása | 100% | 0% |
| Részleges felajánlás | 75% | 25% |
| Egyenlő megosztás | 50% | 50% |
| Teljes felajánlás | 0% | 100% |

Az arányok példák. Egyéni megosztás is választható lenne. A szervezeteknek jóváírt támogatások a főkönyvben ellenőrizhetők lennének.

## Nyilatkozat névvel vagy név nélkül

A [Wallet W05.4 követelménye](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/66776936414e65f8efb6cadf1f89c8a7f520ba07/docs/hu/01_OTLETJEGYZEK.md#w05-4) szerint a tulajdonos a nyilatkozatot a tárcaazonosítója mellett saját nevével is vállalhatja. Alapértelmezésben a név kimarad. A név közzétételéhez külön jóváhagyás szükséges az aláírás előtt. A név a tárcaazonosítóhoz kapcsolódik, és a főkönyvi előzményben tartósan olvasható maradhat. Az önként megadott név nem bizonyít személyazonosságot, és nem befolyásolja a jogosultságot vagy a visszaosztott összeget.

## Közösségi részvételi nyilatkozat

> E nyilatkozat közzétételével önkéntesen csatlakozom az UCSN közösségi visszaosztási rendszeréhez. Vállalom, hogy annak működésével nem élek vissza.
>
> A részemre járó közösségi jutalékot részben vagy teljes egészében egy évre felajánlhatom az általam kiválasztott, hitelesített segélyszervezetek javára.
>
> Hozzájárulok, hogy a rendszer a tárcám digitális aláírásával ellátott részvételi nyilatkozatomat nyilvánosan rögzítse. A nevemet csak külön jóváhagyásommal teheti közzé a tárcaazonosítóm mellett. Elfogadom, hogy csalás gyanúja esetén a közösség felülvizsgálhatja a részvételemet, és szavazással kizárhatja a tárcámat a visszaosztásból.

## Nyitott kérdések

- Mikortól számít az egy év, és hogyan kezeljük a lejáratot átfedő elszámolási ciklust?
- A korábbi tervezet bármikori módosítást és visszavonást engedett a jövőbeli elszámolásokra. Hogyan érvényesüljön ez az egyéves időszak alatt, és hogyan lehet megújítani a felajánlást?
- A felajánlás mely részletei nyilvánosak? Mi történik, ha a kedvezményezett elveszíti a hitelesítését?
- Ki szavazhat, milyen bizonyíték és mekkora többség szükséges? Hogyan biztosítható a válaszadás, a felülvizsgálat és a többszörös szavazás elleni védelem?
- Mikortól hatályos a kizárás, hogyan érinti a folyamatban lévő elszámolást és a felajánlást, és milyen feltételekkel lehetséges újra részt venni?

## Összevetés az első tanulmánnyal

Az [UCSN filozófiai koncepciótanulmánya](../../docs/hu/01_FILOZOFIA.md) alapján:

| Fejezet | Viszony | Indoklás |
|---|---|---|
| I. 6. Erkölcsi szabadság | Megőrzés | A résztvevő a teljes összeget megtarthatja. A támogatás mértéke nem ad rangot. |
| III. 17. A közösségi visszaosztás díjmentessége | Egyeztetendő | Tisztázni kell, hogyan számolható el a felajánlás a visszaosztáson belül. |
| IV. 19–20. Szabadon választott támogatás és hitelesítés | Kiegészítés | A közösség hitelesítheti a szervezetet, a tulajdonos választja ki a kedvezményezetteket. |
| IV. 22. Átlátható segélyezés | Kiegészítés | A szervezeti jóváírások ellenőrizhetősége mellett külön kérdés az adományozó adatainak védelme. |
| V. 25–27. Önrendelkezés és automatizálás | Megőrzés | A tulajdonos dönt a felajánlásról. A közösségi kizárás nem ad rendelkezési jogot a tárca vagyona felett. |
