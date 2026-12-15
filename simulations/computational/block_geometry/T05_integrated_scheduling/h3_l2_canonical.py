"""L2.3a: witness-independent command references and sealed-order fixture.
Reuse existing R/A/B, original transition and original financial checks.
Not an autonomous ordering, proof dissemination or M1 protocol.
"""
import sqlite3
from h3_wallet_replica import encode,decode,digest
from h3_transfer_proofs import ProofVerifier
from h3_l2_replica import verify_certificate

PREFIX="l2ref:v1:"

def request_ref(request):
    if "bps" in request:
        # Keep the existing sort order. Distinguish rates even when fees round
        # to the same atom. Network-specific witnesses stay outside this key.
        terms = dict(request)
        rate = terms.pop("bps")
        return request_ref(terms) + ":" + str(rate)
    return PREFIX+digest(["UCSN-L2-request-v1",request])

def decision_ref(cert):
    # The complete canonical command includes the predecessor state root
    # and logical reference to its required dependency. No collector,
    # transport route, signatures, ballot/rank or response ordering.
    return PREFIX+digest(["UCSN-L2-decision-v1",cert["wallet"],cert["slot"],cert["command"]])

class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS objects(ref TEXT,witness TEXT,body BLOB,PRIMARY KEY(ref,witness))")
    def close(self):self.db.close()
    def put(self,ref,body):
        with self.db:self.db.execute("INSERT OR IGNORE INTO objects VALUES(?,?,?)",(ref,digest(body),encode(body)))
    def get(self,ref):
        if not isinstance(ref,str) or not ref.startswith(PREFIX):return []
        return [decode(r[0]) for r in self.db.execute("SELECT body FROM objects WHERE ref=? ORDER BY witness",(ref,))]
    def count(self,ref):
        return len(self.get(ref))

class RefVerifier(ProofVerifier):
    def __init__(self,members,replica_keys,owner_keys,fee_policy,store):
        super().__init__(members,replica_keys,owner_keys,fee_policy)
        self.store=store
    def insert_request(self,body):
        # Original owner signature and exact request policy remain required.
        try:
            r=super().request(encode(body).decode())
            if r is None:return None
            ref=request_ref(r);self.store.put(ref,body);return ref
        except (KeyError,TypeError,ValueError,AttributeError):return None
    def request(self,ref):
        for body in self.store.get(ref):
            try:
                r=super().request(encode(body).decode())
                if r is not None and request_ref(r)==ref:return r
            except (KeyError,TypeError,ValueError,AttributeError):continue
        return None
    def valid_decision(self,cert):
        try:
            c=cert["command"];members=self.members.get(c["wallet"])
            return members is not None and verify_certificate(cert,members,self.replica_keys) and self(c)
        except (KeyError,TypeError,ValueError,AttributeError):return False
    def insert_decision(self,cert):
        if not self.valid_decision(cert):return None
        ref=decision_ref(cert);self.store.put(ref,cert);return ref
    def certified(self,ref,kind):
        for cert in self.store.get(ref):
            try:
                if decision_ref(cert)==ref and cert["command"]["kind"]==kind and self.valid_decision(cert):
                    return cert["command"]
            except (KeyError,TypeError,ValueError,AttributeError):continue
        return None

class SealedOrder:
    """Fixture supplies a trusted, already agreed ordered batch.
    Arrival order cannot alter the batch. Missing entries block readiness.
    Not a mechanism for agreeing on a batch or a production priority rule.
    """
    def __init__(self,ordered):
        assert len(ordered)==len(set(ordered)) and ordered
        self.ordered=tuple(ordered);self.have=set();self.late=set()
    def receive(self,ref,verify):
        if verify(ref) is None:return False
        if ref not in self.ordered:self.late.add(ref);return False
        self.have.add(ref);return True
    def ready(self):
        return self.ordered if self.have==set(self.ordered) else None
