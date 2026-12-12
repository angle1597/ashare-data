#!/usr/bin/env python3
"""981 three-leg 2026-08 attribution + W4 left-tail; engine from 964/959 three-leg equal-weight 2026 monthly decomposition (paper only, no orders).
Leg engine verbatim from 945/949/955 (P1 frozen, zero new parameters):
cold_A 8 slots hold10 lag1 close (gate t-1); W4 open [0.96,0.97] next-close;
panic LD>=50, 3 slots hold10 t+1 close. Sleeve 1/3, monthly rebalance at prior
close, intra-month drift, rebalance cost tau*c deducted (949 net convention,
tau=one-way turnover, c=same cost tier). Panel: 942 extended npz to 2026-12-11
(cache_full5_v3_ext + bs_aligned_v3_ext; 2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified - 942 report). Window 2021-01-04..2026-12-11.
2026 monthly factors: product of daily simple returns dated in month, median
across 30 paired seeds (cold s + W4 s + panic deterministic); Dec-2026 partial
(9 trading days to 12-11). Approx contribution = (leg monthly factor-1)/3 per
seed; exact contribution = sum over days of (val_before_return/val_month_start)
*w_i*r_i,t with drifted w_i, plus separate rebalance-cost term -tau*c;
exact+cost == combo monthly factor-1 per seed (asserted). Approximation error
= (combo factor-1) - sum approx contributions, per seed. Descriptive only,
trials=1, no parameter search. Offline: reads local npz only."""
import os, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from datetime import date
W = os.path.expanduser('~/workspace/18w-work')
MAIN3 = ("600","601","603","605","000","001","002","003")
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

class Panel:
    def __init__(self, cache, bsfile):
        d = np.load(cache, allow_pickle=False)
        self.O,self.C,self.H,self.L,self.V = (d[k].astype(float) for k in "OCHLV")
        self.days = [str(x)[:10] for x in d["days"]]; self.syms = [str(s) for s in d["syms"]]
        b = np.load(bsfile, allow_pickle=False)
        assert list(b["days"])==list(d["days"]) and list(b["syms"])==list(d["syms"])
        self.ISST = b["isST"].astype(bool); self.AMT = b["amt"].astype(float)
        self.files = [cache, bsfile]; self.build()
    def build(self):
        C,O,H,L,V = self.C,self.O,self.H,self.L,self.V
        self.T,self.N = C.shape; self.di = {x:i for i,x in enumerate(self.days)}
        self.main = np.array([s[-6:][:3] in MAIN3 for s in self.syms])
        self.traded = np.isfinite(C) & (np.nan_to_num(V)>0)
        Cf = C.copy()
        for t in range(1,self.T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
        self.Cf = Cf
        R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
        self.R = R; self.bad = np.abs(R)>0.25
        Rc = np.where(self.bad,0.0,R); self.Rc = Rc
        self.valid = np.isfinite(C) & ~self.bad
        Hf = np.where(np.isfinite(H),H,Cf); Lf = np.where(np.isfinite(L),L,Cf)
        self.luS = self.traded & (R>=0.095) & (Cf>=Hf*0.999)
        self.dnS = self.traded & (R<=-0.095) & (Cf<=Lf*1.001)
        self.LU = self.valid & (R>=0.095); self.LD = self.valid & (R<=-0.095)
        def rsum(x,w):
            cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
        bad60 = rsum(self.bad,61)
        AMTc = np.where(self.traded, Cf*np.nan_to_num(V), 0.0)
        amt20 = rsum(AMTc,20)/20
        r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1; self.r20=r20
        from numpy.lib.stride_tricks import sliding_window_view as sw
        hi60 = np.full_like(C,np.nan)
        if self.T>=60: hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
        off60 = Cf/hi60-1; nhist = np.cumsum(self.traded,0)
        elig = self.main & self.traded & (nhist>=120) & (Cf>=3) & (~self.ISST) & (bad60==0) \
               & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
        self.elig = elig
        def pct(x,el):
            P_=np.full_like(x,np.nan)
            for t in range(self.T):
                idx=np.where(el[t])[0]
                if len(idx)<300: continue
                o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
            return P_
        pr,pa,po = pct(r20,elig), pct(amt20,elig), pct(off60,elig)
        self.maskA = elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)
        self.P = np.cumprod(1+Rc,axis=0)
        m_ = self.main & self.traded & ~self.bad & (np.arange(self.T)[:,None]>0)
        mret = np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(self.T)])
        lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
        self.above = lvl>ma20; self.mret=mret
        H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
        L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
        self.rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
        csV=np.cumsum(np.where(self.valid,V,0.),axis=0)
        cnA=np.cumsum(self.valid.astype(float),axis=0)
        V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
        V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1)
        V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
        self.vr = V5/V60
        self.nDN = (self.LD & ~self.ISST & self.valid).sum(1)
        print(f"PANEL {self.days[0]}..{self.days[-1]} T={self.T} N={self.N} main={int(self.main.sum())}")

