#!/usr/bin/env python3
"""954 cold-62 carry-in cross-month give-back frequency + Oct-type count.
Frozen cold_A(62) rule + Panel/run_cold/run_cold_tracked verbatim from helper954
(itself from helper943/937_decay); zero new parameters, trials=1, description
only, NO filter proposed. All 71 months 2021-01..2026-11 at 0.5% cost, 30 seeds
0-29: monthly net factor sliced by return date (943/954 def), per-trade monthly
contribution = exact additive attribution (954 def, sums to netfac-1 per
seed-month, checked). Carry-in = entry month < month (stock bought earlier,
still held into this month); Oct-type = zero entries in month (median across
seeds) yet netfac_med<1, as in 2026-10 (943/954). Pooled seed-month and
trade-month counts double-count overlapping picks across seeds (descriptive).
Paper only, no orders."""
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

def run_cold_tracked(p,a,b,cost,seed):
    """run_cold identical logic/RNG + daily slot-value-change attribution.
    Returns eq, trades, attr list of (t, entry_t, stock_i, slot_value_diff)."""
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); trades=[]; attr=[]; prev_val=None; prev_hold=None; prev_ent=None
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append((ent[j],t,i,float(r))); hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
        if prev_val is not None:
            for j in range(K):
                if prev_hold[j]>=0:
                    attr.append((t,prev_ent[j],prev_hold[j],float(v[j]-prev_val[j])))
        prev_val=v.copy(); prev_hold=list(hold); prev_ent=list(ent)
    return eq,trades,attr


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
    mos=np.array([x[:7] for x in dates]); ret_mos=mos[1:]; ret_yrs=yrs[1:]
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N}")
    print("DEF cand=maskA stock-days on signal day s (entry s+1 close, gate above[s]); "
          "monthly net factor = full-run eq sliced by return date, per-seed median/p10/p90, 30 seeds 0-29; "
          "trade net = gross r - cost, grouped by entry month; occupancy~entries*10/(8*ndays) approx")
    legs={}
    for cost in COSTS:
        eqs=[]; alltr=[]
        for sd in range(30):
            eq,tr=run_cold(p,a,b,cost,sd); eqs.append(eq); alltr.append(tr)
        eqs=np.array(eqs); legs[cost]=(eqs,alltr)
        rets=eqs[:,1:]/eqs[:,:-1]-1
        tm,t10,t90=stats(eqs[:,-1]); dm,d10,d90=stats([mdd(e) for e in eqs])
        seg={}
        for nm,m in (("21-23",ret_yrs<=2023),("24-26",ret_yrs>=2024)):
            seg[nm]=(stats([sharpe(rets[k,m]) for k in range(30)])[0],
                     float(np.median([np.prod(1+rets[k,m]) for k in range(30)])))
        wk=len({date.fromisoformat(p.days[en]).isocalendar()[:2] for en,_,_,_ in alltr[0]})
        print(f"LEG954 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={len(alltr[0])} indep_weeks_seed0={wk} "
              f"sharpe21-23_med={seg['21-23'][0]:.3f} segfac21-23_med={seg['21-23'][1]:.4f} "
              f"sharpe24-26_med={seg['24-26'][0]:.3f} segfac24-26_med={seg['24-26'][1]:.4f} "
              f"sharpe_full_med={stats([sharpe(rets[k]) for k in range(30)])[0]:.3f}")
        for y in range(2021,2027):
            m=ret_yrs==y
            print(f"YEAR954 cost={cost:.3%} year={y} sharpe_med={stats([sharpe(rets[k,m]) for k in range(30)])[0]:.3f} "
                  f"fac_med={float(np.median([np.prod(1+rets[k,m]) for k in range(30)])):.4f} nd={int(m.sum())} "
                  f"dmean_med={float(np.median([rets[k,m].mean() for k in range(30)])):.6f} "
                  f"dstd_med={float(np.median([rets[k,m].std(ddof=1) for k in range(30)])):.6f}")
    # independent segment reruns (P2 two-segment), 0.5% + all costs term
    bounds={"21-23":(a,max(i for i in range(a,b+1) if yrs[i-a]<=2023)),
            "24-26":(min(i for i in range(a,b+1) if yrs[i-a]>=2024),b)}
    for cost in COSTS:
        parts=[]
        for nm,(aa,bb) in bounds.items():
            eqs=np.array([run_cold(p,aa,bb,cost,sd)[0] for sd in range(30)])
            tm,t10,t90=stats(eqs[:,-1])
            parts.append(f"{nm}[{p.days[aa]}..{p.days[bb]}] term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                         f"sharpe_med={stats([sharpe(e[1:]/e[:-1]-1) for e in eqs])[0]:.3f} "
                         f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f}")
        print(f"SEGIND954 cost={cost:.3%} " + " | ".join(parts))
    # candidate / gate supply by signal month (deterministic, cost-free)
    cand_day=p.maskA[a:b+1].sum(1).astype(float)      # by signal day = dates index
    elig_day=p.elig[a:b+1].sum(1).astype(float)
    gate_day=p.above[a:b+1].astype(float)
    eqs5,alltr5=legs[0.005]; rets5=eqs5[:,1:]/eqs5[:,:-1]-1
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_ret=ew[1:]/ew[:-1]-1
    print(f"EW954 term={ew[-1]:.4f} mdd={mdd(ew):.4f} sharpe_full={sharpe(ew_ret):.3f} "
          + " ".join(f"yr{y}={np.prod(1+ew_ret[ret_yrs==y]):.4f}/sh{sharpe(ew_ret[ret_yrs==y]):.3f}" for y in range(2021,2027))
          + " 2026monthly " + " ".join(f"{m:02d}={np.prod(1+ew_ret[ret_mos==f'2026-{m:02d}']):.4f}" for m in range(1,12)))
    def weekly(eq):
        s=pd.Series(np.log(np.maximum(eq,1e-12)),index=pd.to_datetime(dates))
        return s.resample('W-FRI').last().diff().dropna()
    med=np.median(eqs5,axis=0); lw=weekly(med); ew_w=weekly(ew)
    df=pd.concat([lw,ew_w],axis=1,join='inner').dropna(); diff=(df.iloc[:,0]-df.iloc[:,1]).values
    reqs=np.array([run_cold(p,a,b,0.005,sd,rand=True)[0] for sd in range(1000,1030)])
    rw=weekly(np.median(reqs,axis=0)); df2=pd.concat([lw,rw],axis=1,join='inner').dropna()
    diff2=(df2.iloc[:,0]-df2.iloc[:,1]).values
    tm,t10,t90=stats(reqs[:,-1])
    print(f"CTRL954 cost=0.500% weekly_n={len(lw)} weekly_t_self={lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))):.2f} "
          f"vsEW_diff_mean_wk={diff.mean():.5f} t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} "
          f"rand_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"vsRand_diff_mean_wk={diff2.mean():.5f} t={diff2.mean()/(diff2.std(ddof=1)/np.sqrt(len(diff2))):.2f} (median curves, weeks paired)")
    r=med[1:]/med[:-1]-1
    print("ROLL954 cost=0.500% median-curve 24m windows " + " ".join(
        f"{y0}-{y0+1}:fac={np.prod(1+r[(ret_yrs>=y0)&(ret_yrs<=y0+1)]):.4f}/sh={sharpe(r[(ret_yrs>=y0)&(ret_yrs<=y0+1)]):.3f}"
        for y0 in range(2021,2025)))


    # ---- 954: carry-in cross-month give-back frequency + Oct-type count (0.5%) ----
    print("DEF954 month=calendar month of return dates 2021-01..2026-11 (71 months); "
          "netfac(seed,month)=eq(last day of month)/eq(last day before month) [2021-01 denominator=1.0 initial eq]; "
          "contrib(trade,month)=sum of daily slot value changes in month / eq(last day before month), "
          "sums to netfac-1 per seed-month (950 attribution); carry-in trade-month = entry month < month; "
          "new trade-month = entry month == month; month-level primary stats use median across 30 seeds "
          "(netfac_med/entries_med/carry_n_med/carry_contrib_med); Oct-type = entries_med==0 and netfac_med<1; "
          "strict Oct-type = max entries across seeds==0 and netfac_med<1; flat = |netfac_med-1|<=1e-9; "
          "pooled seed-month/trade-month stats double-count overlapping picks across seeds (descriptive only)")
    tracked=[run_cold_tracked(p,a,b,0.005,sd) for sd in range(30)]
    eq_err=max(abs(tracked[k][0]-eqs5[k]).max() for k in range(30))
    tr_ok=all(tracked[k][1]==alltr5[k] for k in range(30))
    months=sorted(set(mos.tolist()))
    sm=[]          # per seed-month records
    carry_tm=[]    # pooled carry trade-months: (seed,mo,contrib,fullnet)
    new_tm=[]      # pooled new-entry trade-months
    max_id_err=0.0
    for mo in months:
        midx=[i for i,x in enumerate(dates) if x[:7]==mo]
        f,l=midx[0],midx[-1]; t0,t1=a+f,a+l
        for k in range(30):
            eq,tr,at=tracked[k]
            eq_start=eq[f-1] if f>0 else 1.0
            netfac=eq[l]/eq_start
            agg={}
            for (t,en,i,diff) in at:
                if t0<=t<=t1:
                    agg.setdefault((en,i),0.0); agg[(en,i)]+=diff/eq_start
            trmap={(en,i):(ex,r) for en,ex,i,r in tr}
            carry=[(en,i,c) for (en,i),c in agg.items() if p.days[en][:7]<mo]
            new=[(en,i,c) for (en,i),c in agg.items() if p.days[en][:7]==mo]
            for en,i,c in carry: carry_tm.append((k,mo,c,trmap[(en,i)][1]-0.005))
            for en,i,c in new: new_tm.append((k,mo,c,trmap[(en,i)][1]-0.005))
            ssum=sum(agg.values())
            max_id_err=max(max_id_err,abs(ssum-(netfac-1)))
            sm.append(dict(mo=mo,seed=k,netfac=float(netfac),
                           entries=sum(1 for en,_,_,_ in tr if p.days[en][:7]==mo),
                           carry_n=len(carry),carry_c=float(sum(c for _,_,c in carry)),
                           new_n=len(new),new_c=float(sum(c for _,_,c in new))))
    print(f"CHECK954 tracked_vs_runcold eq_max_abs_err={eq_err:.3e} trades_identical={tr_ok} "
          f"attrib_identity_max_err_all_seed_months={max_id_err:.3e} seed_months={len(sm)} months={len(months)}")
    # month-level medians
    M=[]
    for mo in months:
        rows=[x for x in sm if x["mo"]==mo]
        nf=[x["netfac"] for x in rows]; en=[x["entries"] for x in rows]
        cn=[x["carry_n"] for x in rows]; cc=[x["carry_c"] for x in rows]
        nc=[x["new_c"] for x in rows]
        M.append(dict(mo=mo,netfac_med=float(np.median(nf)),
                      netfac_p10=float(np.percentile(nf,10)),netfac_p90=float(np.percentile(nf,90)),
                      entries_med=float(np.median(en)),entries_max=int(max(en)),entries_min=int(min(en)),
                      carry_n_med=float(np.median(cn)),carry_c_med=float(np.median(cc)),
                      carry_c_p10=float(np.percentile(cc,10)),carry_c_p90=float(np.percentile(cc,90)),
                      new_c_med=float(np.median(nc)),
                      gate_frac=float(gate_day[mos==mo].mean()),
                      neg_seeds=int(sum(1 for v in nf if v<1-1e-12)),
                      zeroent_seeds=int(sum(1 for v in en if v==0)),
                      octtype_seeds=int(sum(1 for x in rows if x["entries"]==0 and x["netfac"]<1-1e-12))))
    def sgn(v): return -1 if v<-1e-9 else (1 if v>1e-9 else 0)
    carry_m=[m for m in M if m["carry_n_med"]>0]
    nocarry_m=[m for m in M if m["carry_n_med"]==0]
    neg_m=[m for m in M if sgn(m["netfac_med"]-1)<0]
    flat_m=[m for m in M if sgn(m["netfac_med"]-1)==0]
    pos_m=[m for m in M if sgn(m["netfac_med"]-1)>0]
    zero_m=[m for m in M if m["entries_med"]==0]
    zero_strict=[m for m in M if m["entries_max"]==0]
    oct_m=[m for m in zero_m if sgn(m["netfac_med"]-1)<0]
    oct_strict=[m for m in zero_strict if sgn(m["netfac_med"]-1)<0]
    pure_carry=[m for m in carry_m if m["entries_med"]==0]
    print(f"FREQ954 months={len(M)} carry_months(carry_n_med>0)={len(carry_m)} no_carry_months={len(nocarry_m)} "
          f"netfac_neg_months={len(neg_m)}({len(neg_m)/len(M):.3f}) flat_months={len(flat_m)} pos_months={len(pos_m)}")
    print(f"FREQ954 among_carry_months netfac_neg={sum(1 for m in carry_m if sgn(m['netfac_med']-1)<0)}"
          f"({sum(1 for m in carry_m if sgn(m['netfac_med']-1)<0)/len(carry_m):.3f}) "
          f"netfac_flat={sum(1 for m in carry_m if sgn(m['netfac_med']-1)==0)} "
          f"netfac_pos={sum(1 for m in carry_m if sgn(m['netfac_med']-1)>0)} "
          f"carry_contrib_neg={sum(1 for m in carry_m if sgn(m['carry_c_med'])<0)}"
          f"({sum(1 for m in carry_m if sgn(m['carry_c_med'])<0)/len(carry_m):.3f}) "
          f"carry_contrib_pos={sum(1 for m in carry_m if sgn(m['carry_c_med'])>0)}")
    print(f"FREQ954 joint_carry_months carry_neg&netfac_neg={sum(1 for m in carry_m if sgn(m['carry_c_med'])<0 and sgn(m['netfac_med']-1)<0)} "
          f"carry_neg&netfac_nonneg={sum(1 for m in carry_m if sgn(m['carry_c_med'])<0 and sgn(m['netfac_med']-1)>=0)} "
          f"carry_nonneg&netfac_neg={sum(1 for m in carry_m if sgn(m['carry_c_med'])>=0 and sgn(m['netfac_med']-1)<0)} "
          f"carry_nonneg&netfac_nonneg={sum(1 for m in carry_m if sgn(m['carry_c_med'])>=0 and sgn(m['netfac_med']-1)>=0)}")
    print(f"FREQ954 entries_pos_months={len(M)-len(zero_m)} netfac_neg_among_entries_pos="
          f"{sum(1 for m in M if m['entries_med']>0 and sgn(m['netfac_med']-1)<0)}"
          f"({sum(1 for m in M if m['entries_med']>0 and sgn(m['netfac_med']-1)<0)/max(1,len(M)-len(zero_m)):.3f}) "
          f"pure_carry_months(carry>0&entries_med=0)={len(pure_carry)} "
          f"netfac_neg_among_pure_carry={sum(1 for m in pure_carry if sgn(m['netfac_med']-1)<0)}"
          f"({sum(1 for m in pure_carry if sgn(m['netfac_med']-1)<0)/max(1,len(pure_carry)):.3f})")
    print(f"OCTTYPE954 zero_entry_months(entries_med=0)={len(zero_m)} "
          f"neg={len(oct_m)} flat={sum(1 for m in zero_m if sgn(m['netfac_med']-1)==0)} "
          f"pos={sum(1 for m in zero_m if sgn(m['netfac_med']-1)>0)} "
          f"oct_type_count={len(oct_m)} oct_type_months={[m['mo'] for m in oct_m]} "
          f"strict_zero_entry_months(entries_max=0)={len(zero_strict)} strict_oct_type_count={len(oct_strict)} "
          f"strict_oct_type_months={[m['mo'] for m in oct_strict]}")
    for m in zero_m:
        print(f"ZEROMONTH954 {m['mo']} netfac_med={m['netfac_med']:.4f} p10={m['netfac_p10']:.4f} p90={m['netfac_p90']:.4f} "
              f"entries_med={m['entries_med']:.1f} entries_min={m['entries_min']} entries_max={m['entries_max']} "
              f"carry_n_med={m['carry_n_med']:.1f} carry_contrib_med={m['carry_c_med']:.4f} "
              f"p10={m['carry_c_p10']:.4f} p90={m['carry_c_p90']:.4f} new_contrib_med={m['new_c_med']:.4f} "
              f"gate_frac={m['gate_frac']:.3f} neg_seeds={m['neg_seeds']}/30 zeroent_seeds={m['zeroent_seeds']}/30 "
              f"octtype_seeds={m['octtype_seeds']}/30 class={'OCTTYPE' if sgn(m['netfac_med']-1)<0 else ('FLAT' if sgn(m['netfac_med']-1)==0 else 'POS')}")
    # pooled seed-months
    sm_carry=[x for x in sm if x["carry_n"]>0]
    sm_zero=[x for x in sm if x["entries"]==0]
    sm_oct=[x for x in sm if x["entries"]==0 and x["netfac"]<1-1e-12]
    print(f"SEEDMONTH954 pooled seed_months={len(sm)} carry_seed_months={len(sm_carry)}"
          f"({len(sm_carry)/len(sm):.3f}) netfac_neg_among_carry={sum(1 for x in sm_carry if x['netfac']<1-1e-12)}"
          f"({sum(1 for x in sm_carry if x['netfac']<1-1e-12)/len(sm_carry):.3f}) "
          f"carry_contrib_neg_among_carry={sum(1 for x in sm_carry if x['carry_c']<-1e-12)}"
          f"({sum(1 for x in sm_carry if x['carry_c']<-1e-12)/len(sm_carry):.3f}) "
          f"zero_entry_seed_months={len(sm_zero)} oct_type_seed_months={len(sm_oct)}"
          f"({len(sm_oct)/max(1,len(sm_zero)):.3f} of zero-entry) distinct_oct_months={len({x['mo'] for x in sm_oct})} "
          f"netfac_neg_seed_months={sum(1 for x in sm if x['netfac']<1-1e-12)}({sum(1 for x in sm if x['netfac']<1-1e-12)/len(sm):.3f})")
    partial=[m for m in M if 0<m["octtype_seeds"]<30 or 0<m["zeroent_seeds"]<30]
    print("PARTIAL954 months_with_some_but_not_all_seeds_zero_entry_or_octtype=" +
          (" ".join(f"{m['mo']}(entries_med={m['entries_med']:.1f},netfac_med={m['netfac_med']:.4f},"
                    f"zeroent_seeds={m['zeroent_seeds']}/30,octtype_seeds={m['octtype_seeds']}/30)" for m in partial)
           if partial else "none"))
    # by year (month-level medians)
    for y in range(2021,2027):
        ym=[m for m in M if int(m["mo"][:4])==y]
        yc=[m for m in ym if m["carry_n_med"]>0]
        yz=[m for m in ym if m["entries_med"]==0]
        print(f"YEAR954 year={y} months={len(ym)} carry_months={len(yc)} "
              f"netfac_neg={sum(1 for m in ym if sgn(m['netfac_med']-1)<0)} "
              f"carry_contrib_neg_among_carry={sum(1 for m in yc if sgn(m['carry_c_med'])<0)}"
              f"({sum(1 for m in yc if sgn(m['carry_c_med'])<0)/max(1,len(yc)):.3f}) "
              f"zero_entry_months={len(yz)} oct_type={sum(1 for m in yz if sgn(m['netfac_med']-1)<0)}")
    # distributions across carry months + worst carry months
    def qline(nm,vals):
        v=np.array(vals,float); qs=np.percentile(v,[0,10,25,50,75,90,100])
        print(f"CARRYDIST954 {nm} n={len(v)} mean={v.mean():.4f} min={qs[0]:.4f} p10={qs[1]:.4f} "
              f"p25={qs[2]:.4f} med={qs[3]:.4f} p75={qs[4]:.4f} p90={qs[5]:.4f} max={qs[6]:.4f}")
    qline("carry_contrib_med_across_carry_months",[m["carry_c_med"] for m in carry_m])
    qline("netfac_med_across_carry_months",[m["netfac_med"] for m in carry_m])
    qline("carry_n_med_across_carry_months",[m["carry_n_med"] for m in carry_m])
    for rank,m in enumerate(sorted(carry_m,key=lambda z:z["carry_c_med"])[:10],1):
        print(f"WORSTCARRY954 rank{rank} {m['mo']} carry_contrib_med={m['carry_c_med']:.4f} "
              f"netfac_med={m['netfac_med']:.4f} entries_med={m['entries_med']:.1f} "
              f"carry_n_med={m['carry_n_med']:.1f} new_contrib_med={m['new_c_med']:.4f} gate_frac={m['gate_frac']:.3f}")
    for rank,m in enumerate(sorted(M,key=lambda z:z["netfac_med"])[:10],1):
        print(f"WORSTNETFAC954 rank{rank} {m['mo']} netfac_med={m['netfac_med']:.4f} "
              f"entries_med={m['entries_med']:.1f} carry_n_med={m['carry_n_med']:.1f} "
              f"carry_contrib_med={m['carry_c_med']:.4f} new_contrib_med={m['new_c_med']:.4f}")
    # trade-level crossing + carry trade-month give-back
    cross_per_seed=[]; tot_per_seed=[]
    for k in range(30):
        tr=tracked[k][1]; tot_per_seed.append(len(tr))
        cross_per_seed.append(sum(1 for en,ex,_,_ in tr if p.days[en][:7]!=p.days[ex][:7]))
    cc=np.array([c for _,_,c,_ in carry_tm]); cfn=np.array([fn for _,_,_,fn in carry_tm])
    nc=np.array([c for _,_,c,_ in new_tm])
    print(f"TRADE954 trades_per_seed_med={np.median(tot_per_seed):.1f} cross_month_trades_per_seed_med={np.median(cross_per_seed):.1f} "
          f"p10={np.percentile(cross_per_seed,10):.1f} p90={np.percentile(cross_per_seed,90):.1f} "
          f"cross_share_med={np.median([c/t for c,t in zip(cross_per_seed,tot_per_seed)]):.3f} "
          f"pooled_carry_trade_months={len(carry_tm)} pooled_new_trade_months={len(new_tm)}")
    print(f"TRADE954 pooled_carry_trade_month_contrib n={len(cc)} mean={cc.mean():.4f} med={np.median(cc):.4f} "
          f"neg={int((cc<-1e-12).sum())} neg_freq={(cc<-1e-12).mean():.3f} pos_freq={(cc>1e-12).mean():.3f} "
          f"carry_neg&fullnet_pos={int(((cc<-1e-12)&(cfn>0)).sum())}({((cc<-1e-12)&(cfn>0)).mean():.3f}) "
          f"carry_neg&fullnet_nonpos={int(((cc<-1e-12)&(cfn<=0)).sum())}({((cc<-1e-12)&(cfn<=0)).mean():.3f}) "
          f"carry_pos&fullnet_pos={int(((cc>1e-12)&(cfn>0)).sum())}({((cc>1e-12)&(cfn>0)).mean():.3f})")
    print(f"TRADE954 pooled_new_trade_month_contrib n={len(nc)} mean={nc.mean():.4f} med={np.median(nc):.4f} "
          f"neg={int((nc<-1e-12).sum())} neg_freq={(nc<-1e-12).mean():.3f} (entry-month segment, contrast only)")
    # 2026-10 position in history
    oct26=[m for m in M if m["mo"]=="2026-10"][0]
    rank_net=1+sum(1 for m in M if m["netfac_med"]<oct26["netfac_med"]-1e-12)
    rank_carry=1+sum(1 for m in carry_m if m["carry_c_med"]<oct26["carry_c_med"]-1e-12)
    print(f"RANK954 2026-10 netfac_med={oct26['netfac_med']:.4f} rank_from_worst_among_{len(M)}_months={rank_net} "
          f"carry_contrib_med={oct26['carry_c_med']:.4f} rank_from_worst_among_{len(carry_m)}_carry_months={rank_carry} "
          f"entries_med={oct26['entries_med']:.1f} carry_n_med={oct26['carry_n_med']:.1f}")
    mar26=[m for m in M if m["mo"]=="2026-03"][0]
    print(f"ANCHOR954 950 2026-03 netfac_med=0.8796 entries_med=7.0 | here netfac_med={mar26['netfac_med']:.4f} "
          f"entries_med={mar26['entries_med']:.1f} carry_n_med={mar26['carry_n_med']:.1f} carry_contrib_med={mar26['carry_c_med']:.4f} "
          f"new_contrib_med={mar26['new_c_med']:.4f} ; 950 2026-10 netfac_med=0.9449 entries_med=0.0 carry 8.0/-0.0551 | "
          f"here netfac_med={oct26['netfac_med']:.4f} entries_med={oct26['entries_med']:.1f} "
          f"carry_n_med={oct26['carry_n_med']:.1f} carry_contrib_med={oct26['carry_c_med']:.4f}")
    print("ANCHOR954B 937/943/950 cold 0.500% term_med=1.9264 sharpe2026_med=0.078 fac2026_med=0.9972 (compare LEG954/YEAR954)")
    print("TRIALS954 trials=1 frozen-rule frequency description only; new parameter sets=0; no scan, no tuning, no filter proposed")
    print("NOTE954 2026 partial to 2026-11-30 (Dec panel days excluded, unverified); rules selected knowing "
          "2021-2026 outcomes (pseudo-OOS); delisted final-crash completeness unverified; dividend adjustment "
          "unverified; slippage beyond fixed cost unverified; month medians across seeds are not a tradable curve; "
          "pooled seed-month/trade-month counts overlap across seeds. Paper only, no orders.")
    print("DONE954")

if __name__=="__main__": main()
