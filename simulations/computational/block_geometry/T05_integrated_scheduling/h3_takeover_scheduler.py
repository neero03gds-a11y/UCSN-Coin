"""H3.3c.1 targeted coordinator-only failure, explicit recovery messages.

The simulation client/engine survives and retains causal admission, settlement
and callback records; this is NOT H5 client/process/disk-loss recovery.
A replacement has its own replica, endpoint and bridge databases. It learns
past values through prepare promises or certified sync, never old leader DB.
Election is an external deterministic fault-driver event, not a consensus
election or final protocol timer. H0 ACK-all scheduler remains unchanged.
"""
from collections import OrderedDict
from h3_wallet_scheduler import WalletScheduler
from h3_transfer_proofs import certificate_proof
from h3_wallet_replica import digest

class ClientJournal:
    """Surviving client state; no balances, roots, votes or proposer round."""
    def __init__(self):
        self.auth=OrderedDict()
        self.debits=OrderedDict()
        self.requests={}
        self.results={}
        self.debit_results={}
        self.cursor=0
        self.notified={}

class TakeoverScheduler(WalletScheduler):
    def __init__(self,endpoint,bridge,notify,journal):
        super().__init__(endpoint,bridge,notify)
        self.journal=journal
        for name in ("auth","debits","requests","results","debit_results"):
            setattr(self,name,getattr(journal,name))
        self.floor=-1
        self.synced=set()
        self.enabled=False

    def activate(self,observed_floor=-1):
        # Called by explicit fault trace. No read of old coordinator state.
        self.enabled=True
        self.active=None
        self.floor=max(self.floor,observed_floor)
        self.synced.clear()

    def deactivate(self):
        self.enabled=False
        self.active=None

    def receive(self,p):
        if p.get("kind")=="sync_ack" and self.e.valid(p):
            s=p["slot"]
            cert=self.r.certificate(s)
            if cert is not None and cert[0]==p["ballot"] and p["body"]==digest(cert[1]):
                self.synced.add((p["src"],s))
            return []
        return self.e.receive(p)

    def apply_callback(self,slot,cert):
        """One engine callback per certified slot, replayable from local log."""
        c=cert[1];kind=c["kind"];j=c["tx"]
        proof=certificate_proof(slot,cert)
        assert slot==self.journal.cursor+1
        assert self.v.certified(proof,kind)==c and self.v(c)
        assert (kind,j) not in self.journal.notified
        if kind in ("hold","reject"):
            assert j in self.auth and j not in self.results
            assert self.v.request(self.auth[j][0])==self.requests[j]
            del self.auth[j]
            self.results[j]=(kind=="hold",proof)
        elif kind=="debit":
            assert j in self.debits and j not in self.debit_results
            assert c["proof"]==self.debits[j]
            del self.debits[j]
            self.debit_results[j]=proof
        else:
            assert kind=="credit"
        self.journal.notified[kind,j]=proof
        self.journal.cursor=slot
        self.notify(kind,j,proof)

    def sync_messages(self):
        out=[]
        height=self.r.state()["height"]
        for n in self.r.members:
            if n==self.r.node:continue
            # Request only the next missing certified slot. A peer with
            # only accepted (not certified) value responds via prepare.
            out.append(self.e.request_sync(n,height+1))
            for s in range(1,height+1):
                if (n,s) not in self.synced:
                    b,c,cert=self.r.certificate(s)
                    out.append(self.e.packet(n,"sync",s,b,[c,cert]))
                    break
        return out

    def poll(self):
        assert self.enabled
        out=[]
        # Replay certificates not yet observed by the surviving client.
        # If our own round committed locally, require a majority of commit
        # ACKs before releasing its callback. A recovered certificate from
        # a prior coordinator independently proves two accept votes.
        while self.journal.cursor<self.r.state()["height"]:
            slot=self.journal.cursor+1
            cert=self.r.certificate(slot)
            assert cert is not None
            if self.active is not None and self.active[0]==slot:
                _,b,_=self.active
                round_=self.e.load(slot,b)
                if cert[0]==b and round_["phase"]!="done":
                    return self.e.pending(slot,b)+self.sync_messages()+self._offers()
                # A higher ballot may recover a different previously accepted
                # valid command than requested. The certificate is authoritative.
                self.active=None
            self.apply_callback(slot,cert)
        # New leader may lag behind the already-notified client. Catch up
        # from explicit certificates before any new slot proposal.
        if self.r.state()["height"]<self.journal.cursor:
            return self.sync_messages()
        if self.active is not None:
            slot,b,_=self.active
            return self.e.pending(slot,b)+self.sync_messages()+self._offers()
        c=self._next()
        if c is not None:
            slot=self.r.state()["height"]+1
            b=self.e.start(slot,c,self.floor)
            self.floor=max(self.floor,b)
            self.active=(slot,b,c)
            out.extend(self.e.pending(slot,b))
        out.extend(self.sync_messages())
        out.extend(self._offers())
        return out

    def operational_idle(self):
        return (self.r.state()["height"]==self.journal.cursor and
                self.active is None and not self.auth and not self.debits and
                not self.bridge.pending_offers() and self.bridge.pending_credit() is None)

    def idle(self):
        if not self.operational_idle():return False
        return all((n,s) in self.synced for n in self.r.members if n!=self.r.node
                   for s in range(1,self.r.state()["height"]+1))
