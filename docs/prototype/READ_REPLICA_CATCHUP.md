# S02 / Q62 · Offline olvasó felzárkózása / Read replica catch-up

[Próba / Driver](../../experiments/system_address/catchup.py) · [Eredmények / Results](../../experiments/system_address/catchup.json) · [Sprint](SPRINTS.md#s02)

Három prototípus × online vagy visszatérő olvasó × három lekérdezési ütem. Mind a 18 futás azonos kilenc fizetési kérést dolgozott fel három kötegben. Kötegenként ugyanazt a nyilvános profilt frissítettük és kétféle szavazatot adtunk le. A harmadik köteg első igazolt foglalásakor indult a lekérdezési terhelés. A visszatérő megfigyelő ekkor kezdte kérni a két kihagyott, aláírt gráfblokkot. Minden blokkért a meglévő hálózaton kért és kapott választ, a saját megelőző állapotából ellenőrizte és SQLite-ba írta. A harmadik blokkot megjelenése után követte. A futtató végül mindhárom tárolt blokkot bájtról bájtra összevetette a forrással.

A quiet kontrollban nincs lekérdezés. A steady terhelésnél három időrésenként egy, a burst esetben időrésenként három kérés indul. A két terhelt esetben egyaránt 720 névjegylekérést küldtünk, mindegyikre pontosan egy válasz érkezett. A válasz a kérés kiszolgálásakor helyben elérhető névjegyet mutatja. A megfigyelő felzárkózása közben ez lehet üres vagy korábbi változat. A nyers adatokban a profile_counts sorrendje: nincs profil, első, második, harmadik verzió.

| Változat | Terhelés | Két blokk felzárkózása | Lekérdezési P95 | Utolsó beküldéstől utolsó válaszig | A harmadik köteg két jóváírása az indulástól |
|---|---|---:|---:|---:|---|
| r2_v1 | quiet | 35 | – | 0 | 143, 416 |
| r2_v1 | steady | 39 | 3 | 2 | 145, 421 |
| r2_v1 | burst | 381 | 495 | 502 | 812, 1085 |
| r2_v2 | quiet | 38 | – | 0 | 79, 204 |
| r2_v2 | steady | 43 | 3 | 2 | 84, 210 |
| r2_v2 | burst | 436 | 495 | 502 | 775, 900 |
| dag2 | quiet | 35 | – | 0 | 143, 416 |
| dag2 | steady | 39 | 3 | 2 | 145, 421 |
| dag2 | burst | 381 | 495 | 502 | 812, 1085 |

Minden idő szimulációs időrés. A P95 a lekérdezés indítása és a válasz visszaérkezése közötti idő. Az online kontrollok, a P50/P99, a sorcsúcs és a jóváírásig beküldött kérések száma a JSON-ban található. A kötegek pénzügyi eredménye, sorrendje és egyenlege minden futásban megegyezett. A harmadik köteg kezdetétől számolt jóváírási idő az egyes tanúsítványok első helyi megfigyelése.

Sűrű beérkezésnél az utolsó lekérdezést a 240. időrésben küldtük be. Eddig egyik változaton sem láttunk jóváírást a harmadik kötegből, még a végig online olvasóval sem. A visszatérő olvasóval az első jóváírás a v2-n a 775., a v1-en és a DAG-2-n a 812. időrésben történt. A pontos ok elkülönítéséhez a közös várólisták és a futtató teljes sorürítést váró szakaszainak idejét külön kell mérni. A következő próbában a fizetésbefogadás, a szavazási kör és a jóváírás ideje ugyanabban az eseménynaplóban szerepeljen.

A vizsgálat egy olvasó hálózati kiesését modellezi. Az olvasó a meglevő hálózat egyik végpontjának kapacitását használja. A három konszenzusreplika működik. A pénzügyi kérelmek továbbra is kötegekben érkeznek, míg a profilolvasás időzítetten, az elszámolással közös hálózaton fut. Az utolsó fizetés lezárása után még esedékes lekérdezéseket is végigvisszük. A következő mérésben fizetési kérés is érkezzen egy korábbi fizetés elszámolása közben. A 720 fizetési kéréses teljes S02 és a valós gépeken mért idő külön mérföldkő.

## Reproduction

```bash
python -m pip install -r simulations/computational/system_lab/requirements.txt
python -B experiments/system_address/catchup.py catchup-run.json
```

All 18 matched trials checked six successful payments, three rejections, identical order and balances, and byte-identical reader blocks within each run. Each loaded run offered 720 profile queries at a fixed cadence while the returning or continuously connected reader shared resources with settlement. The table shows simulated catch-up time, request-to-response P95, response drain after the last offer, and the two final-batch credit times. The next open gate is overlapping admission of new **payments** with ongoing settlement.
