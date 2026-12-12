#!/usr/bin/env python3
"""937 factor-decay: Sharpe 2021-2023 vs 2024-2026 for 3 frozen legs (P1).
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

def main():
    p=Panel(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-11-30"]
    dates=p.days[a:b+1]; yrs=np.array([int(x[:4]) for x in dates])
    ret_yrs=yrs[1:]  # return dated by end day
    by=w4_events(p,a,b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} "
          f"w4_signals={sum(len(v) for v in by.values())} panic_days_full={int((p.nDN[a:b]>=50).sum())}")
    print("SHARPE_DEF daily simple eq returns incl cash days, rf=0, ann sqrt252, per-seed then median/p10/p90; seg slice by return date")
    legs={}
    for leg in ("cold","w4","panic"):
        for cost in COSTS:
            seeds=range(30) if leg in ("cold","w4") else [0]
            eqs=[]; tr0=None
            for sd in seeds:
                if leg=="cold": eq,tr=run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr=run_w4(p,a,b,cost,sd,by)
                else: eq,tr,_=run_panic(p,a,b,cost,sd)
                eqs.append(eq)
                if sd==0: tr0=tr
            eqs=np.array(eqs); legs[(leg,cost)]=(eqs,tr0)
            rets=eqs[:,1:]/eqs[:,:-1]-1
            seg={}
            for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024),("full",np.ones(len(ret_yrs),bool))):
                sh=[sharpe(rets[k,m]) for k in range(len(eqs))]
                seg[nm]=(stats(sh), int(m.sum()),
                         float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))])))
            wk=len({date.fromisoformat(p.days[en]).isocalendar()[:2] for en,_,_,_ in tr0})
            tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
            print(f"LEG937 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={len(tr0)} indep_weeks_seed0={wk} "
                  f"sharpe21-23_med={seg['21-23'][0][0]:.3f} p10={seg['21-23'][0][1]:.3f} p90={seg['21-23'][0][2]:.3f} nd={seg['21-23'][1]} segfac_med={seg['21-23'][2]:.4f} "
                  f"sharpe24-26_med={seg['24-26'][0][0]:.3f} p10={seg['24-26'][0][1]:.3f} p90={seg['24-26'][0][2]:.3f} nd={seg['24-26'][1]} segfac_med={seg['24-26'][2]:.4f} "
                  f"sharpe_full_med={seg['full'][0][0]:.3f} dsharpe_med={seg['24-26'][0][0]-seg['21-23'][0][0]:.3f}")
            # per-seed paired dSharpe (same seed both segments)
            dsh=[sharpe(rets[k,ret_yrs>=2024])-sharpe(rets[k,ret_yrs<=2023]) for k in range(len(eqs))]
            dm_,d10_,d90_=stats(dsh)
            print(f"DSHARPE937 {leg} cost={cost:.3%} paired_dsharpe_med={dm_:.3f} p10={d10_:.3f} p90={d90_:.3f} frac_neg={np.mean(np.array(dsh)<0):.3f} nseeds={len(dsh)}")
            for y in range(2021,2027):
                m=ret_yrs==y
                sh=[sharpe(rets[k,m]) for k in range(len(eqs))]
                fac=float(np.median([np.prod(1+rets[k,m]) for k in range(len(eqs))]))
                print(f"YEAR937 {leg} cost={cost:.3%} year={y} sharpe_med={stats(sh)[0]:.3f} p10={stats(sh)[1]:.3f} p90={stats(sh)[2]:.3f} fac_med={fac:.4f} nd={int(m.sum())}")
    # independent segment reruns (P2 two-segment cell), all costs
    bounds={"21-23":(a,max(i for i in range(a,b+1) if yrs[i-a]<=2023)),
            "24-26":(min(i for i in range(a,b+1) if yrs[i-a]>=2024),b)}
    for leg in ("cold","w4","panic"):
        for cost in COSTS:
            parts=[]
            for nm,(aa,bb) in bounds.items():
                bys=w4_events(p,aa,bb) if leg=="w4" else None
                seeds=range(30) if leg in ("cold","w4") else [0]
                eqs=[]
                for sd in seeds:
                    if leg=="cold": eq,_=run_cold(p,aa,bb,cost,sd)
                    elif leg=="w4": eq,_=run_w4(p,aa,bb,cost,sd,bys)
                    else: eq,_,_=run_panic(p,aa,bb,cost,sd)
                    eqs.append(eq)
                eqs=np.array(eqs); tm,t10,t90=stats(eqs[:,-1])
                sh=[sharpe(e[1:]/e[:-1]-1) for e in eqs]
                parts.append(f"{nm}[{p.days[aa]}..{p.days[bb]}] term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                             f"sharpe_med={stats(sh)[0]:.3f} mdd_med={stats([mdd(e) for e in eqs])[0]:.4f}")
            print(f"SEGIND937 {leg} cost={cost:.3%} " + " | ".join(parts))
    # EW control + weekly t (0.5% leg median curve vs EW; random controls)
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])])
    ew_ret=ew[1:]/ew[:-1]-1
    print(f"EW937 term={ew[-1]:.4f} mdd={mdd(ew):.4f} sharpe21-23={sharpe(ew_ret[ret_yrs<=2023]):.3f} "
          f"sharpe24-26={sharpe(ew_ret[ret_yrs>=2024]):.3f} sharpe_full={sharpe(ew_ret):.3f} "
          f"segfac21-23={np.prod(1+ew_ret[ret_yrs<=2023]):.4f} segfac24-26={np.prod(1+ew_ret[ret_yrs>=2024]):.4f} "
          + " ".join(f"yr{y}={np.prod(1+ew_ret[ret_yrs==y]):.4f}/sh{sharpe(ew_ret[ret_yrs==y]):.3f}" for y in range(2021,2027)))
    def weekly(eq):
        s=pd.Series(np.log(np.maximum(eq,1e-12)),index=pd.to_datetime(dates))
        w=s.resample('W-FRI').last().diff().dropna()
        return w
    ew_w=weekly(ew)
    for leg in ("cold","w4","panic"):
        eqs,_=legs[(leg,0.005)]; med=np.median(eqs,axis=0)
        lw=weekly(med); df=pd.concat([lw,ew_w],axis=1,join='inner').dropna()
        diff=(df.iloc[:,0]-df.iloc[:,1]).values
        t_ew=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
        t_self=lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw)))
        # random control
        reqs=[]
        for sd in range(1000,1030):
            if leg=="cold": eq,_=run_cold(p,a,b,0.005,sd,rand=True)
            elif leg=="w4": eq,_=run_w4(p,a,b,0.005,sd,by,rand=True)
            else: eq,_,_=run_panic(p,a,b,0.005,sd,rand=True)
            reqs.append(eq)
        reqs=np.array(reqs); rmed=np.median(reqs,axis=0)
        rrets=reqs[:,1:]/reqs[:,:-1]-1
        rsh21=stats([sharpe(rrets[k,ret_yrs<=2023]) for k in range(30)])[0]
        rsh24=stats([sharpe(rrets[k,ret_yrs>=2024]) for k in range(30)])[0]
        rw=weekly(rmed); df2=pd.concat([lw,rw],axis=1,join='inner').dropna()
        diff2=(df2.iloc[:,0]-df2.iloc[:,1]).values
        t_rand=diff2.mean()/(diff2.std(ddof=1)/np.sqrt(len(diff2)))
        tm,t10,t90=stats(reqs[:,-1])
        print(f"CTRL937 {leg} cost=0.500% weekly_n={len(lw)} weekly_t_self={t_self:.2f} "
              f"vsEW_diff_mean_wk={diff.mean():.5f} t={t_ew:.2f} rand_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"rand_sharpe21-23_med={rsh21:.3f} rand_sharpe24-26_med={rsh24:.3f} "
              f"vsRand_diff_mean_wk={diff2.mean():.5f} t={t_rand:.2f} (median curves, weeks paired)")
    # rolling 24m frozen windows (pseudo-OOS), 0.5%, slice of full curve
    for leg in ("cold","w4","panic"):
        eqs,_=legs[(leg,0.005)]; med=np.median(eqs,axis=0); r=med[1:]/med[:-1]-1
        parts=[]
        for y0 in range(2021,2025):
            m=(ret_yrs>=y0)&(ret_yrs<=y0+1)
            parts.append(f"{y0}-{y0+1}:fac={np.prod(1+r[m]):.4f}/sh={sharpe(r[m]):.3f}")
        print(f"ROLL937 {leg} cost=0.500% median-curve 24m windows " + " ".join(parts))
    print("ANCHOR937 P1 full 0.5% term: cold 1.9264 / w4 3.7996 / panic 2.0441 (compare LEG937 lines)")
    print("TRIALS937 0 new parameter sets; 3 frozen legs x3 costs x2 segments + yearly6 + EW + random30x3 + roll4x3; Sharpe rf=0 sqrt252 convention stated, not searched")
    print("NOTE937 pseudo-OOS: rules selected knowing 2021-2026 outcomes (P1 honesty); 2026 partial to 2026-11-30; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "seed-median curve weekly t is magnitude reference (seeds non-independent). Paper only, no orders.")
    print("DONE937")

if __name__=="__main__": main()
