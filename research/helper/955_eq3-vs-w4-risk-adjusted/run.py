#!/usr/bin/env python3
"""955 three-leg equal-weight (net of rebalance cost, 949 convention) vs single-leg W4 risk-adjusted comparison (945/949 engine verbatim).
Frozen rules verbatim from P1 frozen_rules.json / P_replay engines, zero new
parameters: cold_A(62/522) 8 slots hold10 lag1 close; W4 single slot open
[0.96,0.97] next-close; panic_leg LD>=50, 3 slots hold10 t+1 close.
Sharpe: daily simple returns of each seed equity curve (cash days included,
strategy-level), rf=0, ann=mean/std(ddof=1)*sqrt(252); report median/p10/p90
across seeds 0-29 (panic deterministic, 1 run). Primary decay read = full-run
curve sliced by return date (<=2023-12-31 vs >=2024-01-01); independent
segment reruns also reported for P2 two-segment cell. Window entries
2021-01-04..2026-11-30, panel cache_full5_v2 (no parquet extension).
Random controls (0.5% only, seeds 1000-1029): same timing/slots, random picks
from eligible pool. Paper only, no orders."""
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
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); trades=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r))); hold[j]=-1
        if t<b and p.above[t-1]:
            base = p.elig[t-1] if rand else p.maskA[t-1]
            cand=np.where(base & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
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
            i,en,x,px,f=cur; r=p.Cf[x,i]/px-1; cap*=(1+f*(r-cost))
            trades.append((en,x,i,float(r))); free_after=x; cur=None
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
                cur=(i,t,x,px,f)
        eq[t-a]=cap*(1+cur[4]*(p.Cf[t,cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i,en,x,px,f=cur; r=p.Cf[b,i]/px-1
        trades.append((en,b,i,float(r))); eq[-1]=cap*(1+f*(r-cost))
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
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); trades=[]; panic_days=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.valid[t,i] and p.R[t,i]>-0.095) or t==b):
                r=p.Cf[t,i]/p.Cf[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r))); hold[j]=-1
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
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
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
    print(f"CURVE955 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return eqs


def underwater(eq):
    """Longest consecutive trading days strictly below running peak (peak day resets)."""
    pk=np.maximum.accumulate(eq); cur=0; best=0
    for v,q in zip(eq,pk):
        cur=cur+1 if v<q-1e-12 else 0
        best=max(best,cur)
    return best

def risk(name,eqs,cost):
    eqs=np.array(eqs); rets=eqs[:,1:]/eqs[:,:-1]-1
    sh=[sharpe(r) for r in rets]; vol=[r.std(ddof=1)*np.sqrt(252) for r in rets]
    dd=[mdd(e) for e in eqs]; uw=[underwater(e) for e in eqs]
    sm,s10,s90=stats(sh); dm,d10,d90=stats(dd); um,u10,u90=stats(uw)
    print(f"RISK955 {name} cost={cost:.3%} sharpe_med={sm:.4f} sharpe_p10={s10:.4f} sharpe_p90={s90:.4f} "
          f"annvol_med={np.median(vol):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"uw_days_med={um:.1f} uw_p10={u10:.1f} uw_p90={u90:.1f} uw_max={max(uw)} term_med={np.median(eqs[:,-1]):.4f}")
    return dict(sh=np.array(sh),dd=np.array(dd),uw=np.array(uw,float),term=eqs[:,-1].copy())

def main():
    p = Panel(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-11-30"]
    dates = p.days[a:b+1]; yrs = np.array([int(x[:4]) for x in dates]); ret_yrs = yrs[1:]
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV955 eq3=945 three legs (cold_A 8slot hold10/W4 open[.96,.97] next-close/panic LD>=50 3slot hold10) sleeve 1/3 monthly rebalance drift, net of rebalance cost tau*c (949 convention, c=same tier); "
          "vs single-leg W4 same engine/cost/seeds; sharpe=daily simple rets cash days incl rf=0 ann sqrt252; mdd=daily MTM; underwater=longest consecutive trading days strictly below running peak; seed pairing cold s+W4 s+panic det, paired diffs same seed")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW955 term={ew[-1]:.4f} mdd={mdd(ew):.4f} uw_days={underwater(ew)} sharpe={sharpe(ew[1:]/ew[:-1]-1):.4f}")
    for cost in COSTS:
        legs = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if sd == 0: ntr = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG955 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr} nseeds={len(eqs)}")
        eqs_net=[]; eqs_gross=[]; turns_all=[]
        for sd in range(30):
            lr=np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                         legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                         legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq,turns,wlog=combine(lr,dates,"eq",cost); eqs_net.append(eq); turns_all+=turns
            eqg,_,_=combine(lr,dates,"eq",0.0); eqs_gross.append(eqg)
        eqs_net=np.array(eqs_net); eqs_gross=np.array(eqs_gross)
        print(f"ANCHOR955 eq_gross cost={cost:.3%} term_med={np.median(eqs_gross[:,-1]):.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        summarize(f"w4 cost={cost:.3%}",legs["w4"],dates,ret_yrs,ew_w)
        summarize(f"eq3net cost={cost:.3%}",eqs_net,dates,ret_yrs,ew_w)
        rw=risk("w4",legs["w4"],cost); re=risk("eq3net",eqs_net,cost)
        dsh=re["sh"]-rw["sh"]; ddd=re["dd"]-rw["dd"]; duw=re["uw"]-rw["uw"]; rterm=re["term"]/rw["term"]
        td=[]
        for sd in range(30):
            df=pd.concat([weekly_log(eqs_net[sd],dates),weekly_log(legs["w4"][sd],dates)],axis=1,join='inner').dropna()
            diff=(df.iloc[:,0]-df.iloc[:,1]).values
            td.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        print(f"PAIR955 eq3net_minus_w4 cost={cost:.3%} dsharpe_med={np.median(dsh):.4f} dsharpe_p10={np.percentile(dsh,10):.4f} dsharpe_p90={np.percentile(dsh,90):.4f} frac_sharpe_better={np.mean(dsh>0):.4f} "
              f"dmdd_med={np.median(ddd):.4f} frac_mdd_shallower={np.mean(ddd>0):.4f} duw_days_med={np.median(duw):.1f} frac_uw_shorter={np.mean(duw<0):.4f} "
              f"term_ratio_med={np.median(rterm):.4f} frac_term_higher={np.mean(rterm>1):.4f} weekly_diff_t_med={np.median(td):.2f}")
    print("ANCHOR955 expected 949: eq net term 3.3117/2.6538/1.7049 eq gross 3.3223/2.6706/1.7263 w4 term 5.3617/3.7996/1.9034 legs0.5% cold1.9264/w4 3.7996/panic2.0441")
    print("TRIALS955 trials=1; 0 new parameters; eq3net vs w4 x3 cost tiers, sharpe/mdd/underwater declared once; legs/rebalance inherited 945/949")
    print("NOTE955 pseudo-OOS: legs selected knowing 2021-2026 outcomes; 2026 partial to 2026-11-30; sharpe rf=0 cash days included (W4 mostly cash, vol mechanically low); underwater in trading days below running peak, end-of-window episode truncated; "
          "rebalance cost tau*c combined convention unverified (per-side doubles drag); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; "
          "combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE955")

if __name__ == "__main__":
    main()
