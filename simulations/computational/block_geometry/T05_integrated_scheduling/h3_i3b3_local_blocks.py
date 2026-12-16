"""I3b3 local block validation from transported bytes and local parents.
Original block hash/selector retained; producer HMAC authenticates the
serialization envelope in this crash-fault fixture, not a new consensus.
"""
import base64,hashlib,hmac,sqlite3
from collections import defaultdict
from h3_wallet_replica import encode,decode
from h3_l2_canonical import RefVerifier,decision_ref,request_ref
from h3_l2_replica import wire_sign
from h3_i3b1_certified_blocks import make_block,old,PACKET_BYTES,STRIDE
from relaxed_links import fcc_distance
from network_sim import Block

DOMAIN="UCSN-I3b3-block-v1"
CHUNK=600

class ProofObjects:
    def __init__(self):self.objects=defaultdict(list)
    def get(self,ref):return self.objects.get(ref,[])
    def put(self,ref,body):self.objects[ref].append(body)

def block_nonce(seed, producer, tick, records, transactions, system=None):
    material = (seed, producer, tick, records, transactions)
    if system is not None:
        material += (hashlib.sha256(encode(system)).hexdigest(),)
    return int.from_bytes(hashlib.sha256(repr(material).encode()).digest(), "big")

def envelope(body):
    return encode(dict(body,sig=wire_sign(old.KEYS,body["root"],body)))

def frames(raw,k,root):
    count=(len(raw)+CHUNK-1)//CHUNK
    assert 0<count<STRIDE
    sha=hashlib.sha256(raw).hexdigest()
    out=[encode(dict(k=k,root=root,i=i,n=count,sha=sha,data=base64.b64encode(raw[i*CHUNK:(i+1)*CHUNK]).decode())) for i in range(count)]
    assert all(0<len(p)<=PACKET_BYTES for p in out)
    return out

def fragment_fields(raw):
    x=decode(raw)
    assert set(x)=={"k","root","i","n","sha","data"}
    assert all(type(x[a]) is int for a in ("k","root","i","n"))
    assert x["root"] in old.MEMBERS and 0<=x["i"]<x["n"]<STRIDE
    assert len(x["sha"])==64 and all(c in "0123456789abcdef" for c in x["sha"])
    piece=base64.b64decode(x["data"],validate=True)
    assert 0<len(piece)<=CHUNK and (x["i"]==x["n"]-1 or len(piece)==CHUNK)
    return x,piece

def as_parent(b):
    return dict(k=b.id,t=b.t,coord=list(b.coord),parents=list(b.parents),depth=b.depth,tx=list(b.tx),h=b.h.hex(),size=b.size)

def parent_block(b):
    return Block(b["k"],b["t"],tuple(b["coord"]),tuple(b["parents"]),b["depth"],tuple(b["tx"]),bytes.fromhex(b["h"]),b["size"])

class ParentView(dict):
    def __init__(self,k,parents):super().__init__(parents);self.k=k
    def __len__(self):return self.k

