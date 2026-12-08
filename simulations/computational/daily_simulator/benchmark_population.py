"""Bounded P01 convergence experiment using seven mature historical input days."""
import argparse
import ctypes
import os
import time
import tracemalloc
from dataclasses import asdict
from datetime import date
from fractions import Fraction
from pathlib import Path

from economy import Config
from funded import Actors, Funded
from history import Flow, PIN, load
from simulate import digest, encode, free_space


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if os.name == "nt":
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x40):
            raise OSError("Unable to set idle CPU priority")
    free_space(args.output.parent, Path("C:/"))
    days, provenance = load(args.data, PIN)
    selected = [day for day in days if date(2026, 5, 17) <= day.time <= date(2026, 5, 23)]
    flow = Flow(selected)
    results = []
    for capacity in (16, 64, 256, 1024):
        actors = Actors(maximum_wallets=capacity, addresses_per_wallet=50_000, seed=13013,
                        max_requests=24, calibrate_activity=True)
        config = Config("population")
        world = Funded(config, actors)
        rows = []
        cpu = time.process_time()
        wall = time.perf_counter()
        tracemalloc.start()
        for index, day in enumerate(selected):
            started = time.perf_counter()
            rows.append(world.advance(index, day, *flow.value(day, Fraction(1))))
            time.sleep(max(0.125, time.perf_counter() - started))
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        results.append(dict(capacity=capacity, actors=asdict(actors), config=asdict(config),
                            cpu_seconds=round(time.process_time()-cpu, 3),
                            elapsed_seconds=round(time.perf_counter()-wall, 3),
                            peak_python_bytes=peak, days=rows,
                            totals={key: sum(row[key] for row in rows) for key in
                                    ("demand_atoms", "fulfilled_atoms", "unfulfilled_atoms",
                                     "fees", "paid")}))
    report = dict(code_revision=os.environ.get("UCSN_SIM_REVISION"),
                  source=provenance, mode="historical inputs with synthetic cold-start state",
                  input_days=len(selected), priority="idle on Windows", trials=results)
    data = (encode(report) + "\n").encode("utf-8")
    with args.output.open("xb") as file:
        file.write(data)
    print(encode(dict(output=str(args.output), bytes=len(data), sha256=digest(data))))


if __name__ == "__main__":
    main()
