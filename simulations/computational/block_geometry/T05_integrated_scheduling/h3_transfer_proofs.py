"""H3.2b research proof verifier: exact request -> hold -> debit -> credit.

No mutable remote-state queries. Membership and owner keys are configured
trusted inputs in this crash-fault test, not production key management.
All monetary units are integer; fee_policy validates the signed amount.
"""
import hmac
from contextlib import contextmanager
from contextvars import ContextVar
from h3_wallet_replica import encode,decode

COMMAND_KEYS={"wallet","tx","kind","amount","fee","ops","prev","proof"}
REQUEST_KEYS={"tx","source","destination","amount","fee","ops"}

# Historical H3 experiments have no manifest. The common runner always
# installs a domain for admission, financial votes, notices and replay.
PAYMENT_DOMAIN = ContextVar("payment_domain", default=None)

@contextmanager
def payment_network(manifest):
    domain = tuple(manifest[k] for k in ("network", "version", "variant", "genesis"))
    token = PAYMENT_DOMAIN.set(domain)
    try:
        yield
    finally:
        PAYMENT_DOMAIN.reset(token)

def request_signature(key,request):
    domain = PAYMENT_DOMAIN.get()
    if domain is None:
        if "bps" in request:
            raise ValueError("payment network required")
        body = ["H3-transfer-request-v1", request]
    else:
        body = ["UCSN-payment-v2", domain, request]
    return hmac.digest(key,encode(body),"sha256").hex()

def request_proof(key,request):
    return encode(dict(request=request,signature=request_signature(key,request))).decode()

def certificate_proof(slot,certificate):
    b,cmd,cert=certificate
    return encode(dict(slot=slot,ballot=b,command=cmd,votes=cert)).decode()

class ProofVerifier:
    def __init__(self,members,replica_keys,owner_keys,fee_policy):
        self.members={w:tuple(m) for w,m in members.items()}
        assert all(len(m)==len(set(m))==3 for m in self.members.values())
        self.replica_keys=replica_keys;self.owner_keys=owner_keys
        self.fee_policy=fee_policy
    def request(self,proof):
        p=decode(proof)
        if set(p)!={"request","signature"}:return None
        r=p["request"]
        bound = PAYMENT_DOMAIN.get() is not None
        fields = REQUEST_KEYS | {"bps"} if bound else REQUEST_KEYS
        if type(r) is not dict or set(r)!=fields or any(type(r[k]) is not int for k in fields):return None
        if bound:
            rate = r["bps"]
            if not (rate == 25 or 50 <= rate <= 10000):return None
            if r["fee"] != r["amount"] * rate // 10000:return None
        if min(r["tx"],r["source"],r["destination"],r["fee"],r["ops"])<0 or r["amount"]<=0:return None
        if r["source"] not in self.members or r["destination"] not in self.members:return None
        if r["source"] not in self.owner_keys:return None
        owner = self.owner_keys[r["source"]]
        if hasattr(owner, "verify_request"):
            if not owner.verify_request(r, p["signature"]):
                return None
        elif type(p["signature"]) is not str or not hmac.compare_digest(request_signature(owner,r),p["signature"]):
            return None
        if not self.fee_policy(r):return None
        return r
    def certified(self,proof,kind):
        p=decode(proof)
        if set(p)!={"slot","ballot","command","votes"}:return None
        s,b,c,v=p["slot"],p["ballot"],p["command"],p["votes"]
        if type(s) is not int or s<=0 or type(b) is not int or not 0<=b<2**63:return None
        if set(c)!=COMMAND_KEYS or c["kind"]!=kind:return None
        if any(type(c[k]) is not int for k in ("wallet","tx","amount","fee","ops")):return None
        members=self.members.get(c["wallet"])
        if members is None or not isinstance(v,list) or not 2<=len(v)<=3:return None
        seen=set()
        for node,sig in v:
            if node in seen or node not in members:return None
            expected=hmac.digest(self.replica_keys[node],encode(["H3-wallet-v1",c["wallet"],list(members),"accept",[s,b,c]]),"sha256").hex()
            if not hmac.compare_digest(expected,sig):return None
            seen.add(node)
        return c
    @staticmethod
    def source_match(c,r):
        return c["wallet"]==r["source"] and all(c[k]==r[k] for k in ("tx","amount","fee","ops"))
    def hold_request(self,c):
        if c["kind"]!="hold":return None
        r=self.request(c["proof"])
        return r if r is not None and self.source_match(c,r) else None
    def debit_request(self,c):
        if c["kind"]!="debit":return None
        hold=self.certified(c["proof"],"hold")
        if hold is None:return None
        r=self.hold_request(hold)
        return r if r is not None and self.source_match(c,r) else None
    def __call__(self,c):
        try:
            if set(c)!=COMMAND_KEYS:return False
            if c["kind"] in ("hold","reject"):
                r=self.request(c["proof"])
                return r is not None and self.source_match(c,r)
            if c["kind"]=="debit":return self.debit_request(c) is not None
            if c["kind"]=="credit":
                debit=self.certified(c["proof"],"debit")
                if debit is None:return False
                r=self.debit_request(debit)
                return (r is not None and c["wallet"]==r["destination"] and c["tx"]==r["tx"]
                        and c["amount"]==r["amount"] and c["fee"]==c["ops"]==0)
            return False
        except (KeyError,TypeError,ValueError,AttributeError,OverflowError):return False
