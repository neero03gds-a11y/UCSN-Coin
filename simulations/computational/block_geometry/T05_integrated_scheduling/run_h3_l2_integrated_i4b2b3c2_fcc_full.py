#!/usr/bin/env python3
"""I4b2b3c2 FCC-B: original full 720 wallet/block run, no extra L2 probes.

Reuse the exact FCC-A mapped transport and prior full financial runner.
Require natural same-edge SYSTEM contention via the unchanged FIFO assertion.
No synthetic probe injection, no economic rule or original block policy change.
The legacy logical fault/clock limitations of FCC-A remain explicit.
"""
from unittest.mock import patch
import run_h3_l2_integrated_i4b2b3c2_fcc as fcc
import run_h3_l2_integrated_i4b2b3c2 as c2
import run_h3_l2_integrated_i4b2b3c1 as c1

if __name__ == "__main__":
    c1.fifo_controls()
    c2.fifo_controls()
    with patch.object(c1.prior, "PauseCPU", c1.NativeCPU), \
         patch.object(c1.prior, "ScaledWire", fcc.FccMappedWire):
        c1.prior.main()
