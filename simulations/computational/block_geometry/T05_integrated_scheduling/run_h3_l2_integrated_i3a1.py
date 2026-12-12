#!/usr/bin/env python3
"""I3a1 focused native M1 transport test and full I2 financial regression."""
import argparse,json,tempfile
from pathlib import Path
import run_h3_l2_integrated_i2c2b as i2
import h3_i2c2b_address_wire as address
from h3_i3a1_m1_wire import M1Wire,NODE_CAP,EDGE_CAP,SUBTICKS

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    i2.frame_controls();i2.controls()
    # Execute the existing actual-address controls using the new transport.
    previous=address.AddressWire
    try:
        address.AddressWire=M1Wire
        address.address_controls()
    finally:address.AddressWire=previous
    previous=i2.AddressWire;i2.AddressWire=M1Wire
    rows=[]
    try:
        for scenario in ("normal","branch_pause","fragment_loss","multi_slot_heal","atomic_rollback"):
            for seed in range(2):
                for mode in ("fixed","neighbor"):
                    with tempfile.TemporaryDirectory() as tmp:r=i2.run(Path(tmp),scenario,seed,mode)
                    assert r["m1_served_frames"]==r["m1_native_service"]==r["hops"]+r["control_frames"]
                    assert r["m1_served_bytes"]==r["hop_bytes"]+r["control_bytes"]
                    assert 0<r["m1_max_port_tx"]<=NODE_CAP and 0<r["m1_max_port_rx"]<=NODE_CAP and 0<r["m1_max_edge"]<=EDGE_CAP
                    assert r["m1_native_ticks"]==(r["finance_ticks"]+1)*SUBTICKS
                    assert r["input_hash"]=="fd049f0558c3fb1d414e7ce20ddf4a92f5525361ef720a02609e7973220dedd3"
                    assert r["state_hash"]=="bcc3b0b084206c1eb1a675a2493e9521dbd8b00b66f513e70f026af76e4a9afc"
                    rows.append(r);print("I3A1_ROW",json.dumps(r,sort_keys=True),flush=True)
                    a.out.write_text("\n".join(map(json.dumps,rows))+"\n")
    finally:i2.AddressWire=previous
    assert len(rows)==20 and sum(r["slots"] for r in rows)==280
    assert sum(r.get("address_suffix_repairs",0) for r in rows)>0
    assert sum(r.get("rollbacks",0) for r in rows)==4
    assert sum(r.get("slots_while_paused",0) for r in rows)>=12
    assert sum(r.get("m1_borrowed_system",0) for r in rows)>0
    print("I3A1_PASS",len(rows),"cases",sum(r["slots"] for r in rows),"certified slots",flush=True)
if __name__=="__main__":main()
