"""Integer M01 reservations; no network consensus. Idempotent terminal transitions."""
from collections import Counter

class HoldBook:
    def __init__(self, balances):
        self.balances=balances
        self.held=[0]*len(balances);self.count=[0]*len(balances)
        self.active={};self.terminal={};self.total=0;self.peak_total=0;self.peak_count=0;self.peak_wallet=0
        self.multi_created=0;self.multi_wallets=set();self.released=Counter();self.created=0
    def available(self,w):return self.balances[w]-self.held[w]
    def reserve(self,j,w,amount,t):
        if j in self.terminal:return False
        if j in self.active:return self.active[j][:2]==(w,amount)
        assert amount>0
        if self.available(w)<amount:return False
        self.active[j]=(w,amount,t);self.held[w]+=amount;self.count[w]+=1;self.total+=amount;self.created+=1
        if self.count[w]>1:self.multi_created+=1;self.multi_wallets.add(w)
        self.peak_wallet=max(self.peak_wallet,self.count[w]);self.peak_total=max(self.peak_total,self.total);self.peak_count=max(self.peak_count,len(self.active))
        self.check_wallet(w);return True
    def release(self,j,reason):
        if j not in self.active:return None
        w,a,t=self.active.pop(j);self.held[w]-=a;self.count[w]-=1;self.total-=a
        assert j not in self.terminal;self.terminal[j]=reason;self.released[reason]+=1;self.check_wallet(w)
        return w,a,t
    def check_wallet(self,w):
        assert 0<=self.held[w]<=self.balances[w] and self.count[w]>=0
    def check_empty(self):
        assert not self.active and not any(self.held) and not any(self.count) and self.total==0
        assert self.created==sum(self.released.values())==len(self.terminal)

def reference_cancelled(initial,txs,cancelled):
    """Independent serial replay conditional on observed external cancellations."""
    bal=initial[:];out=[];f=u=v=0
    for j,(_,s,d,a,fee,op,_) in enumerate(txs):
        ok=j not in cancelled and bal[s]>=a+fee+op;out.append(ok)
        if ok:bal[s]-=a+fee+op;bal[d]+=a;f+=fee;u+=op;v+=a
    assert min(bal)>=0 and sum(bal)+f+u==sum(initial)
    return bal,out,f,u,v
