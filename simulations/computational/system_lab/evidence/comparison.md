# UCSN · Három rendszer összehasonlítása

A három változat tranzakciós sorrendje és pénzügyi eredménye profilonként megegyezik.
Az időrés szimulációs egység. Az R2-P9 v2 20 további irányított élt használ.
A táblázatból azonos hálózati kapacitásra érvényes sebességi sorrend nem következik.

## dag8

Készlet alapegységben · 18000000000000000000

Bemenet · `f5b6beed954e33f8d261531361e770b56872bea02de1aa08935bed7faeac21a3`

Pénzügyi állapot · `9b04a775bfc5a9e277e89fc391fe0bed9bacafff36ba44450d2159d8c65b40fe`

| Rendszer | Üzem | Él | Blokk | Sikeres | Elutasított | Időrés | CPU (msu) | Bájt az éleken |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | normál | 536 | 14 | 28 | 14 | 8866 | 326581600 | 54252064 |
| R2-P9 v1 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304033600 | 50510258 |
| R2-P9 v2 | normál | 556 | 14 | 28 | 14 | 4545 | 190501600 | 28708156 |
| R2-P9 v2 | kiesés | 556 | 14 | 28 | 14 | 4653 | 179905600 | 27310966 |
| DAG-2 | normál | 536 | 14 | 28 | 14 | 8866 | 326579360 | 54167896 |
| DAG-2 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304031360 | 50427098 |

## standard

Készlet alapegységben · 3000000000000000

Bemenet · `0adfd96265a3f87e4c9aec4f0a53d71282e4e2f4085fe165167c3cdda4d4d566`

Pénzügyi állapot · `2d958de6f6afed8031c2cdb719bf097ed4329532f7f2d796ac032538529b407b`

| Rendszer | Üzem | Él | Blokk | Sikeres | Elutasított | Időrés | CPU (msu) | Bájt az éleken |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | normál | 536 | 14 | 28 | 14 | 8866 | 326581600 | 54252064 |
| R2-P9 v1 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304033600 | 50510258 |
| R2-P9 v2 | normál | 556 | 14 | 28 | 14 | 4545 | 190501600 | 28708156 |
| R2-P9 v2 | kiesés | 556 | 14 | 28 | 14 | 4653 | 179905600 | 27310966 |
| DAG-2 | normál | 536 | 14 | 28 | 14 | 8866 | 326579360 | 54167896 |
| DAG-2 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304031360 | 50427098 |

## threshold

Készlet alapegységben · 3000000000000000

Bemenet · `398417c55299fdb081fdd5ddca1541c9307d457118b2c89afa5d77ae1f3c810a`

Pénzügyi állapot · `376c164a7325b2603900e52301edccfdfbc0216884aefc78d3246a4b17d46ff8`

| Rendszer | Üzem | Él | Blokk | Sikeres | Elutasított | Időrés | CPU (msu) | Bájt az éleken |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | normál | 536 | 14 | 28 | 14 | 8866 | 326581600 | 54168832 |
| R2-P9 v1 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304033600 | 50432166 |
| R2-P9 v2 | normál | 556 | 14 | 28 | 14 | 4545 | 190501600 | 28662028 |
| R2-P9 v2 | kiesés | 556 | 14 | 28 | 14 | 4653 | 179905600 | 27266314 |
| DAG-2 | normál | 536 | 14 | 28 | 14 | 8866 | 326579360 | 54084412 |
| DAG-2 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304031360 | 50347746 |

## compressed

Készlet alapegységben · 1000000000

Bemenet · `fcd64a101fff1cada8e1de044f2c332a400e9a491b356757a9838e69ce65b228`

Pénzügyi állapot · `1ccf4004827373ad0e42368060ebcdd002ec61dcdb3c40df7d08b9d7b1330cba`

| Rendszer | Üzem | Él | Blokk | Sikeres | Elutasított | Időrés | CPU (msu) | Bájt az éleken |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| R2-P9 v1 | normál | 536 | 14 | 28 | 14 | 8866 | 326581600 | 54251812 |
| R2-P9 v1 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304033600 | 50510258 |
| R2-P9 v2 | normál | 556 | 14 | 28 | 14 | 4545 | 190501600 | 28708156 |
| R2-P9 v2 | kiesés | 556 | 14 | 28 | 14 | 4653 | 179905600 | 27310966 |
| DAG-2 | normál | 536 | 14 | 28 | 14 | 8866 | 326579360 | 54167896 |
| DAG-2 | kiesés | 536 | 14 | 28 | 14 | 9056 | 304031360 | 50426846 |
