# Standalone R2-P9 v2 node

[Magyar](S05_NODE.md) · [Sprint](SPRINTS.en.md#s05) · [Executable test](../../simulations/computational/system_lab/test_v2_node.py)

Each process generates an Ed25519 identity on first start and maintains its own SQLite journal. Bootstrap takes the genesis parameters, exactly three voter public keys and one or more peer endpoints. Each node signs its request for the next checkpoint. The serving peer signs the response, binding it to that request and its nonce.

For each checkpoint, the node checks v2 source finality, the predecessor, block proof and payment certificates. It replays the v2 ledger to derive fees, rewards and balances. Two distinct configured voter signatures authorize an atomic commit of the checkpoint and the account balances. A fresh node can retrieve and independently verify this certified history from any available relay. Nodes outside the voter roster can verify and relay the history.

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

**Scope.** The existing v2 lab producer provided payment and mining inputs. The inner payment certificates retain their lab key format. The standalone nodes authenticate network messages and cast votes using individual private keys. End-to-end processing of new, externally signed transfers by the standalone nodes remains an S05 task. This test ran on one machine with explicitly configured peer endpoints.