def run_cold(p,a,b,cost,seed,rand=False):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and p.above[t-1]:
            base = p.elig[t-1] if rand else p.maskA[t-1]
            cand=np.where(base & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades

def w4_events(p,a,b):
    by={}
    for en in range(max(a,2),b):
        cnd=np.where(p.LU[en-1]&~p.LU[en-2]&p.main&p.valid[en-1]&~p.ISST[en-1]
                     &(p.Cf[en-1]>=3)&np.isfinite(p.rp60[en-1])&(p.rp60[en-1]<=0.5))[0]
        lst=[]
        for i in cnd:
            if not np.isfinite(p.O[en,i]) or p.O[en,i]<=0: continue
            op=p.O[en,i]/p.Cf[en-1,i]
            if not (0.96<=op<=0.97): continue
            x=en+1
            while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
            if x>=p.T: continue
            lst.append((int(i),float(op),x))
        if lst: by[en]=lst
    return by

def run_w4(p,a,b,cost,seed,by,rand=False):
    rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(b-a+1); trades=[]
    cur=None; free_after=-1
    for t in range(a,b+1):
        if cur and t>=cur[2]:
            i,en,x,px,f,capb=cur; r=p.Cf[x,i]/px-1; cap*=(1+f*(r-cost))
            trades.append((en,x,i,float(r),float(capb),float(f),float(px))); free_after=x; cur=None
        if cur is None and t>free_after and t in by and t<b:
            if rand:
                pool=np.where(p.main&p.valid[t-1]&~p.ISST[t-1]&(p.Cf[t-1]>=3)
                              &np.isfinite(p.O[t])&(p.O[t]>0))[0]
                i=int(rng.choice(pool)); x=t+1
                while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
                if x>=p.T: i=None
            else:
                lst=by[t]; i,op,x=lst[int(rng.choice(len(lst)))]
            if i is not None:
                px=p.O[t,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.0
                if x>b: x=b
                cur=(i,t,x,px,f,cap)
        eq[t-a]=cap*(1+cur[4]*(p.Cf[t,cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i,en,x,px,f,capb=cur; r=p.Cf[b,i]/px-1
        trades.append((en,b,i,float(r),float(capb),float(f),float(px))); eq[-1]=cap*(1+f*(r-cost))
    return eq,trades

def panic_picks(p,t):
    U=p.main&p.valid[t]&~p.ISST[t]&(p.Cf[t]>=3)&np.isfinite(p.r20[t])&np.isfinite(p.vr[t])
    def qr(X):
        out=np.full(p.N,np.nan); idx=np.where(U&np.isfinite(X))[0]
        if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score=np.where(U,qr(p.r20[t])+qr(p.vr[t]),np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def run_panic(p,a,b,cost,seed=0,rand=False):
    rng=np.random.default_rng(seed); K=3
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entcap=[0.0]*K
    eq=np.zeros(b-a+1); trades=[]; panic_days=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.valid[t,i] and p.R[t,i]>-0.095) or t==b):
                r=p.Cf[t,i]/p.Cf[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r),float(entcap[j]))); hold[j]=-1
        if t<b and t-1>=0 and p.nDN[t-1]>=50:
            panic_days.append(p.days[t-1])
            free=[j for j in range(K) if hold[j]<0]
            if free:
                if rand:
                    pool=[int(i) for i in np.where(p.main&p.valid[t]&~p.ISST[t]&(p.Cf[t]>=3)
                          &(p.R[t]<0.095))[0] if i not in {h for h in hold if h>=0}]
                    pick=list(rng.choice(pool,min(len(free),len(pool)),replace=False)) if pool else []
                else:
                    pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[t,i]) and p.R[t,i]<0.095
                          and i not in {h for h in hold if h>=0}]
                    pick=pool[:len(free)]
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10; entcap[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.Cf[t,hold[j]]/p.Cf[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,panic_days

def sharpe(rets):
    r=np.asarray(rets,float); r=r[np.isfinite(r)]
    if len(r)<20 or r.std(ddof=1)==0: return float('nan')
    return float(r.mean()/r.std(ddof=1)*np.sqrt(252))
def mdd(eq):
    pk=np.maximum.accumulate(eq); return float((eq/pk-1).min())
def stats(vals):
    v=np.array(vals,float)
    return float(np.median(v)),float(np.percentile(v,10)),float(np.percentile(v,90))

# ---- 945 main: three-leg (cold_A / W4 / panic, P1 frozen) correlation + rebalance ----
# Engine above copied verbatim from 937_decay/run.py (P1 frozen legs, zero new params).
# Rebalance convention declared once, no search: monthly, first trading day of month,
# sleeve weights reset then drift intra-month (859/57 convention). Equal weight = 1/3.
# Inverse-vol: w_i propto 1/vol_i, vol_i = std(ddof=1) of leg daily simple returns over
# trailing 60 trading days strictly before rebalance date (60d = panel rp60/bad60 horizon;
# no prior inverse-vol convention found in helper reports, declared here, window not searched).
# Until 60 returns exist, inverse-vol falls back to equal weight. Rebalance cost not deducted
# (859 convention), turnover reported. Seed pairing: cold seed s + W4 seed s + panic deterministic.
def weekly_log(eq, dates):
    s = pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates))
    return s.resample('W-FRI').last().diff().dropna()

