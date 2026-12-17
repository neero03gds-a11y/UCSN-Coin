"""Per-run L2 dependencies and local settlement, derived from the I1 reference.

The ordering engine supplies certified requests. No historical driver, mutable
fixture ledger or workload is imported here.
"""
import collections

from model import require
from h3_lab_config import KEYS, MEMBERS
from h3_wallet_replica import encode, transition
from h3_transfer_proofs import ProofVerifier
from h3_l2_replica import Replica, verify_certificate, signed, valid_wire
from h3_l2_canonical import RefVerifier, Store


class Runtime:
    def __init__(self, count, epochs, *, owners=None):
        require(count >= 3 and epochs > 0, "missing producers or epochs")
        self.epochs = epochs
        self.owners = owners if owners is not None else {w: f"l2-test-owner-{w}".encode() for w in range(count)}
        self.roster = {w: MEMBERS for w in self.owners}
        self.requests = {}
        self.proofs = ProofVerifier(self.roster, KEYS, self.owners, self.fee_policy)

    def fee_policy(self, request):
        return self.requests.get(request["tx"]) == request

    def __call__(self, packet):
        return self.proofs.request(encode(packet))

    def verifier(self, store):
        return RefVerifier(self.roster, KEYS, self.owners, self.fee_policy, store)


DOMAIN = 'L2-I1-wallet-cert'


def command(state, r, kind, proof):
    return dict(wallet=state['wallet'], tx=r['tx'], kind=kind, amount=r['amount'],
                fee=0 if kind == 'credit' else r['fee'], ops=0 if kind == 'credit' else r['ops'],
                prev=state['root'], proof=proof)


class Local:
    def __init__(self, node, path, runtime, balances):
        self.node = node
        self.path = path
        self.store = Store(path / f"store{node}.sqlite")
        self.v = runtime.verifier(self.store)
        self.wallets = {w: Replica(node, path / f"w{w}n{node}.sqlite", w, b,
                                   MEMBERS, KEYS, self.v)
                        for w, b in enumerate(balances)}
        self.order = []
        self.inbox = []
        self.announced = set()
        self.stats = collections.Counter()

    def close(self):
        for r in self.wallets.values():
            r.close()
        self.store.close()

    def find_cert(self, w, tx, kind):
        r = self.wallets[w]
        for s in range(1, r.state()['height'] + 1):
            c = r.certificate(s)
            if c['command']['tx'] == tx and c['command']['kind'] == kind:
                return c
        return None

    def planned(self):
        # Reconstruct progress from local durable wallet state and proofs.
        for ref in self.order:
            r = self.v.request(ref)
            assert r is not None
            j = r['tx']
            k = str(j)
            src, dst = (r['source'], r['destination'])
            ss = self.wallets[src].state()
            ds = self.wallets[dst].state()
            terminal = ss['terminal'].get(k)
            if terminal == 'reject':
                continue
            if terminal == 'debit':
                if k in ds['credits']:
                    continue
                c = self.find_cert(src, j, 'debit')
                assert c is not None
                dep = self.v.insert_decision(c)
                assert dep
                return (dst, command(ds, r, 'credit', dep))
            if k in ss['holds']:
                c = self.find_cert(src, j, 'hold')
                assert c is not None
                dep = self.v.insert_decision(c)
                assert dep
                return (src, command(ss, r, 'debit', dep))
            hold = command(ss, r, 'hold', ref)
            if transition(ss, ss['height'] + 1, hold, self.v) is not None:
                return (src, hold)
            reject = command(ss, r, 'reject', ref)
            assert transition(ss, ss['height'] + 1, reject, self.v) is not None
            return (src, reject)
        return None

    def announce(self):
        out = []
        for w, r in self.wallets.items():
            for s in range(1, r.state()['height'] + 1):
                c = r.certificate(s)
                assert c is not None
                ref = self.v.insert_decision(c)
                assert ref
                if ref in self.announced:
                    continue
                self.announced.add(ref)
                out.extend(signed(KEYS, self.node, dict(protocol=DOMAIN, src=self.node,
                                                       dst=d, kind='wallet_cert', cert=c))
                           for d in MEMBERS if d != self.node)
                self.stats['announced'] += 1
        return out

    def ready(self, m):
        if m.get('kind') == 'wallet_cert':
            c = m['cert']
            r = self.wallets[c['wallet']]
            s = c['slot']
            if s <= r.state()['height']:
                return True
            p = self.planned()
            return s == r.state()['height'] + 1 and p is not None and (p == (c['wallet'], c['command']))
        r = self.wallets[m['wallet']]
        s = m['slot']
        x = r.load()
        return str(s) in x['rounds'] or s <= x['state']['height']

    def process(self, m):
        if m.get('kind') == 'wallet_cert':
            c = m['cert']
            r = self.wallets[c['wallet']]
            assert self.v.insert_decision(c)
            if r.catch_up(c):
                self.stats['network_catchup'] += 1
            else:
                self.stats['cert_replay'] += 1
            return []
        return self.wallets[m['wallet']].receive(m)

    def receive(self, m):
        if m['dst'] != self.node or not valid_wire(KEYS, MEMBERS, m):
            return []
        if m.get('kind') == 'wallet_cert':
            if m.get('protocol') != DOMAIN or not verify_certificate(m['cert'], MEMBERS, KEYS):
                return []
        elif m.get('wallet') not in self.wallets:
            return []
        if not self.ready(m):
            if m not in self.inbox:
                self.inbox.append(m)
            return []
        return self.process(m)

    def tick(self):
        out = self.announce()
        p = self.planned()
        if p:
            w, c = p
            r = self.wallets[w]
            s = r.state()['height'] + 1
            if str(s) not in r.load()['rounds']:
                assert transition(r.state(), s, c, self.v) is not None
                out += r.start(c)
                self.stats['starts'] += 1
        while True:
            ready = [m for m in self.inbox if self.ready(m)]
            if not ready:
                break
            self.inbox = [m for m in self.inbox if not self.ready(m)]
            for m in ready:
                out += self.process(m)
        out += self.announce()
        return out

    def states(self):
        return {w: r.state() for w, r in self.wallets.items()}
