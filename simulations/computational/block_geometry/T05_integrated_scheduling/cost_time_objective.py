"""N-SN common cost/time objective. All values are normalized model units.
The coefficients are research hypotheses, not currency, measured energy,
or real-world operating prices. Deterministic financial validity is a guard,
never a soft reward. MIT.
"""
from dataclasses import dataclass,asdict
import math

@dataclass(frozen=True)
class Resources:
    hops:float=0
    cpu:float=0
    edge_ticks:float=0
    setup:float=0
    telemetry:float=0
    memory_ticks:float=0
    def __post_init__(self):
        assert all(math.isfinite(v) and v>=0 for v in asdict(self).values())

@dataclass(frozen=True)
class Prices:
    hops:float=1.
    cpu:float=.5
    edge_ticks:float=.04
    setup:float=8.
    telemetry:float=1.
    memory_ticks:float=.0001
    def __post_init__(self):
        assert all(math.isfinite(v) and v>=0 for v in asdict(self).values())
    def cost(self,r):
        return sum(getattr(self,k)*v for k,v in asdict(r).items())

@dataclass(frozen=True)
class Objective:
    cost_ref:float
    time_ref:float
    time_weight:float
    def __post_init__(self):
        assert self.cost_ref>0 and self.time_ref>0 and 0<=self.time_weight<=1
    def score(self,cost,delay):
        assert cost>=0 and delay>=0
        return (1-self.time_weight)*cost/self.cost_ref+self.time_weight*delay/self.time_ref
    def improvement(self,old_cost,old_delay,new_cost,new_delay):
        return self.score(old_cost,old_delay)-self.score(new_cost,new_delay)

def pareto(rows):
    """Retain nondominated feasible rows, no forced winner."""
    valid=[r for r in rows if r["feasible"]]
    return [r for r in valid if not any(
        q["cost"]<=r["cost"] and q["delay"]<=r["delay"] and
        (q["cost"]<r["cost"] or q["delay"]<r["delay"]) for q in valid)]

def from_integrated(r,prices=Prices()):
    # Known measured/modelled counters only. Unknown physical edge lifetime,
    # setup/maintenance, memory and telemetry are NOT silently treated as
    # proven zero. This returns a partial cost and lists missing components.
    cost=prices.cost(Resources(hops=r["hop_kb_tx"]*r["offered"],cpu=r["cpu_units"]))
    return dict(candidate=r["candidate"],profile=r["profile"],mode=r["recovery_mode"],
                partial_cost=cost/r["offered"],delay=r["system_p95_ms"],
                excluded=["edge_ticks","setup","telemetry","memory_ticks","physical_energy","disk_io"])