def combine(leg_rets, dates, mode, rebal_cost=0.0):
    """leg_rets: (3,T-1) daily simple returns dated dates[1:]. Returns eq curve len T, turnover list, weight list."""
    R = leg_rets.T  # (T-1,3)
    n = len(R)
    months = [d[:7] for d in dates]
    w = np.array([1/3, 1/3, 1/3]); val = 1.0; eq = [1.0]; turns = []; wlog = []
    for t in range(n):
        day = dates[t+1]
        if months[t+1] != months[t]:  # first trading day of new month: rebalance at prior close
            if mode == 'eq':
                target = np.array([1/3, 1/3, 1/3])
            else:
                if t >= 60:
                    vol = R[t-60:t].std(axis=0, ddof=1)
                    inv = 1.0 / np.maximum(vol, 1e-9); target = inv / inv.sum()
                else:
                    target = np.array([1/3, 1/3, 1/3])
            turn=float(np.abs(target - w).sum() / 2); turns.append(turn); w = target; wlog.append(target.copy())
            val *= (1 - turn * rebal_cost)  # 949: tau=one-way turnover, deduct tau*c (c=leg roundtrip tier, sell+buy combined)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns, wlog

def summarize(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    # weekly t per seed
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    roll = {}
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    print(f"CURVE959 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return eqs


def combine_attr(leg_rets, dates, rebal_cost):
    """Equal-weight monthly rebalance (same arithmetic as combine mode='eq')
    plus exact additive attribution. Returns eq, turns, daily_contrib (3,n)
    in absolute val units (val starts 1.0), daily_cost (n,) absolute.
    For a month starting at val V0: sum_i sum_t contrib[i,t]/V0 + sum_t cost[t]/V0
    == monthly factor - 1 exactly (cost term = -tau*c at rebalance)."""
    R = leg_rets.T; n = len(R); months = [d[:7] for d in dates]
    w = np.array([1/3, 1/3, 1/3]); val = 1.0; eq = [1.0]; turns = []
    contrib = np.zeros((3, n)); cost_term = np.zeros(n)
    for t in range(n):
        if months[t+1] != months[t]:
            target = np.array([1/3, 1/3, 1/3])
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            cost_term[t] = -turn * rebal_cost * val
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t])
        contrib[:, t] = val * w * R[t]
        val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns, contrib, cost_term

