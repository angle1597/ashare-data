#!/usr/bin/env python3
"""HELPER_TODO 1563: exposure-normalized (full-investment) counterfactual of
1553/1558 two-line synthesis. DIAGNOSTIC ONLY: no weight change, no weight
search, implicit leverage, not directly tradable.
Primary (as tasked): synth daily return / same-day total exposure when
exposure>0, 0 on zero-exposure days. Exposure = 0.5*cold + 0.5*panic invested
weight at day close (after exits/entries), recorded per seed and per cost.
Timing check (counted as 2nd diagnostic variant, no selection): divide by
prior-day exposure, since day-t return accrues on holdings from t-1 close
while same-day exposure is measured after t exits/entries.
Costs: leg returns are net of {0.25,0.5,1}% roundtrip (0.5% main); dividing
net return by exposure also scales the embedded cost drag by the leverage
factor, while financing / daily resize-to-full friction / margin interest are
NOT charged. Cost-sensitivity amplification vs original synth is printed.
Engine verbatim 1558/1553 apart from per-cost exposure recording.
--- 1553 doc ---
HELPER_TODO 1553: cold + panic two-line equal-weight synthesis (no W4).
Legs built exactly as 1542/1549 (cold 1534 caliber, panic; local 3y panel).
Synthesis: cold seed k + deterministic panic, 1/2 each. Compare vs 1549
three-line (rebal 1.6914 / mdd -20.10% / weekly t 0.989 at 0.5% cost).
 (a) daily-rebalanced: daily return = mean of leg daily returns (baseline 1.0
     prepended before first curve point, so leg finals preserved);
     rebalancing friction NOT charged beyond leg costs (turnover reported).
 (b) no-rebalance: curve = mean of leg curves (initial thirds, drift).
Correlations: Pearson on median-curve daily / W-FRI weekly simple returns,
 plus both-nonzero-day conditional daily corr (descriptive only).
Weekly t vs main-board EW, segments/years, costs {0.25,0.5,1}% as in 1542.
No weight search, no new parameters; trials=0 new. Two legs none formally
passed; synthesis claims no pass unless truly meets bar, pseudo-OOS labelled.
--- 1542 leg construction below ---
Cold: exact 1534 baseline (cap inf x hold10, D+gate lag1) rerun; validation
 target weekly t=1.916 / 142 weeks / mean excess +0.434% at 0.5% cost.
Panic: frozen leg definition from helper981 engine (P1 frozen legs),
 adapted to local 3y panel only. Deviations labelled in report:
 panel starts 2023-12-12 (3282 syms with rows vs 3446 universe), entry window
 starts index61 after 60d warmup, isST missing 2026-12-09..11 -> treated as
 ineligible/not-counted (981 panel used placeholder False), unadjusted prices,
 cold nhist>=60 + turn20-observed>=15 (1534 caliber, vs 981 nhist>=120).
Panic: trigger day t-1 main-board limit-down count (valid & R<=-9.5% & non-ST)
 >=50; entry t close, 3 slots hold10, picks = lowest (pct(r20)+pct(vr)) at
 t-1 among main/valid/non-ST/price>=3, vr=V5/V60; exit deferred if R<=-9.5%.
Weekly: W-FRI last equity, simple pct_change, paired excess vs main-board
 equal-weight (1534 mret caliber, gross). Year = Friday label year.
Costs {0.25,0.5,1}% roundtrip; cold median curve across 30 seeds per cost,
 panic deterministic. No new parameters searched; trials=0 new.
"""
import os, json
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST","turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V,TURN = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume"),mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
LU = valid & (R >= 0.095); LD = valid & (R <= -0.095)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok,TURN,0.0),20)/np.maximum(rsum(turn_ok,20),1)
turn20[rsum(turn_ok,20) < 15] = np.nan
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma
H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
csV=np.cumsum(np.where(valid,V,0.),axis=0); cnA=np.cumsum(valid.astype(float),axis=0)
V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1)
V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
vr = V5/V60
nDN = (LD & (ISST==0) & valid).sum(1)

