# UCSN Coin – Mathematical and economic concept study

**2026-12-15** · [M06 and M08 amendment](../../decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) · Both opening cycles allocate 33% to miners and 67% to the community even without prior activity. Later activation requires at least 10% levy growth.

**Version:** 0.1 · **Date:** 7 December 2026 · **ID:** M01–M10  
**Status:** synthesis of accepted principles, pre-simulation research baseline; not INTEGRATED.  
[Magyar](../hu/2026-12-07_matematikai_gazdasagi_koncepcio.md) · [Interactive calculators (HTML)](../tools/2026-12-07_M01-M10_calculators.html)

## 1. Introduction and objective

The mathematical and economic concept of UCSN Coin aims to establish a decentralized community economy capable of sustaining economic circulation, community distribution of value and long-term network operation while maintaining a finite monetary supply. Rather than restricting wealth accumulation, the system encourages active economic participation. Freedom to dispose of property, equality of economic participants, voluntary participation and community responsibility are philosophical principles that must also be reflected in the mathematical rules.

A defining feature is that completion of original monetary issuance need not end the economic role of mining. Returning transaction levies to a mineable reserve can create continuous economic circulation, potentially providing a financial basis for network maintenance and community distribution after the original supply is fully mined.

This study consolidates previously accepted principles while distinguishing agreed mechanisms, preferred simulation assumptions and open technological alternatives. It seeks a model operating under predictable, verifiable rules without central economic intervention; sustainability has not yet been demonstrated.

### 1.1. Research structure

| Research ID | Area |
| --- | --- |
| M01 | Transactions and levy accounting |
| M02 | Rolling reference turnover |
| M03 | Time-proportional eligibility exclusion |
| M04 | Community subsistence index |
| M05 | Activity-based eligibility |
| M06 | Renewable mineable levy reserve |
| M07 | Normal mining issuance |
| M08 | Collective activity issuance |
| M09 | Issuance cycle transitions |
| M10 | Economic self-sustainability |

### 1.2. Economic architecture

```mermaid
flowchart TD
    S["Finite original supply: preferred 30 M UCSN"] --> B["Normal mining: 21 M"]
    S --> A["Activity issuance: 9 M"]
    B --> V["Economic circulation"]
    A --> V
    V --> J["Levy collection"]
    J --> R["Renewable mineable reserve"]
    R --> M["Mining revenue"]
    R --> C["Conditional community share"]
    M --> V
    C --> V
```

## 2. M01 – Transactions and levy accounting

All economic participants have equal conditions, whether individuals, companies, humanitarian organizations or states. Senders can choose a standard, discounted or voluntarily increased levy for each transaction. The discounted levy entails time-proportional exclusion from community rewards; voluntarily paying more does not create additional rights. Donations alone confer no special discount. There is no role-specific fee choice, mandatory payment request, prescribed minimum transaction amount or cross-border surcharge.

| Levy type | Fixed baseline rate |
|---|---:|
| Discounted | 0.25% |
| Standard | 0.50% |
| Voluntarily increased | Above 0.50% |

### 2.1. Mathematical definition

Let $T$ be the amount intended for the recipient, $r$ the applicable levy rate, $J$ the levy and $K$ the sender's total debit. The levy is calculated on the intended amount but paid by the sender, so the recipient receives exactly $T$.

$$
J=Tr,\qquad K=T+J=T(1+r)
$$

| Amount sent | Levy rate | Levy | Total debit |
| --- | --- | --- | --- |
| 10,000 | 0.25% | 25 | 10,025 |
| 10,000 | 0.5% | 50 | 10,050 |
| 10,000 | 1% | 100 | 10,100 |
| 10,000 | 2% | 200 | 10,200 |

Amounts are in UCSN; this example excludes a separate operating fee.

### 2.2. Unified levy model

A renewable mineable reserve may allow the separate operating transaction fee to be eliminated. Under the new model direction, one levy would fund both network maintenance and community value distribution. The previously accepted M01 formula is:

$$
K=T(1+r)+U
$$

Eliminating the separate dynamic operating fee $U$ is an accepted research direction, not a validated sustainability result. Simulations must compare fixed and dynamic levy rates. Protocol community distributions remain fee-free. Joint sender/recipient levy payment is a separate theoretical alternative requiring both parties' consent ([ECO-R004](2026-12-05_joint_levy.md)), not part of the accepted M01 rule.

## 3. M02 – Rolling reference turnover

The rolling reference turnover makes the consequences of choosing a discounted levy proportional to the participant's own economic turnover rather than a universal amount. The same relative economic burden can therefore have the same consequence irrespective of the transaction's absolute value.

### 3.1. Reference period

The maximum reference period is 365 days. For a new wallet, the actual period starts at the first credit, with the first day counted as one. After 365 days, a rolling window applies. If both incoming and outgoing reference turnover have expired from the window, the first new economic transaction starts a new reference period.

