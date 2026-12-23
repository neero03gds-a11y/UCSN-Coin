# ECO-R005 – Önkéntes részvétel a visszaosztásban és egyéves felajánlás

**2026. december 23. · PROPOSED · UCSN Wallet és Coin** · [English](../en/2026-12-23_voluntary_redistribution_donation.md) · [Kutatási napló](../README.md)

## Kiinduló kérdés és döntési állapot

Hogyan támogathat a résztvevő rendszeresen segélyszervezeteket és a hálózatot fenntartó bányászokat a neki járó közösségi jutalékrészből? A saját jóváírást követő kézi utalás mellett a Walletben előre megadható rendelkezést javasoljuk. Ez ismételt utalások nélkül is lehetővé tenné a rendszeres segítségnyújtást.

A következő szabályok a 2026. december 24-én pontosított javaslatot írják le. A prototípus jelenlegi működése változatlan. A részvétel és az adott ciklusban ténylegesen járó összeg két külön kérdés.

## Részvétel és közösségi felülvizsgálat

| Tárca állapota | Hogyan jön létre? | Hatás a visszaosztásra |
|---|---|---|
| Semleges | Minden tárca ebből az állapotból indul. | A tárca nyilatkozat nélkül kimarad a visszaosztásból. |
| Résztvevő | A tulajdonos közzéteszi a tárcával digitálisan aláírt részvételi nyilatkozatot a nyilvános főkönyvben. | A közzététellel a tárca belép a visszaosztási rendszerbe. Felajánlás nélkül is részt vehet. |
| Felfüggesztett | Az ügy első érvényes, a gyanút megerősítő negatív szavazatát a hálózat rögzíti. | A visszaosztás kifizetése szünetel. A rendszer a felfüggesztés kezdetétől nyilvántartja az egyébként járó összeget. |
| Kizárt | Csalás gyanúja miatt a közösség felülvizsgálja a részvételt, és szavazással a kizárás mellett dönt. | A tárca kiesik a visszaosztásból. A tulajdonos továbbra is rendelkezik a meglévő egyenlegével, fizethet és fogadhat utalásokat. |

A jelzés önmagában nem függeszt fel. Az első érvényes negatív szavazat akkor is felfüggeszt, ha addig több pozitív voks érkezett. A kizáráshoz közösségi döntés szükséges. A nyilvános nyilvántartásban a tárca azonosítója, a nyilatkozat verziója, a közzététel időpontja és a digitális aláírás szerepelne.

## Egyéves felajánlás a Walletben

