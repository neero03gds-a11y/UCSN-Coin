#!/usr/bin/env python3
"""Local sequential cryptographic reference; not a distributed consensus protocol.
Requires cryptography==46.0.4. Fixed difficulty (8 zero prefix bits), no money issuance.
Synthetic keys only: NEVER use these wallets for real funds.
"""
import argparse,csv,hashlib,random,struct,time
from dataclasses import dataclass,replace
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.exceptions import InvalidSignature
from ucsn_geometry_sim import D2,D3,radius2
from parallel_frontier import Frontier

H=lambda x: hashlib.sha256(x).digest()
H2=lambda x: H(H(x))
TARGET_BITS=8

def require(condition,reason):
    if not condition: raise ValueError(reason)

def pubkey(k):
    return k.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.CompressedPoint)

@dataclass(frozen=True)
class Tx:
    prev:bytes; recipient:bytes; amount:int; sig:bytes
    def message(self): return b'UCSN-TEST-TX\x00'+self.prev+self.recipient+struct.pack('>Q',self.amount)
    def raw(self): return self.message()+struct.pack('>H',len(self.sig))+self.sig
    def id(self): return H2(self.raw())

def sign(prev,recipient,amount,key):
    tx=Tx(prev,recipient,amount,b'')
    return replace(tx,sig=key.sign(tx.message(),ec.ECDSA(hashes.SHA256(),deterministic_signing=True)))

def apply(utxo,tx):
    require(tx.prev in utxo,'missing/spent input'); owner,amount=utxo[tx.prev]
    require(0<tx.amount==amount,'amount mismatch')
    ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(),tx.recipient)
    try: ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(),owner).verify(tx.sig,tx.message(),ec.ECDSA(hashes.SHA256()))
    except InvalidSignature as e: raise ValueError('invalid signature') from e
    output=tx.id(); require(output not in utxo,'duplicate output'); del utxo[tx.prev]; utxo[output]=(tx.recipient,tx.amount)

def merkle(txs):
    level=[tx.id() for tx in txs]
    if not level: return H2(b'')
    while len(level)>1:
        if len(level)%2: level.append(level[-1])
        level=[H2(level[i]+level[i+1]) for i in range(0,len(level),2)]
    return level[0]

@dataclass(frozen=True)
class Block:
    coord:tuple; parents:tuple; txs:tuple; root:bytes; nonce:int; hash:bytes
    def prefix(self,model):
        return (b'UCSN-TEST-BLOCK\x00'+model.encode()+b'\x00'+bytes([len(self.coord)])+
                b''.join(struct.pack('>q',x) for x in self.coord)+bytes([len(self.parents)])+
                b''.join(self.parents)+self.root+bytes([TARGET_BITS]))
    def header(self,model): return self.prefix(model)+struct.pack('>Q',self.nonce)

def mine(model,coord,parents,txs):
    b=Block(coord,tuple(sorted(parents)),tuple(txs),merkle(txs),0,b''); prefix=b.prefix(model)
    nonce=0
    while True:
        h=H2(prefix+struct.pack('>Q',nonce))
        if h[0]==0: return replace(b,nonce=nonce,hash=h),nonce+1
        nonce+=1

class Validator:
    def __init__(self,model,utxo):
        self.model=model; self.utxo=dict(utxo); self.blocks={}; self.coords={}; self.head=None
        self.dirs=D2 if model=='2D' else D3 if model=='3D' else None
    def accept(self,b):
        require(b.hash not in self.blocks,'duplicate block')
        require(b.hash==H2(b.header(self.model)) and b.hash[0]==0,'invalid PoW/header')
        require(b.root==merkle(b.txs),'invalid transaction root')
        require(b.parents==tuple(sorted(set(b.parents))),'duplicate/unsorted parents')
        require(all(p in self.blocks for p in b.parents),'unknown parent')
        n=len(self.blocks)
        if self.dirs:
            require(len(b.coord)==len(self.dirs[0]) and b.coord not in self.coords,'coordinate conflict')
            if n==0: require(b.coord==(0,)*len(b.coord) and not b.parents,'invalid genesis')
            else:
                expected={p for d in self.dirs if (p:=self.coords.get(tuple(x+y for x,y in zip(b.coord,d)))) is not None}
                require(set(b.parents)==expected,'wrong neighbor set')
                if n==1: require(len(expected)==1,'invalid bootstrap')
                else: require(any(q in expected for p in expected for q in self.blocks[p].parents),'no actual triangle')
        else:
            require(not b.coord,'unexpected coordinate')
            require(b.parents==(() if n==0 else (self.head,)),'invalid linear parent')
        # Atomic block application: invalid blocks cannot mutate the live ledger.
        trial=dict(self.utxo)
        for tx in b.txs: apply(trial,tx)
        self.utxo=trial; self.blocks[b.hash]=b; self.head=b.hash
        if self.dirs: self.coords[b.coord]=b.hash

