# Standalone R2-P9 v2 node

[Closed testnet startup kit, three-voter comparison and Q19 pool trial (Hungarian)](S05_TESTNET.md)

The current S05 payment trial uses the [`network-v2` profile with independent voter certificates](#native-settlement).

[Magyar](S05_NODE.md) · [Sprint](SPRINTS.en.md#s05) · [Executable test](../../simulations/computational/system_lab/test_v2_node.py)

Each process generates an Ed25519 identity on first start and maintains its own SQLite journal. Bootstrap takes the genesis parameters, exactly three voter public keys and one or more peer endpoints. Each node signs its request for the next checkpoint. The serving peer signs the response, binding it to that request and its nonce.

For each checkpoint, the node checks v2 source finality, the predecessor, block proof and payment certificates. It replays the v2 ledger to derive fees, rewards and balances. Two distinct configured voter signatures authorize an atomic commit of the checkpoint and the account balances. A fresh node can retrieve and independently verify this certified history from any available relay. Nodes outside the voter roster can verify and relay the history.

## Automatic peer discovery

Start participating voters and the reader with `--discover` once. The first voter may wait for inbound connections. Other nodes need one reachable seed, for example `--peer 127.0.0.1:7401`. Voters advertise their listening address. When binding to a wildcard, use `--advertise IP:PORT` to specify a concrete address reachable from the other machines. Configure port forwarding separately when needed.

Each of the three configured voters signs its address, port and address sequence number bound to the network ID. Nodes exchange these records and persist them in local SQLite storage. An earlier announcement cannot replace a later one. Replies from a learned address must verify under the expected voter key. Discovery stays enabled for the same data directory across restarts.

First launch and restart of the reader using the same directory:

```sh
python ucsn.py node serve --config network.json --dir Reader --discover --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir Reader
```

In `test_discovered_voters_survive_seed_loss_and_reader_restart`, the two remaining voters finalize Anna’s payment after the seed and reader stop. The reader resumes from a saved contact. The test compares the block, full balances, receipt and both parties’ history after resubmission.

## Running the trial

Install the [dependencies](../../simulations/computational/system_lab/requirements.txt) for Python 3.11 or later. Run the following from the repository root to start the voters and the joining node on loopback TCP.

```sh
python -B -m unittest discover -s simulations/computational/system_lab -p test_v2_node.py -v
```

For manual operation, run `python ucsn.py node key --dir A` on each voter's host with its own data directory. Share the printed public keys. In a common `network.json`, set `version` to `ucsn-s05-r2_v2-1` and `voters` to the list of three public keys. Set `genesis` to the producer's `opening` and `policy`, plus `time_unit` and `work_profile` if used. All subsequent checkpoints arrive over the network. Start each process in a separate terminal.

```sh
python ucsn.py node serve --config network.json --dir A --listen 127.0.0.1:7401 --peer 127.0.0.1:7402
python ucsn.py node serve --config network.json --dir B --listen 127.0.0.1:7402 --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir C --listen 127.0.0.1:7403 --peer 127.0.0.1:7401
python ucsn.py node serve --config network.json --dir New --listen 127.0.0.1:7404 --peer 127.0.0.1:7402
```

The existing v2 producer exports numbered certified checkpoints with `python ucsn.py run --v2 --clean --scenario scenario.json --out producer --export-checkpoints wire`. Replace `NETWORK` with the network identifier printed at startup. Submit the first exported record and inspect the joining node with these commands.

```sh
python ucsn.py node offer --dir A --connect 127.0.0.1:7401 --network NETWORK wire/1.json
python ucsn.py node status --connect 127.0.0.1:7404 --network NETWORK
```

## Results

The control produced three checkpoints using the 48-block difficulty window and local BTC-AuxPoW proofs. The first voter stopped after persisting its vote and before anyone else saw it. Balances still matched genesis. It restarted and finalized the first checkpoint with its peers. A fresh node caught up through checkpoint two, went offline during the third and caught up again using its original identity and a surviving voter. After all three voters shut down, another empty node rebuilt all three checkpoints using the first joining node as its only relay.

| Value agreed by all three voters, the joining node and the control | Result |
|---|---|
| Latest checkpoint | `794e236b7ae390a9011b4f175dac81d6574c450ea46dc90c89333c1a6e1d195c` |
| Final block | `5043a41bbc0ff31d537f93d3a824aa6ff9a91c16a33282ada7a18d312c99a580` |
| Account balances in wallet order, in atoms | 5142991281, 5143091032, 5142991031, 100000, 100000 |

A state that diverged from local replay was rejected even with two valid node signatures. Resubmission preserved the finalized state.

**Scope.** The existing v2 lab producer provided payment and mining inputs. The inner payment certificates retain their lab key format. The standalone nodes authenticate network messages and cast votes using individual private keys. The following trial submitted an externally signed transfer directly to a standalone node. This test ran on one machine with explicitly configured peer endpoints.

<a id="direct-payment"></a>
## Submitting an owner-signed payment to a node

The sender signs the network ID, predecessor, next height, producer slot, source and destination accounts, amount, commission rate, operating fee and nonce with an external Ed25519 key. The receiving producer builds a mined v2 candidate from its own finalized history. The payment proof carries the original owner signature. Peers verify that signature during settlement and catch-up.

The first durable vote returns a `pending` receipt. Final balances stay unchanged until two distinct nodes sign the checkpoint. Resubmission of the original envelope to any caught-up node then returns the same `finalized` financial receipt.

**Configuration.** Use a separate development network with `genesis.work_profile` set to `q15-active48-v2-lab-v1`. Add a top-level `payments.owners` list of 32-byte lowercase hex Ed25519 public keys in opening-account order and an integer `payments.ops` fee in atoms. Both are bound to the network ID. Start the new network with fresh data directories. Existing configurations continue to accept exported lab checkpoints.

The commands below transfer 1,000,000 atoms from account 3 to account 4 with the default 0.5% commission. Substitute the network ID printed at startup for `NETWORK`. The external signing command reads a raw 32-byte Ed25519 seed on the sender's machine. Submission sends only the signed envelope.

```sh
python ucsn.py node payment-info --connect 127.0.0.1:7401 --network NETWORK > quote.json
python ucsn.py node sign-payment --quote quote.json --key sender.seed --source 3 --destination 4 --amount 1000000 > signed.json
python ucsn.py node submit --connect 127.0.0.1:7401 --network NETWORK signed.json
```

**Trial.** Three voters and an initially empty node ran in separate processes on one host. The first client closed its TCP connection before reading the reply. The producer stopped after persisting its first vote. Two nodes finalized on restart. A different producer built the second payment in the opposite direction. Each payment incurred an operating fee of 5 atoms.

| Final state | Account 3, atoms | Account 4, atoms |
|---|---:|---:|
| Opening | 5,000,000 | 0 |
| 1,000,000 sent to account 4, commission 5,000 | 3,994,995 | 1,000,000 |
| 400,000 sent back, commission 2,000 | 4,394,995 | 597,995 |

The restarted and fresh nodes agreed on the final block and every balance. A changed destination, wrong owner key and insufficient funds were rejected. A checkpoint with a bad owner proof or incorrect ledger result was rejected on replay even with two valid node signatures.

Two isolated voters received competing instructions for 3,000,000 and 4,000,000 atoms at the same height from an account holding 5,000,000 atoms. Each had sufficient funds in isolation. The third voter saw the 4,000,000-atom proposal first. After reconnect all three nodes retained that single debit. Retrying the other instruction returned `not-included` and the actual checkpoint ID.

**Scope.** This implementation handles one ordinary transfer per checkpoint, a configured operating fee, the lab clock and local BTC-AuxPoW work. The producer constructs inner hold, debit and credit certificates with the existing L2 lab protocol. The sender and the network finalizers use independent keys.

<a id="runoff"></a>
## Second round following three different first votes

Two of the three payment voters must agree to finalize. Two matching first votes finalize in round one, including when the deciding signature arrives late.

A runoff requires one signed first ballot from each registered voter on the same network, height and predecessor, for three different candidates. Each producer in this prototype can initiate one candidate per height. Producer slots follow the sorted public keys in the network configuration. Heights one, two and three select slots zero, one and two, respectively, and the order repeats. With only two conflicting votes and no retrievable third ballot, settlement waits.

Each node saves the first ballots and their candidates in its own SQLite database and validates the selected block locally. A second ballot signs the round, network, height, predecessor, producer, candidate and digest of the complete first-round certificate. It is persisted before publication. Settlement requires signatures from two distinct voters in the same round. Catch-up independently verifies the split and recomputes the rotating choice.

| Separate-process loopback TCP trial | Result |
|---|---|
| Three successive heights began with each voter isolated and supporting its own distinct candidate. After reconnection each voter polled only its next neighbor. | Producer slots zero, one and two won in order. All three voters agreed on the block and balances at each height. Retrying losing payments returned `not-included`. The sender's 5,000,000 atoms became 4,396,985 and the recipient received 600,000. |
| The minority voter first saw one conflicting first vote. The third voter later voted for the competing proposal. | The delayed 2–1 finalized in round one. Only the 4,000,000-atom payment settled, leaving the sender with 979,995 atoms. |
| The process exited after saving the third first ballot and before casting a second ballot. | Restarting without peers selected the winner from disk. A second restart returned the same signed ballot. With one second vote, balances still matched genesis. Reconnecting a peer finalized one block and one debit. An empty node recovered the same result. |

These trials cover crash, restart and delayed delivery with three fixed voters. Previously finalized journals remain readable. On upgrade, a node signs the round context for the original candidate of its own pending legacy vote. A runoff requires all three first votes with this context. [Executable tests](../../simulations/computational/system_lab/test_v2_node.py)

<a id="network-settlement"></a>
## Network certificates for hold, debit and credit

To reproduce the earlier trial, set `"settlement": "network-v1"` inside the `payments` object. Use the same configuration on all three voters and the reader. The profile contributes to the network ID and requires fresh data directories. Existing networks can continue with their original configuration and journals. Clients use the same `sign-payment` and `submit` commands.

The voters first select one proposed block. Each checks the owner-signed instruction, the three proposed operations and the resulting balances. Hold, debit and credit then each require a separate quorum of at least two distinct voter Ed25519 signatures. Each signature binds the network, checkpoint, operation and previous step. The node persists its signature before forwarding it. The `settlement` field of the `get` response contains the signatures for all three operations.

A certified hold reduces the sender's available funds by the amount plus commission and operating fee. The `node status` command returns `balances`, `reserved` and `available` per account. Once credit is certified, the node persists the final checkpoint and account balances in one database transaction and releases the hold. All three voters replicate both accounts.

| Separate-process TCP trial on one host | Result |
|---|---|
| The receiving node exited immediately after persisting the two-signature hold, before the first debit signature. | Of the sender's 5,000,000 atoms, 1,005,005 were reserved and 3,994,995 remained available. Another node rejected a competing 4,000,000-atom order. |
| The receiver restarted offline and received the original signed instruction again. The initiating node also restarted and reconnected. | The hold survived. One block finalized, leaving the sender with 3,994,995 atoms and the recipient with 1,000,000. All three voters and a reader starting with an empty database returned the same final block, balances and final receipt. |
| In a separate run, the other two voters communicated while the receiver stayed offline. | They certified debit and credit. The returning receiver caught up and returned the same final receipt on resubmission. |

These trials use one transfer per checkpoint and three preconfigured voters. The L2 lab still assembles the inner operation proofs for the proposed block. The network profile requires the independent node certificates during both live settlement and journal replay. [Executable tests](../../simulations/computational/system_lab/test_v2_node.py)

<a id="debit-restart"></a>
### All three voters stop after certified debit

The uninterrupted control and interrupted run used the same genesis, test identities and signed instruction for 1,000,000 atoms. Each run started with independent empty journals. Before the stop, the test controlled delivery of signed packets over TCP. Voters A and B each held two valid debit signatures. C still had only its own. All three held the same two-signature reservation, and none had signed credit. The test read this evidence back from the three live processes, then killed all three.

| Restart order | Verified result |
|---|---|
| C, one message behind, started alone | The proof recovered from disk matched its pre-stop proof. Of the sender's 5,000,000 atoms, 1,005,005 remained reserved. The recipient's posted balance was zero. |
| A connected to C | The two voters completed the transfer without another client request. One block finalized, leaving the sender with 3,994,995 atoms, the recipient with 1,000,000 and no remaining reservation. |
| B joined, followed by a reader with an empty database | On all four nodes the entire finalized block and every account's posted, reserved and available balances matched the control. Only then did the client retry. Each node returned the control's final receipt and retained the same balances. |

The control also exposed a one-way synchronization gap. A voter that had received a final certificate on another link could already be requesting the next height from a peer still waiting for that certificate. In this case S05 periodically reads the peer's signed status and sends its first missing finalized checkpoint. An independent regression test recovered two missing blocks on an inbound-only voter. All trials ran on one host, with separate processes and databases. [Executable tests](../../simulations/computational/system_lab/test_v2_node.py)

<a id="native-settlement"></a>
## Building blocks from owner and network signatures

Set `"settlement": "network-v2"` inside `payments` for a new S05 trial network. The network ID includes the profile. All participants start from new data directories with the same configuration. Existing `network-v1` configurations continue to operate with their own networks and journals.

The producer builds a proposal from the owner's Ed25519-signed instruction. Each voter reproduces R2-P9 parent selection from its own finalized history and the instruction. It recomputes the block contents, fees and projected ledger state and checks the proof of work against the lane target. The proposal contains no lab-generated ordering, hold, debit or credit certificates.

The finalized record carries the selected proposal alongside independent node signatures in its `settlement` field. Hold and debit bind the sender and total charge, credit binds the recipient and transferred amount. Every step binds the network, instruction, candidate and preceding step. Posting requires two distinct voter signatures for each of the three steps. Different valid voter pairs can attest to the same candidate, so the block identifier refers to that candidate.

| Fresh observer with its own key | Result |
|---|---|
| With lab proof generation disabled, a peer delivers a certified hold and one debit signature over TCP. | Duplicate delivery and an offline restart preserve the 1,005,005-atom hold. The posted recipient balance is zero. |
| The second debit signature and then the first credit signature arrive. | Debit is certified. The observer retains the hold while waiting for the second credit signature. |
| The full certificate arrives, then both certificate delivery and client submission repeat. | One finalized block, one debit, one credit. The sender has 3,994,995 atoms, the recipient has 1,000,000 and all holds are cleared. All three voters and the observer agree on the block, every balance and the receipt. |

### First trial with the WS03 wallet

Two disposable accounts were created in the standalone WS03 Linux key screen. Both passed its local signing challenge. The test decoded the two public identifiers copied from the screen and assigned their Ed25519 keys to two accounts at S05 genesis. An S05 test sender transferred 100,000 and 250,000 atoms to the respective accounts. These were their final balances after retry and two-block reader catch-up. Only the public recipient identifiers are included in the executable fixture.

### Sending from the unlocked WS03 wallet

The wallet requests a `wallet-quote` from its configured S05 voter for the sender and recipient public keys. In the screen test it displayed the recipient, a payment of 1,000,000 atoms, commission of 5,000 and an operating fee of 5. All 5,000,000 opening atoms remained available until approval. The wallet signature binds both public keys and account indices, amount, fee terms and block anchor. Voters check the keys against the genesis account mapping. Earlier index-only orders can still be replayed.

The wallet verified the responding voter's signature and queried `payment-receipt` with the original signed order. A single voter returned a pending receipt. After quorum returned, all three voters and a reader starting with an empty database agreed on the final block and balances. The sender retained 3,994,995 atoms and the recipient received 1,000,000. Reopening the wallet and resubmitting its saved order returned the same final receipt and balances. The trials used separate node processes over local TCP.

[Executable node tests](../../simulations/computational/system_lab/test_v2_node.py) · [Wallet test instructions](https://github.com/neero03gds-a11y/UCSN-Wallet/blob/ws03/cake-native-trial-packages/integration/cake/README.md#s05)

<a id="prior-transfer"></a>
### Prior finalized transfer between two wallets

S05 `network-v2` voters and readers serve `prior-transfer` for two registered wallet public keys. Either party may have sent the payment. Each node indexes the first direct transfer per pair when the payment is finalized and rebuilds that index from its verified journal at startup. A hold, certified debit or single credit signature leaves the result empty.

```sh
python ucsn.py node prior-transfer --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --first OWNER_A --second OWNER_B
```

Use the hexadecimal owner keys from genesis. The outer `height` and `checkpoint` identify the responding node's finalized tip. The `transfer` field contains the first matching height, checkpoint and block ID, or `null` if there is no match through that tip. A lagging reader can speak only for the history it has verified. The client verifies the request-bound response signature and the supplied node key. To inspect the full certified record, request the matching height with `get`.

Resubmission and a later transfer in the opposite direction preserved the first reference. Three voters and a reader that caught up from an empty database and then restarted without peers returned identical results. This provides the prior-payment prerequisite for W03.13 trust voting. Vote admission and target-profile verification remain separate work. [Executable tests](../../simulations/computational/system_lab/test_v2_node.py)

Two voters finalized the return transfer while only its producer initiated TCP connections. When the peer has no candidate at the queried height, the connecting voter relays its saved first-round ballot. The receiver applies the same candidate checks and settlement rules used when pulling a ballot.

<a id="data-vote-activity"></a>
### Thirty-day owner activity for data verification votes

On a WS06-enabled S05 network, `community-info` reports voter activity for the **next quoted block height**. The last owner activity comes from finalized economic history. The permission query, candidate builder and verifying peers use the same protocol clock. Target role and profile version have separate admission rules.

A new or amended data vote requires less than 30 days since the last qualifying owner action. At the deadline the existing vote still counts and can be withdrawn. Incoming funds, voting and pending outgoing payments do not renew the clock. The first newly finalized owner payment restores data voting. Trust voting continues to use the prior finalized transfer between the two wallets.

The TCP test finalized a data vote one second before expiry. The next candidate fell exactly on the deadline. Its quote reported inactivity, the amendment was rejected and a trust vote could still finalize. All three voters allowed the amendment after the first new outgoing payment finalized. A reader starting with an empty database obtained the same result and retained it after an offline restart. A test-only protocol clock skipped the idle interval while preserving the full 30-day threshold. A separate transition test covers one millisecond before expiry. [Network test](../../simulations/computational/system_lab/test_v2_node.py) · [Vote transitions](../../simulations/computational/system_lab/test_v2_community.py)

<a id="mixed-runoff"></a>
### Mixed 1–1–1 runoff with a payment, profile revision and data vote

At height four, each voter received a different valid instruction signed against the same parent. The candidates were a 1,000,000-atom payment, an update to a charity's profile and a change to an existing data vote from no to yes on the original profile. Three assignments placed each operation with the producer selected by the rotating order.

Each assignment ran twice from the same finalized prefix with identical identities and signed instructions. The test controlled first-round delivery over TCP and read all three signed first ballots back from every voter while checking that account balances were still unchanged. The control then continued running. In the interrupted run all three processes stopped before the second round and the normal executables resumed from their journals.

| Winning operation | Verified effect |
| --- | --- |
| Payment | One debit of 1,005,005 atoms and one credit of 1,000,000. The hold cleared. Profile version one and the original no vote remained. |
| Profile update | Version two began with zero data votes. The no vote remained in version one's history. A new submission anchored to the next height but signed for version one was rejected. |
| Data vote | A single yes replaced the no vote on version one. Sender and recipient balances were unchanged. |

All three voters and a reader starting with an empty database returned the same finalized block, account state, profile and counts. Repeated submissions on each node returned `finalized` for the winner and `not-included` for both other candidates, without changing the state. The control and restart runs compare finalized contents and outcomes. Different valid voter pairs can certify the same block. [Executable test](../../simulations/computational/system_lab/test_v2_node.py)

## WS06 · Publication fees and voluntary exit

On a `ws06-v2` network the first pair in `payments.profile_rates` takes effect at height 1. Subsequent activation heights strictly increase. The second value is the whole-atom price per 1024 bytes. The schedule is bound to the network ID. The development example uses `[[1,17],[5,23]]` as measurement inputs.

For a publication or update, nodes verify the approved `fee_atoms` against the entire canonical signed message size, rounding up to a whole atom. The system address receives the message. The charge flows from the publisher into block operating-fee settlement. An incorrect charge, insufficient funds or a stale quote cannot cause a new debit. Voting, withdrawals and lookups are free.

An owner-signed `participation=false` addressed to the same account suspends new votes, vote revisions and new community allocations until re-entry. Earlier votes keep counting under ordinary version and activity rules and can be separately withdrawn. Transfers, incoming credits and previously earned entitlements continue to settle. Re-entry requires the owner’s signed `participation=true` message.

### Transfer commission after voluntary exit

The `wallet-quote` uses the sender’s last finalized participation state. After a finalized exit it returns `bps=0`, `commission=0` and `debit=amount+ops`. The recipient receives the full amount. An active sender pays the usual commission even when the recipient has exited. Finalized re-entry restores the active rate. Block verification and journal replay validate the signed rate against the finalized parent state.

A certified hold covers the original amount and both fee components. S05 completes the transfer at the selected height. An exit request that receives `occupied` needs a fresh request anchored at the next height. An unused payment quote from before a finalized exit requires a fresh quote and signature. Resubmission of a completed order returns its original receipt.

New `ws06-v2` networks default to `payments.exit_commission=sender-participation-v1`, which is bound to the network ID. To continue an earlier `ws06-v2` journal, set this field to `legacy` on all voters and readers. This reconstructs the original network ID and preserves historical signed fees. Use a separate data directory and matching wallet connection profile for the new test network.

### Single-wallet balance (Q25)

`wallet-balance` returns the responding node’s locally verified view in atoms for one registered owner public key. Response version 1 includes the height and checkpoint of the finalized tip. `confirmed` is the finalized balance. `reserved` includes the amount and fees of an outgoing hold certified by two voters at the next height. `available` is confirmed minus reserved. `pending_incoming` is the net amount due to the recipient of a certified hold. It moves to the finalized balance after the second credit signature and commit. Pending values can change at the same finalized tip as the node receives settlement evidence.

```sh
python ucsn.py node wallet-balance --connect 127.0.0.1:7401 --network NETWORK --owner OWNER --node-key NODE_KEY
```

<a id="incoming-transfers"></a>
### Retrieving finalized incoming transfers

Query a `network-v2` voter or reader with the recipient's registered hexadecimal public key. The response lists direct payments credited to that recipient in ascending height order. Each entry contains the sender's public key and all fields from the original finalized payment receipt. The `amount` is the recipient credit in atoms and `debit` is the sender charge including fees. An outstanding hold or partially certified payment becomes visible only after final credit. Mining rewards and community operations are separate ledger events.

```sh
python ucsn.py node incoming-transfers --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --recipient OWNER --limit 25
```

The `receipts` array is one page. The outer `height` and `checkpoint` identify the responding node's finalized tip. Page size is 1–100 and defaults to 25. After processing a page, save its entire `cursor` object as JSON and pass `--cursor cursor.json` on the next call. A true `more` flag indicates additional receipts. The last page, including an empty page, advances the cursor through the observed tip for later polling. A different node can resume after checking the network, recipient, height and checkpoint. A lagging reader returns `reader behind history cursor` until it catches up.

A reader went offline and missed two incoming payments. All three voters and the recovered reader returned identical receipts, including on one-entry pages. Resubmission left a single history entry. In a separate upgrade test, nodes running the previous `997e113` revision finalized a payment of 50,000 atoms. Using the same identity and journal offline, the new node returned the original receipt. Rolling back to the earlier executable preserved the block, balances and receipt. [Executable network test](../../simulations/computational/system_lab/test_v2_node.py)

<a id="outgoing-transfers"></a>
### Finalized outgoing transfers

Query a `network-v2` voter or reader with the sender's registered hexadecimal public key. Each finalized direct payment receipt includes the recipient public key, the credited amount (`amount`), commission (`commission`), operating fee (`operations`) and total sender charge (`debit`). Both sides share the payment ID, block ID and checkpoint.

```sh
python ucsn.py node outgoing-transfers --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --sender OWNER --limit 25
```

Pagination and resume follow the [incoming transfer](#incoming-transfers) protocol. The outgoing cursor binds the network, sender, direction and verified checkpoint. A hold or a partially certified debit appears as a transfer only after final credit. On restart the node reconstructs both lists from its verified journal.

| Direction | Credited atoms | Commission | Operating fee | Total debit |
| --- | ---: | ---: | ---: | ---: |
| Anna → Béla | 1,000,000 | 5,000 | 5 | 1,005,005 |
| Béla → Anna | 250,000 | 1,250 | 5 | 251,255 |

A reader went offline before both transfers, restarted with its original identity and database, and caught up from a peer. Resubmitting both original signed instructions twice on each of the three voters and the reader returned the original receipts. Each payment appeared once in the sender's outgoing list and once in the recipient's incoming list. Opening balances of 5,000,000 and zero became 4,244,995 and 748,745 atoms with no outstanding holds. [Executable network tests](../../simulations/computational/system_lab/test_v2_node.py)

<a id="wallet-economy"></a>
### Discounted transfers and certified economy data (Q25, M01–M03)

This experimental S05 v2 profile is available on a **new, separate test network**: pass `--wallet-economy` to `testnet config`. The genesis-bound `payments.wallet_economy = "m02-m03-proof-v1"` parameter enables the 25-basis-point rate and the economic state root. It changes the network identifier: this is a fresh test genesis, not a rolling upgrade of an existing data directory. Without the flag, the previous behaviour and identifier remain unchanged. Production parameters are not finalized.

- `wallet-quote` accepts an optional integer `bps`: 25 (discount), 50–10000 (normal or increased), or 0 for an exited sender. Omission retains the earlier 50/0 default. The new profile returns selectable rates in `commission_rates`. The M03 proportional exclusion applies to a discounted transfer and accumulates with any remaining exclusion. The signed envelope and receipt are unchanged. Sender pays levy and separate U; recipient receives T.
- `wallet-economy` is read-only and takes `owner`, the wallet's 32-byte hexadecimal public key. It returns `network`, `height`, `checkpoint`, `binding`, `view`, `proof` and `certificate`. Its view is finalized: a speculative candidate or hold does not change it.
- `view` contains incoming/outgoing reference volumes, the applied reference and source, earned/pending/paid community claims, and the same totals for levy-derived claims, in atoms. `participating` differs from `eligible`; the latter is ordinary activity/exclusion-based eligibility, subject to the separate opening activity exception. Times and durations in seconds are exact rational `[numerator, denominator]` values relative to the test-genesis clock, not wall-clock dates or floats. This is the present lab policy, not production economics.

Query:

```sh
python ucsn.py node wallet-economy --connect 127.0.0.1:7401 --network NETWORK --node-key NODE_KEY --owner OWNER
```

**Wallet verification.** Verify the responding node signature and expected network, digest the binding and verify the owner. The `certificate` is a base64-encoded canonical finalized block packet. Decode and verify the body digest against the checkpoint and height, at least two distinct configured voter signatures, and, for payment blocks, the hold/debit/credit certificates. The leaf is `digest(["UCSN-S05-wallet-economy-v1", "leaf", view])`; combine the side-labelled sibling hashes in `proof.path` using `digest(["UCSN-S05-wallet-economy-v1", "branch", left, right])`. Match the result to `proof.root` and the certified body `economic_root`. At height zero the certificate is null: there is no finalized block proof yet. A genuine historical certificate alone cannot establish freshness; reconcile the checkpoint after reconnecting. The current proof is measured on five test accounts; scaling is a separate task.

[Automated test](../../simulations/computational/system_lab/test_v2_node.py) · [Release workflow](https://github.com/neero03gds-a11y/UCSN-Coin/actions/runs/50084706362). Shared-levy payment requests (ECO-R004/Q68–Q69) are not part of this change; M01 is preserved.

## Dual approval and certified incoming notices

Create a fresh network with `testnet config --shared-levy`. This also enables certified economic views. Use `node wallet-quote --shared`, then the recipient's offline `node request-shared`, the sender's offline `node approve-shared`, and the ordinary `node submit`. Both approvals bind the same network, previous checkpoint, height, parties, gross amount, rate and operating fee. A changed tip requires a fresh quote. The 0.5% levy is shared equally, with any odd atom paid by the recipient. The sender pays U. For 1,000,200 gross atoms and U=5, the debit is 1,002,705; the credit is 997,699. Outgoing and incoming reference amounts are 1,000,200 and 997,699 respectively.

`node incoming-notice --owner B --after H --wait-ms 5000 --connect HOST:PORT --network ID --node-key NODE` returns the next finalized incoming transfer, the current certified hold, or idle. Advance the cursor only on finalization. A wallet can wait independently of settlement and resume from its last finalized height. Validate the packet and quorum before displaying its state. Cake integration is a separate step.

The receiving CLI authenticates the voter roster against its pinned network ID, checks the signed payment and recipient, and requires two hold attestations for a reservation or two attestations for each of the three settlement phases for final credit.

Request the discounted quote with `wallet-quote --bps 25`. The `wallet-economy` CLI checks the network-bound roster, the payment certificate and the wallet inclusion path. It returns `verified-checkpoint` for a certified block and `genesis-node-report` before the first block. In a local synthetic test, all 10,000 account paths reconstructed the same root in 14 steps each.

<a id="q18-native"></a>
## Same-coordinate blocks in native S05 · 21 December 2026

Add `--q18-siblings` to the usual `testnet config` command for a new network. Start one configured voter with `node serve --mine-siblings` and give the quoting voter `node serve --q18-peer HOST:PORT` pointing to the other miner. Use the regular `--peer` connections for voting and synchronization. Wallets continue to use `submit`. The Q18 option binds the rules to genesis. Existing networks can replay their original journals.

Two processes independently mine the same signed payment against the same prefix at the same site, with separate producer-bound work. Voters validate the group before voting. Both blocks survive in the graph. Their shared slot and distinct hashes determine Q18 ledger order. A single sequence of hold, debit and credit attestations settles the payment. If the optional miner is unavailable or declines the job, the primary can finalize by itself. The [next-checkpoint profile](#q18-late) also supports arrivals after voting has started.

The integration test starts three voting processes and a late reader with separate keys and directories. It checks miner balances, wallet histories and complete block membership, then restarts the primary and finalizes another payment. From `simulations/computational/system_lab` run the command below. Set `UCSN_Q18_REPORT` to an output path to save the public evidence.

```sh
python -m unittest -v test_v2_node.Standalone.test_native_q18_independent_sibling_miners
```

<a id="q18-late"></a>
## Late sibling in the following checkpoint · 21 December 2026

Use `testnet config --q18-late` on a fresh network to enable both same-checkpoint and next-checkpoint settlement. The participating miner uses `--mine-siblings` and the quoting voter uses `--q18-peer HOST:PORT`. The voter's local `--q18-wait-ms` setting controls the first-ballot wait (1–8000 ms, default 8000). The work request can finish after voting has started. The miner and the voter receiving the reply independently journal it in SQLite. The next producer looks for work for the previous confirmed payment in its journal and on its configured or discovered peers.

Voters check the previous payment, original anchor, site, parents, historical work target and miner signature. A producer already rewarded for that job is ineligible for another reward on it. The Q18 ledger pays the reserved fee share to the late miner. The original payment receipt remains tied to the first checkpoint.

Admission lasts one checkpoint. Work must be available to the next proposer during assembly. If none qualifies, Q18 releases the reserved amount to the first miner. A new payment or a system message can carry the block; a late reply alone does not trigger a new checkpoint. Existing networks retain their genesis-bound rules.

```sh
python -m unittest -v test_v2_node.Standalone.test_native_late_q18_after_first_ballot test_v2_node.Standalone.test_native_late_q18_with_new_transfer
```
