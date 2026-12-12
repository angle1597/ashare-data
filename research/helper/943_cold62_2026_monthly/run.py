#!/usr/bin/env python3
"""943 cold-62 2026 monthly attribution: candidates / gate / net return by month.
Frozen cold_A(62) rule verbatim from 937_decay run.py (Panel + run_cold copied
unchanged; W4/panic engines dropped). Zero new parameters, trials=1 (0 new).
Window entries 2021-01-04..2026-11-30 (2026 partial, Dec excluded to keep
937 anchor), panel cache_full5_v2. Monthly net = full-run equity curve sliced
by return date, per-seed then median/p10/p90 (30 seeds 0-29). Candidate/gate
counts by signal day s (entry s+1). Sharpe: daily simple eq returns incl cash
days, rf=0, ann sqrt252. Paper only, no orders."""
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
        print(f"LEG943 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} "
              f"mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_seed0={len(alltr[0])} indep_weeks_seed0={wk} "
              f"sharpe21-23_med={seg['21-23'][0]:.3f} segfac21-23_med={seg['21-23'][1]:.4f} "
              f"sharpe24-26_med={seg['24-26'][0]:.3f} segfac24-26_med={seg['24-26'][1]:.4f} "
              f"sharpe_full_med={stats([sharpe(rets[k]) for k in range(30)])[0]:.3f}")
        for y in range(2021,2027):
            m=ret_yrs==y
            print(f"YEAR943 cost={cost:.3%} year={y} sharpe_med={stats([sharpe(rets[k,m]) for k in range(30)])[0]:.3f} "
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
        print(f"SEGIND943 cost={cost:.3%} " + " | ".join(parts))
    # candidate / gate supply by signal month (deterministic, cost-free)
    cand_day=p.maskA[a:b+1].sum(1).astype(float)      # by signal day = dates index
    elig_day=p.elig[a:b+1].sum(1).astype(float)
    gate_day=p.above[a:b+1].astype(float)
    eqs5,alltr5=legs[0.005]; rets5=eqs5[:,1:]/eqs5[:,:-1]-1
    def month_row(mo):
        ms=mos==mo; mr=ret_mos==mo; nd=int(ms.sum()); go=int(gate_day[ms].sum())
        fac=[np.prod(1+rets5[k,mr]) for k in range(30)]
        fm,f10,f90=stats(fac)
        ent=[sum(1 for en,_,_,_ in alltr5[k] if p.days[en][:7]==mo) for k in range(30)]
        net=[np.mean([r-0.005 for en,_,_,r in alltr5[k] if p.days[en][:7]==mo])
             if any(p.days[en][:7]==mo for en,_,_,_ in alltr5[k]) else np.nan for k in range(30)]
        win=[np.mean([r-0.005>0 for en,_,_,r in alltr5[k] if p.days[en][:7]==mo])
             if any(p.days[en][:7]==mo for en,_,_,_ in alltr5[k]) else np.nan for k in range(30)]
        cg=cand_day[ms][gate_day[ms]>0]
        print(f"MONTH943 {mo} ndays={nd} gate_open_days={go} gate_frac={go/nd:.3f} "
              f"cand_stockdays={int(cand_day[ms].sum())} cand_per_day={cand_day[ms].mean():.1f} "
              f"cand_per_gateopen_day={cg.mean() if len(cg) else float('nan'):.1f} elig_per_day={elig_day[ms].mean():.1f} "
              f"entries_med={np.median(ent):.1f} entries_p10={np.percentile(ent,10):.1f} entries_p90={np.percentile(ent,90):.1f} "
              f"occupancy_approx={np.median(ent)*10/(8*nd):.3f} "
              f"netfac_med={fm:.4f} netfac_p10={f10:.4f} netfac_p90={f90:.4f} "
              f"trade_net_mean_med={np.nanmedian(net):.4f} trade_win_med={np.nanmedian(win):.3f} "
              f"dmean_med={float(np.median([rets5[k,mr].mean() for k in range(30)])):.6f} "
              f"dstd_med={float(np.median([rets5[k,mr].std(ddof=1) for k in range(30)])):.6f}")
        return dict(mo=mo,nd=nd,go=go,cand=float(cand_day[ms].mean()),
                    cg=float(cg.mean()) if len(cg) else np.nan,ent=float(np.median(ent)),
                    fac=fm,net=float(np.nanmedian(net)),win=float(np.nanmedian(win)))
    print("MONTHLY943 2026 by month (cost 0.500%)")
    rows26=[month_row(f"2026-{m:02d}") for m in range(1,12)]
    print("MONTHLY943 2025 by month (cost 0.500%, comparator)")
    rows25=[month_row(f"2025-{m:02d}") for m in range(1,13)]
    # yearly supply/quality summary 2021-2026
    print("YEARSUPPLY943 by signal/entry year (cost 0.500%)")
    ysum={}
    for y in range(2021,2027):
        ms=yrs==y; nd=int(ms.sum()); go=int(gate_day[ms].sum()); cg=cand_day[ms][gate_day[ms]>0]
        ent=[sum(1 for en,_,_,_ in alltr5[k] if int(p.days[en][:4])==y) for k in range(30)]
        net=[np.mean([r-0.005 for en,_,_,r in alltr5[k] if int(p.days[en][:4])==y]) for k in range(30)]
        win=[np.mean([r-0.005>0 for en,_,_,r in alltr5[k] if int(p.days[en][:4])==y]) for k in range(30)]
        mr=ret_yrs==y
        fac=float(np.median([np.prod(1+rets5[k,mr]) for k in range(30)]))
        sh=stats([sharpe(rets5[k,mr]) for k in range(30)])[0]
        ysum[y]=dict(nd=nd,gate=go/nd,cand=float(cand_day[ms].mean()),cg=float(cg.mean()),
                     ent=float(np.median(ent)),net=float(np.median(net)),win=float(np.median(win)),
                     fac=fac,sh=sh,elig=float(elig_day[ms].mean()))
        print(f"YEARSUPPLY943 year={y} ndays={nd} gate_frac={go/nd:.3f} cand_per_day={cand_day[ms].mean():.1f} "
              f"cand_per_gateopen_day={cg.mean():.1f} elig_per_day={elig_day[ms].mean():.1f} "
              f"entries_med={np.median(ent):.1f} entries_per_month={np.median(ent)/(nd/21):.1f} "
              f"occupancy_approx={np.median(ent)*10/(8*nd):.3f} trade_net_mean_med={np.median(net):.4f} "
              f"trade_win_med={np.median(win):.3f} netfac_med={fac:.4f} sharpe_med={sh:.3f}")
    # attribution ratios 2026 vs 2025 and vs 2021-25 monthly average
    base={k:float(np.mean([ysum[y][k] for y in range(2021,2026)])) for k in ("gate","cand","cg","ent","net","win","elig")}
    for nm,ref in (("2025",ysum[2025]),("2021-25avg",base)):
        print(f"ATTR943 2026_vs_{nm} gate_frac {ysum[2026]['gate']:.3f} vs {ref['gate']:.3f} ratio={ysum[2026]['gate']/ref['gate']:.3f} "
              f"cand_per_day {ysum[2026]['cand']:.1f} vs {ref['cand']:.1f} ratio={ysum[2026]['cand']/ref['cand']:.3f} "
              f"cand_per_gateopen_day {ysum[2026]['cg']:.1f} vs {ref['cg']:.1f} ratio={ysum[2026]['cg']/ref['cg']:.3f} "
              f"entries {ysum[2026]['ent']:.1f} vs {ref['ent']:.1f} ratio={ysum[2026]['ent']/ref['ent']:.3f} "
              f"trade_net_mean {ysum[2026]['net']:.4f} vs {ref['net']:.4f} diff={ysum[2026]['net']-ref['net']:.4f} "
              f"trade_win {ysum[2026]['win']:.3f} vs {ref['win']:.3f}")
    neg=[r['mo'] for r in rows26 if r['fac']<1]; pos=[r['mo'] for r in rows26 if r['fac']>=1]
    print(f"ATTR943 2026 months netfac<1: {len(neg)} {neg} ; >=1: {len(pos)} {pos} ; "
          f"gate_frac<0.5 months: {[r['mo'] for r in rows26 if r['go']/r['nd']<0.5]} ; "
          f"entries_med<=10 months: {[r['mo'] for r in rows26 if r['ent']<=10]}")
    # EW control + weekly t + random control (0.5%)
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])]); ew_ret=ew[1:]/ew[:-1]-1
    print(f"EW943 term={ew[-1]:.4f} mdd={mdd(ew):.4f} sharpe_full={sharpe(ew_ret):.3f} "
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
    print(f"CTRL943 cost=0.500% weekly_n={len(lw)} weekly_t_self={lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))):.2f} "
          f"vsEW_diff_mean_wk={diff.mean():.5f} t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} "
          f"rand_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"vsRand_diff_mean_wk={diff2.mean():.5f} t={diff2.mean()/(diff2.std(ddof=1)/np.sqrt(len(diff2))):.2f} (median curves, weeks paired)")
    r=med[1:]/med[:-1]-1
    print("ROLL943 cost=0.500% median-curve 24m windows " + " ".join(
        f"{y0}-{y0+1}:fac={np.prod(1+r[(ret_yrs>=y0)&(ret_yrs<=y0+1)]):.4f}/sh={sharpe(r[(ret_yrs>=y0)&(ret_yrs<=y0+1)]):.3f}"
        for y0 in range(2021,2025)))
    print("ANCHOR943 937 cold 0.500% term_med=1.9264 sharpe2026_med=0.078 fac2026_med=0.9972 sharpe2025_med=1.995 (compare LEG943/YEAR943)")
    print("TRIALS943 trials=1 frozen-rule attribution only; new parameter sets=0; no scan, no tuning")
    print("NOTE943 2026 partial to 2026-11-30 (Dec panel days excluded, unverified); rules selected knowing "
          "2021-2026 outcomes (pseudo-OOS); delisted final-crash completeness unverified; dividend adjustment "
          "unverified; slippage beyond fixed cost unverified; monthly trade stats grouped by entry month while "
          "netfac sliced by return date (hold10 crosses months); occupancy approx ignores exit deferral. "
          "Paper only, no orders.")
    print("DONE943")

if __name__=="__main__": main()