COSTS = np.array([0.0025,0.005,0.01])
S, E = 61, T-1
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open={int(above[S:E].sum())}/{E-S}")
print(f"FUNNEL cold elig/day median={np.median(elig[S-1:E].sum(1)):.0f} "
      f"cand_stockdays={int(base_mask[S-1:E-1].sum())} cand/day median={np.median(base_mask[S-1:E-1].sum(1)):.0f} "
      f"zero_days={int((base_mask[S-1:E-1].sum(1)==0).sum())}/{E-S}")
print(f"FUNNEL panic trigger_days_in_window={int((nDN[S-1:E]>=50).sum())} max_nDN={int(nDN[S-1:E].max())} "
      f"trigger_dates={[days[t] for t in range(S-1,E) if nDN[t]>=50]}")

# ---- cold (1534 baseline verbatim logic) ----
def run_cold(nsim=30):
    cands=[None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx=np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); curves=np.zeros((nsim,E-S+1,nc)); ntr=np.zeros(nsim)
    expo=np.zeros((nsim,E-S+1,nc)); slots=np.zeros((nsim,E-S+1))
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            eq=cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq+=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S]=eq
            for ci2 in range(nc):
                inv=sum(cap[j,ci2]*(P[t,hold[j]]/P[ent[j],hold[j]]) for j in range(8) if hold[j]>=0)
                expo[k,t-S,ci2]=inv/eq[ci2] if eq[ci2]>0 else 0.0
            slots[k,t-S]=sum(1 for j in range(8) if hold[j]>=0)
        ntr[k]=ntl
    return curves,ntr,expo,slots

# ---- panic (981 frozen, local panel) ----
def panic_picks(t):
    U=main&valid[t]&(ISST[t]==0)&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
    def qr(X):
        out=np.full(N,np.nan); idx=np.where(U&np.isfinite(X))[0]
        if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score=np.where(U,qr(r20[t])+qr(vr[t]),np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def run_panic():
    nc=len(COSTS); curves=np.zeros((1,E-S+1,nc)); ntl=0; trig=[]
    expo=np.zeros((E-S+1,nc)); slots=np.zeros(E-S+1)
    cap=np.full((3,nc),1.0/3); hold=[-1]*3; ent=[0]*3; exd=[0]*3
    for t in range(S,E+1):
        for j in range(3):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==E):
                r=Cf[t,i]/Cf[ent[j],i]-1; cap[j]*=(1+r-COSTS); hold[j]=-1; ntl+=1
        if t<E and t-1>=0 and nDN[t-1]>=50:
            trig.append(days[t-1])
            free=[j for j in range(3) if hold[j]<0]
            if free:
                pool=[i for i in panic_picks(t-1) if np.isfinite(C[t,i]) and R[t,i]<0.095
                      and i not in {h for h in hold if h>=0}]
                for j,i in zip(free,pool[:len(free)]): hold[j]=int(i); ent[j]=t; exd[j]=t+10
        eq=cap.sum(0).copy()
        for j in range(3):
            if hold[j]>=0: eq+=cap[j]*(Cf[t,hold[j]]/Cf[ent[j],hold[j]]-1)
        curves[0,t-S]=eq
        for ci2 in range(nc):
            inv=sum(cap[j,ci2]*(Cf[t,hold[j]]/Cf[ent[j],hold[j]]) for j in range(3) if hold[j]>=0)
            expo[t-S,ci2]=inv/eq[ci2] if eq[ci2]>0 else 0.0
        slots[t-S]=sum(1 for j in range(3) if hold[j]>=0)
    print(f"FUNNEL panic entries_trigger_days_used={len(trig)} trades={ntl}")
    return curves,np.array([ntl]),expo,slots