def run(model,seed,n=240,tx_per_block=8):
    rng=random.Random(seed); keys=[ec.derive_private_key(i+1,ec.SECP256K1()) for i in range(32)]
    owners={pubkey(k):k for k in keys}; pubs=list(owners)
    initial={H(b'genesis'+struct.pack('>I',i)):(pubs[i%len(pubs)],1000) for i in range(256)}
    build=dict(initial); val=Validator(model,initial); f=Frontier(val.dirs) if val.dirs else None
    occupied={}; chain=[]; attempts=header_bytes=tx_bytes=0; verify_s=mine_s=0.0
    for i in range(n):
        if f:
            if i==0: coord=(0,)*len(val.dirs[0]); parents=()
            elif i==1: coord=val.dirs[0]; parents=(occupied[(0,)*len(coord)],)
            else:
                coord=min(f.ready,key=lambda p:(radius2(p),p)); parents=tuple(occupied[p] for p in f.near[coord])
        else: coord=(); parents=() if i==0 else (chain[-1].hash,)
        txs=[]
        for _ in range(tx_per_block if i>=2 else 0):
            prev=rng.choice(sorted(build)); owner,amount=build.pop(prev); recipient=rng.choice(pubs)
            tx=sign(prev,recipient,amount,owners[owner]); build[tx.id()]=(recipient,amount); txs.append(tx)
        start=time.process_time(); b,work=mine(model,coord,parents,txs); mine_s+=time.process_time()-start
        start=time.process_time(); val.accept(b); verify_s+=time.process_time()-start
        assert val.utxo==build and len(build)==len(initial)
        attempts+=work; header_bytes+=len(b.header(model)); tx_bytes+=sum(len(tx.raw()) for tx in txs); chain.append(b)
        if f:
            occupied[coord]=b.hash
            if i>=2: f.put(coord)
    replay=Validator(model,initial)
    for b in chain: replay.accept(b)
    assert replay.utxo==val.utxo and sum(v[1] for v in replay.utxo.values())==256000
    # Correctness tests on a valid block's original preceding state.
    b=chain[-1]; check=Validator(model,initial)
    for old in chain[:-1]: check.accept(old)
    rejected=0; before=dict(check.utxo)
    bad=replace(b,nonce=b.nonce+1)
    for badblock in [bad, mine(model,b.coord,b.parents, [replace(b.txs[0],sig=b'bad')])[0], mine(model,b.coord,b.parents,[b.txs[0],b.txs[0]])[0]]:
        try: check.accept(badblock)
        except ValueError: rejected+=1; assert check.utxo==before
    assert rejected==3
    state=H2(b''.join(k+v[0]+struct.pack('>Q',v[1]) for k,v in sorted(val.utxo.items()))).hex()
    return dict(model=model,seed=seed,blocks=n,transactions=(n-2)*tx_per_block,hash_attempts=attempts,mean_header_bytes=header_bytes/n,serialized_tx_bytes=tx_bytes,mining_cpu_s=mine_s,validation_cpu_s=verify_s,validation_tx_per_cpu_s=(n-2)*tx_per_block/verify_s,utxo_count=len(val.utxo),total_units=sum(v[1] for v in val.utxo.values()),negative_tests_passed=rejected,state_hash=state)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--csv',type=Path,default=Path('crypto_results.csv')); p.add_argument('--blocks',type=int,default=240); a=p.parse_args(); assert a.blocks>=3
    rows=[]
    for seed in range(3):
        for model in ['linear','2D','3D']:
            r=run(model,seed,a.blocks); rows.append(r); print(model,seed,r['validation_tx_per_cpu_s'],flush=True)
    with a.csv.open('w',newline='') as f: wr=csv.DictWriter(f,fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
