# UCSN-Coin · Development plan through public testnet preparation

**21 December 2026 · S05 and Cake.** The v2 node and Cake development wallet support discounted 0.25% transfers and dual-approved fixed 50/50 payment requests. The node and CLI support incoming hold notifications. Cake verifies and displays each wallet’s reference turnover, eligibility and entitlements. The open recipient wallet displays certified holds, retains the last known state across a network interruption, and shows one final credit after reconnection. [Recipient disconnection test](https://github.com/neero03gds-a11y/UCSN-Coin/blob/54ffd5708dfd0e4b65e3505cbbb57d957bd4bd93/tests/2026-12-21-v2/cake-foglalasi-ertesites-szakadasproba.md). [Four-node, two-wallet test](https://github.com/neero03gds-a11y/UCSN-Coin/blob/f42772f19db2087a2f602d7fdebb762e0e527b8f/tests/2026-12-21-v2/cake-gazdasagi-kimutatas.md). [Two-wallet results and remaining v2 work](https://github.com/neero03gds-a11y/UCSN-Coin/blob/5f97bfde12bfbfa2916ad7b62e541ebcf952f0a1/tests/2026-12-21-v2/cake-50-50-es-v2-integracio.md)

**December 21 verification.** Three local S05 nodes agreed on receipts, debits and credits for dual-approved payments in the 0.5% example and with an odd levy atom. The receiving CLI verifies hold and credit attestations. The discounted payment, exclusion and wallet economy evidence passed the restart scenario. All ten Q18 fee and recovery lab cases passed. The standalone node now commits siblings received before voting to one checkpoint, pays both subsidies and charges a shared transfer and its fees once. [Native Q18 test](S05_NODE.en.md#q18-native). The new Q18 profile also admits a late sibling of the previous payment in the next payment or system-message checkpoint. [Late work and the reserved fee](S05_NODE.en.md#q18-late). Adaptive routing under load, M04 reporting privacy, physical M10/S07 costs and the complete Cake trial remain open. [Commands and examples](S05_NODE.en.md)

**Wallet update · 15 December 2026.** [W ↔ S ↔ Q](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/docs/en/10_WALLET_INTEGRATION.md) · [W03.7](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w03-7) · [W04.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-3) · [W04.4](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-4) · [W08.2](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w08-2) · [ECO-R004](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/research/en/2026-12-05_joint_levy.md) · [M10/G12](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m10-testnet-miner-cost)

15 December 2026 · [Magyar](SPRINTS.md) · [Open questions](QUESTIONS.en.md) · [System guide](README.en.md) · [Source branches](SOURCES.md)

**The project owner approved the sequence of ten steps below.** The split into sprints, completion criteria and measurement procedures are a working plan. Duration depends on evidence and results. The intended outcome of S10 is an installable test release for external participants and a documented launch rehearsal. Mainnet requires a separate decision.

<a id="sprint-status"></a>
## Current sprint · 17 December 2026

**Current goal · Assemble the system.** Integrate the Wallet, v2 node and approved system functions into one testable version. Record the Wallet and Coin commits and how to run them together. Verify the assembly with software integration checks. Multi-machine S06 trials, physical iPhone/APNs delivery and S07/M10 hardware measurements are deferred to a later phase.

**22 December 2026 · Merchant QR.** Payment can proceed without a separate preliminary ping when the receiving node is reachable. Healthy and interrupted software traces are now recorded. [S06 · PING-01](#ping-01)

**[S03 laboratory trials](#s03) are complete. [Q14](QUESTIONS.en.md#q14) gives R2-P9 v2 development priority. The final choice follows S07 hardware measurements. [S04, mining and block eligibility](#s04) is under way. The [Q15](QUESTIONS.en.md#q15) trial is complete. [Q17](QUESTIONS.en.md#q17) now has lab results for sudden capacity changes and total mining pauses. Production parameters remain open.** [S01 payment notices](#s01) remains open. The Wallet already specifies [immediate reservation and concurrent launch](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-5) and [mandatory once-only settlement and its wallet display](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-6).

| Sprint | Current position |
|---|---|
| S04 · Q15 | [Three-proof v2 validation](../../experiments/mining/Q15_MULTI.md#v2-en) produced identical blocks and one base subsidy per block on three replicas and a rebuilt node for BTC-AuxPoW, KAWPOW and RandomX. Bitcoin Core also accepted the parent on regtest. |
| S04 · Q15/Q17 | [Independent v2 targets](../../experiments/mining/Q15_WINDOWS.md#v2) use a 48-mined-block activity window across voting replicas and replay. Settled CPU and GPU shares were about 33% each with a 9× BTC pool and about 50% after exit. |
| S04 · Q19 | In the [two-miner v2 trial](../../experiments/mining/Q19_POOL.md#english) the workers earned 6 and 5 distinct share receipts, and the node recorded 3 base subsidies. Duplicate submissions, late work across retargeting and process restart passed. Each pool sets its own payout rules. Within a pool, equal verified work earns equal pay under the same terms. The [receipt trial](../../experiments/mining/Q19_POOL.md#receipt) reproduced the original acknowledgement after retargeting in 8/8 runs. The two miners received 512 work units each for equivalent contributions. In the [independent miner trial](../../experiments/mining/Q19_POOL.md#clients) the second miner kept working while the first was down. Disk replay after retarget matched control receipts and accounting in both cases. [The three-lane v2 pool](../../experiments/mining/Q19_POOL.md#active48) issues separate targets, verifies each algorithm, restores the original receipt after retarget, and selects one proof per signed candidate. The [Q19 Bitcoin Core regtest](../../experiments/mining/Q19_POOL.md#regtest) delivered the saved dual proof after a pre-forwarding crash and awarded one child subsidy. During the [Core outage](../../experiments/mining/Q19_POOL.md#core-outage), both local lanes produced blocks and BTC work resumed on the new parent tip. |
| S04 · Q17 | The [Q17 v2 retarget](../../experiments/mining/Q17_RESTART.md#v2-en) produced identical per-block targets on three replicas and a rebuilt node during continuous mining and across restarts at the end of 64T and 256T pauses. |
| S04 · Q18 | [v2 fee postings](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees-en) passed same-checkpoint, deadline, duplicate and cold-restart trials. |
| S01 · Shared runner | Across 33 targeted trials R2-P9 v1, R2-P9 v2 and DAG-2 matched their financial controls. Across all 15 process cuts the original payment resumed from intact durable data. [Trials and scope](../../experiments/hold_notice/INTEGRATED.md) |
| S01 · Accepted and tested | Final credit is available by recipient ID. An unacknowledged hold notice is retired. Proof retention is separate. |
| S05 · v2 | The [standalone v2 node](S05_NODE.en.md) caught up from an empty directory over TCP and matched the final block and balances after interruption. The [direct-payment trial](S05_NODE.en.md#direct-payment) finalized two externally signed transfers with a single posting each after receipt loss and restart. The [three-way split](S05_NODE.en.md#runoff) finalized one block with rotating producer priority, including after restart. The [network-certified transfer](S05_NODE.en.md#network-settlement) settled once across receiver failure and resubmission. [After a full voter outage](S05_NODE.en.md#debit-restart), two returning voters completed the transfer from its certified debit. The [standalone proof path and credits to two WS03 trial keys](S05_NODE.en.md#native-settlement) were verified on v2 nodes. |
| W03.12 · S05 | [Genesis system address](GENESIS_SYSTEM_ADDRESS.md) implemented and tested on all three prototypes. 15 mixed-load configurations measured (Q62). [18 additional trials](READ_REPLICA_CATCHUP.md) measured reader catch-up with profile queries during settlement. |
| [S02 · Lab results](BOUNDED.md#english) | All six runs with 12 pending places per replica matched the control for every ID. Each run credited 480 transfers and rejected 240 before HOLD. All queues drained. |
| [S03 · Equal resources](../../experiments/equal_capacity/S03.md#english) | Six sustained runs, 32 sensitivity checks, 66 message trials and six saturation configurations. Every long run credited the same 480 and rejected the same 240 requests. All three prototypes remain available. |
| [S04 · Dual proof trial](../../experiments/mining/DUAL.md#english) | 24 runs, 48 blocks, 3,072 local acceptances. Both work paths passed replay. External capacity loss makes difficulty adjustment the next priority. |

<details>
<summary>Earlier S02 trials and controls</summary>

| Trial | Evidence |
|---|---|
| [S02.4 · Sustained load](#s02-4) | Three schedules on all three variants. Each run settled 480 requests and rejected 240 of 720. Only the first in certified order succeeded in each of 120 competing pairs. All queues drained. |
| [S02.3 · Q10](#s02-3) | The pair settled during isolation in 15 cases and waited for one original in 12. All 27 final states matched their controls. All nine hard stops recovered. |
| [S02.2 · Codi items 3–6](#s02-2) | Millisecond time, durable incremental state, cumulative allocation and driver independence tested in the lab. |
| [S02.1 · Repairs](#s02-1) | Signed rates and network-bound payments work on all three variants. Four batch types recovered after interrupting the first voting round, covering 12 cases. |
| S02 · Q06, Q07, Q62 | [36 trials](PAYMENT_OVERLAP.md) measured admission and settlement. Three replicas persisted the next batch during settlement. Local scheduling advanced both credits under burst load. Reader catch-up took 19 extra ticks versus staged. |
| S02 · Q06, Q10, Q62 | [27 trials](PUBLICATION_OVERLAP.md) compared block propagation and ordering. All nine overlap runs started voting during dissemination. Settlement waited for the prior posting. |
| S02 · Q10 | [Six interrupted runs](PARTIAL_ORDER.md) recovered from one or two saved copies of a quorum certificate. Three further interruptions during repair also recovered. |
| S02 · Q10 | [21 stops before certification](UNFINISHED_ORDER.md) covered admission, local start, R/A/B votes and mixed phases. Recovery used the signed requests already present on all three replicas. |
| S02 · Q10 | [21 stops during admission](ADMISSION_RECOVERY.md). In 12 runs the replicas held all originals between them. In 9 runs voting waited for explicit client retransmission of missing originals. |
| S02 · Q10 | [27 partition trials](PARTITION_RECOVERY.md). The connected pair certified 15 orders before reconnection. In 12 cases one original was unavailable. All 27 settled after rejoin. |

</details>

## Starting point

- [Three prototypes](README.en.md) share a single-process lab. I1–I2 results apply to the model tested. Completing I3–I6 requires simultaneous load, full failure testing, hardware costs and scaling data. [Original I1–I7 plan](../../simulations/computational/block_geometry/T05_integrated_scheduling/FULL_INTEGRATION_PLAN.md)
- [Original C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49454001584) passed all three arms, comparison and I4b2a regression. Each variant processed 720 requests with 649 successes and 71 rejections. C5 ordering and C6 execution are separate stages. The [24 short economic trials](../../simulations/computational/system_lab/evidence/comparison.md) use a different load.
- The [21 notice trials](../../experiments/hold_notice/README.md) and [36 fallback trials](../../experiments/hold_notice/FALLBACK.md) are separate experiments. S01 integrates them. The [equal aggregate capacity comparison](../../experiments/equal_capacity/README.md) covers part of S03 early. [Matched C6](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49471601747) passed with 94,241 ticks for v2 and 205,955 each for v1 and DAG-2. The [S03 trials](../../experiments/equal_capacity/S03.md#english) repeated the concurrent S02 workload.
- [Economic decisions](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#m06-m08-20261215) and [open items](QUESTIONS.en.md) are separate. A trial alone cannot amend a decision.

## Ten sprints

Test every new capability on R2-P9 v1, R2-P9 v2 and DAG-2 with the same inputs. Record failures, skipped runs and resource differences alongside performance. Preserve previous revisions and evidence.

<a id="s01"></a>
### S01 · Integrated payment notices

**Status** – [All 33 targeted shared-runner trials](../../experiments/hold_notice/INTEGRATED.md) passed. Verified final credit retires an earlier hold notice. I3–I5. [Q01–Q05](QUESTIONS.en.md#q01) · [Q61](QUESTIONS.en.md#q61) · [Q64](QUESTIONS.en.md#q64)

**Accepted launch order · [W04.5](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-5).** The first financial action after payer authorization and validation is to reserve the full debit immediately. For ordinary M01 transfers this includes the amount, levy and any U. On certified hold, enqueue the authenticated transaction details and start settlement in parallel. Neither delivery nor a storage acknowledgement is a prerequisite. A payment request alone reserves nothing. Failed holds cannot trigger positive notices. A retry retains the same transaction ID.

**Mandatory settlement · [W04.6](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/main/docs/en/01_IDEA_REGISTER.md#w04-6) · 2026-12-15.** After a durable certified hold and the launch of notification and settlement, the network must irrevocably credit the original amount to the original recipient exactly once. Launch means scheduling both operations. Delivery and acknowledgement are independent. Neither party disconnecting, message loss, timeouts nor restart can cancel the obligation. Only a certified debit for that same payment may consume the hold. After interruption the network resumes from retained evidence with the same identity and no new owner approval.

A request, intent or delivery ACK alone proves no guarantee. The receiver may see “Guaranteed, awaiting credit” only after verification of the obligation bound to the amount, recipient and transaction. Only verified final credit makes the funds spendable. When evidence cannot be verified the wallet shows pending. Late notices cannot reverse a credit.

[15 restart trials](../../experiments/hold_notice/COMMITMENT.md#english) passed with intact durable records. The [shared runner](../../experiments/hold_notice/INTEGRATED.md) now exercises resumption on restart, independent validation and competing repairs with a notifier outage. Availability affects completion time, never expiry.

[21 isolated trials](../../experiments/hold_notice/PARALLEL.md) passed. All 504 holds triggered both queues in the same slot. The final timeout remains open.

W04.2–3. Evaluate the fast channel for authenticated requests, acceptance, rejection and profile lookup. A storage receipt cannot authorize payment. **Additional test.** Requests, rejection, expiry and profile lookup move no funds. Correlate each event and prevent replay from starting another payment. Keep ECO-R004 experimental.

Add switches to the common runner for direct notice after verified reservation, durable acknowledgement, edge-disjoint fallback and proof readback from the receiver. Show held, pending and spendable balances separately.

**Completion.** With features off, reproduce the short control. Test each variant with lost notices, lost receipts, both paths down, delays, duplicates, restart and competing repairs. The same order yields the same final state. Prevent duplicate credit and unproven release. The interface describes exactly what a storage receipt proves.

<a id="s02"></a>
### S02 · Continuous concurrent processing

**Status** – [Laboratory criteria met](BOUNDED.md#english) at [d6cea666](https://github.com/neero03gds-a11y/UCSN-Coin/tree/d6cea666935370eb5569d47e13b8bc72c05e317d). The traces cover concurrent admission, voting during propagation, the quiet interval, overload and rejoin. All 120 competing pairs per run resolved in certified order. The client retained the originals when replicas deferred admission. Longer partitions, permanent data loss and sizing for independent clients remain open. I3–I5, H3–H5. [Q06–Q10](QUESTIONS.en.md#q06) · [Q62](QUESTIONS.en.md#q62)

**15 December 2026 · Review of [Codi’s interim assessment](id%C5%91k%C3%B6zi%20ki%C3%A9rt%C3%A9kel%C3%A9s.md).** Focused checks used revision `197cb2cc`, the first block of `scenario.json` and the notice-enabled runner. R2-P9 v1, v2 and DAG-2 agreed.

- **Commission rate.** A single 100-atom transfer cost zero commission at both 25 and 50 basis points. The signed request and order were identical, but economic states differed. The discounted sender lost distribution eligibility for one day in this example. The signed request omits the selected rate and network genesis identifier. The journal checks the separate input.
- **[Q06](QUESTIONS.en.md#q06) and [Q10](QUESTIONS.en.md#q10).** A profile-only block completed normally. Restart failed after interrupting the first saved local voting round. Empty and all-rejected batches without a system message stopped at publication. A rejected payment accompanied by a profile message also completed after interruption.
- **[Q33](QUESTIONS.en.md#q33).** The lab credited a normal reward of 50 UCSN for the profile-only first block. Its eligibility for issuance remains open. No new decision was made on the proposals, the [Q14](QUESTIONS.en.md#q14) architecture choice or sprint order.

<a id="s02-1"></a>
**S02.1 · 15 December 2026 · [Repairs and measurements](S02_1.md#english)**

- The signed request carries the commission rate. Replicas recompute the fee. The signature covers network, variant, version and genesis. In the 100-atom control the two equal charges now correspond to distinct requests and the expected eligibility outcomes.
- The journal closes empty and fully rejected batches without a block or reward when there are no system messages. Profile-only publication resumes after restart. The previous lab reward remains a control. [Q33](QUESTIONS.en.md#q33) stays open.
- The [regression test](../../simulations/computational/system_lab/test_s021.py) checks restart without re-signing. Old notice databases require the previous code. Use a fresh state directory for new runs.

<a id="s02-2"></a>
**S02.2 · 15 December 2026 · [Codi items 3–6 and measurements](S02_2.md#english)**

- **[Q41](QUESTIONS.en.md#q41).** All variants processed ten logical blocks in a one-second interval across the 30-day boundary. Adding an eleventh batch at an existing timestamp still closed the period once.
- **[Q62](QUESTIONS.en.md#q62).** Historical block reads for system-message validation dropped from 4,950 per peer to zero for 100 updates. Blocks and their state changes commit atomically.
- **[Q43](QUESTIONS.en.md#q43) and [Q44](QUESTIONS.en.md#q44).** Cumulative allocation updates claims on eligibility changes. Replay uses the earlier allocator as an independent control. Full audits still depend on wallet count.
- **[S09](#s09).** The common runner works independently of the historical experiment drivers. The full S09 comparison remains scheduled after the T10 baseline.

Codi items 7–9 keep their original places. Standalone nodes and keys belong to [S05](#s05). Open-network security review depends on the [Q22](QUESTIONS.en.md#q22) trust model and [S10](#s10). Physical performance and cost measurements belong to [S06](#s06) and [S07](#s07).

<a id="s02-3"></a>
**S02.3 · 15 December 2026 · [Settlement during isolation](PARTITION_SETTLEMENT.md#english)**

- Each variant settled five batches with the original two-signature quorum. Four batches per variant waited for a missing original. A singleton cannot decide.
- Returning peers applied 105 certified commands. Repeating every delivery left the wallets unchanged. Nine hard process stops covered the first durable debit, the point before reconnection and interrupted catch-up.
- Block publication, final posting and proof of spendable credit waited for catch-up. [Q10](QUESTIONS.en.md#q10) remains open for permanent loss and partitions spanning multiple batches.

<a id="s02-4"></a>
**S02.4 · 15 December 2026 · [Sustained concurrent processing](SUSTAINED.md#english)**

- [Q06](QUESTIONS.en.md#q06) and [Q08](QUESTIONS.en.md#q08) · 240 payment batches and one empty epoch. Per-ID and per-epoch traces show durable arrival, admission and voting during block dissemination. Financial execution waited for the preceding posting.
- [Q07](QUESTIONS.en.md#q07) · The 96-request burst left all IDs traceable. Arrival span and subsequent drain are measured separately. No admission limit is imposed in this experiment.
- [Q09](QUESTIONS.en.md#q09) and [Q10](QUESTIONS.en.md#q10) · Outage runs lost a notifier after HOLD, then isolated one ordering and wallet endpoint in each of three later batches. The client retried missed copies with the original signatures. All 480 credits were checked in three stores.
- [C6](../../simulations/computational/block_geometry/T05_integrated_scheduling/C6_RETRY.md) remains a historical control. The current staged run uses the same signed workload and fee rules as the two concurrent runs.

**Q09 · Existing evidence.** [L2.1](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/48991686759) passed 88 wallet cases. [L2.3b](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49001106964) passed 56 autonomous ordering cases including each single-replica crash. [I4a](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/49161227574) showed peer progress during financial actor pauses. In the [short suite](../../simulations/computational/system_lab/evidence/comparison.json), all 12 fault runs across three variants and four profiles recorded three replica catch-ups and 21 certificate replays each. [The runner](../../simulations/computational/system_lab/network.py#L251-L303) rotates the paused replica and checks unchanged state after repeated delivery. These remain controls. The [fixed notice sender](../../experiments/hold_notice/notice.py#L22) belongs to a separate experiment. Q09 targets its outage under simultaneous S02 traffic. An unavailable route alone does not reproduce this combination.

**Additional test.** Mix payments, payment requests, profile queries, votes and receipts. Label simulated messages for unavailable features. Trace every operation after offline catch-up and congestion. Payments remain independent of votes.

Run ordering, holds, settlement, proof handling and block propagation together while requests keep arriving. Retain staged C6 as the control. Include persistent queues, retries, catch-up after partition and conflicting requests.

**Completion.** A timestamped trace demonstrates overlap. Account for every request in the 720 workload, idle periods, overload, outage and rejoin. Separate active load from queue drain time. Measure queues, throughput and median, 95th and 99th percentile latency.

<a id="s03"></a>
### S03 · Equal resource comparison

**Status** – [S03 laboratory criteria met](../../experiments/equal_capacity/S03.md#english) at [399b4711](https://github.com/neero03gds-a11y/UCSN-Coin/tree/399b47111bb9bdcd014dcc034938d1d33b20f0fd). [Q11–Q14](QUESTIONS.en.md#q11) · [Q63](QUESTIONS.en.md#q63)

R2-P9 v2 used 45.30% fewer ticks than v1 with the common link budget on the base graph and 45.41% fewer with additional outages. The [cost table](../../experiments/equal_capacity/s03/costs.json) separates signed messages and simulated envelopes. Earlier 56-run and C6 controls remain available. On 15 December the owner approved R2-P9 v2 as the lead development candidate. Continue developing and comparing all three variants until a separate decision after S07 hardware measurements. S04 starts with [Q15](QUESTIONS.en.md#q15).

Match requests, arrival times, economic profile, CPU, port and aggregate link budgets. Publish network geometry and differences in faults separately. Repeat after S02 with multiple topologies, growing load, matched failures and varied initial states.

**Completion.** Retain inputs, final state, order and costs per run. Demonstrate enforcement with saturation tests. Compare traffic, queueing, processing, storage and recovery. Report conditions behind each difference for matching outcomes. Retain all three variants.

<a id="s04"></a>
### S04 · Mining and block eligibility

**Status** – in progress. [Q15–Q19](QUESTIONS.en.md#q15)

**[Q15 · Approved joint trial](../../experiments/mining/DUAL.md#english).** The first [ranked option](../../experiments/mining/README.md#ranking) passed standalone SHA-256d, synthetic Bitcoin AuxPoW and both mixed orders on all three prototypes. Work is checked before block storage and on replay in the opt-in lab. Live pools, ASICs and competing block eligibility remain open. After a simulated 90% capacity loss the mean interval rose to 10.10 baseline units until manual correction. [Q17 receiver-side measurement and block-only adaptation](../../experiments/mining/Q17_TELEMETRY.md#english) compared announced exit, sudden exit and delayed samples. An isolated observer confused delayed delivery with loss. [Existing H3 monitor with one alternate work query](../../experiments/mining/Q17_NEIGHBOR_PROBE.md#english) tested encoded payload cost, shared delays and an on-demand-only alternate route. [Q17 on v2 dedicated links](../../experiments/mining/Q17_V2_LOAD.md#english): 12/12 on time with 85 payment submissions and 15 block broadcasts, 0/12 when adding 296 L2 messages. [Q17 CPU reservation, priority and private routing](../../experiments/mining/Q17_CPU.md#english): with the same 296 L2 messages, 6.25% protected 12/12 deadlines, max 104 slots. [Multiple pools with the selected 6.25%](../../experiments/mining/Q17_MULTIPOOL.md#english): zero through six pools, paired ingress and L2 delays, additional live settlement timing. Live network cost and restart remain open. [Block-only return trial](../../experiments/mining/Q17_HASH_RETURN.md#english) measured recovery and the burst after miners returned. [V2 return-load trial](../../experiments/mining/Q17_RETURN_PAYMENTS.md#english) measured +566.54 slots on average to verified credit over 24 pairs. [Receiver-side replay](../../experiments/mining/Q17_RETURN_PAYMENTS.md#receiver-credit-timestamps) located 93.8% of the mean delay increase before the first durable destination credit. [S01 recipient notice](../../experiments/mining/Q17_HOLD_DELIVERY.md#english) arrived within eight slots of the certified hold in 48/48 trials; local wallet reader available. [V2 payment barriers and a fourth route](../../experiments/mining/Q17_PAYMENT_ROUTE.md#english) measured 368 vs 847 slots to first credit during the surge with selective waiting; adding the fourth route gave 435 slots. [Full mining stop and restart](../../experiments/mining/Q17_RESTART.md#english) measured the restart burst and slower adjustment to persistent capacity loss with a per-block elapsed-time cap.

Specify work, proof, target, difficulty adjustment, independent work ranges, block acceptance and reward rules. Provide shared test vectors and a reference miner. Evaluate CPU, GPU and combined execution.

**Completion.** All nodes verify the same proof identically. Handling invalid, late and repeated work is deterministic. Verify eligible block count, issuance, remainders and total payouts under competing blocks. Hardware selection also depends on S07.

Two distinct valid accepted blocks at one coordinate each earn their scheduled block subsidy. A shared transaction and its fee are booked once. The [Q18 accounting fixture](../../experiments/mining/q18_shared_coordinate.py) reproduced this in six arrival orders including alternate and duplicate work. The fixture takes the accepted pair as input. **Decision (2026-12-16).** When two distinct accepted blocks at the same coordinate contain the same certified transfer, split its miner fee share equally. If the share contains an odd number of smallest units, the producer of the first block in finalized ledger order earns the extra unit (5 units split as 3 then 2). The v2 ledger charges the signed operating fee U once. The first producer receives the rounded-up half at its checkpoint. The remaining half is reserved for that payment. A matching sibling at the same coordinate in that checkpoint or the next earns the remainder upon finalization. If none qualifies by the next final checkpoint, even an empty one, the first producer receives it. A later sibling earns its own block subsidy. [Payout and recovery trials](../../experiments/mining/Q18_PEER_ORDER.md#q18-fees-en). The sender pays once and each accepted block earns its scheduled subsidy. Duplicate delivery creates no additional entitlement. Compare checkpoint height first, then block index, then block hash, all in ascending order. A block accepted in a later checkpoint keeps that later position. [Q18 order trial](../../experiments/mining/Q18_PEER_ORDER.md#first-block-in-the-common-ledger): in 15 v2 runs, checkpoint height, block index and hash yielded a common order despite opposite arrivals. The proposal tick can rank the same pair differently. In the [v2 receiver trial](../../experiments/mining/Q18_PEER_ORDER.md#english), both blocks survived even at the same coordinate and numeric index. Each receiver recorded the identical certified transfer once by transaction ID, at its first valid inclusion. The [checkpoint trial](../../experiments/mining/test_q18_finalization.py) produced identical journals, two subsidies and one payment after recovery in all three arrival patterns.

<a id="s05"></a>
### S05 · Standalone node

[Implemented and tested in the shared runner: genesis identity, join, signed publications, block validation and replay.](GENESIS_SYSTEM_ADDRESS.md)

**Status** – in progress. The [standalone v2 node](S05_NODE.en.md) caught up from an empty directory over TCP and matched the final block and balances after interruption. T06–T09. [Q20–Q25](QUESTIONS.en.md#q20) · [Q65](QUESTIONS.en.md#q65) · [Q66](QUESTIONS.en.md#q66)

<a id="eco-r005-records"></a>
**ECO-R005 · Persist and retrieve redistribution events**

2026-12-24 · **Open development task** · [Declaration](../../research/en/2026-12-23_voluntary_redistribution_donation.md#eco-r005-declaration) · [Wallet WS04](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#ws04) · [WS06–WS07](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#ws06) · [S08 settlement](#eco-r005-settlement)

Validate the network, event type and version, signer authority, signature and prior references. Record a unique ID, target wallet and timestamp for each event, adding the block reference, position within the block and receipt at finality. Keep pending requests separate from final records.

| Event | Required data |
|---|---|
| Declaration | Wallet, text and version, signature, publication and separately approved name. Final publication enrols a neutral wallet. |
| Behavioural alert | Alert ID, algorithm version, observation window, reason and verifiable event references. |
| Veto case and response | Case ID, alert, target declaration, reasoning, response and status. |
| Vote | Case, eligibility proof, voter and polarity. Count at most one valid vote per eligible voter per case. |
| Suspension | Case, affected wallet, first valid negative ballot ID and effective start. Later votes in the same case do not restart the period. |
| Public appeal | ID, case, affected wallet signature, approved message text, references, time, substantive review and evidence of acceptance or rejection. |
| Ballot revision | Case, appeal, same voter, prior ballot, new polarity and signature. Preserve the old version in history. At most one competing revision of the same version can take effect. |
| Withholding and retroactive credit | Wallet, case, original settlement period and entitlement item, atoms, decision accepting the appeal and credit receipt. |
| Decision and exclusion | Case, valid positive and negative counts, closure, decision evidence, effective time and outcome. Preserve access to the prior declaration. |
| One-year donation | Instruction ID, beneficiary types and identifiers, split, 25%, 50%, 75% or 100%, start, expiry, independent name consent and signature. |
| Settlement | Cycle, instruction, actual entitlement, retained share, atoms per beneficiary and final receipt. |

**Internal messages and public appeals · [Wallet WS08](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#eco-r005-inbox).** Send encrypted, addressed UCSN notices to the affected owner for the case, suspension, decision and credit. Notify voters when an appeal is filed and when reconsideration opens. Keep private messages and read status off the public ledger. Publish the separately signed public appeal on the ledger. Support authorised lookup by case ID of the original vote, revision, decision and retroactive credit receipt. Network state changes do not depend on delivery or reading. On reconnect show one notice per event per recipient.

**Lookup.** Return current status and paginated history by wallet ID. Return related history by event, case, instruction or receipt ID. Support checking credits by beneficiary ID and cycle. Identify the final block in each response and allow replay up to a historical block. A public name is not a unique key. Omit unapproved names at submission. Keep personal financial statements and private data out of public responses.

**Acceptance test.** An identical submission returns the same ID and final receipt. Reject conflicting content under the same ID, invalid signatures and votes bound to another case. After restart, index rebuild, connection loss, retry and a fourth node catching up, verify matching state, order and receipts at the same final block. Check the history before a report, during review and after closure.

**[Cake Wallet base version · W08.3](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/45c2a17ad6cf20fe2ebae81e60512e31516f6942/docs/en/07_CAKE_INTEGRATION_SPRINT.md#coin).** Wallet development can start in parallel using clearly labelled local test data. Keep signing on the device and isolate Coin access behind the same module. For the first joint trial, agree on test addresses and signatures ([Q21](QUESTIONS.en.md#q21)) and a versioned interface ([Q25](QUESTIONS.en.md#q25)) for network identity, balances, history, quotes, signed submission and status after reconnect. The [Coin-only A → B test](../../simulations/computational/system_lab/test_wallet_baseline.py) provides expected balances and a durable credit for comparison. The lab signs internally. The [joint WS06–S05 trial](../../simulations/computational/system_lab/s05_exit_roundtrip_test.dart) verified the fee preview, signatures and final receipts for transfers in both directions using finalized sender participation. Sprint order is unchanged.

The [v2 per-owner Q25 balance query](S05_NODE.en.md) reports finalized, reserved, available and pending incoming amounts. The three-voter and reader trial checks this view across certified hold, reader restart and final credit.

**Common Wallet Core and API.** Use the same test client to request addresses, balances, eligibility, payout state, proofs and quotes from all variants. Send a signed test payment and verify final state after reconnecting. The network supplies authoritative amount, levy, any U and total debit. W08.2 compatibility and final wallet selection remain separate.

Provide a data directory, network ID, initial state, networking, peer discovery, keys, CLI, wallet interface, status and full resync. Start each architecture under its own test configuration. Prevent accidental cross-protocol traffic. W03.12 (Q20, Q61): design and verify a genesis-bound logical system address distinct from payment addresses and known/verified by every unit on joining, message-type-specific verification and decentralized handling, using valid and invalid/repeated inputs; preserve financial regressions.

**Completion.** Separate processes with independent keys and databases start, connect, transfer, verify blocks and recover after interruption. A new node converges from an empty directory. Each node works without reading another database or relying on shared test credentials.

<a id="s06"></a>
### S06 · Private physical testnet

**Status** – requires hardware. The [closed testnet kit](S05_TESTNET.md) supports local key generation, a shared public configuration and comparison of signed results from all three voters. The standalone S05 node verifies actual winning proofs from all three Q19 lanes. The first physical network run remains pending. [Q26–Q28](QUESTIONS.en.md#q26)

<a id="ping-01"></a>
**Accepted decision · 2026-12-22.** The merchant QR carries the network and receiving node identity. The wallet requests payment information (`payment-info`) at a known or discovered endpoint. After a valid reply the normal payment flow can continue without a separate PING-01 message. The reply confirms reachability at the time of the request. [Wallet route selection](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/651e0f7195b79d23bd3bff35e5a2926bc2cf0f2f/integration/cake/keys/lib/ucsn_lab/ws03/payment_route.dart)

**Executed measurement plan.** [Pinned software and results](S06_MERCHANT_QR.md). After the merged Wallet merchant QR trial, run unchanged v2 and optional discovery under the same load. For each variant, test a healthy route and a recipient disconnection immediately after a certified hold. Record the added probe time and traffic, whether and when the fast notice arrives, and the single final credit after reconnection.

**PING-01 · Proactive adaptive route discovery (2026-12-20).** Approved research plan linked to v2; the first software implementation and four matched trials are recorded above. In the experimental variant, upon entry of a valid recipient address, before approval, send one round-trip discovery message using existing adaptive neighbour monitoring, without changing financial state. Participating nodes append latency, load and known alternative neighbour-link information; the sender can select a better route in advance. Existing in-flight adaptive correction and fast temporal links remain unchanged. The recipient wallet may be offline if the network destination can be resolved. This is separate from W03 profile retrieval and does not initiate a payment or reservation. First verify the actual v2 neighbour-monitoring and routing code. Compare unchanged v2 with the single round-trip probe variant using identical workload and failure traces, without capacity reservations. Measure approval-to-finality latency, congestion, route corrections, CPU and additional traffic; fall back to existing routing on stale or missing replies. Rate-limit probes and validate reported load against measured outcomes. Preserve financial and single-execution invariants. This phase checks integration of the combined software. Physical trials belong to a later phase.


**S06 v2 published-kit trial.** Three Linux network namespaces ran release `12ec4d5`. All voters finalized Anna's transfer before the first voter's network interface was detached from the bridge. Heights reached 1/2/2 as the connected pair finalized Bela's return transfer. Restoring the link let the same process catch up automatically. All voters reported the same final block, balances and two receipts. Resubmitting Bela's signed order returned its original receipt. Anna and Bela finished with 4,244,995 and 748,745 spendable atoms, respectively, and zero reservations or pending incoming payments. [GitHub run and downloadable evidence](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50071928841)

**Suggested integration order before the hardware trial**

**Q24/Q54 · Rolling upgrade and backup.** Two published SHA-256-verified kits, `6fbb1d7` and `12ec4d5`, ran in separate Python environments on Linux. Each of three nodes upgraded individually; a new producer finalized with two old voters, and an old producer with two new voters. A height-one offline backup started in a separate directory after the original identity stopped and caught up to height three, matching the blocks, balances and receipts. SQLite integrity checks and replay succeeded. [Run and evidence](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50083791277). Physical, cross-OS and real schema-migration trials remain open.

**Q25 · Wallet economics.** The opt-in [M01–M03 trial profile](S05_NODE.en.md#wallet-economy) exposes 25-basis-point payments, exact exclusion time, and checkpoint-certified reference, eligibility and claim data. Linux, macOS and Windows startup trials matched across all three voters and the restarted node; the [release run](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706362) and the [three-variant comparison](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706252) passed. Higher load, the other two prototype network interfaces, and Cake-side proof verification remain open. Q68 shared levy is not an approved integration.

**Q27/Q28/Q25/Q67 · [Rotating partitions and per-operation measurements](S06_ROTATION.en.md).** Two GitHub runs on published kit `53cceef` rotated all three disconnected voters while the connected pair finalized. Finality stopped under 1+1+1 isolation; a reconnected pair finalized the fifth saved order without a new signature. Repeated partition, catch-up and wallet endpoint switching matched receipts, balances and economic proofs. The expanded run measured 720 signed application requests at 1/5/15 concurrency, with separate idle and interface counters. Physical machines, sustained scaling and Cake UI remain open.

1. Q24/Q54 – upgrade one node at a time between two published kits, reusing its data directory. Check voter identities, receipts and single posting while both versions run. Verify a backup on a separate instance.
2. Q27/Q28 – rotate the isolated voter. With all three voters separated, verify that finality stops. Measure catch-up as pairs rejoin and a link fails again.
3. Q25/W08.3 – use the same wallet client with its own key and saved order to query balances, history and receipts from two nodes. After reconnect, match the previously pending order to the same final debit.
4. Q67 – record wire bytes, elapsed time and database growth per operation in packaged node trials, with an idle baseline. Physical energy use belongs to S07.

Use Windows, Lubuntu and MacBook with separate processes, keys and valueless test funds. Record assignments, clock skew, bandwidth, versions and logs. Rotate roles to isolate hardware effects.

**Completion.** For all three architectures test installation, connection, two-way payment, cable or radio loss, partition, rejoin, host restart and catch-up. Logs establish matching state, receipt outcome and single posting. Three machines test functionality. Large-scale behaviour requires additional evidence.

<a id="s07"></a>
### S07 · Hardware and operating cost

**Status** – requires physical measurements. [Q29–Q31](QUESTIONS.en.md#q29) · [Q67](QUESTIONS.en.md#q67)

**M10/G12 measurement.** Compare an additional packet and operation against empty blocks. Separate payload, propagation, retries, repair, verification and state writes. Vary load for available transfers, requests, profiles, votes and community credits. Identify free operations and mark unavailable features unmeasured.

Separate idle, node-only, mining and combined consumption. Record instruments, temperature, CPU/GPU time, memory, storage growth, traffic by direction, useful work, rejections and failures.

**Completion.** Repeated matched workloads yield Wh per successful transfer, Wh per accepted block, traffic and storage. Separate miner costs from node costs. Record unit prices, uncertainty and idle correction.

<a id="s08"></a>
### S08 · M01–M10 and economic sustainability

**Status** – engine partly operational, final review after S07. I5–I6, SIM-013. [Q32–Q45](QUESTIONS.en.md#q32) · [Q68](QUESTIONS.en.md#q68) · [Q69](QUESTIONS.en.md#q69)

<a id="eco-r005-settlement"></a>
**ECO-R005 · Behavioural alerts, community veto and one-year donations**

2026-12-24 · **Open development task** · [S05 log](#eco-r005-records) · [Wallet WS07](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#ws07) · [WS08](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#ws08) · [ECO-R005](../../research/en/2026-12-23_voluntary_redistribution_donation.md) · [Earlier fraud experiment](../../experiments/redistribution/README.md)

1. **Alerts.** Compare recurring common funding, coordinated payment times and redistribution converging on a common destination. Measure detections and false positives under equal load with single and multiple wallets, families and a phone farm. Make reasons reproducible. A shared node, IP address, name or donation alone cannot justify exclusion. An alert carries no vote, suspension or debit.
2. **Voting.** Count only valid votes in that case. N is the number of negative votes for exclusion and P the number of positive votes for continued participation. For positive N + P, display 100 × N / (N + P) and 100 × P / (N + P). Show no percentages for zero votes. At valid closure a community veto requires **N > P**, independent of display rounding. Profile ratings do not count.
3. **Effect.** Final exclusion applies only to redistribution once effective. Sending, receiving and recovery remain available. Restoring or republishing cannot erase a decision. Expose economic eligibility, M03/M05, voluntary exit and community exclusion as distinct reasons.
4. **Donations.** Participants keep their full share without an instruction. For one year choose **25%, 50%, 75% or 100%** for verified aid organisations, miners maintaining the network or a split between both. Calculate the aggregate donation once from the actual entitlement for that cycle. Retained atoms plus all beneficiary credits must equal the entitlement. Account for miner support separately without changing base rewards or operating fees. Settle once even when the Wallet is offline. Expired instructions cannot start new transfers. Declaration and donation each require independent consent to publish a name.

<a id="eco-r005-pairs"></a>
**Completed transfers between private wallets · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#eco-r005-pairs)**

Start by measuring how often one private address paid another during the same window. Retain the shared recipient test as a separate control.

- **Counting.** At a fixed network and final checkpoint, include transfers finalised in the window, inclusive of its start and exclusive of its end. Track A → B and B → A separately by count, total atoms and chronology. Independent transfers of equal amounts count separately. Count a unique ledger settlement ID only once across blocks and receipts. Requests, holds, pending transfers and rejections do not count.
- **Classification.** Require distinct endpoints classified as private at settlement. Measure organisational and unknown cases separately. A missing public profile does not prove private status. Aggregate addresses into a wallet only with verified linkage. The network source for historical classification still needs verification.
- **Proposed measurement.** For each A → B settlement, find the first strictly later B → A settlement, and vice versa. Mark missing reverse transfers separately. One reverse transfer may be the next event for multiple observations but contributes its amount only once. Timing does not establish common ownership or the origin of funds.

**Small synthetic trial · 2026-12-24.** Within [0, 180), A → B settled at 0, 60 and 120. B → A settled at 15, 75 and 135 in the first case and 1, 61 and 121 in the second. With 1,000,000 atoms per transfer, both cases produced 3 settlements and 3,000,000 atoms per direction. Delays from A → B to the next reverse transfer were 15, 15, 15 and 1, 1, 1 respectively. These inputs establish no alert threshold.

Append a duplicate and a hold for the first record, a pending transfer, a rejection, a merchant payment, an unknown recipient and a transfer at the excluded endpoint. Testing all 13 rotations in forward and reverse order for both fixtures yielded 52 successful ordering checks. This local counting trial used predefined statuses. Joint node and Wallet testing remains open.

**Next simulation.** Match duration, transaction count and gross volume across family support, prompt expense sharing, repeated two-way transfers and an A → B → C → A cycle. Include identical traces with different real motives. These must give identical measurements and the ledger cannot decide the motive. Measure false positives and missed cases by scenario. Test cycles invisible to individual pairs separately. Counts and timing alone trigger neither voting nor suspension.

<a id="eco-r005-evidence"></a>
**Ledger reference verification · [Wallet WS06](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/prototype/docs/en/05_SPRINTS.md#eco-r005-evidence)**

Proposed algorithm and tests. Specific suspicious patterns and thresholds remain open. The ledger can substantiate a sequence of events. The sequence alone establishes neither intent nor fraud.

1. **Fixed inputs.** Bind the [S05 case](#eco-r005-records) to the network, final checkpoint, target declaration and wallet, observation window, rule ID and version, transaction IDs, allegation and rationale. The signed ballot must reference this exact revision. Prevent later substitution.
2. **Verification.** Each node reads its verified ledger. Check finality, time window, target role, transfer direction and the relationship required by the rule. Count each transaction once even across blocks. Reconstruct the entire scope required by the rule at the fixed checkpoint to prevent selective reporting. Use the same rule version, integer atoms and ledger order throughout.
3. **Outcome and effect.** A node missing history waits to catch up. Reject demonstrably invalid, unrelated or insufficient references with a reason. An unknown rule cannot verify a pattern. A successful receipt identifies the rule, checkpoint, supporting entries and outcome. Only the [first valid negative ballot](#eco-r005-appeal) tied to a verified case can suspend eligibility. An alert, receipt or appeal carries no vote.
4. **Replay.** For the same target, rule and verified events, reordering references, changing the reporter, rewording the rationale or using a fresh submission ID must never restart suspension. Replay the evidence after a successful appeal. Handling partially overlapping cases and genuinely new evidence requires separate review.

**Control test.** Use transfers from two distinct senders to B as a test fixture only. A → B and C → B match. A → B twice, or A → B and C → D, fail. Two customers paying the same shop also match despite potentially legitimate trade. Measure this false alarm risk. Never enable the fixture as a suspension rule. Require the same final outcome and reason code on four nodes after different arrival orders, restart and catch-up. Track false alerts, wrongful suspensions and missed cases separately.

**Reference check in isolation.** Synthetic ledger entries in order are 1 (A → B), 2 (C → B), 3 (C → D), 4 (A → B) and another copy of 1. Expected results for the supplied references only are [1,2] and [2,1,1] → same match, [1,1] and [1,4] → insufficient distinct senders, [1,3] → unrelated, [1,9] → missing on a complete ledger, [1,2] before sync → pending. Repeat in original order, reverse order and with left rotations of one and two entries. This isolated check covers neither full-window analysis nor voting.

<a id="eco-r005-appeal"></a>
**Suspension, appeal and retroactive settlement · 2026-12-24**

- **First negative vote.** Suspend redistribution eligibility from the first eligible, authenticated and final negative ballot in a valid open case. No negative majority is required for suspension. An alert, report, positive vote or invalid ballot cannot trigger it. Only a closed vote may impose final exclusion.
- **Held items.** Starting at suspension, compute what the wallet would otherwise have received in each original period, preserving all other eligibility conditions. Keep these items separate, unavailable for spending, forwarding or redistribution to others. Existing funds remain untouched.
- **Substantive appeal.** Once the public case message is under substantive review, voters may retain their vote or sign a revision of their own ballot. Replace the previous valid vote in the tally. Recompute counts and percentages. Neither filing nor an interim shift in percentages constitutes acceptance.
- **Acceptance.** A verified decision accepting the appeal lifts the case-specific suspension. Credit all otherwise due amounts retroactively and exactly once from the original items. Credit and mark each item settled atomically. Use the original entitlement item ID to prevent duplicate payment across retries, overlapping cases and restarts.

**Acceptance test.** After two positive votes the first negative already suspends. Two further negative votes bring the tally to 3/2. Following a substantive appeal, change one negative to positive. The result is 2/3, or 40% and 60%. After separately verified acceptance, a wallet without donations receives exactly 200,000 atoms for two held items of 120,000 and 80,000 atoms. Replaying the decision adds 0 atoms. Verify matching receipts and item histories on four nodes and the returning Wallet. An invalid appeal or one signed for a different wallet cannot open reconsideration.

**Joint Wallet test.** For validly closed cases, 51/49 negative/positive votes exclude, while 49/51, 50/50 and 0/0 do not. At 10,001/10,000 a negative majority still decides even when rounded percentages look equal. With 1,000,000 atoms due, the four rates divert 250,000, 500,000, 750,000 and 1,000,000 atoms respectively. One mixed 75% example gives 500,000 atoms to an aid organisation, 250,000 to miners and 250,000 to the owner. Test zero entitlement, expiry, invalid rates, repeated settlement and all four combinations of the two name permissions.

**Open decisions.** Alert thresholds, voter eligibility, quorum, closure time, criteria for substantive review and acceptance, treatment of held amounts without acceptance, effective time of final exclusion, one-year boundary cases, atom rounding and allocation among miners are still open.

**Additional test.** Compare measured cost and available revenue in matching periods and units. Separate season and reward gaps. After both reserves end, sufficient coverage implies zero supplementary U for this purpose. Any supplement studied for a shortfall goes entirely to mining operations. Preserve the community 67% and M08 split. Test two-party atomic settlement in an isolated ECO-R004 experiment alongside M01.

**Q69 · [Isolated ECO-R004 laboratory](../../experiments/shared_levy/README.md).** One SQLite transaction with two role-bound Ed25519 approvals, normal/increased rate and experimental gross T exercised 126 integer-atom configurations, seven regression tests, five actual process interruptions and concurrent replay. The local trial and [Linux, macOS and Windows CI](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50092819789) passed. Not network integration. The [2026-12-17 partial Q68 decision](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-recipient-deduction) approves deduction of the recipient's share from the incoming transfer, without separate prior recipient funding. [Fixed 50/50 split](https://github.com/neero03gds-a11y/UCSN-Coin/blob/main/decisions/en/2026-12-05_ECONOMIC_CONSENSUS.md#eco-r004-fixed-half) accepted; v2 lab rejects alternative split execution, eight local tests passed. The December 21 network implementation uses a gross request and a fixed 0.5% rate. The recipient covers the odd commission atom and the payer covers U. Reference turnover uses the gross request for the payer and net credit for the recipient. [Network and Cake tests](https://github.com/neero03gds-a11y/UCSN-Coin/blob/5f97bfde12bfbfa2916ad7b62e541ebcf952f0a1/tests/2026-12-21-v2/cake-50-50-es-v2-integracio.md)

Reconcile the decision log, code and outcomes item by item. Test low and high volume, extended inactivity, the 10% boundary, postponement, separate and joint exhaustion of both reserves and subsequent operation.

**Completion.** Account for every atom. Reconcile reserves, pending payouts, entitlements and fees with the ledger. Calculate coverage and shortfalls from measured costs. Link decisions to sources, tests and versions. Re-evaluate parameters if coverage is insufficient, keeping the community pool separate from operations.

<a id="s09"></a>
### S09 · Simplification and optimization

**Status** – driver separation moved forward to [S02.2](#s02-2). Full evaluation follows the T10 baseline. I7. [Q46–Q48](QUESTIONS.en.md#q46)

Identify costly or overlapping mechanisms. Disable each separately, then test combinations. Retain unchanged controls, sources and rollback instructions.

**Completion.** Adopt only measured improvements that preserve accounting, recovery and single execution. Keep all variants runnable alongside the chosen default.

<a id="s10"></a>
### S10 · Public testnet preparation

**Status** – planned. [Q49–Q56](QUESTIONS.en.md#q49) · [Q70](QUESTIONS.en.md#q70) · [Q71](QUESTIONS.en.md#q71) · [Q72](QUESTIONS.en.md#q72)

**Public status · [Q51](QUESTIONS.en.md#q51).** Test W03.16 single selection, draft changes, publication and historical lookup separately. Check the published status and preserve historical organizational votes. Under W03.17 individuals can pay and receive without a card and cannot be rated. Under W03.18 the other three statuses require at least one publicly checkable source. Test publication without a source, each link separately, both together and revisions. Under W03.19 test both, either or neither tax and registration number. Each existing number is required for businesses and aid organizations. Published changes restart data verification. Under W03.21 test a valid source without a displayed wallet address for businesses and aid organizations. They can still publish and receive verification votes.

**Aid organization · W03.22.** Verify that an official public registry entry is sufficient without a separate website. Check existing identifiers and keep community verification independent of the link.

**State card · W03.20.** Check the official country name, acting institution, any existing identifier and government or institutional URL. Compare the full address on that page with the UCSN address. Distinguish a match, a missing address, a mismatch and an unreachable page. A match does not grant community verification.

**Voting eligibility · [Q52](QUESTIONS.en.md#q52).** Test W03.13–15 against confirmed transfers, the 30-day activity boundary, reactivation and profile revisions. Check that a new organizational version restarts data verification. Individuals may vote on eligible organizations under the same voter rules. Neither tally applies to an individual as target. The S02 load fixture uses synthetic votes.

**Wallet acceptance test.** W08.2 selects Cake Wallet as the primary candidate. Record iOS, Android, macOS, Windows and Linux separately. Check the W03 card and, for organizational recipients, two independent tallies and the unrated state. W03.10 prohibits owner overwriting of their own community tallies. W03.11: test public-profile publication/update, publisher data-cost accounting and retrieval of an offline recipient's current profile from certified graph state, subject to Q62/Q66 measurements and protocol details. W03.12: verify profile and vote messages targeting the genesis system address, fee accounting and separation from ordinary transfers. M01 requires no recipient action. W03.9/W03.11/W06.1: entering an address shows the Info request button; only pressing it initiates retrieval. Display the contact card on a valid direct response or certified graph lookup; show a clear unavailable state if neither is available. Ordinary M01 transfers must remain possible without a separate aid directory or aid transaction type. Receive is reserved for supported shared requests. Display levy, any U, total debit and net credit before approval. Identify unavailable features.

Prepare release candidates for node, miner and unified test wallet. Include isolated test coins, installers, bootstrap peers, versioning, logs, recovery guide, issue reporting and an upgrade drill. The [wallet repository](https://github.com/neero03gds-a11y/UCSN-Wallet/tree/main) tracks its own development.

**Completion.** An external tester follows published instructions on a clean machine to install, sync, receive, send, recover and upgrade. Publish supported platforms and limitations. Decide separately whether to open the testnet after launch and recovery rehearsals.

## Release milestones

S05 targets a developer-run node. S06 targets a functional private network. S10 targets an installable public test build with entry criteria. **Before mainnet**, evaluate public testing, freeze protocol and genesis parameters, obtain independent review, verify release and recovery procedures and record a launch decision. See [Q57–Q60](QUESTIONS.en.md#q57). User messaging and external financial integrations remain later research under [POST-R001](../../research/en/2026-12-14_post_working_version_integrations.md).

## Maintaining this plan

At each development step, decision or new measurement, update the [current sprint](#sprint-status) and the affected sprint in both languages. Record what changed, what the evidence establishes, what remains open and the next step. Link existing Wallet decisions by W identifier and link measured outcomes to their evidence. Use this plan for project status reports.

Record the commit, command, variants, inputs, outputs, discrepancies and regression check for each completed sprint. Update the [shared log](SOURCES.md#updates) and both language guides with actual capabilities. Track adoption and implementation separately in the [register](QUESTIONS.en.md).
