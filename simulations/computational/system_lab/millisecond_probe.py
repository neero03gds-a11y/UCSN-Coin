"""One logical second straddling day 30 and an extra tied epoch, all lab variants."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from model import PERIOD, require
from run import dag_reference, execute, compare, VARIANTS
from system_address import identity, sign_message


def scenario(tie=True):
    data = dag_reference()
    data["time_unit"] = "ms"
    data["opening"] = [[created * 1000, amount] for created, amount in data["opening"]]
    boundary = PERIOD * 1000
    data["blocks"] = []
    # Ten distinct ticks 100 ms apart. One additional tied batch at the boundary.
    offsets = list(range(-500, 500, 100))
    if tie:
        offsets.insert(6, 0)
    for i, dt in enumerate(offsets):
        t = boundary + dt
        block = dict(clock=[t+1, t-1, t], miner=0, payments=[[3*i, 1, 2, 10000, 50]])
        if dt == 0:
            block["system_messages"] = {
                variant: [sign_message(identity(data, variant)["system_address"],
                                       {0: b"l2-test-owner-0"}, "profile", 0, 0, i-4, f"revision-{i-4}")]
                for variant in VARIANTS}
        data["blocks"].append(block)
    return data


def measure(tie=True):
    data = scenario(tie)
    rows = []
    with TemporaryDirectory() as work:
        for v in VARIANTS:
            path = Path(work) / v
            row = execute(data, v, path, True, notice_state=Path(work) / ("state-" + v))
            events = row["results"]
            require(len(set(e["time"] for e in events)) == 10 and
                    [i for i, e in enumerate(events) if e["closed"]] == [5]
                    and events[5]["closed"] == [[250, 0, 250]]
                    and events[5]["paid"] and not events[6]["paid"], "calendar or payment drift")
            require(row["metrics"]["accepted"] == len(events) == row["metrics"]["blocks"] == 10 + int(tie),
                    "incomplete boundary run")
            entries = json.loads((path / "rebuild/system_state.json").read_bytes())["entries"]
            require(entries["profile/0/0"]["sequence"] == 1 + int(tie), "wrong tie order")
            rows.append(row)
    compare(rows)
    return [dict(variant=r["variant"], balances=r["balances"], state=r["replay"]["state"],
                 order=r["replay"]["order"], times=[x["time"] for x in r["results"]],
                 posted=r["metrics"]["accepted"], calendar=r["results"][5]["closed"],
                 paid=r["results"][5]["paid"]) for r in rows]


if __name__ == "__main__":
    print(json.dumps(dict(ten=measure(False), tied=measure()), indent=2))