def period_factors(eqs, ret_dates, keys):
    """eqs (S,T) -> dict key -> per-seed factor over return-days with key."""
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    out = {}
    for k in sorted(set(keys)):
        m = np.array([x == k for x in keys])
        out[k] = np.prod(1 + rets[:, m], axis=1)
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    ret_months = [x[:7] for x in ret_dates]
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV959 legs=945/949/955 frozen (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10); eq sleeve1/3 monthly rebalance prior close, drift, net tau*c (949); panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False unverified); monthly factor=prod daily rets in month, median 30 paired seeds, panic deterministic; approx contrib=(leg factor-1)/3; exact contrib=drift-weighted daily attribution + cost term separate; Dec2026 partial 9 trading days")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW959 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    ew_month = period_factors(ew[None, :], ret_dates, ret_months)
    ew_year = period_factors(ew[None, :], ret_dates, [x[:4] for x in ret_dates])
    print("EWYEAR959 " + " ".join(f"yr{y}={ew_year[str(y)][0]:.4f}" for y in range(2021, 2027)))
    store = {}
    for cost in COSTS:
        legs = {}; ntr0 = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg,[]).append(tr)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG959 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []; contribs = []; cost_terms = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, contrib, ct = combine_attr(lr, dates, cost)
            eq_chk, _, _ = combine(lr, dates, "eq", cost)
            assert np.max(np.abs(eq - eq_chk)) < 1e-12
            eqs_net.append(eq); turns_all += turns; contribs.append(contrib); cost_terms.append(ct)
        eqs_net = np.array(eqs_net); contribs = np.array(contribs); cost_terms = np.array(cost_terms)
        store[cost] = (legs, eqs_net, contribs, cost_terms, legs_tr)
        print(f"COMBO959 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    # ---- 2026 monthly decomposition, main cost 0.5% ----
    cost = 0.005; legs, eqs_net, contribs, cost_terms, legs_tr = store[cost]
    leg_eq = {"cold": legs["cold"], "w4": legs["w4"], "panic": np.repeat(legs["panic"], 30, axis=0)}
    combo_m = period_factors(eqs_net, ret_dates, ret_months)
    leg_m = {leg: period_factors(leg_eq[leg], ret_dates, ret_months) for leg in leg_eq}
    months26 = [f"2026-{m:02d}" for m in range(1, 13)]
    # month-start val index in eq array: eq index of last day before month
    print("MONTH959 cost=0.500% cols: month ndays combo_med combo_p10 combo_p90 cold_med w4_med panic ew approx_cold approx_w4 approx_panic exact_cold_med exact_w4_med exact_panic_med cost_med approx_err_med approx_err_p10 approx_err_p90")
    cum_exact = np.zeros((30, 3)); cum_cost = np.zeros(30)
    start26_idx = max(i for i, d in enumerate(dates) if d < "2026-01-01")
    v_start26 = eqs_net[:, start26_idx]
    for mo in months26:
        idx = [t for t, x in enumerate(ret_months) if x == mo]
        v0 = eqs_net[:, idx[0]]  # eq at prior close (return t maps eq[t]->eq[t+1])
        exact = contribs[:, :, idx].sum(axis=2) / v0[:, None]      # (30,3)
        cst = cost_terms[:, idx].sum(axis=1) / v0
        assert np.max(np.abs(exact.sum(1) + cst - (combo_m[mo] - 1))) < 1e-9
        approx = np.column_stack([(leg_m[leg][mo] - 1) / 3 for leg in ("cold", "w4", "panic")])
        err = (combo_m[mo] - 1) - approx.sum(1)
        cum_exact += contribs[:, :, idx].sum(axis=2) / v_start26[:, None]
        cum_cost += cost_terms[:, idx].sum(axis=1) / v_start26
        cm, c10, c90 = stats(combo_m[mo]); em, e10, e90 = stats(err)
        print(f"MONTHMEAN959 {mo} combo_mean={np.mean(combo_m[mo]):.4f} exact_cold_mean={np.mean(exact[:,0]):.4f} exact_w4_mean={np.mean(exact[:,1]):.4f} exact_panic_mean={np.mean(exact[:,2]):.4f} cost_mean={np.mean(cst):.4f}")
        print(f"MONTH959 {mo} ndays={len(idx)} combo_med={cm:.4f} combo_p10={c10:.4f} combo_p90={c90:.4f} "
              f"cold_med={np.median(leg_m['cold'][mo]):.4f} w4_med={np.median(leg_m['w4'][mo]):.4f} panic={leg_m['panic'][mo][0]:.4f} ew={ew_month[mo][0]:.4f} "
              f"approx_cold={np.median(approx[:,0]):.4f} approx_w4={np.median(approx[:,1]):.4f} approx_panic={approx[0,2]:.4f} "
              f"exact_cold_med={np.median(exact[:,0]):.4f} exact_w4_med={np.median(exact[:,1]):.4f} exact_panic_med={np.median(exact[:,2]):.4f} "
              f"cost_med={np.median(cst):.4f} approx_err_med={em:.4f} approx_err_p10={e10:.4f} approx_err_p90={e90:.4f}")
    # 2026 cumulative (Jan..Dec-11) vs 2021-25 yearly, 0.5%
    combo_y = period_factors(eqs_net, ret_dates, [x[:4] for x in ret_dates])
    leg_y = {leg: period_factors(leg_eq[leg], ret_dates, [x[:4] for x in ret_dates]) for leg in leg_eq}
    for y in range(2021, 2027):
        k = str(y)
        print(f"YEAR959 {y} combo_med={np.median(combo_y[k]):.4f} combo_p10={np.percentile(combo_y[k],10):.4f} combo_p90={np.percentile(combo_y[k],90):.4f} "
              f"cold_med={np.median(leg_y['cold'][k]):.4f} w4_med={np.median(leg_y['w4'][k]):.4f} panic={leg_y['panic'][k][0]:.4f} ew={ew_year[k][0]:.4f}")
    approx26 = np.column_stack([(leg_y[leg]["2026"] - 1) / 3 for leg in ("cold", "w4", "panic")])
    err26 = (combo_y["2026"] - 1) - approx26.sum(1)
    assert np.max(np.abs(cum_exact.sum(1) + cum_cost - (combo_y["2026"] - 1))) < 1e-9
    print(f"CUM2026_959 combo_med={np.median(combo_y['2026']):.4f} approx_cold={np.median(approx26[:,0]):.4f} approx_w4={np.median(approx26[:,1]):.4f} approx_panic={approx26[0,2]:.4f} "
          f"exact_cold_med={np.median(cum_exact[:,0]):.4f} exact_w4_med={np.median(cum_exact[:,1]):.4f} exact_panic_med={np.median(cum_exact[:,2]):.4f} "
          f"cost_med={np.median(cum_cost):.4f} approx_err_med={np.median(err26):.4f}")
    print(f"CUM2026MEAN959 combo_mean={np.mean(combo_y['2026']):.4f} exact_cold_mean={np.mean(cum_exact[:,0]):.4f} exact_w4_mean={np.mean(cum_exact[:,1]):.4f} exact_panic_mean={np.mean(cum_exact[:,2]):.4f} cost_mean={np.mean(cum_cost):.4f} sum_check={np.mean(cum_exact.sum(1)+cum_cost):.4f}")
    for leg in ("cold","w4","panic"):
        hist=[float(np.median(leg_y[leg][str(y)])) for y in range(2021,2026)]
        print(f"LEGHIST959 {leg} yr2021-25_med_of_yearly={np.median(hist):.4f} min={min(hist):.4f} max={max(hist):.4f} yr2026={np.median(leg_y[leg]['2026']):.4f}")
    histc=[float(np.median(combo_y[str(y)])) for y in range(2021,2026)]
    print(f"LEGHIST959 combo yr2021-25_med_of_yearly={np.median(histc):.4f} min={min(histc):.4f} max={max(histc):.4f} yr2026={np.median(combo_y['2026']):.4f}")
    logs={mo:float(np.log(np.median(combo_m[mo]))) for mo in months26}
    neg=sum(v for v in logs.values() if v<0); pos=sum(v for v in logs.values() if v>0)
    worst=sorted(logs.items(), key=lambda kv: kv[1])
    print("WORST959 " + " ".join(f"{mo}={np.median(combo_m[mo]):.4f}/log{v:.4f}" for mo,v in worst[:5]) + f" neg_log_sum={neg:.4f} pos_log_sum={pos:.4f} jun_oct_share_of_neg={(logs['2026-06']+logs['2026-10'])/neg:.4f} prod_monthly_medians={np.exp(sum(logs.values())):.4f}")
    # 2026 cumulative at other cost tiers (combo + legs median)
    for c2 in COSTS:
        legs2, eqs2, _, _, _ = store[c2]
        cy = period_factors(eqs2, ret_dates, [x[:4] for x in ret_dates])["2026"]
        parts = []
        for leg in ("cold", "w4", "panic"):
            ly = period_factors(legs2[leg], ret_dates, [x[:4] for x in ret_dates])["2026"]
            parts.append(f"{leg}2026_med={np.median(ly):.4f}")
        print(f"CUM2026TIER959 cost={c2:.3%} combo2026_med={np.median(cy):.4f} " + " ".join(parts))

    # ---- 981: 2026-08 three-leg attribution + W4 left-tail in leg/combo layer ----
    print("CONV981 Aug2026 only, descriptive, trials=1; leg/combo monthly factor=prod daily rets in Aug, median 30 paired seeds panic deterministic, 0.5% main; "
          "log_contrib=log(median factor), approx log share=log/3 and approx contrib=(factor-1)/3 (1/3 sleeve approx, ignores intra-month drift/rebalance cost/median non-additivity); "
          "exact contrib=drift-weighted daily attribution (959) + cost separate, asserted per seed; "
          "W4 left-tail event=gross<=-0.05 entry in 2026-08 (972: 15 signals/7 left); event logsum_net05=sum log1p(f*(gross-0.005)), f=1wan lot fraction (972), "
          "event combo approx=logsum/3 ONLY an upper-magnitude 1/3 approx: assumes every signal taken sequentially in full W4 sleeve, but W4 is single-ticket (one pick/day, seed-dependent), one Aug left signal f=0 unbuyable, Aug31 entries exit in Sep, sleeve weight drifts from 1/3; "
          "portfolio layer=actual per-seed W4 overlapping trades in Aug (entry<=Aug31, exit>=Aug01), month MTM pnl/leg prior-close equity, left subset=entry in Aug and full-trade gross<=-0.05, "
          "combo approx=leg_contrib/3, combo exact-scale=(1+rebal_cost_rel)/3*leg_contrib; removal arithmetic 1+(total-left) is descriptive only, replacement pick unknown, not tradable")
    # assert 2026 monthly medians vs 959 output (all 12 months combo+legs, 4dp)
    exp959 = {  # combo, cold, w4, panic from helper959/output.txt MONTH959
      "2026-01":(1.0030,1.0754,0.9640,0.9696),"2026-02":(1.0197,1.0307,1.0039,1.0247),
      "2026-03":(1.0705,0.8796,1.3173,1.0366),"2026-04":(1.0123,1.0303,0.9760,1.0366),
      "2026-05":(0.9976,0.9828,1.0102,1.0000),"2026-06":(0.9115,1.0000,0.8336,0.9009),
      "2026-07":(0.9666,1.0000,0.9831,0.9170),"2026-08":(1.0894,1.0591,1.0621,1.1612),
      "2026-09":(0.9734,1.0003,0.9363,0.9830),"2026-10":(0.9041,0.9449,0.9448,0.8229),
      "2026-11":(1.0082,1.0000,0.9877,1.0374),"2026-12":(1.0006,1.0311,0.8851,1.0803)}
    maxdiff = 0.0
    for mo, exp in exp959.items():
        got = (float(np.median(combo_m[mo])), float(np.median(leg_m['cold'][mo])),
               float(np.median(leg_m['w4'][mo])), float(leg_m['panic'][mo][0]))
        maxdiff = max(maxdiff, max(abs(g-e) for g, e in zip(got, exp)))
        assert all(abs(g-e) < 5e-5 for g, e in zip(got, exp)), (mo, got, exp)
    assert abs(float(np.median(combo_y["2026"])) - 0.9457) < 5e-5
    print(f"ASSERT981 monthly2026_vs959 all12 combo+3legs match 4dp maxdiff={maxdiff:.2e} combo2026_med={np.median(combo_y['2026']):.4f} expected959=0.9457 aug_combo={np.median(combo_m['2026-08']):.4f} aug_cold={np.median(leg_m['cold']['2026-08']):.4f} aug_w4={np.median(leg_m['w4']['2026-08']):.4f} aug_panic={leg_m['panic']['2026-08'][0]:.4f}")
    mo = "2026-08"
    idx = [t for t, x in enumerate(ret_months) if x == mo]
    m_start = a+idx[0]+1; m_end = a+idx[-1]+1; prior = m_start-1
    v0c = eqs_net[:, idx[0]]; cst_m = cost_terms[:, idx].sum(axis=1)/v0c
    exact_m = contribs[:, :, idx].sum(axis=2)/v0c[:, None]
    assert np.max(np.abs(exact_m.sum(1)+cst_m-(combo_m[mo]-1))) < 1e-9
    print(f"AUG981 ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} combo_med={np.median(combo_m[mo]):.4f} combo_p10={np.percentile(combo_m[mo],10):.4f} combo_p90={np.percentile(combo_m[mo],90):.4f} combo_mean={np.mean(combo_m[mo]):.4f} combo_log_med={np.log(np.median(combo_m[mo])):.4f} ew={ew_month[mo][0]:.4f} ew_log={np.log(ew_month[mo][0]):.4f} cost_med={np.median(cst_m):.4f} rank2026_combo_med={1+sum(np.median(combo_m[m])>np.median(combo_m[mo]) for m in months26)}/12")
    for c2 in COSTS:
        legs2, eqs2, _, _, _ = store[c2]
        cm2 = period_factors(eqs2, ret_dates, ret_months)[mo]
        parts = [f"{leg}_med={np.median(period_factors(legs2[leg], ret_dates, ret_months)[mo]):.4f}" for leg in ("cold","w4","panic")]
        print(f"TIER981 {mo} cost={c2:.3%} combo_med={np.median(cm2):.4f} combo_p10={np.percentile(cm2,10):.4f} combo_p90={np.percentile(cm2,90):.4f} " + " ".join(parts))
    for li, leg in enumerate(("cold","w4","panic")):
        lm = leg_m[leg][mo]; med = float(np.median(lm))
        share_gain = exact_m[:, li]/(combo_m[mo]-1)
        print(f"LEG981 {mo} {leg} factor_med={med:.4f} p10={np.percentile(lm,10):.4f} p90={np.percentile(lm,90):.4f} mean={np.mean(lm):.4f} "
              f"log_med={np.log(med):.4f} approx_log_contrib={np.log(med)/3:.4f} approx_contrib_med={np.median((lm-1)/3):.4f} "
              f"exact_contrib_med={np.median(exact_m[:,li]):.4f} exact_contrib_mean={np.mean(exact_m[:,li]):.4f} "
              f"exact_minus_approx_med={np.median(exact_m[:,li]-(lm-1)/3):.4f} share_of_combo_gain_med={np.median(share_gain):.4f} share_of_combo_gain_mean={np.mean(share_gain):.4f}")
    approx_sum_med = float(np.median(sum((leg_m[leg][mo]-1)/3 for leg in ("cold","w4","panic"))))
    print(f"SUM981 approx_contrib_sum_med={approx_sum_med:.4f} combo_gain_med={np.median(combo_m[mo])-1:.4f} approx_err_med={np.median((combo_m[mo]-1)-sum((leg_m[leg][mo]-1)/3 for leg in ('cold','w4','panic'))):.4f} "
          f"exact_sum_plus_cost_med={np.median(exact_m.sum(1)+cst_m):.4f} log_approx_sum={sum(np.log(np.median(leg_m[leg][mo]))/3 for leg in ('cold','w4','panic')):.4f} combo_log_med={np.log(np.median(combo_m[mo])):.4f}")
    def trade_value(p_, leg, tr, t, cost_, at_exit=False):
        en, x, i, r = tr[0], tr[1], tr[2], tr[3]
        if leg == "cold":
            capb = tr[4]; return capb*(1+r-cost_) if at_exit else capb*p_.P[t,i]/p_.P[en,i]
        if leg == "panic":
            capb = tr[4]; return capb*(1+r-cost_) if at_exit else capb*p_.Cf[t,i]/p_.Cf[en,i]
        capb, f, px = tr[4], tr[5], tr[6]
        return capb*(1+f*(r-cost_)) if at_exit else capb*(1+f*(p_.Cf[t,i]/px-1))
    # per-leg overlapping trades in Aug (964 identity)
    aug_rows = {}
    for li, leg in enumerate(("cold","w4","panic")):
        nseeds = 30 if leg in ("cold","w4") else 1
        rows = []
        for sd in range(nseeds):
            trs = legs_tr[leg][sd]
            ov = [tr for tr in trs if tr[0] <= m_end and tr[1] >= m_start]
            leg_eq0 = float(leg_eq[leg][sd, idx[0]]); leg_eq1 = float(leg_eq[leg][sd, idx[-1]+1])
            pnls = []
            for tr in ov:
                base = trade_value(p, leg, tr, prior, cost) if tr[0] < m_start else tr[4]
                endv = trade_value(p, leg, tr, tr[1], cost, at_exit=True) if tr[1] <= m_end else trade_value(p, leg, tr, m_end, cost)
                pnls.append((endv-base, tr))
            assert abs(sum(v for v, _ in pnls)-(leg_eq1-leg_eq0)) < 1e-9, (leg, sd)
            scale = (1+cst_m[sd])/3/leg_eq0 if leg != "panic" else (1+np.median(cst_m))/3/leg_eq0
            ctr = sorted([(v/leg_eq0, v*scale, tr) for v, tr in pnls])
            neg = [c for c in ctr if c[0] < 0]; pos = [c for c in ctr if c[0] > 0]
            rows.append(dict(sd=sd, nov=len(ov), nent=sum(m_start <= tr[0] <= m_end for tr in trs),
                nexit=sum(m_start <= tr[1] <= m_end for tr in trs), npos=len(pos), nneg=len(neg),
                sumpos=sum(c[0] for c in pos), sumneg=sum(c[0] for c in neg),
                worst_leg=ctr[0][0] if ctr else 0.0, worst_combo=ctr[0][1] if ctr else 0.0,
                worst_tr=ctr[0][2] if ctr else None, best_leg=ctr[-1][0] if ctr else 0.0,
                pnls=pnls, leg_eq0=leg_eq0, scale=scale))
        aug_rows[leg] = rows
        def med(k): return float(np.median([r[k] for r in rows]))
        def pctl(k, q): return float(np.percentile([r[k] for r in rows], q))
        print(f"TRADE981 {mo} {leg} nseeds={nseeds} overlap_med={med('nov'):.1f} overlap_p10={pctl('nov',10):.1f} overlap_p90={pctl('nov',90):.1f} "
              f"entered_med={med('nent'):.1f} exited_med={med('nexit'):.1f} pos_med={med('npos'):.1f} neg_med={med('nneg'):.1f} "
              f"sum_pos_legcontrib_med={med('sumpos'):.4f} sum_neg_legcontrib_med={med('sumneg'):.4f} "
              f"worst_legcontrib_med={med('worst_leg'):.4f} worst_combo_contrib_med={med('worst_combo'):.4f} best_legcontrib_med={med('best_leg'):.4f}")
        r0 = rows[0]
        if r0['worst_tr'] is not None:
            tr = r0['worst_tr']
            print(f"WORST981 {mo} {leg} seed0 sym={p.syms[tr[2]]} entry={p.days[tr[0]]} exit={p.days[tr[1]]} full_trade_gross_r={tr[3]:.4f} month_legcontrib={r0['worst_leg']:.4f} month_combo_contrib={r0['worst_combo']:.4f} seed0_overlap={r0['nov']}")
    # W4 event layer Aug (972)
    evs = []
    for en in sorted(by):
        if p.days[en][:7] != mo: continue
        for (i, op, x) in by[en]:
            px = float(p.O[en, i]); sh = int(10000//(px*100))*100; f = sh*px/10000 if sh > 0 else 0.0
            evs.append(dict(en=en, i=i, sym=p.syms[i], op=op, x=x, gross=float(p.Cf[x,i]/px-1), f=float(f)))
    left = [e for e in evs if e['gross'] <= -0.05]; non = [e for e in evs if e['gross'] > -0.05]
    assert len(evs) == 15 and len(left) == 7 and len(non) == 8, (len(evs), len(left))
    def logsum(es): return float(np.sum(np.log1p(np.array([e['f'] for e in es])*(np.array([e['gross'] for e in es])-0.005)))) if es else 0.0
    for name, es in (("all15", evs), ("left7", left), ("nonleft8", non)):
        ls = logsum(es)
        print(f"EVENT981 w4_aug {name} n={len(es)} gross_med={np.median([e['gross'] for e in es]):.4f} gross_mean={np.mean([e['gross'] for e in es]):.4f} "
              f"logsum_net05={ls:.4f} event_factor_exp={np.exp(ls):.4f} combo_approx_log_1over3={ls/3:.4f} combo_approx_factor_exp={np.exp(ls/3):.4f} f0_n={sum(e['f']==0 for e in es)}")
    print(f"EVENT981 check left_plus_non_logsum={logsum(left)+logsum(non):.4f} all_logsum={logsum(evs):.4f} expected972 left-0.3920 non0.4221 all0.0301")
    for e in sorted(evs, key=lambda e: (e['en'], e['sym'])):
        picked = sum(1 for sd in range(30) for tr in legs_tr['w4'][sd] if tr[0] == e['en'] and tr[2] == e['i'])
        print(f"EV981 entry={p.days[e['en']]} exit={p.days[e['x']]} sym={e['sym']} gross={e['gross']:.4f} f={e['f']:.4f} left={int(e['gross']<=-0.05)} picked_seeds={picked}/30 log_net05={np.log1p(e['f']*(e['gross']-0.005)):.4f}")
    # W4 portfolio layer: actual picked left-tail subset per seed
    prows = []
    for sd in range(30):
        r = aug_rows['w4'][sd]
        lft = [(v, tr) for v, tr in r['pnls'] if m_start <= tr[0] <= m_end and tr[3] <= -0.05]
        oth = [(v, tr) for v, tr in r['pnls'] if not (m_start <= tr[0] <= m_end and tr[3] <= -0.05)]
        leg_left = sum(v for v, _ in lft)/r['leg_eq0']; leg_oth = sum(v for v, _ in oth)/r['leg_eq0']
        assert abs(leg_left+leg_oth-(leg_m['w4'][mo][sd]-1)) < 1e-9
        prows.append(dict(sd=sd, nleft=len(lft), leg_left=leg_left, leg_oth=leg_oth,
            combo_approx_left=leg_left/3, combo_exactscale_left=sum(v for v, _ in lft)*r['scale'],
            w4_factor=float(leg_m['w4'][mo][sd]), w4_exleft_factor=1+leg_oth,
            combo_factor=float(combo_m[mo][sd]), combo_exleft_approx=float(combo_m[mo][sd])-leg_left/3, neg_sum=r['sumneg']))
    for k in ("nleft","leg_left","leg_oth","combo_approx_left","combo_exactscale_left","w4_factor","w4_exleft_factor","combo_factor","combo_exleft_approx"):
        v = np.array([r[k] for r in prows], float)
        print(f"PORT981 w4_left {k} med={np.median(v):.4f} mean={np.mean(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f}")
    print(f"PORT981 seeds_picking_left={sum(r['nleft']>0 for r in prows)}/30 seeds_picking_ge2left={sum(r['nleft']>=2 for r in prows)}/30 total_left_picks_across_seeds={sum(r['nleft'] for r in prows)} "
          f"left_share_of_w4_neg_month_pnl_med={np.median([r['leg_left']/r['neg_sum'] if r['neg_sum']<0 else np.nan for r in prows]):.4f}")
    # left drag vs combo gain / panic+cold offset (median approx)
    print(f"OFFSET981 combo_gain_med={np.median(combo_m[mo])-1:.4f} w4_left_combo_approx_med={np.median([r['combo_approx_left'] for r in prows]):.4f} "
          f"panic_exact_med={np.median(exact_m[:,2]):.4f} cold_exact_med={np.median(exact_m[:,0]):.4f} w4_exact_med={np.median(exact_m[:,1]):.4f} "
          f"event_left_combo_approx_log={logsum(left)/3:.4f} event_nonleft_combo_approx_log={logsum(non)/3:.4f}")
    print("TRIALS981 trials=1; descriptive Aug2026 three-leg + W4 left-tail attribution only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955 via 959/964, W4 left definition 972, panel 942 ext")
    # anchor: truncated to 2026-11-30 at 0.5% must reproduce 945/949/955 (ext panel == v2 to 12-08 per 942)
    b30 = p.di["2026-11-30"]; dates30 = p.days[a:b30+1]; by30 = w4_events(p, a, b30)
    alegs = {}
    for leg in ("cold", "w4", "panic"):
        seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
        for sd in seeds:
            if leg == "cold": eq, _ = run_cold(p, a, b30, 0.005, sd)
            elif leg == "w4": eq, _ = run_w4(p, a, b30, 0.005, sd, by30)
            else: eq, _, _ = run_panic(p, a, b30, 0.005, sd)
            eqs.append(eq)
        alegs[leg] = np.array(eqs)
    anet, agross = [], []
    for sd in range(30):
        lr = np.array([alegs["cold"][sd][1:]/alegs["cold"][sd][:-1]-1,
                       alegs["w4"][sd][1:]/alegs["w4"][sd][:-1]-1,
                       alegs["panic"][0][1:]/alegs["panic"][0][:-1]-1])
        anet.append(combine(lr, dates30, "eq", 0.005)[0]); agross.append(combine(lr, dates30, "eq", 0.0)[0])
    print(f"ANCHOR959 trunc2026-11-30 cost=0.500% cold={np.median(alegs['cold'][:,-1]):.4f} w4={np.median(alegs['w4'][:,-1]):.4f} panic={alegs['panic'][0,-1]:.4f} "
          f"eq_gross={np.median(np.array(agross)[:,-1]):.4f} eq_net={np.median(np.array(anet)[:,-1]):.4f} expected945/949 cold1.9264 w4 3.7996 panic2.0441 gross2.6706 net2.6538")
    print("TRIALS959 trials=1; descriptive monthly decomposition only, 0 new parameters, 0 search; legs/rebalance inherited 945/949/955, panel 942 ext")
    print("NOTE959 Dec2026 partial to 2026-12-11 (9 trading days); 2026-12-09..11 isST placeholder False/amount NaN unverified (942); medians across seeds are not additive (sum of median contributions != median combo return; per-seed exact identity asserted); "
          "approx (leg-1)/3 ignores intra-month drift, compounding cross-terms and rebalance cost, error reported per month; pseudo-OOS (legs selected knowing 2021-2026 outcomes, hist ~15000 param sets); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; rebalance tau*c combined convention unverified; "
          "combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("NOTE981 panic worst combo contrib uses median rebalance-cost scale (diff <0.0001); Aug per-trade identity asserted per seed/leg; medians not additive; event-layer 1/3 approx is NOT actual combo contribution (single-ticket seed pick, f=0 signal, Sep exits, drift); removal arithmetic not tradable. Paper only, no orders.")
    print("DONE981")

if __name__ == "__main__":
    main()