$$
1\le N\le365
$$

```mermaid
flowchart LR
    A["Older turnover"] --> B["Expires from the 365-day window"]
    C["Current reference window"] --> D["Next time point"]
    E["New transactions"] --> D
    D --> F["Updated rolling reference"]
```

### 3.2. Determining reference turnover

Incoming economic turnover takes precedence; when it is absent, outgoing turnover is used, including the current transfer. The two are not added together. When new qualifying incoming turnover appears, it becomes primary again; changes to the reference do not erase earlier exclusions.

$$
F_{\mathrm{in}}=\sum_i T_i,\qquad F_{\mathrm{out}}=\sum_j T_j
$$

$$
F=\begin{cases}
F_{\mathrm{in}},&F_{\mathrm{in}}>0\\
F_{\mathrm{out}},&F_{\mathrm{in}}=0
\end{cases}
$$

| Incoming credit | Included in incoming reference |
|---|---|
| Economic transaction, incoming donation | Yes |
| Normal mining reward | Yes |
| Network maintenance work income | Yes |
| Community levy redistribution | No |
| Collective activity community reward | No |

Outgoing reference turnover includes only the amounts intended for recipients, excluding levies and any separate operating fee. Community income may increase the wallet balance but does not increase incoming reference turnover. Classifying the mining portion of renewable levies as work income is consistent with the earlier principles but requires separate confirmation when finalizing the new model.

## 4. M03 – Time-proportional eligibility exclusion

When a discounted levy is selected, the sender's eligibility for community rewards is suspended for a specified period. The duration follows from the ratio of the discounted transfer to the applicable reference turnover and the actual reference period.

$$
D=\frac{T_k}{F}N
$$

Here $D$ is the exclusion duration in days, $T_k$ the discounted transfer amount, $F$ the M02 reference turnover and $N$ the number of reference days.

| Reference turnover (UCSN) | Period (days) | Discounted transfer (UCSN) | Exclusion (days) |
| --- | --- | --- | --- |
| 100,000 | 365 | 1,000 | 3.65 |
| 100,000 | 365 | 10,000 | 36.5 |
| 100,000 | 365 | 50,000 | 182.5 |
| 1,000 | 30 | 500 | 15 |

For example, transferring 10% of a 365-day reference turnover with the discount results in 36.5 days of exclusion. For the first outgoing transaction in a new reference period, when $F=T_k$ and $N=1$, exclusion is one day. Durations are not rounded to whole days; exact time resolution is a technological detail.

For subsequent discounted transactions, newly calculated exclusion is added to the remaining exclusion:

$$
D_{\mathrm{total}}=D_{\mathrm{remaining}}+D_{\mathrm{new}}
$$

Elapsed time is not charged again, previously acquired community rewards are not clawed back, and the owner's right to dispose of property is not restricted. [Interactive exclusion calculator](../tools/2026-12-07_M01-M10_calculators.html#exclusion).

## 5. M04 – Community subsistence index

The subsistence index examines UCSN purchasing power through community input, without a mandatory external exchange rate feed. The reference is the cost in UCSN of one person's basic food for one day. Each participant may voluntarily submit one value per 30-day cycle free of charge, with all submissions weighted equally. Optional use of external economic information is not prohibited.

### 5.1. Mathematical processing

The submissions form a list $X=(x_1,\ldots,x_n)$; repeated values are counted individually. The system calculates the median, then retains only values within ±50% of it. The arithmetic mean of the retained values becomes the reference for the next cycle.

$$
M=\operatorname{median}(X),\qquad X'=(x_i:0.5M\le x_i\le1.5M)
$$

