"""Patch copies of the I01 engine, preserving the original selector and workload.
All CPU work is integer milli-units; 8 units per 10 ms tick at nominal capacity.
Selection is performed when its scheduled charge completes, using the then-local view.
"""
from pathlib import Path

def build(root):
    p=root/'engine'/'ledger_stage.py'
    s=p.read_text()
    if 'def propose_node(' not in s:
        start=s.index('    def propose(self,t,flush):')
        end=s.index('    def receive(self,k,phase,t):',start)
        old=s[start:end]
        inner=old[old.index('            start=time.process_time()'):]
        inner='\n'.join(line[4:] for line in inner.splitlines())+'\n'
        inner=inner.replace('if chosen is None:continue','if chosen is None:return False')
        s=s[:start]+'''    def eligible(self,n,t,flush):
        q=self.pending[n]
        return bool(q and (len(q)>=MAX_TX or flush or t-self.success_times[q[0]]>=FLUSH_TICKS))
    def propose(self,t,flush):
        self.max_pending=max(self.max_pending,sum(map(len,self.pending)))
        for n in range(N):
            if self.eligible(n,t,flush):self.propose_node(n,t)
    def propose_node(self,n,t):
        q=self.pending[n]
        assert q
'''+inner+'        return True\n'+s[end:]
        p.write_text(s)
    p=root/'engine'/'integrated_sim.py';s=p.read_text()
    if 'selection_charge_msu=0' in s:return
    def rep(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
    rep('from t03_state import TICKS,MAX_DRAIN,CPU,W,PER,reference,digest,placements','from t03_state import TICKS,MAX_DRAIN,CPU as BASE_CPU,W,PER,reference,digest,placements\nCPU_SCALE=1000\nCPU=BASE_CPU*CPU_SCALE')
    rep('EXTRA=16;PRE=8;ALPHA=.15','EXTRA=16;PRE=8*CPU_SCALE;ALPHA=.15')
    rep('def run(seed,model,policy,profile,ledger_mode="none"):', 'def run(seed,model,policy,profile,ledger_mode="none",selection_charge_msu=0):\n    assert isinstance(selection_charge_msu,int) and selection_charge_msu>=0\n    ledger_cpu=ledger_cpu_cut=0;ledger_jobs=ledger_deferred=ledger_wait_ticks=0\n    ledger_wait_since={};ledger_ready=set()')
    rep('add_cpu(n,j,3+k,4)','add_cpu(n,j,3+k,4*CPU_SCALE)')
    rep('debit=12-PRE if split else 12;credit=4','debit=12*CPU_SCALE-PRE if split else 12*CPU_SCALE;credit=4*CPU_SCALE')
    rep('cpu_cutoff=cpu_used;auth_cut=', 'cpu_cutoff=cpu_used;ledger_cpu_cut=ledger_cpu;auth_cut=')
    rep('        for k in range(N):\n            n=(k+t)%N;budget=CPU','        spare=[0]*N\n        for k in range(N):\n            n=(k+t)%N;budget=CPU')
    rep('                if task[2]==0:\n', '                if kind==5:ledger_cpu+=used\n                if task[2]==0:\n')
    rep('                    if kind==2:dispatch_inputs(j,n)','                    if kind==5:ledger_ready.add(n)\n                    elif kind==2:dispatch_inputs(j,n)')
    rep('''            cpu_hist[n]=(1-ALPHA)*cpu_hist[n]+ALPHA*(CPU-budget)/CPU
            if t<horizon:cpu_busy[n]+=CPU-budget
            assert cpu_pending[n]>=0
        if chain:chain.propose(t,completed==total)''','''            spare[n]=budget
            assert cpu_pending[n]>=0
        if chain:
            if not selection_charge_msu:
                chain.propose(t,completed==total)
            else:
                chain.max_pending=max(chain.max_pending,sum(map(len,chain.pending)))
                for n in range(N):
                    if n in ledger_ready:
                        ledger_ready.remove(n);ledger_wait_ticks+=t-ledger_wait_since.pop(n)
                        assert chain.propose_node(n,t)
                    elif n not in ledger_wait_since and chain.eligible(n,t,completed==total):
                        ledger_jobs+=1
                        # Original proposal phase: take only remaining local CPU.
                        # If insufficient, the residual work enters the common FIFO.
                        used=min(spare[n],selection_charge_msu)
                        spare[n]-=used;cpu_used+=used;ledger_cpu+=used
                        remaining=selection_charge_msu-used
                        if remaining:
                            ledger_deferred+=1;ledger_wait_since[n]=t
                            add_cpu(n,-1,5,remaining)
                        else:assert chain.propose_node(n,t)
        for n in range(N):
            cpu_hist[n]=(1-ALPHA)*cpu_hist[n]+ALPHA*(CPU-spare[n])/CPU
            if t<horizon:cpu_busy[n]+=CPU-spare[n]''')
    rep('cpu_used==16*total and','cpu_used==16*total*CPU_SCALE+ledger_cpu and')
    rep('    book.check_empty();assert not waiting','    assert not ledger_ready and not ledger_wait_since\n    assert ledger_cpu==ledger_jobs*selection_charge_msu\n    if selection_charge_msu:assert chain and ledger_jobs==len(chain.blocks)-chain.initial\n    book.check_empty();assert not waiting')
    rep('    return dict(**ledger_metrics,state_drain_ms=', '    return dict(**ledger_metrics,selection_charge_msu=selection_charge_msu,ledger_cpu_units=ledger_cpu/CPU_SCALE,ledger_cpu_cut_units=ledger_cpu_cut/CPU_SCALE,ledger_cpu_deferred=ledger_deferred,ledger_cpu_wait_ticks=ledger_wait_ticks,ledger_cpu_jobs=ledger_jobs,state_drain_ms=')
    rep('cpu_units=cpu_used,cpu_util_cut=', 'cpu_units=cpu_used/CPU_SCALE,cpu_util_cut=')
    p.write_text(s)

if __name__=='__main__':build(Path(__file__).resolve().parent)
