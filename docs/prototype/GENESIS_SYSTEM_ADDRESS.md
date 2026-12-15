# W03.12 · Genezishez kötött rendszercím / Genesis-bound system address

2026-12-15 · [Wallet W03.12](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/hu/01_OTLETJEGYZEK.md#w03-12) · [S05](SPRINTS.md#s05) · [Futtatható példa](../../simulations/computational/system_lab/system_address_scenario.json) · [Tesztek](../../simulations/computational/system_lab/test_system_address.py)

A résztvevő a saját laborhálózati konfigurációjából indul. A SHA-256 lenyomat a hálózat nevét, a prototípus változatát, az induló gráf blokkjainak hash-eit, a nyitó tárcaállapotot és a gazdasági konfigurációt köti össze. Ebből külön azonosítóval képződik az előre kiszámítható `ucsn-sys-v1-…` cím. Későbbi blokkok és üzenetek nem változtatják meg. Csatlakozáskor a résztvevő összeveti a hirdetett adatokat a helyi konfigurációból számoltakkal. A szimulált blokkcsomópontok és a konszenzusreplikák megkapják az ellenőrzött címet. A csatlakozási ellenőrzés más kliensből is hívható.

A fizetési címek a prototípusban egész számok. A rendszercím külön szöveges névtérben van, nincs hozzá számla vagy kulcs. A profil üzenetét a profil tulajdonosa, a véleményt a szavazó írja alá. Külön mező a logikai címzett és az érintett tárca. A laborban a profil, az adategyezésről leadott szavazat és a bizalmi szavazat külön adatsor. Mindegyiknek saját sorrendszáma van. Ugyanannak az üzenetnek az ismétlése és a hiányos sorrend elutasítást eredményez. A profilból a közösségi értékelés nem írható át.

A küldő a normál szimulált hálózaton juttatja el az aláírt adatot a három replikához. Ezek függetlenül ellenőrzik. Az előállító a sorosított gráfblokkba helyezi az üzeneteket és az új állapot lenyomatát. A blokk azonosítója is függ ettől a tartalomtól. Minden blokkcsomópont a saját korábbi blokkjai alapján ellenőriz, mielőtt eltárolja a blokkot. Kizárólag rendszerüzenetet tartalmazó blokk is kiadható. A hitelesített naplók visszajátszásából újra előáll a névjegy és a két külön szavazatsor.

A kétblokkos példában az első blokk egy közzétételt, a második profilfrissítést és két szavazatot visz. Mindhárom architektúrában mindkét blokkot 64 csomópont fogadta el. A két profilüzenet együtt 625 bájt, az adathitelesítési szavazat 298 bájt, a bizalmi szavazat 300 bájt a kanonikus aláírt kódolásban. A labor ezt a közzétevőhöz rendeli. A tényleges tárolási, továbbítási és ellenőrzési költség, az UCSN-ben fizetendő tarifa és a végleges szavazói jogosultság Q62/Q66 feladata. A példában nincs pénzbeli adatdíj-terhelés.

## Terhelési próba / Traffic measurement

[15 párosított konfiguráció](../../experiments/system_address/measured.json) · [Mérőprogram](../../experiments/system_address/measure.py). Azonos két fizetési köteg, változatonként kikapcsolt kontroll, csak profil, csak adatszavazat, csak bizalmi szavazat, végül mind együtt. Az egyenlegek, a pénzügyi eredmények és a fizetések sorrendje minden esetben megegyezett az adott változat kontrolljával.

| Minden üzenet együtt, kontrollhoz képest | R2-P9 v1 | R2-P9 v2 | DAG-2 |
|---|---:|---:|---:|
| Többletforgalom a hálózati éleken, bájt | 170 190 | 170 442 | 170 190 |
| Többletidő, szimulált időrés | 18 | 17 | 18 |

The two-batch measurement covers 15 configurations. The table shows additional bytes summed over traversed links and additional simulation ticks. The byte counts include block propagation. Miner energy, physical storage costs, saturation and longer offline catch-up require separate measurements.

## Futtatás / Reproduction

```bash
python -B ucsn.py system_address --variant dag2
python -B experiments/system_address/measure.py measured-run.json
python -B ucsn.py run --scenario simulations/computational/system_lab/system_address_scenario.json --out system-demo
python -B ucsn.py system_address --variant dag2 --peer system-demo/33/dag2/network.json
```

A `network.json` a helyi hálózat leírása. A `rebuild/system_state.json` az ellenőrzött naplókból újraépített állapot. A változatok külön teszthálózatok. Ezek a címek a labor konfigurációjához tartoznak. Az S05 önálló node, az S10 kliensfelület és az éles hálózat induló konfigurációja külön mérföldkő.

Each participant derives its lab system address from its trusted bootstrap configuration and checks peer announcements against that address. Profile publication and updates, data votes and trust votes are owner-signed, separately sequenced data. The signed envelopes and resulting state root are committed in the graph block, validated locally at all 64 block peers and reconstructed on replay. A data-only block needs no payment. Published bytes are accounted to the sender in this lab. An actual UCSN tariff, vote eligibility and production genesis parameters remain open.
