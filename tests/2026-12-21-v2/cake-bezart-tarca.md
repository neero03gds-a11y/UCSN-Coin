# Bezárt Cake tárca · foglalási rendszerértesítés

2026. december 21. · Egy 1 000 000 atomos (0,01 UCSN) utalás a címzett tárcafolyamatának leállása után. A feladó ténylegesen aláírta és beadta az utalást. A címzett saját közvetítője ellenőrizte a node és a szavazók igazolását, majd egy foglalási értesítést készített. A folyamaton kívüli szolgáltatásnak csak a címzett nyilvános azonosítójára, a node profiljára és az értesítési regisztrációra van szüksége.

| Próba | Eredmény |
|---|---|
| Leállított címzetti folyamat, működő v2 node-ok, helyi értesítési kimenet | Egy foglalási jelzés. A szöveges tesztkimenet ezen a lépcsőn az APNs-adaptert helyettesítette. |
| Ismételt beadás a véglegesítés után | Ugyanaz a végleges nyugta. |
| Új címzetti folyamat, ugyanaz a titkosított tárcatár | 1 000 000 atom végleges egyenleg, 0 atom függő beérkezés, egyetlen bejövő tétel az 1. magasságon. |
| Teljes helyi Cake-integrációs tesztcsomag | 10/10 sikeres. A statikus elemző nem jelzett hibát. |
| iOS rendszerértesítés, elkülönített Cake UCSN-felület az iPhone-szimulátoron | Sikeres. A címzett folyamata leállt. Újraindításkor az iOS egyetlen kézbesített jelzést adott vissza az utalás azonosítójával. A felület egy jóváírást és 0,01 UCSN végleges egyenleget mutatott. [iOS mérési adatok](cake-bezart-tarca-ios.json) · [Kézbesítési próba](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/runs/50883663598/job/157061533174) |
| Fizikai iPhone, Apple-szervereken át történő kézbesítés | Ehhez az alkalmazáshoz jogosult APNs szolgáltatói tanúsítvány, megfelelően aláírt alkalmazás és regisztrált készülék szükséges. Ezt a próbát a helyi eredmény nem fedi le. |

A sikeres elkülönített iPhone-cél a Cake tényleges UCSN nézetét, tárcatárát, natív értesítési csatornáját és egy műszerezett belépési pontot használ. A teljes Cake alkalmazást külön munkafolyamat építi és ellenőrzi. A tárca a szimulátorban hozza létre a próbatárcatárat. A teszt ellenőrzi a folyamat leállását, a natív rendszernek átadja a tényleges foglalásból létrehozott értesítést, majd újraindításkor lekéri az iOS által kézbesített jelzések azonosítóit. Az újranyitott Cake-felületen ugyanannak a fizetésnek az egyetlen jóváírása a siker feltétele. A szimulátorban a rendszerengedély előzetesen engedélyezett, a készüléktoken és az Apple internetes szolgáltatója helyett a szimulátor helyi push útvonala működik.

[Helyi mérési adatok](cake-bezart-tarca-local.json) · [iPhone-szimulátoros futás](https://github.com/neero03gds-a11y/UCSN-Wallet/actions/runs/50883663598) · [Regisztráció és közvetítő beállítása](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/f80b8074e23b4dca8742ebd138244800e1dcbc46/integration/cake/push/README.md) · [Megismételhető teszt](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/f80b8074e23b4dca8742ebd138244800e1dcbc46/integration/cake/checks/closed_alert/trial.py)