$$
L=\frac{\sum_{x_i\in X'}x_i}{|X'|}
$$

| Daily food cost (UCSN) | Contributors | Retained |
| --- | --- | --- |
| 1 | 2 | No |
| 2 | 3 | No |
| 5 | 5 | Yes |
| 9 | 60 | Yes |
| 10 | 8 | Yes |
| 30 | 3 | No |
| 300 | 1 | No |

```mermaid
xychart-beta
    title "Number of community submissions"
    x-axis [1, 2, 5, 9, 10, 30, 300]
    y-axis "Contributors" 0 --> 60
    bar [2, 3, 5, 60, 8, 3, 1]
```

The median of the 82 submissions is 9 UCSN, giving an accepted interval of 4.5–13.5 UCSN. The unfiltered mean is $1043/82\approx12.72$ UCSN; 73 submissions remain after filtering.

$$
L=\frac{5\cdot5+60\cdot9+8\cdot10}{73}=\frac{645}{73}\approx8.8356
$$

### 5.2. Continuity

A single valid submission is sufficient, and the number of contributors must be publicly displayed alongside the reference. If no new data arrive, the last valid reference remains in force; there is no artificial startup reference. The index is an independent economic and purchasing-power indicator, not an eligibility threshold. The mathematical edge case in which filtering leaves an empty list remains open; retaining the last valid reference is a possible solution.

## 6. M05 – Activity-based eligibility

Eligibility does not depend on wealth. The former minimum-balance requirement was discarded, leaving economic activity and the time exclusion from discounted transactions as the two determinants of individual community eligibility. Let $a_i(t)$ be the time since the last owner-initiated economic activity, $d_i(t)$ the remaining exclusion and $E_i(t)$ the eligibility state.

$$
E_i(t)=\begin{cases}
1,&a_i(t)<30\text{ days},\ d_i(t)=0\\
0,&\text{otherwise}
\end{cases}
$$

| Activity | Exclusion | Balance | Eligibility |
|---|---|---:|---|
| Active | None | 10 | Yes |
| Active | None | 100,000 | Yes |
| Inactive | None | 10 | No |
| Inactive | None | 100,000 | No |
| Active | Outstanding | Any | No |

Thirty continuous days of inactivity suspend eligibility. New owner-initiated economic activity restores it if no exclusion remains. Automatic community credits alone do not constitute owner activity. There is no holding fee, wallet capacity cap or minimum balance requirement, and suspension does not confiscate property. The precise qualifying activity event and initial eligibility state require technological specification.

## 7. M06 – Renewable mineable levy reserve

The system returns levies collected from transactions to a mineable reserve, from which they can re-enter economic circulation through new block production. This is not new original monetary issuance but the temporary separation and recirculation of previously issued UCSN. The renewable reserve is not halved because its purpose is ongoing economic circulation and network maintenance.

### 7.1. Economic cycle and collective activation

The renewable reserve operates in uniform network-wide 30-day economic cycles. Levies collected during one cycle become available for re-mining on a time-proportional basis only during the following cycle, while new levies accumulate separately.

$$
J_n=\sum_{i=1}^{m_n}T_i r_i
$$

```mermaid
flowchart LR
    J1["Cycle 1: collect J1"] --> R1["Cycle 2: re-mine J1"]
    J2["Cycle 2: collect J2"] --> R2["Cycle 3: re-mine J2"]
    J3["Cycle 3: collect J3"] --> R3["Cycle 4: re-mine J3"]
```

The first 30 days use a 33/67 split. Subsequent periods require at least 10% growth in levies. Otherwise miners receive the full amount and no community share carries over. The simulation requires a positive amount after a zero baseline.

$$
G_n=\begin{cases}
1,&n\ge2,\ J_n>0,\ 10J_n\ge11J_{n-1}\\
0,&\text{otherwise}
\end{cases}
$$

### 7.2. Allocation ratios

| Condition / model | Miners | Eligible users |
|---|---:|---:|
| Growth, A (baseline) | 50% | 50% |
| Growth, B (alternative) | 33% | 67% |
| First cycle | 33% | 67% |
| Later cycle below threshold | 100% | 0% |

The final ratio for later successful cycles is a simulation decision. Let $p$ be the mining share during successful cycles, and $B_n$ and $C_n$ the mining and community reserves assigned to that collection cycle.

$$
p\in\{0.50,0.33\},\quad
B_n=\begin{cases}0.33J_n,&n=1\\pJ_n,&n\ge2,\ G_n=1\\J_n,&n\ge2,\ G_n=0\end{cases}
$$

$$
C_n=J_n-B_n,\qquad B_n+C_n=J_n
$$

### 7.3. Time-proportional release and block production interruption

The maximum amount available is determined by elapsed time, not the number of blocks produced. Actual re-mining requires a valid new block. With $D=30$ days and $t$ the elapsed time since the start of the release cycle:

$$
F_n(t)=J_n\frac{t}{D},\quad 0\le t\le D
$$

```mermaid
xychart-beta
    title "Release of a 30,000 UCSN reserve"
    x-axis [0, 5, 10, 15, 20, 25, 30]
    y-axis "UCSN" 0 --> 30000
    line [0, 5000, 10000, 15000, 20000, 25000, 30000]
```

During a slowdown or interruption of block production, amounts that have become available but have not been re-mined accumulate. All become available upon mining the next valid block, including amounts carried across cycle boundaries, while the allocation ratios assigned to each original cycle remain unchanged. Let $Q_n$ be the amount previously re-mined from a cycle and $t_b$ the new block time. The available amount is the sum of unused released amounts; elapsed time for each cycle is clamped to the interval from zero to 30 days.

$$
R_b=\sum_n\max(0,F_n(t_b)-Q_n)
$$

```mermaid
xychart-beta
    title "Accrual during a block production gap"
    x-axis [0, 5, 10, 15, 20, 25, 30]
    y-axis "UCSN" 0 --> 30000
    line [0, 5000, 10000, 15000, 20000, 25000, 30000]
    line [0, 5000, 10000, 10000, 10000, 25000, 30000]
```

The first curve illustrates cumulative available funds and the second cumulative actual re-mining. Consensus time, rounding and atomic-unit rules remain open.

### 7.4. Per-block reward and economic circulation

As an illustration, a ten-minute average block interval would yield 4,320 blocks per 30-day cycle. This is not a final technological parameter. With continuous block production and full re-mining, the average reward is:

$$
N_b=\frac{30\cdot24\cdot60}{10}=4320,\qquad \overline{R_b}=\frac{J_n}{4320}
$$

| Collected levy (UCSN) | Average total re-mined block reward (UCSN) |
| --- | --- |
| 1,000 | 0.2315 |
| 10,000 | 2.3148 |
| 100,000 | 23.1481 |
| 1,000,000 | 231.4815 |

The following example uses the 50/50 variant, assumes continuous block production and full release, and illustrates how the collection cycle's evaluation governs the reserve re-mined during the next cycle.

| Cycle | Collected | Re-mined | Miners | Community |
| --- | --- | --- | --- | --- |
| 1 | 1,000 | 0 | 0 | 0 |
| 2 | 1,200 | 1,000 | 330 | 670 |
| 3 | 900 | 1,200 | 600 | 600 |
| 4 | 1,100 | 900 | 900 | 0 |
| 5 | 1,300 | 1,100 | 550 | 550 |
| 6 | 1,500 | 1,300 | 650 | 650 |
| 7 | 1,400 | 1,500 | 750 | 750 |
| 8 | 1,600 | 1,400 | 1,400 | 0 |

```mermaid
xychart-beta
    title "Renewable levy allocation"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "UCSN" 0 --> 1500
    bar [0, 330, 600, 900, 550, 650, 750, 1400]
    bar [0, 670, 600, 0, 550, 650, 750, 0]
```

The first bar series shows mining shares, the second community shares.

### 7.5. Community share

The prototype shares opening community amounts equally among all existing wallets even without prior economic activity. Later funds use normal eligibility. The economic objective is simultaneous accrual of each block's community reward to all eligible users, in alignment with the mining reward. Equal shares depend on eligibility and the number of eligible users at the relevant time, not on wealth or turnover. With $C_b$ the block's community share and $N_b>0$ the number of eligible users:

$$
R_b^{\mathrm{individual}}=\frac{C_b}{N_b},\qquad
R_i=\sum_{b:N_b>0}E_i(b)\frac{C_b}{N_b}
$$

| Community block reward | Eligible users | Individual share |
| --- | --- | --- |
| 10 UCSN | 100 | 0.1 UCSN |
| 10 UCSN | 1,000 | 0.01 UCSN |
| 10 UCSN | 10,000 | 0.001 UCSN |
| 10 UCSN | 100,000 | 0.0001 UCSN |
| 10 UCSN | 1,000,000 | 0.00001 UCSN |

This is an illustrative mathematical model of entitlement accrual, not a final crediting algorithm. The handling of periods with zero eligible users and the exact attribution of community rewards accrued during block production interruptions remain open.

### 7.6. Divisibility buffer

The atomic monetary unit can prevent exact equal distribution. A possible divisibility buffer preserves the remainder. An illustrative formula in atomic units ($N>0$) is:

$$
q=\left\lfloor\frac{C+P}{N}\right\rfloor,\qquad P_{\mathrm{new}}=C+P-qN
$$

Here $C$ is the new community reward, $P$ the previous buffer, $N$ the number of eligible users and $q$ the whole number of atomic units per user. The formula does not determine how earlier remainders should be attributed to changing groups of eligible users; this and the zero-eligibility case require research.

### 7.7. Community crediting technology alternatives

Simultaneous credits can impose significant network load with a large user base, so accrual of entitlement can be separated from actual wallet settlement. Three alternatives must be compared while preserving equal, time-proportional economic shares.

```mermaid
flowchart TD
    A["A: staggered wallet-specific 30-day payouts"] --> PA["Buffer and individual due date"]
    PA --> WA["Credits at different times"]
    B["B: direct per-block credit"] --> WB["All eligible users simultaneously"]
    C["C: cumulative accounting"] --> I["Shared accounting index"]
    I --> WC["Batched / on-use settlement"]
```

A uses staggered 30-day payouts measured from wallet creation, with a community buffer and time-proportional accounting. B directly credits every eligible user per block, with a divisibility buffer. C accrues rights simultaneously using a shared cumulative index and batched, deferred or on-use settlement without a separate wallet transaction per block. Selection must be based on network load, storage, computational cost, scalability, eligibility changes, actual spendability and consensus-level verifiability. The staggered payout baseline remains until a better solution is established.

## 8. M07 – Normal mining issuance

The original monetary supply is divided between two issuance mechanisms. The preferred baseline is 30 million UCSN at a 70/30 split: 21 million for normal mining and 9 million for collective activity. The 80/20 variant (24 and 6 million) is also to be studied; final supply parameters are not selected before simulation.

| Reserve | Preferred amount | Share |
|---|---:|---:|
| Normal mining | 21,000,000 | 70% |
| Collective activity | 9,000,000 | 30% |
| Total | 30,000,000 | 100% |

### 8.1. Halving mechanism

Normal issuance retains a halving every 210,000 blocks for now. Halving applies only to the original normal reserve. The collective activity reserve follows increasing stages, while the renewable levy reserve is not halved.

$$
H=210000,\qquad B_k=B_0(0.5)^k,\quad k=0,1,\ldots
$$

$$
S_B=HB_0\sum_{k=0}^{\infty}(0.5)^k=2HB_0
$$

$$
B_0=\frac{21000000}{420000}=50
$$

| Cycle | Block reward | Cycle issuance | Cumulative issuance |
| --- | --- | --- | --- |
| 1 | 50 | 10,500,000 | 10,500,000 |
| 2 | 25 | 5,250,000 | 15,750,000 |
| 3 | 12.5 | 2,625,000 | 18,375,000 |
| 4 | 6.25 | 1,312,500 | 19,687,500 |
| 5 | 3.125 | 656,250 | 20,343,750 |
| 6 | 1.5625 | 328,125 | 20,671,875 |
| 7 | 0.7813 | 164,062.5 | 20,835,937.5 |
| 8 | 0.3906 | 82,031.25 | 20,917,968.75 |

```mermaid
xychart-beta
    title "Normal mining block reward"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "UCSN" 0 --> 50
    line [50, 25, 12.5, 6.25, 3.125, 1.5625, 0.78125, 0.390625]
```

```mermaid
xychart-beta
    title "Cumulative normal reserve issuance"
    x-axis [0, 1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Percent" 0 --> 100
    line [0, 50, 75, 87.5, 93.75, 96.875, 98.4375, 99.21875, 99.609375]
```

After eight cycles, 99.609375% of the normal reserve is theoretically issued. The geometric series approaches a limit; actual depletion depends on the atomic unit and rounding rule. The rounding remainder and exact issuable supply require further specification.

## 9. M08 – Collective activity issuance

The collective activity reserve forms part of the finite original monetary supply. Its purpose is to enable growing conditional community issuance alongside declining normal mining rewards. Actual timing of the predetermined issuance sequence depends on economic performance.

### 9.1. Opposite-direction issuance

The normal reward decreases by a factor of 0.5, while successive activity stages grow by the accepted baseline factor of 1.33. This is not automatic time-based growth: unsuccessful cycles do not increase the value of the next stage. The geometric sequence must be normalized to the finite activity reserve.

$$
A_k=A_0(1.33)^k
$$

$$
S_A=\sum_{k=0}^{m-1}A_0(1.33)^k=A_0\frac{1.33^m-1}{0.33}
$$

$$
A_0=S_A\frac{0.33}{1.33^m-1}
$$

Eight stages are a simulation assumption only. With a nine-million-UCSN reserve and eight stages:

| Activity stage | Issuance reserve (UCSN) | Average per-block issuance (UCSN) |
| --- | --- | --- |
| 1 | 337,857.587 | 1.6088 |
| 2 | 449,350.591 | 2.1398 |
| 3 | 597,636.286 | 2.8459 |
| 4 | 794,856.26 | 3.785 |
| 5 | 1,057,158.825 | 5.0341 |
| 6 | 1,406,021.238 | 6.6953 |
| 7 | 1,870,008.246 | 8.9048 |
| 8 | 2,487,110.968 | 11.8434 |

The unrounded total is exactly 9 million UCSN.

```mermaid
xychart-beta
    title "Normal and activity issuance by stage"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Million UCSN" 0 --> 11
    bar [10.5, 5.25, 2.625, 1.3125, 0.65625, 0.32813, 0.16406, 0.08203]
    bar [0.33786, 0.44935, 0.59764, 0.79486, 1.05716, 1.40602, 1.87001, 2.48711]
```

The first bar series shows normal issuance and the second activity stages. The chart compares stage indices, not calendar time, and omits the reference interval and possible deferrals. [Interactive reserve ratio and stage calculator](../tools/2026-12-07_M01-M10_calculators.html#issuance).

### 9.2. Collective activation and continuous issuance

The first stage of the finite reserve starts during the first 210,000-block cycle, proportionally per block. Miners receive 33% and the community 67% even at zero turnover. First-cycle levies also provide the baseline for cycle two. From cycle two onward, growth of at least 10% activates the next unused stage for the following cycle.

$$
j\ge2,\ W_j>0,\ 10W_j\ge11W_{j-1},\qquad a_b=\frac{A_k}{210000}
$$

Here $W_j$ is the total levy collected in the completed block-count cycle. After the opening stage, conditional activity issuance is a shared reward for all individually eligible economic participants, including eligible miners. The original activity reserve's 210,000-block evaluation cycle remains separate from the renewable reserve's 30-day economic cycle. Actual settlement must align with M06 community accounting requirements.

## 10. M09 – Issuance cycle transitions

### 10.1. Unsuccessful cycles and deferral

When the collective condition is not met, the next activity stage is not activated and the entire remaining sequence is deferred by one cycle. The reserve is not lost, and two cycles' issuance is not activated together. The next successful cycle activates only the next unused stage.

| Block-count cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Normal mining | B1 | B2 | B3 | B4 | B5 | B6 | B7 | B8 |
| Continuous success | A1 | – | A2 | A3 | A4 | A5 | A6 | A7 |
| Two failed activations | A1 | – | A2 | – | A3 | A4 | – | A5 |

A1 in the table denotes $A_0$ in the formula. After the opening stage $k_1=1$. The first comparison takes place in cycle two. During normal issuance the next stage follows this rule.

$$
g_j=\begin{cases}1,&j\ge2,\ W_j>0,\ 10W_j\ge11W_{j-1}\\0,&\text{otherwise}\end{cases},
\qquad k_{j+1}=\min(m,k_j+g_j)
$$

### 10.2. Depletion of normal block rewards

Ending normal rewards does not end block production. When multiple unused activity stages remain, the next stage can be allocated exclusively to miners without the collective condition. If the collective condition is also met, the subsequent available stage becomes the common reward of all eligible users, including eligible miners. The two reserves are distinct stages of the same finite reserve and are issued proportionally over 210,000 blocks without double counting.

| Remaining stages | Collective condition | Mining issuance | Community issuance |
|---|---|---|---|
| A6, A7, A8 | Not met | A6 | – |
| A6, A7, A8 | Met | A6 | A7 |
| A7, A8 | Not met | A7 | – |
| A7, A8 | Met | A7 | A8 |
| A8 | Not met | A8 | – |
| A8 | Met | – | A8, all eligible users |

If only one stage remains, successful collective activation gives priority to community issuance; otherwise miners receive it. This earlier accepted rule remains unchanged, although its economic implications must also be simulated after introduction of the renewable reserve. Technical alignment of normal depletion and cycle boundaries remains open.

### 10.3. Depletion of the full original supply

After the normal and activity reserves are depleted, issuance of new original monetary units ceases. Levies generated by economic turnover continue to form a renewable mineable reserve. Mining then returns previously issued value to circulation; its sustainability depends on actual turnover and levies.

```mermaid
flowchart LR
    A["Startup: normal + conditional activity + renewable levy"] --> B["Normal reserve depleted"]
    B --> C["Remaining activity stages + renewable levy"]
    C --> D["Full original reserve depleted"]
    D --> E["Renewable levy circulation only"]
```

## 11. M10 – Economic self-sustainability

Network economic sustainability depends on the balance between actual economic turnover, the applicable levy rate, the mining share and operating costs. The renewable reserve connects economic activity directly to maintenance remuneration, but its existence alone does not demonstrate sustainability.

### 11.1. Turnover and levies

$$
V_n=\sum_i T_i,\qquad r_{\mathrm{eff}}=\frac{\sum_i T_i r_i}{\sum_i T_i}
$$

$$
J_n=V_nr_{\mathrm{eff}}
$$

The effective levy rate is turnover-weighted and defined for positive turnover. With zero turnover, $J_n=0$. After depletion of the full original reserve, amounts allocated to the following cycle when the collective condition is met are:

$$
B_{n+1}=V_nr_{\mathrm{eff}}p,\qquad C_{n+1}=V_nr_{\mathrm{eff}}(1-p)
$$

When the condition is not met:

$$
B_{n+1}=V_nr_{\mathrm{eff}},\qquad C_{n+1}=0
$$

Actual income accrues upon re-mining through valid block production. These formulas refer to the mining and community portions of the renewable reserve, not to any separate community eligibility income of miners.

### 11.2. Comparing allocation ratios

The table assumes a 0.5% effective levy, successful collective activation and full re-mining.

| 30-day turnover | Total levy | Miners 50% | Miners 33% |
| --- | --- | --- | --- |
| 100,000 | 500 | 250 | 165 |
| 1,000,000 | 5,000 | 2,500 | 1,650 |
| 10,000,000 | 50,000 | 25,000 | 16,500 |
| 100,000,000 | 500,000 | 250,000 | 165,000 |

With 50,000 UCSN in levies, the 50/50 variant assigns 25,000 UCSN to each group, while the 33/67 variant assigns 16,500 UCSN to miners and 33,500 UCSN to the community. The latter reduces the mining share by 34% and increases the community share by 34% compared with the former.

```mermaid
xychart-beta
    title "Allocation of 50,000 UCSN"
    x-axis [50-50, 33-67]
    y-axis "UCSN" 0 --> 35000
    bar [25000, 16500]
    bar [25000, 33500]
```

The first bar series represents miners and the second the community.

### 11.3. Sustainability condition

Let $C_H$ be network operating costs for 30 days in a chosen external unit of value, $P_{\mathrm{UCSN}}$ the value of one UCSN in that same unit, and $B$ the actual mining income in UCSN. A necessary economic condition is:

$$
BP_{\mathrm{UCSN}}\ge C_H
$$

After original supply depletion, assuming a positive effective levy rate, positive UCSN value and full re-mining, the minimum preceding cycle turnover is:

$$
V_{\min}=\frac{C_H}{r_{\mathrm{eff}}p_{\mathrm{eff}}P_{\mathrm{UCSN}}}
$$

Here $p_{\mathrm{eff}}$ is 0.33 for the opening cycle, 0.50 or 0.33 after a successful cycle, otherwise 1. This is necessary but not sufficient for network security and decentralization. Operating costs, value and turnover are not validated forecasts. Illustrative calculator defaults: 10 million UCSN turnover, 0.5% rate, 10,000 eligible users, assumed HUF 100/UCSN and HUF 2 million in costs. [Interactive sustainability calculator](../tools/2026-12-07_M01-M10_calculators.html#sustainability).

### 11.4. Fixed and dynamic levy rates

Fixed rates provide predictability, while dynamic rates may adapt to economic conditions. The dynamic formula, inputs, bounds, adjustment speed and relationship to the discounted rate remain open. Increasing a dynamic rate can itself increase total levies even with unchanged turnover. Simulations must distinguish the effects of turnover and rate changes without prematurely modifying the accepted collective activation condition.

| Model | Levy rate | Miners on growth | Community on growth |
|---|---|---:|---:|
| A1 | Fixed | 50% | 50% |
| A2 | Fixed | 33% | 67% |
| B1 | Dynamic | 50% | 50% |
| B2 | Dynamic | 33% | 67% |

The four variants must be compared under identical economic paths. Final rate and allocation ratio selection follows simulation.

## 12. Monetary supply conservation

The renewable mineable reserve must not increase the original supply cap. Monetary value can move among mutually exclusive states, whose sum is conserved.

| Symbol | Reserve state |
|---|---|
| $S_B(t)$ | Unmined normal reserve |
| $S_A(t)$ | Unissued activity reserve |
| $S_F(t)$ | Funds held by economic participants |
| $S_R(t)$ | Collected, unreleased or available mineable levies |
| $S_P(t)$ | Funds awaiting community settlement |

$$
S_{\max}=S_B(t)+S_A(t)+S_F(t)+S_R(t)+S_P(t)
$$

The preferred model has $S_{\max}=30000000$ UCSN. Unreleased levies and available but unmined levies must also be tracked separately within $S_R$. Accrued community claims and their backing reserve must not be double counted. Any normal issuance rounding remainder must be handled consistently with conservation.

```mermaid
flowchart TD
    B["Normal reserve"] --> F["Funds held by participants"]
    A["Activity reserve"] --> P["Community settlement"]
    A -->|"Post-depletion mining stage"| F
    F -->|"Levy"| R["Renewable reserve"]
    R -->|"Mining share"| F
    R -->|"Community share"| P
    P -->|"Credit"| F
```

## 13. Economic simulation research requirements

The objective is to investigate economic consequences of alternatives, not prove a preselected model. Simulations must cover startup, different growth paths, stagnation and decline, normal reserve depletion with activity stages remaining, and operation after full original supply depletion. The research focuses on intended economic operation.

| Area | Variants |
|---|---|
| Original supply ratio | 70/30, 80/20 |
| Activity issuance | 1.33 multiplier, different stage counts |
| Economic development | Slow, steady and rapid growth |
| Economic decline | Temporary, persistent, stagnant paths |
| Levy rates | Fixed and dynamic |
| Renewable levy | 50/50, 33/67 |
| Users | Different populations and eligibility ratios |
| Discounted transactions | Different shares of turnover |
| Mining | During issuance and after depletion |
| Monetary circulation | Velocity, distribution and available reserve |

```mermaid
xychart-beta
    title "Illustrative economic development paths"
    x-axis [1, 2, 3, 4, 5, 6, 7, 8]
    y-axis "Turnover index" 0 --> 650
    line [100, 130, 169, 220, 286, 371, 483, 627]
    line [100, 110, 120, 130, 140, 150, 160, 170]
    line [100, 100, 100, 100, 100, 100, 100, 100]
    line [100, 95, 90, 85, 75, 70, 65, 60]
```

The curves in order represent rapid growth, steady growth, stagnation and decline. These are hypothetical index paths, not forecasts. Metrics include mining income, individual and total community rewards, monetary velocity, renewable and circulating reserves, deferral and depletion of activity issuance, purchasing power and maintenance cost coverage. Sustainability of the unified levy and the feasibility of eliminating the separate operating fee must be evaluated separately.

## 14. Technological requirements

Technology selection must follow economic and mathematical requirements, not the reverse. The solution must provide precise, deterministic, consensus-verifiable accounting, uniform timekeeping, rolling reference turnover, tracking of eligibility and exclusion states and separation of the three reward sources. It must preserve scalability, resource efficiency, the finite supply cap and autonomous operation even with large eligible populations.

| Area | Requirement |
|---|---|
| Accounting and divisibility | Deterministic precision, preservation of remainders |
| Wallets and eligibility | Individual states, fractional days, rolling 365 days |
| Consensus time | Consistent 30-day and block-count cycles |
| Community credits | Compare three settlement alternatives |
| Reserves | Separate cycle accounting, supply conservation |
| Block production | Parallel handling of multiple reward sources |
| Autonomy and scaling | Operation without central economic intervention |

Final technology selection follows economic simulation and model correction. The offline calculators are illustrative research aids, not protocol implementations.

## 15. Status, open questions and philosophical reconciliation

| Area | Status |
|---|---|
| M01 | Transaction principles accepted; unified/dynamic levy to be evaluated |
| M02 | Reference accepted; exact new mining income classification requires confirmation |
| M03 | Time-proportional formula accepted; technical time resolution open |
| M04 | Baseline accepted; empty filtered list case open |
| M05 | Activity eligibility accepted; qualifying events open |
| M06 | Renewable mechanism accepted; final ratio, rounding and settlement open |
| M07 | Halving and baseline interval accepted; final supply parameters open |
| M08 | Activation, deferral and 1.33 multiplier accepted; stage count to be studied |
| M09 | Basic transitions accepted; exact boundary cases to be examined |
| M10 | Prior to economic validation |

Further research aims to measure the effects of accepted mechanisms and resolve open parameters, rather than renegotiate agreed principles. Workflow: philosophical concept → economic concept → mathematical concept → economic simulations → correction and finalization → integrated study → technological requirements → technology research and selection → compatibility → prototype.

### 15.1. Reconciliation with the first study

The table relates the mathematical model to the [philosophical concept study](../../docs/en/01_PHILOSOPHY.md). This research study does not automatically amend the philosophical or other canonical documentation.

| First study sections | Treatment | Rationale |
|---|---|---|
| 1–3, 11, 25–27 | Preserve | Sovereignty, freedom, owner control, equality, owner automation |
| 4–7, 8 | Extend | Equal-weight public participation data and independent reference value |
| 9 | Preserve and extend | Finite original supply, conservation and re-mining |
| 10, 12–14, 18 | Proposed amendment direction | Unified levy funding mining and community circulation; sustainability to be studied |
| 13 | Preserve | Voluntary additional levy creates no privilege |
| 15–17 | Extend | Time-proportional, activity-based, wealth-independent, fee-free community settlement |
| 19–22, 31–36 | Preserve | Voluntary direct aid, verification, equal economic conditions, no role-based privilege |
| 23 | Extend | Two distinct collective activation cycles and deferral |
| 24, 28–30 | Implementation to reconcile | Autonomy, decentralization, simplicity and open research; technology selection remains open |

## 16. Conclusion

The UCSN Coin mathematical and economic concept lays the theoretical foundation for a finite-supply yet continuously renewing decentralized community economy. It combines three mechanisms: declining normal mining issuance, growing activity issuance conditional on collective development, and re-mining of transaction levies. Together, they may allow the network to remain economically sustainable after the original issuance period.

The renewable reserve connects economic turnover directly with network maintenance and community value distribution. The monetary supply remains finite, while previously issued value can return to the mineable reserve and then to participants through new block production. Community rewards are based on active economic participation rather than ownership of wealth; individual eligibility is governed by activity and the consequences of choosing discounted levies.

The next stage is economic simulation to compare supply ratios, stage counts, levy rates, allocation ratios and sustainability conditions. Technological research can then seek infrastructure capable of implementing the accepted mathematical rules efficiently and autonomously.

**The system aims not to increase the monetary supply continuously, but to sustain the economic circulation of existing value, community participation and network self-maintenance.**

---

### Project and source documentation

- [UCSN Coin – GitHub](https://github.com/neero03gds-a11y/UCSN-Coin)
- [Hungarian decision log, pinned source state](https://github.com/neero03gds-a11y/UCSN-Coin/blob/59e96fcfcc6a060181ca00ad74f3875066bced6c/decisions/hu/2026-12-05_GAZDASAGI_KONSZENZUSOK.md)
- [English decision log, pinned source state](https://github.com/neero03gds-a11y/UCSN-Coin/blob/59e96fcfcc6a060181ca00ad74f3875066bced6c/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md)
- [Interactive calculators](../tools/2026-12-07_M01-M10_calculators.html): open the HTML file locally, without a network connection.

This study adapts the version developed in the conversation of 7 December 2026 for GitHub. Formulas, tables and diagrams are illustrative derivations; simulation assumptions are not new consensus decisions. Mermaid diagrams and standalone HTML calculators replace the chat-specific interactive components. Earlier decision logs and canonical documentation remain unchanged.
