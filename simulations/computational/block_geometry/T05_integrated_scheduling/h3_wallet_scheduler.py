"""H3.3b.1: local wallet slot scheduler for T04.1 authorization.

No owner balance or serial oracle is an input to a monetary decision.
The engine supplies causal admission and settlement readiness only.
A callback follows a locally applied certificate and completed commit
round, not a balance projection. Static leader/H0 slice, not yet engine
integration; queue/callback crash recovery and failover are later gates.
"""
from collections import OrderedDict
from h3_transfer_proofs import certificate_proof

class WalletScheduler:
    def __init__(self,endpoint,bridge,notify):
        self.e=endpoint
        self.r=endpoint.r
        self.bridge=bridge
        self.v=bridge.v
        self.notify=notify
        assert bridge.r is self.r
        self.auth=OrderedDict()
        self.debits=OrderedDict()
        self.requests={}
        self.results={}
        self.debit_results={}
        self.active=None

    def admit(self,proof,may_reject=False):
        """Engine calls when source role is eligible, in source-wallet order.

        may_reject means all earlier operations on this wallet settled, not
        that funds are insufficient. Until then, insufficient funds defer.
        A later call can monotonically enable rejection of the same request.
        """
        r=self.v.request(proof)
        if r is None or r["source"]!=self.r.wallet:
            raise ValueError("invalid source request")
        j=r["tx"]
        if j in self.requests and self.requests[j]!=r:
            raise ValueError("conflicting request")
        self.requests[j]=r
        if j in self.results:
            return
        if j in self.auth:
            old,allowed=self.auth[j]
            self.auth[j]=(old,allowed or bool(may_reject))
        else:
            self.auth[j]=(proof,bool(may_reject))

    def enable_reject(self,j):
        if j in self.auth:
            proof,_=self.auth[j]
            self.auth[j]=(proof,True)

    def settle(self,j,hold_proof):
        """Called only when the original T04.1 settlement dependencies clear."""
        c=self.v.certified(hold_proof,"hold")
        if (c is None or not self.v(c) or c["wallet"]!=self.r.wallet
                or c["tx"]!=j or self.results.get(j)!=(True,hold_proof)):
            raise ValueError("settlement requires the exact local hold result")
        if j not in self.debit_results:
            self.debits.setdefault(j,hold_proof)

    def _command(self,state,r,kind,proof):
        return dict(wallet=self.r.wallet,tx=r["tx"],kind=kind,
                    amount=r["amount"],fee=r["fee"],ops=r["ops"],
                    prev=state["root"],proof=proof)

    def _next(self):
        state=self.r.state()
        # Prior eligible settlements/credits can unblock a deferred hold.
        # Engine gates debit eligibility; destination accepts only certified
        # source debits via its local durable bridge inbox.
        if self.debits:
            j,proof=next(iter(self.debits.items()))
            return self._command(state,self.requests[j],"debit",proof)
        credit=self.bridge.pending_credit()
        if credit is not None:
            return credit
        if not self.auth:
            return None
        j,(proof,allowed)=next(iter(self.auth.items()))
        r=self.requests[j]
        available=state["balance"]-sum(sum(v) for v in state["holds"].values())
        enough=available>=r["amount"]+r["fee"]+r["ops"]
        if not enough and not allowed:
            return None
        return self._command(state,r,"hold" if enough else "reject",proof)

    def _offers(self):
        # The engine must observe the certified debit before a downstream
        # credit callback can occur. The bridge can discover a local commit
        # earlier than all commit ACKs; hold its offers until notification.
        return [p for p in self.bridge.pending_offers()
                if self.bridge.debit(p["proof"])["tx"] in self.debit_results]

    def poll(self):
        """Local pump: send messages only, never invoke another replica."""
        out=[]
        if self.active is not None:
            slot,b,requested=self.active
            round_=self.e.load(slot,b)
            pending=self.e.pending(slot,b)
            if round_["phase"]!="done" or pending:
                return pending+self._offers()
            cert=self.r.certificate(slot)
            assert cert is not None and cert[1]==requested
            c=cert[1];j=c["tx"];kind=c["kind"]
            proof=certificate_proof(slot,cert)
            assert self.v.certified(proof,kind)==c and self.v(c)
            self.active=None
            if kind in ("hold","reject"):
                assert j in self.auth and j not in self.results
                del self.auth[j]
                self.results[j]=(kind=="hold",proof)
            elif kind=="debit":
                assert j in self.debits and j not in self.debit_results
                del self.debits[j]
                self.debit_results[j]=proof
            else:
                assert kind=="credit"
            self.notify(kind,j,proof)
        c=self._next()
        if c is not None:
            slot=self.r.state()["height"]+1
            b=self.e.start(slot,c)
            self.active=(slot,b,c)
            out.extend(self.e.pending(slot,b))
        out.extend(self._offers())
        return out

    def idle(self):
        return self.active is None and not self.auth and not self.debits and not self.bridge.pending_offers() and self.bridge.pending_credit() is None
