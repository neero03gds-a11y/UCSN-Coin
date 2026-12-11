#!/usr/bin/env python3
"""R2-P9/DAG2 common deterministic network organizer integration.

Preserve each ledger's original parent selection and common H2 finance.
Reuse the verified structural-factorial builder; no ST parent policy,
no neural routing inference or SGD. The open OFF arm retains the
same observer instrumentation as the measured structural controls.
MIT license.
"""
import run_structural_factorial as core

ARMS=(
    ("r2","r2",False,False,"off",False),
    ("dag2","dag2",False,False,"off",False),
    ("r2_growth","r2",True,False,"off",False),
    ("dag2_growth","dag2",True,False,"off",False),
    ("r2_open","r2",True,True,"off",False),
    ("dag2_open","dag2",True,True,"off",False),
)

def configure():
    # Keep the archived nine-arm experiment unchanged. Only the imported
    # runner's process-local candidate registry is set for this experiment.
    assert len(ARMS)==6 and len({a[0] for a in ARMS})==6
    assert all(a[1] in ("r2","dag2") and a[4]=="off" and not a[5] for a in ARMS)
    core.ARMS=ARMS
    core.CANDIDATES=tuple(a[0] for a in ARMS)
    core.ARM_MAP={a[0]:a[1:] for a in ARMS}
    original_validate=core.validate
    def validate(r,candidate,mode):
        original_validate(r,candidate,mode)
        assert r["route_neural_updates"]==0 and r["inferences"]==0
        assert r["local_on"]==r["remote_on"]==0
        if core.ARM_MAP[candidate][0]=="r2":
            assert r["exact_audit_count"]==r["blocks"]
        else:assert r["exact_audit_count"]==0
        assert r["original_edges_preserved"]==268
        assert r["original_fast_edges_preserved"]==16
    core.validate=validate

if __name__=="__main__":
    configure()
    core.main()
