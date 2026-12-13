"""I3b2 signed USER delivery gates already-certified financial execution.

The old certified batch remains the ordering source. A separate local
durable admission marker is required before the existing wallet planner
can start a request. No new monetary policy or fresh-order consensus.
"""
from h3_wallet_replica import encode,decode
from h3_l2_canonical import request_ref
from run_h3_l2_integrated_i2c1 import Node,i1,old

class UserNode(Node):
    def __init__(self,n,path,batch_state,stats):
        super().__init__(n,path,batch_state,stats)
        self.db.execute("CREATE TABLE IF NOT EXISTS user_gate(j INTEGER PRIMARY KEY,ref TEXT UNIQUE,body BLOB NOT NULL)")
        self.db.commit()
        self.original_planned=self.local.planned
        self.local.planned=self.planned
    def planned(self):
        plan=self.original_planned()
        if plan is not None:
            j=plan[1]["tx"]
            if self.db.execute("SELECT 1 FROM user_gate WHERE j=?",(j,)).fetchone() is None:
                self.stats["user_planner_wait"]+=1
                return None
        return plan
    def admit_user(self,raw):
        # The actual original owner signature and exact request policy
        # are checked, and the request must belong to this node's locally
        # certified batch. The preexisting certified batch proof is NOT
        # used as a substitute for arrival through USER transport.
        try:
            body=decode(raw)
            r=i1.batch.verify(body)
            if r is None: return "invalid"
            ref=request_ref(r)
            if ref not in self.local.order or self.local.v.request(ref)!=r:
                return "invalid"
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
            return "invalid"
        def insert():
            before=self.db.execute("SELECT ref,body FROM user_gate WHERE j=?",(r["tx"],)).fetchone()
            if before is not None:
                assert before==(ref,raw)
                return "duplicate"
            self.db.execute("INSERT INTO user_gate VALUES(?,?,?)",(r["tx"],ref,raw))
            return "accepted"
        return self.event(insert)
    def user_rows(self):
        return self.db.execute("SELECT j,ref,body FROM user_gate ORDER BY j").fetchall()

def expected_rows():
    return [(j,request_ref(r),encode(i1.batch.PROOFS[j])) for j,r in sorted(i1.batch.REQUESTS.items())]
