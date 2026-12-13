#!/usr/bin/env python3
"""HELPER_TODO 1548: signal decay, cumulative excess T+1..T+10.

Cold candidates: exact 1534/1542 base_mask (signal day T, 4928 stock-days
expected in signal window index 60..724). For horizon h=1..10:
  cum_excess(stock,T,h) = [P[T+h]/P[T]-1] - [EWlvl[T+h]/EWlvl[T]-1]
where P = cumprod(1+Rc) (bad |R|>25% zeroed, 1542 caliber), EW = main-board
equal-weight daily mret (1542 caliber, gross). This T-close curve is
DIAGNOSTIC for h>=1: executable entry is T+1 close, so the executable
segment is T+1 close -> T+h close (h>=2; at h=1 executable return = 0 by
construction, not yet bought). Executable curve also printed.
Stats clustered by signal day: first average across candidates within each
signal day, then mean/median/t over signal days (t = mean/(sd/sqrt(n_days))).
Split by signal year. No future re-filtering (no lookahead/survivorship);
horizon truncated at panel end, n printed per h. Suspended days: Cf flat.
W4 (1542 caliber, optional same method): filtered signals only (137 exp.),
T = limit-up day; diagnostic from T close, executable from T+1 open
(open/prevclose in [0.96,0.97]) to T+h close; EW benchmark over same span
(for executable: EW T close->T+h close, overnight gap mismatch labelled).
Cost check: cold 8-slot portfolio rerun (1542 run_cold verbatim logic,
30 seeds) terminal at 0.25/0.5/1% roundtrip, hold-10; plus per-signal
h=10 net = gross cum excess - cost (diagnostic & executable).
No new parameters; trials=0 new. Base rules from prior ~15000 sets.
Panel deviations as 1542: 2023-12-12 start, 3282 syms with rows (universe
3446 incl delisted, no deletion by current name), nhist>=60 + turn20 obs>=15
(listing>=120 unverifiable), isST missing 2026-12-09..11 -> ineligible,
unadjusted prices, amount = close*volume proxy.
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
LU = valid & (R >= 0.095)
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
    P_ = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P_[t,idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma
H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)

S, E = 61, T-1
# signal window exactly as 1542 funnel: base_mask[S-1:E-1] -> T in [60,724]
sig_days = list(range(S-1, E-1))
cand = {t: np.where(base_mask[t])[0] for t in sig_days}
n_cand = sum(len(v) for v in cand.values())
print(f"FUNNEL elig/day median={np.median(elig[S-1:E].sum(1)):.0f} "
      f"cand_stockdays={n_cand} cand/day median={np.median([len(cand[t]) for t in sig_days]):.0f} "
      f"zero_days={sum(1 for t in sig_days if len(cand[t])==0)}/{len(sig_days)} "
      f"signal_window {days[sig_days[0]]}..{days[sig_days[-1]]} gate_open_entry={int(above[S:E].sum())}/{E-S}")
for y in (2024,2025,2026):
    tt=[t for t in sig_days if int(days[t][:4])==y]
    print(f"FUNNEL cold signal year={y} days={len(tt)} stockdays={sum(len(cand[t]) for t in tt)} "
          f"range {days[tt[0]]}..{days[tt[-1]]}")

def cluster_stats(day_vals):
    """day_vals: list of arrays (per-stock values) per signal day."""
    dm = np.array([np.mean(v) for v in day_vals if len(v)])
    n_stock = int(sum(len(v) for v in day_vals)); n_day = len(dm)
    if n_day == 0: return dict(n_stock=0,n_day=0,mean=None,median=None,t=None,stock_mean=None,stock_median=None,pos_day=None)
    sd = dm.std(ddof=1) if n_day>1 else 0.0
    t = float(dm.mean()/(sd/np.sqrt(n_day))) if sd>0 else None
    allv = np.concatenate([v for v in day_vals if len(v)])
    return dict(n_stock=n_stock, n_day=int(n_day),
                mean=round(float(dm.mean()),5), median=round(float(np.median(dm)),5),
                t=round(t,3) if t is not None else None,
                stock_mean=round(float(allv.mean()),5),
                stock_median=round(float(np.median(allv)),5),
                pos_day=round(float((dm>0).mean()),4))

def decay(events, label):
    """events: dict T -> list of (stock_idx, entry_price_or_None).
    Diagnostic base = P[T] (T close); executable base = entry_price if given
    else P[T+1] (T+1 close). EW diag base lvl[T]; EW exec base lvl[T+1]
    (cold) -- for W4 entry is T+1 open, EW exec base lvl[T] labelled."""
    out = {}
    for mode in ("diag_Tclose","exec"):
        out[mode] = {}
        for h in range(1,11):
            for ylab, ysel in [("all",None),(2024,2024),(2025,2025),(2026,2026)]:
                day_vals=[]
                for t, lst in events.items():
                    if ysel is not None and int(days[t][:4])!=ysel: continue
                    if t+h > E: continue
                    vals=[]
                    for i, epx in lst:
                        if mode=="diag_Tclose":
                            sr = P[t+h,i]/P[t,i]-1; er = lvl[t+h]/lvl[t]-1
                        else:
                            if epx is None:  # cold: buy T+1 close
                                if h==1: continue
                                sr = P[t+h,i]/P[t+1,i]-1; er = lvl[t+h]/lvl[t+1]-1
                            else:            # W4: buy T+1 open, price in Cf units
                                sr = Cf[t+h,i]/epx-1; er = lvl[t+h]/lvl[t]-1
                        vals.append(sr-er)
                    if vals: day_vals.append(np.array(vals))
                st = cluster_stats(day_vals)
                out[mode][f"h{h}_{ylab}"] = st
                print(f"DECAY {label} {mode} h={h} year={ylab} n_stock={st['n_stock']} n_day={st['n_day']} "
                      f"mean={st['mean']} median_day={st['median']} t_cluster={st['t']} "
                      f"stock_mean={st['stock_mean']} stock_median={st['stock_median']} pos_day={st['pos_day']}")
    # marginal (incremental day h) excess, diagnostic, all years
    marg={}
    prev=0.0
    for h in range(1,11):
        cur=out["diag_Tclose"][f"h{h}_all"]["mean"]
        marg[h]=round(cur-prev,5); prev=cur
        print(f"MARGINAL {label} diag h={h} incr_mean_excess={marg[h]} cum_mean={cur}")
    out["marginal_diag_all"]=marg
    return out

cold_events = {t:[(int(i),None) for i in cand[t]] for t in sig_days if len(cand[t])}
cold_decay = decay(cold_events, "COLD")

# ---- W4 filtered signals (1542 caliber) ----
w4_events={}; n_pre=0
for en in range(max(S,2),E):
    cnd=np.where(LU[en-1]&~LU[en-2]&main&valid[en-1]&(ISST[en-1]==0)
                 &(Cf[en-1]>=3)&np.isfinite(rp60[en-1])&(rp60[en-1]<=0.5))[0]
    n_pre+=len(cnd); lst=[]
    for i in cnd:
        if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
        op=O[en,i]/Cf[en-1,i]
        if 0.96<=op<=0.97: lst.append((int(i),float(O[en,i])))
    if lst: w4_events[en-1]=lst   # T = limit-up day, entry T+1 open
print(f"FUNNEL w4 pre_open_candidates={n_pre} signals={sum(len(v) for v in w4_events.values())} "
      f"signal_days={len(w4_events)}")
for y in (2024,2025,2026):
    tt=[t for t in w4_events if int(days[t][:4])==y]
    print(f"FUNNEL w4 signal year={y} days={len(tt)} signals={sum(len(w4_events[t]) for t in tt)}")
w4_decay = decay(w4_events, "W4")

# ---- cost check: per-signal h=10 net + cold portfolio terminal (1542) ----
COSTS=np.array([0.0025,0.005,0.01])
for label, dec in (("COLD",cold_decay),("W4",w4_decay)):
    for mode in ("diag_Tclose","exec"):
        g=dec[mode]["h10_all"]["mean"]
        print(f"COSTCHECK {label} {mode} h10 gross_mean_excess={g} "
              f"net@0.25%={round(g-0.0025,5)} net@0.5%={round(g-0.005,5)} net@1%={round(g-0.01,5)} "
              f"(mean minus roundtrip cost, approx)")

def run_cold(nsim=30):
    cands=[None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx=np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(COSTS); curves=np.zeros((nsim,E-S+1,nc)); ntr=np.zeros(nsim)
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
        ntr[k]=ntl
    return curves,ntr

curves,ntr=run_cold()
ew_fin=float(lvl[E]/lvl[S-1]); ew_curve=lvl[S:E+1]/lvl[S-1]
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={float((ew_curve/np.maximum.accumulate(ew_curve)-1).min()):.4f} "
      f"window {days[S]}..{days[E]} gross")
port={}
for ci,c in enumerate(COSTS):
    fin=curves[:,-1,ci]
    mdds=[(curves[k,:,ci]/np.maximum.accumulate(curves[k,:,ci])-1).min() for k in range(30)]
    def ratio(d0,d1):
        i1=max(i for i,d in enumerate(days) if d<=d1)-S
        base=np.ones(30) if d0 is None else curves[:,max(i for i,d in enumerate(days) if d<=d0)-S,ci]
        return round(float(np.median(curves[:,i1,ci]/base)),4)
    port[str(c)]=dict(fin_med=round(float(np.median(fin)),4),
        p10=round(float(np.percentile(fin,10)),4),p90=round(float(np.percentile(fin,90)),4),
        mdd_seedmed=round(float(np.median(mdds)),4),
        seg_2024_2025=ratio(None,"2025-12-31"),seg_2026=ratio("2025-12-31",days[E]),
        year={"2024_partial":ratio(None,"2024-12-31"),"2025":ratio("2024-12-31","2025-12-31"),
              "2026":ratio("2025-12-31",days[E])})
    print(f"PORTFOLIO cold hold10 cost={c}: fin_med={port[str(c)]['fin_med']} p10={port[str(c)]['p10']} "
          f"p90={port[str(c)]['p90']} mdd={port[str(c)]['mdd_seedmed']} "
          f"seg24-25={port[str(c)]['seg_2024_2025']} seg26={port[str(c)]['seg_2026']} yr={port[str(c)]['year']}")
print(f"PORTFOLIO trades median={float(np.median(ntr)):.0f} min={int(ntr.min())} max={int(ntr.max())} seeds=30")
print("VALIDATION target 1534/1542 fin_med 0.25%=2.4993 0.5%=2.2559 1%=1.8370 ew_fin=1.2354")
print("JSON "+json.dumps({"cold_decay":cold_decay,"w4_decay":w4_decay,"portfolio":port,
                          "ew_fin":round(ew_fin,4)},ensure_ascii=False))
print("TRIALS new_params=0; horizons 1..10 pre-specified, no scan; base rules from prior ~15000 sets, bias not removed")