class LocalBlocks:
    def __init__(self,path,mode,seed,genesis,*,runtime=None, parallel_blocks=False):
        self.parallel_blocks=parallel_blocks
        self.runtime=runtime
        self.system_index=None
        self.work_rules=None
        self.path=path;self.mode=mode;self.seed=seed;self.initial=len(genesis)
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("CREATE TABLE IF NOT EXISTS recorded(j INTEGER PRIMARY KEY,k INTEGER NOT NULL)")
            columns = self.db.execute("PRAGMA table_info(blocks)").fetchall()
            legacy = any(col[1] == "k" and col[5] for col in columns)
            if legacy:
                self.db.execute("ALTER TABLE blocks RENAME TO old_blocks")
            self.db.execute("CREATE TABLE IF NOT EXISTS blocks(k INTEGER NOT NULL,h TEXT PRIMARY KEY,body BLOB NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS first_payment(j INTEGER PRIMARY KEY,h TEXT NOT NULL,request TEXT NOT NULL,credit TEXT NOT NULL)")
            if legacy:
                self.db.execute("INSERT INTO blocks SELECT k,h,body FROM old_blocks")
                for k, h, raw in self.db.execute("SELECT k,h,body FROM old_blocks WHERE k>=?", (self.initial,)):
                    body = decode(raw)
                    for j, proof in zip(body["tx"], body["proofs"], strict=True):
                        self.db.execute("INSERT INTO first_payment VALUES(?,?,?,?)",
                                        (j,h,request_ref(proof["request"]["request"]),decision_ref(proof["credit"])))
                self.db.execute("DROP TABLE old_blocks")
            self.db.execute("CREATE INDEX IF NOT EXISTS blocks_at_k ON blocks(k)")
            for b in genesis:
                raw=encode(as_parent(b))
                self.db.execute("INSERT OR IGNORE INTO blocks VALUES(?,?,?)",(b.id,b.h.hex(),raw))
                assert self.raw(b.id)==raw
    def close(self):self.db.close()
    def raw(self,k,h=None):
        if h is None:
            row=self.db.execute("SELECT body FROM blocks WHERE k=? ORDER BY rowid LIMIT 1",(k,)).fetchone()
        else:
            row=self.db.execute("SELECT body FROM blocks WHERE k=? AND h=?",(k,h)).fetchone()
        return row[0] if row is not None else None
    def parent(self,k,h=None):
        raw=self.raw(k,h)
        return None if raw is None else parent_block(decode(raw))
    def ids(self):return {k for (k,) in self.db.execute("SELECT k FROM blocks")}
    def snapshot(self):
        return (self.db.execute("SELECT * FROM blocks ORDER BY k,h").fetchall(),self.db.execute("SELECT * FROM recorded ORDER BY j").fetchall())
    def check(self,raw):
        """Return valid body, None for missing parent, False for invalid.
        No producer/global block or wallet state lookup. All evidence is
        either a locally accepted parent or included authenticated proof."""
        try:
            x=decode(raw)
            if self.work_rules is not None:
                if type(x) is not dict or encode(x)!=raw:return False
                proof_of_work=x.pop("work",None)
            b={k:v for k,v in x.items() if k!="sig"}
            fields=set(b)-{"system"}
            if fields!={"domain","mode","seed","root","k","t","tick","coord","parents","depth","tx","h","size","nonce","geom","temp","records","proofs","parent_hashes"}:return False
            if b["domain"]!=DOMAIN or b["mode"]!=self.mode or b["seed"]!=self.seed or b["root"] not in old.MEMBERS:return False
            if not hmac.compare_digest(wire_sign(old.KEYS,b["root"],b),x["sig"]):return False
            if any(type(b[a]) is not int for a in ("k","root","tick","nonce","depth","size")) or b["k"]<self.initial or b["tick"]<0:return False
            k=b["k"];tx=tuple(b["tx"]);ps=tuple(b["parents"]);coord=tuple(b["coord"])
            if (not tx and not b.get("system",{}).get("messages")) or len(tx)!=len(set(tx)) or any(type(j) is not int or j<0 for j in tx):return False
            if not 2<=len(ps)<=3 or len(set(ps))!=len(ps) or any(type(p) is not int or not 0<=p<k for p in ps):return False
            if b["t"]!=b["tick"]*i1_tick_ms()/1000:return False
            if len(b["records"])!=len(tx) or len(b["proofs"])!=len(tx):return False
            records=tuple(tuple(r) for r in b["records"])
            for j,r,proof in zip(tx,records,b["proofs"]):
                if len(r)!=8 or r[0]>b["tick"] or r[6] not in old.MEMBERS:return False
                if not self.parallel_blocks and (r[6]!=b["root"] or j%len(old.MEMBERS)!=b["root"]):return False
                if self.parallel_blocks and r[6] not in (b["root"], j%len(old.MEMBERS)):return False
                if self.runtime is None:
                    # Only the historical standalone fixtures use their own workload.
                    import run_h3_l2_integrated_i1 as historical
                    v=RefVerifier(historical.old.ROSTER,old.KEYS,historical.old.OWNERS,
                                  historical.fee_policy,ProofObjects())
                else:
                    v=self.runtime.verifier(ProofObjects())
                if set(proof)!={"request","hold","debit","credit"}:return False
                ref=v.insert_request(proof["request"])
                if ref is None:return False
                request=v.request(ref)
                if request is None or request["tx"]!=j:return False
                if tuple(request[z] for z in ("source","destination","amount","fee","ops"))!=r[1:6]:return False
                for kind in ("hold","debit","credit"):
                    cert=proof[kind]
                    if cert["command"]["kind"]!=kind or cert["command"]["tx"]!=j or v.insert_decision(cert) is None:return False
                if proof["hold"]["command"]["proof"]!=ref or proof["debit"]["command"]["proof"]!=decision_ref(proof["hold"]) or proof["credit"]["command"]["proof"]!=decision_ref(proof["debit"]):return False
                if r[7]!=decision_ref(proof["credit"]):return False
            nonce=block_nonce(self.seed,b["root"],b["tick"],records,tx,b.get("system"))
            if nonce!=b["nonce"]:return False
            hashes=b["parent_hashes"]
            if not isinstance(hashes,list) or len(hashes)!=len(ps) or any(type(h) is not str or len(h)!=64 for h in hashes):return False
            parents={p:self.parent(p,h if self.parallel_blocks else None) for p,h in zip(ps,hashes)}
            if any(v is None for v in parents.values()):return None
            if "system" in b:
                if not getattr(self,"check_system",None):return False
                checked=self.check_system(k,b["system"])
                if checked is not True:return checked
            if b["parent_hashes"]!=[parents[p].h.hex() for p in ps]:return False
            g=tuple(b["geom"]);r=tuple(b["temp"])
            if self.mode=="r2":
                if len(coord)!=3 or len(g)!=2 or len(r)>1 or len(set(g+r))!=len(ps) or set(g+r)!=set(ps):return False
                if len({parents[p].coord for p in g})!=2 or not all(1<=fcc_distance(coord,parents[p].coord)<=2 for p in g):return False
                if not all(p>=self.initial and 0<b["t"]-parents[p].t<=30 and fcc_distance(coord,parents[p].coord)>1 for p in r):return False
            elif coord or g or r or len(ps)!=2:return False
            expected=make_block(ParentView(k,parents),b["t"],coord,ps,tx,nonce)
            if as_parent(expected)!={a:b[a] for a in as_parent(expected)}:return False
            if self.work_rules is not None and not self.work_rules.check(x,proof_of_work):return False
            return b
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError,IndexError):return False
    def accept(self,raw):
        try:
            candidate=decode(raw)
            k,h=candidate["k"],candidate["h"]
            if type(k) is not int or not self.initial<=k<2**63 or type(h) is not str:return False
        except (ValueError,TypeError,KeyError):
            return False
        with self.db:
            if not self.db.in_transaction:
                self.db.execute("BEGIN IMMEDIATE")
            existing=self.raw(k,h)
            if existing is not None:
                return "duplicate" if existing==raw else False
            if (not self.parallel_blocks and self.raw(k) is not None) or self.db.execute(
                    "SELECT 1 FROM blocks WHERE h=?", (h,)).fetchone():
                return False
            b=self.check(raw)
            if b is None or b is False:return b
            fresh=[]
            for j,proof in zip(b["tx"],b["proofs"],strict=True):
                refs=(request_ref(proof["request"]["request"]),decision_ref(proof["credit"]))
                previous=self.db.execute("SELECT request,credit FROM first_payment WHERE j=?", (j,)).fetchone()
                if previous is None:
                    fresh.append((j,h,*refs))
                elif not self.parallel_blocks or previous!=refs:
                    return False
            self.db.execute("INSERT INTO blocks VALUES(?,?,?)",(k,h,raw))
            self.db.executemany("INSERT INTO first_payment VALUES(?,?,?,?)",fresh)
            self.db.executemany("INSERT INTO recorded VALUES(?,?)",[(item[0],k) for item in fresh])
            if self.system_index is not None and "system" in b:
                self.system_index.write(b)
        if self.system_index is not None and "system" in b:
            self.system_index.committed()
        return "accepted"

def i1_tick_ms():
    from h3_i3b1_certified_blocks import TICK_MS
    return TICK_MS
