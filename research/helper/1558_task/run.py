#!/usr/bin/env python3
"""HELPER_TODO 1558: exposure/drawdown decomposition of 1553 two-line synthesis.
Engine verbatim 1553 plus exposure tracking (0.5% cost): invested weight =
held slot market value / leg equity at day close (after that day exits/entries);
slot occupancy and empty-day shares per year; MDD peak-trough leg contribution
(0.5*leg daily return summed, median curves). No new params, trials=0.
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
    expo=np.zeros((nsim,E-S+1)); slots=np.zeros((nsim,E-S+1))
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
            inv=sum(cap[j,1]*(P[t,hold[j]]/P[ent[j],hold[j]]) for j in range(8) if hold[j]>=0)
            expo[k,t-S]=inv/eq[1] if eq[1]>0 else 0.0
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
    expo=np.zeros(E-S+1); slots=np.zeros(E-S+1)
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
        inv=sum(cap[j,1]*(Cf[t,hold[j]]/Cf[ent[j],hold[j]]) for j in range(3) if hold[j]>=0)
        expo[t-S]=inv/eq[1] if eq[1]>0 else 0.0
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
for mode in ("rebal","norebal"):
    sc=synth_curves(mode)
    synth[mode]=leg_summary("SYNTH2_"+mode.upper(),sc,cold_ntr+panic_ntr[0])
    for ci,c in enumerate(COSTS):
        med=np.median(sc[:,:,ci],axis=0)
        ext=np.hstack([[1.0],med]); dr=ext[1:]/ext[:-1]-1
        wk=pd.Series(med,index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
        print(f"SYNTH2_{mode.upper()} cost={c} median_curve_fin={med[-1]:.4f} "
              f"daily_vol={dr.std(ddof=1):.5f} weekly_vol={wk.pct_change().dropna().std(ddof=1):.5f} "
              f"mdd_median_curve={float((med/np.maximum.accumulate(med)-1).min()):.4f}")
corrs={str(c):corr_block(ci) for ci,c in enumerate(COSTS)}
turn=rebal_turnover(); print(f"REBAL_TURNOVER median_curves_0.5pct {turn} "
      f"implied_drag_if_0.5pct_per_oneway={turn['cum_oneway']*0.005:.4f} (estimate, not charged)")
out={"ew_fin":round(ew_fin,4),
     "cold":leg_summary("COLD",cold_curves,cold_ntr),
     "panic":leg_summary("PANIC",panic_curves,panic_ntr),
     "synth_rebal":synth["rebal"],"synth_norebal":synth["norebal"],
     "correlations":corrs,"rebal_turnover":turn}
chk=out["cold"]["0.005"]["weekly"]["all"]
print(f"VALIDATION cold_05 weekly t={chk['t']} weeks={chk['weeks']} mean_excess={chk['mean_excess']} "
      f"(1534/1542 target t=1.916 weeks=142 mean_excess=0.00434)")
print("JSON "+json.dumps(out,ensure_ascii=False))
print("TRIALS new_params=0; equal weights fixed 1/2 cold+panic no W4 (no weight search), 2 rebal modes x 3 costs, "
      "cold-seed 30 + deterministic panic; base rules from prior ~15000 sets selection, bias not removed; "
      "rebalancing friction beyond leg costs not charged")


# ---- 1558 exposure / drawdown decomposition (0.5% cost) ----
print("=== 1558 EXPOSURE (invested weight at close, 0.5% cost) ===")
win_days=days[S:E+1]; years=np.array([int(d[:4]) for d in win_days])
cold_expo_med=np.median(cold_expo,axis=0); cold_slots_med=np.median(cold_slots,axis=0)
comb_expo=0.5*cold_expo_med+0.5*panic_expo
def expo_block(label,mask):
    # seed-wise yearly stats then median across seeds
    ce=np.median(cold_expo[:,mask].mean(1)); ce10=np.percentile(cold_expo[:,mask].mean(1),10); ce90=np.percentile(cold_expo[:,mask].mean(1),90)
    cempty=np.median((cold_slots[:,mask]==0).mean(1)); cslots=np.median(cold_slots[:,mask].mean(1))
    cfull=np.median((cold_slots[:,mask]==8).mean(1))
    both_empty=np.median(((cold_slots[:,mask]==0)&(panic_slots[mask]==0)).mean(1))
    both_act=np.median(((cold_slots[:,mask]>0)&(panic_slots[mask]>0)).mean(1))
    one_empty=1-both_empty-both_act
    print(f"EXPO {label} days={int(mask.sum())} cold_mean={ce:.4f} cold_seed_p10={ce10:.4f} p90={ce90:.4f} "
          f"cold_empty={cempty:.4f} cold_slots_mean={cslots:.2f}/8 cold_full8={cfull:.4f} "
          f"panic_mean={panic_expo[mask].mean():.4f} panic_empty={(panic_slots[mask]==0).mean():.4f} "
          f"panic_slots_mean={panic_slots[mask].mean():.2f}/3 panic_full3={(panic_slots[mask]==3).mean():.4f} "
          f"comb_mean={comb_expo[mask].mean():.4f} comb_median={np.median(comb_expo[mask]):.4f} "
          f"both_empty={both_empty:.4f} one_empty={one_empty:.4f} both_active={both_act:.4f}")
    return dict(days=int(mask.sum()),cold_mean=round(float(ce),4),cold_empty=round(float(cempty),4),
      panic_mean=round(float(panic_expo[mask].mean()),4),panic_empty=round(float((panic_slots[mask]==0).mean()),4),
      comb_mean=round(float(comb_expo[mask].mean()),4),both_empty=round(float(both_empty),4),
      one_empty=round(float(one_empty),4),both_active=round(float(both_act),4))
expo_res={"all":expo_block("ALL",np.ones(len(win_days),bool))}
for y in (2024,2025,2026): expo_res[str(y)]=expo_block(str(y),years==y)
# exposure quartiles overall
for nm,arr in (("cold_med",cold_expo_med),("panic",panic_expo),("comb",comb_expo)):
    print(f"EXPO_DIST {nm} mean={arr.mean():.4f} median={np.median(arr):.4f} p10={np.percentile(arr,10):.4f} p90={np.percentile(arr,90):.4f} zero_share={(arr==0).mean():.4f}")

print("=== 1558 DRAWDOWN DECOMPOSITION (median curves, 0.5%) ===")
sc_rebal=synth_curves("rebal"); synth_med=np.median(sc_rebal[:,:,1],axis=0)
cold_med_curve=cold_med["0.005"]; pan_med_curve=pan_curve["0.005"]
def leg_rets(curve):
    ext=np.hstack([[1.0],curve]); return ext[1:]/ext[:-1]-1
cr,pr,sr=leg_rets(cold_med_curve),leg_rets(pan_med_curve),leg_rets(synth_med)
def dd_episode(curve,label,mask=None):
    idx=np.where(mask)[0] if mask is not None else np.arange(len(curve))
    sub=curve[idx]; runmax=np.maximum.accumulate(sub); dd=sub/runmax-1
    ti=int(np.argmin(dd)); peak_val=runmax[ti]
    pi=int(np.where(sub[:ti+1]==peak_val)[0][-1])
    gi,gj=idx[pi],idx[ti]  # global indices in win_days
    # daily returns strictly after peak day up to trough day: ret index = day index (ret[0] is first day vs 1.0)
    seg=slice(gi+1,gj+1)
    contrib_cold=0.5*cr[seg].sum(); contrib_panic=0.5*pr[seg].sum()
    leg_cold=cold_med_curve[gj]/cold_med_curve[gi]-1; leg_panic=pan_med_curve[gj]/pan_med_curve[gi]-1
    print(f"DD {label} peak={win_days[gi]} trough={win_days[gj]} trading_days={gj-gi} dd={dd[ti]:.4f} "
          f"synth_ret_peak_trough={synth_med[gj]/synth_med[gi]-1:.4f} "
          f"contrib_cold_arith={contrib_cold:.4f} contrib_panic_arith={contrib_panic:.4f} "
          f"leg_cold_ret={leg_cold:.4f} leg_panic_ret={leg_panic:.4f} "
          f"expo_cold_mean_in_dd={cold_expo_med[gi+1:gj+1].mean() if gj>gi else 0:.4f} "
          f"expo_panic_mean_in_dd={panic_expo[gi+1:gj+1].mean() if gj>gi else 0:.4f} "
          f"expo_comb_mean_in_dd={comb_expo[gi+1:gj+1].mean() if gj>gi else 0:.4f}")
    return dict(peak=win_days[gi],trough=win_days[gj],dd=round(float(dd[ti]),4),
      contrib_cold=round(float(contrib_cold),4),contrib_panic=round(float(contrib_panic),4),
      leg_cold=round(float(leg_cold),4),leg_panic=round(float(leg_panic),4))
dd_res={"synth_mdd":dd_episode(synth_med,"SYNTH_REBAL_MDD"),
        "cold_mdd":dd_episode(cold_med_curve,"COLD_MDD"),
        "panic_mdd":dd_episode(pan_med_curve,"PANIC_MDD")}
for y in (2024,2025,2026):
    dd_res[f"synth_{y}"]=dd_episode(synth_med,f"SYNTH_{y}_within_year",years==y)
# recovery after synth MDD trough
gi=win_days.index(dd_res["synth_mdd"]["peak"]); gj=win_days.index(dd_res["synth_mdd"]["trough"])
peak_val=synth_med[gi]; rec=[win_days[i] for i in range(gj,len(win_days)) if synth_med[i]>=peak_val]
print(f"DD_RECOVERY synth_mdd peak_val={peak_val:.4f} trough_val={synth_med[gj]:.4f} recovered={rec[0] if rec else 'not_by_end'} end_val={synth_med[-1]:.4f}")
# top-5 synth drawdown episodes (non-overlapping greedy by trough)
def top_episodes(curve,k=5):
    runmax=np.maximum.accumulate(curve); dd=curve/runmax-1; used=np.zeros(len(curve),bool); eps=[]
    order=np.argsort(dd)
    for ti in order:
        if used[ti] or dd[ti]>-0.03: continue
        pi=int(np.where(curve[:ti+1]==runmax[ti])[0][-1])
        if used[pi:ti+1].any(): continue
        eps.append((pi,int(ti),float(dd[ti]))); used[pi:ti+1]=True
        if len(eps)>=k: break
    return sorted(eps,key=lambda x:x[2])
for pi,ti,dv in top_episodes(synth_med):
    seg=slice(pi+1,ti+1)
    print(f"DD_EPISODE peak={win_days[pi]} trough={win_days[ti]} days={ti-pi} dd={dv:.4f} "
          f"contrib_cold={0.5*cr[seg].sum():.4f} contrib_panic={0.5*pr[seg].sum():.4f} "
          f"expo_comb_mean={comb_expo[pi+1:ti+1].mean():.4f}")
print("JSON1558 "+json.dumps({"exposure":expo_res,"drawdown":dd_res},ensure_ascii=False))