**2026. december 24. · Sprintkövetelmények** · [S05 – rögzítés és lekérdezés](../../docs/prototype/SPRINTS.md#eco-r005-records) · [S08 – vétó és elszámolás](../../docs/prototype/SPRINTS.md#eco-r005-settlement) · [Wallet W05.4–7](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/01_OTLETJEGYZEK.md#w05-4)

A résztvevő egy évre rendelkezhet a neki járó közösségi visszaosztásról. A választható arány **25%, 50%, 75% vagy 100%**. A felajánlás önkéntes. Aki nem rendelkezik róla, a teljes járandóságát megtartja. A sprintben ez a négy választható arány váltja fel a korábbi szabad százalékbevitelt.

| Választás | Saját tárca | Kedvezményezettek együtt |
|---|---:|---:|
| Nincs felajánlás | 100% | 0% |
| Egynegyed | 75% | 25% |
| Fele | 50% | 50% |
| Háromnegyed | 25% | 75% |
| Teljes felajánlás | 0% | 100% |

Kedvezményezettként egy vagy több **közösségileg hitelesített segélyszervezet**, illetve a **hálózatot fenntartó bányászok** jelölhetők meg. Megosztáskor a kedvezményezettek együtt kapják a választott részt. A bányászok támogatása külön könyvelendő az alapjutalomtól, az üzemeltetési díjtól és a protokoll szerinti bányászrésztől.

Az érvényes rendelkezést a rendszer minden érintett ciklusban automatikusan alkalmazza, kizárólag a ténylegesen járó összegre. A korábbi egyenleg érintetlen marad. A lejárt rendelkezés alapján több továbbítás nem indul. A részvétel ettől függetlenül megmarad.

A felajánláshoz a tulajdonos külön nyilvános nevet adhat meg. A nyilatkozathoz adott hozzájárulás nem terjed ki a felajánlásra. A név alapból kimarad, csak kifejezett jóváhagyással szerepelhet az aláírt nyilvános adatok között.

## Szokásfigyelés és közösségi vétó

Az algoritmus az ismétlődő főkönyvi mintákat jelezheti. A közösség a jelzés indoklását, az ellenőrizhető eseményeket és az érintett válaszát mérlegeli. A jelzésnek nincs szavazati súlya, és nem eredményez automatikus kizárást.

Az érvényes szavazatok alapján a Wallet mindkét oldal darabszámát és százalékát megjeleníti. A negatív voks a kizárást, a pozitív a részvétel fenntartását támogatja. Szabályosan lezárt szavazáskor **több negatív, mint pozitív voks** eredményez közösségi vétót és kizárást a visszaosztásból. Döntetlennél, pozitív többségnél vagy érvényes szavazat híján nincs kizárás.

## Nyilatkozat névvel vagy név nélkül

A [Wallet W05.4 követelménye](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/01_OTLETJEGYZEK.md#w05-4) szerint a tulajdonos a nyilatkozatot a tárcaazonosítója mellett saját nevével is vállalhatja. Alapértelmezésben a név kimarad. A név közzétételéhez külön jóváhagyás szükséges az aláírás előtt. A név a tárcaazonosítóhoz kapcsolódik, és a főkönyvi előzményben tartósan olvasható maradhat. Az önként megadott név nem bizonyít személyazonosságot, és nem befolyásolja a jogosultságot vagy a visszaosztott összeget.

## Belső értesítés és nyilvános óvás

A [Wallet üzenetei](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/hu/05_SPRINTEK.md#eco-r005-inbox) a címzetteknek szólnak. Az érintett a felfüggesztésről értesítést kap, és a tárcájával aláírt, ügyazonosítóhoz kapcsolt **nyilvános főkönyvi üzenetben** óvást nyújthat be. A közzétételhez külön jóváhagyás szükséges.

Érdemi óvás esetén az ügy szavazói újraértékelhetik saját voksukat. Módosításkor a korábbi szavazat megmarad az előzményben, de csak a legutóbbi érvényes változat számít. Az óvás beadása még nem jelenti az elfogadását.

**Elfogadott óváskor** az adott ügy miatti felfüggesztés megszűnik. A felfüggesztés kezdetétől az egyébként járó teljes közösségi jutalékot visszamenőleg, időszakonként ellenőrizhetően és egyszer kell elszámolni. A már meglévő vagyon, a fizetés és a fogadás a felfüggesztés alatt is elérhető. [Elszámolási próba](../../docs/prototype/SPRINTS.md#eco-r005-appeal)

<a id="eco-r005-declaration"></a>
## Közösségi részvételi nyilatkozat

> E nyilatkozat közzétételével önkéntesen csatlakozom az UCSN közösségi visszaosztási rendszeréhez. Vállalom, hogy annak működésével nem élek vissza.
>
> A nekem járó közösségi visszaosztás 25, 50, 75 vagy 100 százalékát egy évre felajánlhatom az általam választott hitelesített segélyszervezeteknek, a hálózatot fenntartó bányászoknak vagy mindkét csoportnak. A felajánlást külön, névvel vagy név nélkül vállalhatom.
>
> Hozzájárulok, hogy a rendszer a tárcám digitális aláírásával ellátott részvételi nyilatkozatomat nyilvánosan rögzítse. A nevemet csak külön jóváhagyásommal teheti közzé a tárcaazonosítóm mellett. Elfogadom, hogy csalás gyanúja esetén a közösség felülvizsgálhatja a részvételemet, és ha a lezárt szavazáson több érvényes voks támogatja a kizárást, mint a részvétel fenntartását, a tárcám kiesik a visszaosztásból.
>
> Tudomásul veszem, hogy az első érvényes, a gyanút megerősítő szavazat ideiglenesen felfüggeszti a visszaosztási jogosultságomat. Erről a Walletben értesítést kapok. A főkönyvön nyilvános üzenetben óvást nyújthatok be. Érdemi óvásom után a szavazók módosíthatják szavazatukat. Ha az óvásomat elfogadják, a felfüggesztés alatt nekem járó jutalékot visszamenőleg megkapom.

## Nyitott kérdések

- Ki és milyen határidővel állapítja meg az óvás érdemi voltát, illetve elfogadását? Mikor zárul az újraszavazás? Hogyan védjük a résztvevőt az ismétlődő rosszhiszemű felfüggesztésektől?
- Mi legyen a visszatartott összeg sorsa elutasított vagy elmaradt óvás, döntetlen vagy végleges kizárás esetén? Hogyan kezeljük a közben lejárt vagy változott felajánlást és az átfedő ügyeket?
- Mikortól számít az egy év, és hogyan kezeljük a lejáratot átfedő elszámolási ciklust?
- A korábbi tervezet bármikori módosítást és visszavonást engedett a jövőbeli elszámolásokra. Hogyan érvényesüljön ez az egyéves időszak alatt, és hogyan lehet megújítani a felajánlást?
- Az önként megadott néven túl a felajánlás mely részletei nyilvánosak? Mi történik, ha a kedvezményezett elveszíti a hitelesítését?
- Ki szavazhat, mikor zárulhat le egy ügy, kell-e minimális részvétel, és milyen eljárás védi a válaszadás, illetve a felülvizsgálat lehetőségét? A negatív többlet szabálya rögzített.
- Hogyan igazoljuk a jogosult bányászokat, és hogyan oszlik meg köztük a felajánlott rész? Mi a kerekítés szabálya, ha nem egész atom jutna valamelyik címzettnek?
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