# ---- weekly stats ----
ew_wk = pd.Series(lvl[S:E+1],index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
ew_ret = ew_wk.pct_change()
def wk_stats(curve):
    wk=pd.Series(curve,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ret=wk.pct_change(); d=(ret-ew_ret).dropna(); r=ret.loc[d.index]
    def one(dd,rr):
        n=len(dd)
        t=float(dd.mean()/(dd.std(ddof=1)/np.sqrt(n))) if n>2 and dd.std(ddof=1)>0 else None
        return dict(weeks=int(n),mean_excess=round(float(dd.mean()),5) if n else None,
                    t=round(t,3) if t is not None else None,
                    pos_excess=round(float((dd>0).mean()),4) if n else None,
                    pos_strat=round(float((rr>0).mean()),4) if n else None,
                    mean_strat=round(float(rr.mean()),5) if n else None,
                    mean_ew=round(float((rr-dd).mean()),5) if n else None)
    out={"all":one(d,r)}
    for y in (2024,2025,2026):
        sel=d.index.year==y
        out[str(y)]=one(d[sel],r[sel])
    return out

def leg_summary(name,curves,ntr):
    res={}
    for ci,c in enumerate(COSTS):
        fin=curves[:,-1,ci]; med_curve=np.median(curves[:,:,ci],axis=0)
        mdds=[(curves[k,:,ci]/np.maximum.accumulate(curves[k,:,ci])-1).min() for k in range(curves.shape[0])]
        def ratio(d0,d1):
            i1=max(i for i,d in enumerate(days) if d<=d1)-S
            if d0 is None: base=np.ones(curves.shape[0])
            else:
                i0=max(i for i,d in enumerate(days) if d<=d0)-S; base=curves[:,i0,ci]
            return round(float(np.median(curves[:,i1,ci]/base)),4)
        res[str(c)]=dict(fin_med=round(float(np.median(fin)),4),
            p10=round(float(np.percentile(fin,10)),4),p90=round(float(np.percentile(fin,90)),4),
            mdd_seedmed=round(float(np.median(mdds)),4),
            seg_2024_2025=ratio(None,"2025-12-31"),seg_2026=ratio("2025-12-31",days[E]),
            year={"2024_partial":ratio(None,"2024-12-31"),"2025":ratio("2024-12-31","2025-12-31"),
                  "2026":ratio("2025-12-31",days[E])},
            weekly=wk_stats(med_curve))
        w=res[str(c)]["weekly"]
        print(f"{name} cost={c}: fin_med={res[str(c)]['fin_med']} p10={res[str(c)]['p10']} p90={res[str(c)]['p90']} "
              f"mdd={res[str(c)]['mdd_seedmed']} seg24-25={res[str(c)]['seg_2024_2025']} seg26={res[str(c)]['seg_2026']} "
              f"yr={res[str(c)]['year']}")
        for y in ("all","2024","2025","2026"):
            s=w[y]
            print(f"  WK {name} cost={c} {y}: weeks={s['weeks']} mean_excess={s['mean_excess']} t={s['t']} "
                  f"pos_excess={s['pos_excess']} pos_strat={s['pos_strat']} mean_strat={s['mean_strat']} mean_ew={s['mean_ew']}")
    print(f"{name} trades median={float(np.median(ntr)):.0f} min={int(ntr.min())} max={int(ntr.max())} seeds={len(ntr)}")
    return res

ew_fin=float(lvl[E]/lvl[S-1]); ew_curve=lvl[S:E+1]/lvl[S-1]
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={float((ew_curve/np.maximum.accumulate(ew_curve)-1).min()):.4f} "
      f"window {days[S]}..{days[E]} gross")
# EW own weekly by year (excess vs itself =0; report mean/pos)
ew_d=ew_ret.dropna()
for y in ("all",2024,2025,2026):
    sel=ew_d if y=="all" else ew_d[ew_d.index.year==y]
    print(f"  WK EW {y}: weeks={len(sel)} mean={sel.mean():.5f} pos={float((sel>0).mean()):.4f}")

cold_curves,cold_ntr,cold_expo,cold_slots=run_cold()
panic_curves,panic_ntr,panic_expo,panic_slots=run_panic()
cold_med={str(c):np.median(cold_curves[:,:,ci],axis=0) for ci,c in enumerate(COSTS)}
pan_curve={str(c):panic_curves[0,:,ci] for ci,c in enumerate(COSTS)}

def synth_curves(mode):
    # returns (30, T', 3costs) seed-paired
    nc=len(COSTS); outc=np.zeros((30,E-S+1,nc))
    for ci in range(nc):
        legs=[cold_curves[:,:,ci],
              np.repeat(panic_curves[:1,:,ci],30,axis=0)]
        if mode=="norebal":
            outc[:,:,ci]=sum(legs)/2.0
        else:
            rets=[]
            for lg in legs:
                ext=np.hstack([np.ones((30,1)),lg])
                rets.append(ext[:,1:]/ext[:,:-1]-1)
            outc[:,:,ci]=np.cumprod(1+sum(rets)/2.0,axis=1)
    return outc

def rebal_turnover():
    # median curves, 0.5% cost: daily one-way turnover to restore halves
    ci=1; legs=[cold_med[str(COSTS[ci])],pan_curve[str(COSTS[ci])]]
    ext=[np.hstack([[1.0],lg]) for lg in legs]
    rets=np.array([e[1:]/e[:-1]-1 for e in ext])  # 2 x T'
    w=np.full(2,1/2); tos=[]
    for t in range(rets.shape[1]):
        drift=w*(1+rets[:,t]); drift=drift/drift.sum()
        tos.append(0.5*np.abs(drift-1/2).sum()); w=np.full(2,1/2)
    tos=np.array(tos)
    return dict(mean_daily_oneway=round(float(tos.mean()),5),
                median_daily_oneway=round(float(np.median(tos)),5),
                cum_oneway=round(float(tos.sum()),3), days=int(len(tos)))

def corr_block(ci):
    c=str(COSTS[ci])
    med={"cold":cold_med[c],"panic":pan_curve[c]}
    daily={}; weekly={}
    for k,v in med.items():
        ext=np.hstack([[1.0],v]); daily[k]=ext[1:]/ext[:-1]-1
        wk=pd.Series(v,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
        weekly[k]=wk.pct_change().dropna()
    pairs=[("cold","panic")]
    res={}
    for a,b in pairs:
        x,y=daily[a],daily[b]; m=(x!=0)&(y!=0)
        res[f"{a}-{b}"]=dict(
            daily=round(float(np.corrcoef(x,y)[0,1]),4), daily_n=int(len(x)),
            daily_both_nonzero=round(float(np.corrcoef(x[m],y[m])[0,1]),4) if m.sum()>3 else None,
            both_nonzero_n=int(m.sum()),
            weekly=round(float(np.corrcoef(weekly[a],weekly[b])[0,1]),4),
            weekly_n=int(len(weekly[a])))
    zero={k:round(float((daily[k]==0).mean()),4) for k in daily}
    vol_d={k:round(float(daily[k].std(ddof=1)),5) for k in daily}
    vol_w={k:round(float(weekly[k].std(ddof=1)),5) for k in weekly}
    # synth median-curve vol for comparison (0.5% focus, all costs printed)
    print(f"CORR cost={c} zero_day_share={zero} daily_vol={vol_d} weekly_vol={vol_w}")
    for k,v in res.items(): print(f"  CORR cost={c} {k}: {v}")
    return dict(pairs=res,zero_day_share=zero,daily_vol=vol_d,weekly_vol=vol_w)

synth={}
for mode in ("rebal",):
    sc=synth_curves(mode)
    synth[mode]=leg_summary("SYNTH2_"+mode.upper(),sc,cold_ntr+panic_ntr[0])
    for ci,c in enumerate(COSTS):
        med=np.median(sc[:,:,ci],axis=0)
        ext=np.hstack([[1.0],med]); dr=ext[1:]/ext[:-1]-1
        wk=pd.Series(med,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
        print(f"SYNTH2_{mode.upper()} cost={c} median_curve_fin={med[-1]:.4f} "
              f"daily_vol={dr.std(ddof=1):.5f} weekly_vol={wk.pct_change().dropna().std(ddof=1):.5f} "
              f"mdd_median_curve={float((med/np.maximum.accumulate(med)-1).min()):.4f}")
corrs={}
turn=rebal_turnover(); print(f"REBAL_TURNOVER median_curves_0.5pct {turn} "
      f"implied_drag_if_0.5pct_per_oneway={turn['cum_oneway']*0.005:.4f} (estimate, not charged)")
out={"ew_fin":round(ew_fin,4),
     "cold":leg_summary("COLD",cold_curves,cold_ntr),
     "panic":leg_summary("PANIC",panic_curves,panic_ntr),
     "synth_rebal":synth["rebal"],
     "rebal_turnover":turn}
chk=out["cold"]["0.005"]["weekly"]["all"]
print(f"VALIDATION cold_05 weekly t={chk['t']} weeks={chk['weeks']} mean_excess={chk['mean_excess']} "
      f"(1534/1542 target t=1.916 weeks=142 mean_excess=0.00434)")
print("JSON "+json.dumps(out,ensure_ascii=False))
print("TRIALS new_params=0; weights fixed 1/2+1/2 no search; diagnostic variants=2 (same-day exposure primary + prior-day timing check) x 3 costs x 30 cold seeds; base rules from prior ~15000 sets, selection bias not removed; implicit leverage, financing/resize friction not charged")



# ---- 1563 exposure-normalized counterfactual (diagnostic only) ----
print("=== 1563 EXPOSURE-NORMALIZED COUNTERFACTUAL (diagnostic, implicit leverage, not tradable) ===")
win_days=days[S:E+1]; years=np.array([int(d[:4]) for d in win_days])
sc_rebal=synth_curves("rebal")  # (30,T',3costs), same as baseline above

def norm_curves(shift):
    # shift=0 same-day exposure (primary); shift=1 prior-day exposure (timing check)
    outc=np.zeros_like(sc_rebal)
    for ci in range(len(COSTS)):
        ext=np.hstack([np.ones((30,1)),sc_rebal[:,:,ci]])
        sr=ext[:,1:]/ext[:,:-1]-1
        expo=0.5*cold_expo[:,:,ci]+0.5*panic_expo[None,:,ci]
        if shift==1:
            expo=np.hstack([np.zeros((30,1)),expo[:,:-1]])
        nr=np.where(expo>0,sr/np.where(expo>0,expo,1.0),0.0)
        outc[:,:,ci]=np.cumprod(1+nr,axis=1)
    return outc

norm_same=norm_curves(0); norm_lag=norm_curves(1)
res_same=leg_summary("NORM_SAMEDAY",norm_same,cold_ntr+panic_ntr[0])
res_lag=leg_summary("NORM_LAG1",norm_lag,cold_ntr+panic_ntr[0])

def med_curve_stats(name,curves3):
    for ci,c in enumerate(COSTS):
        med=np.median(curves3[:,:,ci],axis=0)
        ext=np.hstack([[1.0],med]); dr=ext[1:]/ext[:-1]-1
        wk=pd.Series(med,index=pd.to_datetime(win_days)).resample("W-FRI").last().dropna()
        dd=med/np.maximum.accumulate(med)-1; ti=int(np.argmin(dd))
        pi=int(np.where(med[:ti+1]==np.maximum.accumulate(med)[ti])[0][-1])
        print(f"MEDCURVE {name} cost={c} fin={med[-1]:.4f} mdd={dd[ti]:.4f} peak={win_days[pi]} trough={win_days[ti]} "
              f"daily_vol={dr.std(ddof=1):.5f} weekly_vol={wk.pct_change().dropna().std(ddof=1):.5f} "
              f"daily_ret_min={dr.min():.4f}@{win_days[int(np.argmin(dr))]} daily_ret_max={dr.max():.4f}@{win_days[int(np.argmax(dr))]}")
med_curve_stats("ORIG_SYNTH",sc_rebal)
med_curve_stats("NORM_SAMEDAY",norm_same)
med_curve_stats("NORM_LAG1",norm_lag)

# leverage distribution, 0.5% cost, median-exposure series (1558 comb caliber)
ci=1
comb_expo_med=0.5*np.median(cold_expo[:,:,ci],axis=0)+0.5*panic_expo[:,ci]
synth_med=np.median(sc_rebal[:,:,ci],axis=0)
ext=np.hstack([[1.0],synth_med]); sr_med=ext[1:]/ext[:-1]-1
nr_med=np.where(comb_expo_med>0,sr_med/np.where(comb_expo_med>0,comb_expo_med,1.0),0.0)
lev=np.where(comb_expo_med>0,1.0/np.where(comb_expo_med>0,comb_expo_med,1.0),np.nan)
print(f"EXPO1563 days={len(win_days)} comb_mean={comb_expo_med.mean():.4f} median={np.median(comb_expo_med):.4f} "
      f"p10={np.percentile(comb_expo_med,10):.4f} p90={np.percentile(comb_expo_med,90):.4f} max={comb_expo_med.max():.4f} "
      f"zero_days={int((comb_expo_med==0).sum())} zero_share={(comb_expo_med==0).mean():.4f}")
bins=[(1.0,1.25),(1.25,1.5),(1.5,2.0),(2.0,3.0),(3.0,5.0),(5.0,np.inf)]
for lo,hi in bins:
    m=np.isfinite(lev)&(lev>=lo)&(lev<hi)
    print(f"LEV_BIN [{lo},{hi}) days={int(m.sum())} share_all={m.mean():.4f} "
          f"expo_mean={comb_expo_med[m].mean() if m.any() else float('nan'):.4f} "
          f"synth_ret_sum={sr_med[m].sum():.4f} norm_ret_sum={nr_med[m].sum():.4f}")
inv=np.isfinite(lev)
print(f"LEV_DIST invested_days={int(inv.sum())} lev_mean={np.nanmean(lev):.4f} lev_median={np.nanmedian(lev):.4f} "
      f"lev_p90={np.nanpercentile(lev,90):.4f} lev_p99={np.nanpercentile(lev,99):.4f} lev_max={np.nanmax(lev):.4f}@{win_days[int(np.nanargmax(lev))]}")
for thr in (2.0,3.0,5.0):
    m=inv&(lev>thr)
    print(f"LEV_GT{thr:g} days={int(m.sum())} share_all={m.mean():.4f} share_invested={m.sum()/inv.sum():.4f} "
          f"expo_mean={comb_expo_med[m].mean() if m.any() else float('nan'):.4f} expo_min={comb_expo_med[m].min() if m.any() else float('nan'):.4f} "
          f"synth_ret_sum={sr_med[m].sum():.4f} synth_ret_mean={sr_med[m].mean() if m.any() else float('nan'):.5f} "
          f"norm_ret_sum={nr_med[m].sum():.4f} norm_ret_min={nr_med[m].min() if m.any() else float('nan'):.4f}")
print(f"LEV_EQ2 days={int((inv&(lev==2.0)).sum())} share_all={float((inv&(lev==2.0)).mean()):.4f} "
      f"lev_in_2_3_open days={int((inv&(lev>2.0)&(lev<3.0)).sum())} lev_le2_invested_share={float((inv&(lev<=2.0)).sum()/inv.sum()):.4f}")
m2=inv&(lev>2.0)
print(f"LEV_GT2_DATES {[win_days[i] for i in np.where(m2)[0]]}")
# pooled seed-days check (per-seed exposure, 0.5%)
expo_pool=0.5*cold_expo[:,:,ci]+0.5*panic_expo[None,:,ci]
lev_pool=np.where(expo_pool>0,1.0/np.where(expo_pool>0,expo_pool,1.0),np.nan)
print(f"LEV_POOL seed_days={expo_pool.size} zero_share={(expo_pool==0).mean():.4f} "
      f"gt2_share_all={np.nanmean(lev_pool>2):.4f} gt2_share_invested={np.nansum(lev_pool>2)/np.isfinite(lev_pool).sum():.4f} "
      f"lev_median_invested={np.nanmedian(lev_pool):.4f} lev_max={np.nanmax(lev_pool):.4f}")
# zero-exposure days: return dropped to 0 by construction
mz=comb_expo_med==0
print(f"ZERO_EXPO days={int(mz.sum())} synth_ret_nonzero_days={int((sr_med[mz]!=0).sum())} "
      f"synth_ret_sum_dropped={sr_med[mz].sum():.4f} synth_ret_mean={sr_med[mz].mean() if mz.any() else float('nan'):.5f} "
      f"synth_ret_min={sr_med[mz].min() if mz.any() else float('nan'):.4f} synth_ret_max={sr_med[mz].max() if mz.any() else float('nan'):.4f}")
# lag1 leverage (prior-day exposure) summary
expo_lag=np.hstack([[0.0],comb_expo_med[:-1]])
lev_lag=np.where(expo_lag>0,1.0/np.where(expo_lag>0,expo_lag,1.0),np.nan)
print(f"LEV_LAG1 zero_days={int((expo_lag==0).sum())} lev_median={np.nanmedian(lev_lag):.4f} "
      f"gt2_days={int(np.nansum(lev_lag>2))} lev_max={np.nanmax(lev_lag):.4f}")
# normalized daily-return extremes (median series, same-day)
for thr in (-0.05,-0.10):
    print(f"NORM_RET_LE{thr} days={int((nr_med<=thr).sum())}")
print(f"NORM_RET_GE0.10 days={int((nr_med>=0.10).sum())} norm_ret_min={nr_med.min():.4f}@{win_days[int(np.argmin(nr_med))]} "
      f"norm_ret_max={nr_med.max():.4f}@{win_days[int(np.argmax(nr_med))]} any_le_minus1={bool((nr_med<=-1).any())}")
# per-seed normalized return floor (curve validity)
for nm,curves3 in (("NORM_SAMEDAY",norm_same),("NORM_LAG1",norm_lag)):
    ext3=np.concatenate([np.ones((30,1,3)),curves3],axis=1)
    dr3=ext3[:,1:,:]/ext3[:,:-1,:]-1
    print(f"SEEDRET {nm} cost05 daily_ret_min_over_seeds={dr3[:,:,1].min():.4f} any_le_minus1={bool((dr3[:,:,1]<=-1).any())} "
          f"fin_min={curves3[:,-1,1].min():.4f} fin_max={curves3[:,-1,1].max():.4f}")
# yearly leverage
for y in (2024,2025,2026):
    m=years==y; mm=m&inv
    print(f"LEV_YEAR {y} days={int(m.sum())} expo_mean={comb_expo_med[m].mean():.4f} zero_share={(comb_expo_med[m]==0).mean():.4f} "
          f"lev_median_invested={np.nanmedian(lev[m]):.4f} gt2_days={int((mm&(lev>2)).sum())} gt2_share={float((mm&(lev>2)).sum()/m.sum()):.4f}")
# cost-drag amplification: log-final spread across cost columns
def log_spread(res):
    f={c:res[str(c)]["fin_med"] for c in COSTS}
    return (np.log(f[0.0025])-np.log(f[0.005]), np.log(f[0.0025])-np.log(f[0.01]))
orig_ls=log_spread(synth["rebal"]); same_ls=log_spread(res_same); lag_ls=log_spread(res_lag)
print(f"COST_DRAG log_fin_spread orig_025vs05={orig_ls[0]:.4f} orig_025vs10={orig_ls[1]:.4f} "
      f"norm_same_025vs05={same_ls[0]:.4f} norm_same_025vs10={same_ls[1]:.4f} "
      f"amplification_same_05={same_ls[0]/orig_ls[0]:.3f}x amplification_same_10={same_ls[1]/orig_ls[1]:.3f}x "
      f"norm_lag_025vs05={lag_ls[0]:.4f} norm_lag_025vs10={lag_ls[1]:.4f} "
      f"amplification_lag_05={lag_ls[0]/orig_ls[0]:.3f}x amplification_lag_10={lag_ls[1]/orig_ls[1]:.3f}x")
# 0.5% comparison block
def cmp_line(name,res):
    r=res["0.005"]; w=r["weekly"]["all"]
    print(f"COMPARE05 {name} fin_med={r['fin_med']} p10={r['p10']} p90={r['p90']} mdd_seedmed={r['mdd_seedmed']} "
          f"weekly_t={w['t']} weeks={w['weeks']} mean_excess={w['mean_excess']} seg24_25={r['seg_2024_2025']} seg26={r['seg_2026']} yr={r['year']}")
cmp_line("NORM_SAMEDAY",res_same); cmp_line("NORM_LAG1",res_lag)
cmp_line("ORIG_SYNTH",synth["rebal"]); cmp_line("COLD",out["cold"]); cmp_line("PANIC",out["panic"])
print(f"COMPARE05 EW fin={ew_fin:.4f} mdd={float((ew_curve/np.maximum.accumulate(ew_curve)-1).min()):.4f} gross")
print("JSON1563 "+json.dumps({"norm_sameday":res_same,"norm_lag1":res_lag,
  "expo_mean":round(float(comb_expo_med.mean()),4),"zero_days":int(mz.sum()),
  "lev_gt2_days":int(m2.sum()),"lev_median_invested":round(float(np.nanmedian(lev)),4),
  "cost_amplification_same_10":round(float(same_ls[1]/orig_ls[1]),3)},ensure_ascii=False))
