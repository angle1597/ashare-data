#!/usr/bin/env python3
"""87 unified linear score: 6 near-pass sleeves, rolling-estimated weights.
Sleeves (post-hoc selection, stated): 62cold D+gate lag1, W4, 41draft20,
42unlock dingzeng>=5% off+1 hold20, 16holders H20, 12panic-cold B hold10.
Excluded as non-independent/falsified: 55 score, 56/19 mine-filter, 57 combo
itself, 44/74 cold-pool priority variants (overlap 62/16). Engines identical
to 57 (cold slot, baskets) + 56 ev42 + 16 trades + 12 events (exit-step).
Primary estimator pre-stated in tail; sensitivity estimators counted as trials.
"""
#!/usr/bin/env python3
import json, os, csv, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = pd.DataFrame(Hf).rolling(60).max().values
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
ddays = days[s:e+1]; ND = e-s+1
print(f"WINDOW87 {days[s]}..{days[e]} {ND} days cand_cold_cells={int(mask[s:e+1].sum())}")

COSTS = (0.0025, 0.005, 0.01); NSEED = 30
# ---------- cold slot engine (identical to 62-deep/56, curve kept) ----------
def cold_run(costs=COSTS, nsim=NSEED):
    K, Hd, lag = 8, 10, 1; cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = np.zeros((nsim, ND, nc)); ntr = np.zeros(nsim)
    active = np.zeros((nsim, ND))
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((ND, nc)); tl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs)); tl += 1; hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + P[t, hold[j]]/P[ent[j], hold[j]]-1)
            eq[t-s] = v.sum(0); active[k, t-s] = sum(h >= 0 for h in hold)
        curves[k] = eq; ntr[k] = tl
    return curves, ntr, active

# ---------- baskets (41/W4): selection identical to 56 basket_runs ----------
didx = {x: i for i, x in enumerate(days)}; cidx = {x[-6:]: i for i, x in enumerate(syms)}
def basket_select(cands, seed, choice=False):
    """cands list of dicts en,ex,ret,f,i. Returns taken list (56 rng order)."""
    by_day = {}
    for c in cands: by_day.setdefault(c["en"], []).append(c)
    rng = np.random.default_rng(seed); free = -1; taken = []
    for en in sorted(by_day):
        if en <= free: continue
        lst = by_day[en]
        c = lst[int(rng.choice(len(lst))) if choice else rng.integers(len(lst))]
        taken.append(c); free = c["ex"]
    return taken
def basket_terminal(cands, cost, choice=False):
    caps, dds, tks = [], [], []
    for sd in range(NSEED):
        cap, eq = 1.0, [1.0]; taken = basket_select(cands, sd, choice)
        for c in taken:
            cap *= (1 + c["f"]*(c["ret"]-cost)); eq.append(cap)
        eq = np.array(eq); caps.append(cap)
        dds.append(float((eq/np.maximum.accumulate(eq)-1).min())); tks.append(len(taken))
    return np.array(caps), np.array(dds), np.array(tks)
def basket_curves(cands, choice=False):
    curves = np.ones((NSEED, ND, len(COSTS))); active = np.zeros((NSEED, ND))
    open_end = np.zeros(NSEED)
    for sd in range(NSEED):
        taken = basket_select(cands, sd, choice)
        cap = np.ones(len(COSTS)); cur = None
        ti = 0
        for t in range(s, e+1):
            while ti < len(taken) and taken[ti]["en"] <= t and cur is None:
                cur = taken[ti]; ti += 1
            if cur is not None and t >= cur["en"]:
                active[sd, t-s] = 1
                if t >= cur["ex"]:
                    cap = cap*(1 + cur["f"]*(cur["ret"]-np.array(COSTS)))
                    curves[sd, t-s] = cap; cur = None
                else:
                    fac = (1+cur["ret"])*Cf[t, cur["i"]]/Cf[cur["ex"], cur["i"]]
                    curves[sd, t-s] = cap*(1 + cur["f"]*(fac-1))
            else:
                curves[sd, t-s] = cap
        open_end[sd] = 1 if cur is not None else 0
    return curves, active, open_end

ev41 = []
df41 = pd.read_csv(f"{OUT}/events41.csv", dtype={"code": str})
for r in df41.itertuples():
    if not (r.buyable is True or str(r.buyable) == "True") or not np.isfinite(r.ret20): continue
    en = didx[str(r.signal_date)[:10]]; i = cidx[str(r.code).zfill(6)]
    ev41.append(dict(en=en, ex=en+20, ret=float(r.ret20), f=1.0, i=i))
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60, 1e-12)
evw4 = []
for en in range(s, e):
    cand = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & ~ISST[en-1]
                    & (Cf[en-1] >= 3) & np.isfinite(rp60[en-1]) & (rp60[en-1] <= 0.5))[0]
    for i in cand:
        op = O[en, i]/Cf[en-1, i] if np.isfinite(O[en, i]) else np.nan
        if not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
        if x >= T or not np.isfinite(C[x, i]): continue
        p = O[en, i]; sh = int(10000//(p*100))*100; f = sh*p/10000 if sh > 0 else 0.0
        evw4.append(dict(en=en, ex=x, ret=float(C[x, i]/p-1), f=float(f), i=int(i)))
print(f"FUNNEL87 cand41={len(ev41)} candW4={len(evw4)} cand_cold_cells={int(mask[s:e+1].sum())}")


# --- 42 dingzeng unlock>=5% (56口径), 16 holders H20, 12 panic-cold B hold10 ---
ev42=[]
df42=pd.read_csv(f"{OUT}/events42.csv",dtype={"code":str})
df42=df42[(df42.type=="dingzeng")&(df42.total_ratio>=0.05)]
for _,r in df42.iterrows():
    if not np.isfinite(r["off+1_ret"]): continue
    en=didx[str(r["t0_date"])[:10]]+1; i=cidx[str(r["code"]).zfill(6)]
    ev42.append(dict(en=en,ex=en+20,ret=float(r["off+1_ret"]),f=1.0,i=i))
ev16=[]; miss16=0
df16=pd.read_csv(f"{OUT}/events16.csv",dtype={"code":str})
for _,r in df16.iterrows():
    code=str(r["code"]).zfill(6)
    if code not in cidx or str(r["entry_date"])[:10] not in didx or str(r["exit_date"])[:10] not in didx:
        miss16+=1; continue
    ev16.append(dict(en=didx[str(r["entry_date"])[:10]],ex=didx[str(r["exit_date"])[:10]],
                     ret=float(r["ret"]),f=1.0,i=cidx[code]))
print(f"FUNNEL87 cand42={len(ev42)} cand16={len(ev16)} miss16={miss16}")
def panic_curves():
    df=pd.read_csv(f"{OUT}/events12.csv")
    df=df[(df.n>0)&np.isfinite(df.gross)].sort_values("entry")
    taken=[]; free=-1
    for _,r in df.iterrows():
        en=didx[str(r["entry"])[:10]]; ex=didx[str(r["exit"])[:10]]
        if en<=free: continue
        taken.append((en,ex,float(r["gross"]))); free=ex
    curves=np.ones((NSEED,ND,len(COSTS))); active=np.zeros((NSEED,ND))
    cap=np.ones(len(COSTS)); ti=0; cur=None
    for t in range(s,e+1):
        if cur is None and ti<len(taken) and taken[ti][0]<=t: cur=taken[ti]; ti+=1
        if cur is not None:
            active[:,t-s]=1
            if t>=cur[1]:
                cap=cap*(1+cur[2]-np.array(COSTS)); cur=None
        curves[:,t-s,:]=cap
    print(f"FUNNEL87 panic12 taken={len(taken)} cand_nonempty={len(df)} note=exit-step curve, intra MTM未核实")
    return curves,active,len(taken)

cold_curves, cold_ntr, cold_active = cold_run()
w4_curves, w4_active, w4_open = basket_curves(evw4, choice=True)
d41_curves, d41_active, d41_open = basket_curves(ev41, choice=False)
u42_curves, u42_active, u42_open = basket_curves(ev42, choice=False)
h16_curves, h16_active, h16_open = basket_curves(ev16, choice=False)
p12_curves, p12_active, p12_ntr = panic_curves()
SLEEVES = ["62cold", "W4", "41draft20", "42unlock", "16holders", "12panic_cold"]
CUR = {"62cold": cold_curves, "W4": w4_curves, "41draft20": d41_curves,
       "42unlock": u42_curves, "16holders": h16_curves, "12panic_cold": p12_curves}
print(f"FUNNEL87 trades_med cold={int(np.median(cold_ntr))} "
      f"W4={int(np.median(basket_terminal(evw4,0.005,True)[2]))} "
      f"41={int(np.median(basket_terminal(ev41,0.005)[2]))} "
      f"active_share cold={float((cold_active>0).mean()):.4f} W4={float(w4_active.mean()):.4f} "
      f"41={float(d41_active.mean()):.4f} all3_active={float(((cold_active>0)&(w4_active>0)&(d41_active>0)).mean()):.4f} "
      f"open_at_end_med W4={float(np.median(w4_open))} 41={float(np.median(d41_open))} "
      f"42trades_med={int(np.median(basket_terminal(ev42,0.005)[2]))} 16trades_med={int(np.median(basket_terminal(ev16,0.005)[2]))} 12trades={p12_ntr} "
      f"active42={float(u42_active.mean()):.4f} active16={float(h16_active.mean()):.4f} active12={float(p12_active.mean()):.4f}")

# baseline reproduction vs helper-56 RESULT56 base
BASE = {"62cold": dict(med=[3.119,2.535,1.676], p10=2.185, p90=2.947, mdd=-0.216),
        "W4": dict(med=[5.3617,3.7996,1.9034], p10=2.8857, p90=4.7325, mdd=-0.3247),
        "41draft20": dict(med=[5.4286,4.6153,3.3319], p10=1.9965, p90=9.1764, mdd=-0.4251)}
for name in ["62cold","W4","41draft20"]:
    if name == "62cold":
        caps = {c: cold_curves[:, -1, ci] for ci, c in enumerate(COSTS)}
        eq = cold_curves[:, :, 1]; mdd = float(np.median((eq/np.maximum.accumulate(eq,1)-1).min(1)))
    else:
        ev, ch = (evw4, True) if name == "W4" else (ev41, False)
        caps = {c: basket_terminal(ev, c, ch)[0] for c in COSTS}
        mdd = float(np.median(basket_terminal(ev, 0.005, ch)[1]))
    meds = [float(np.median(caps[c])) for c in COSTS]
    p10, p90 = float(np.quantile(caps[0.005],.1)), float(np.quantile(caps[0.005],.9))
    ok = all(abs(meds[i]-BASE[name]["med"][i]) < 0.002 for i in range(3)) and abs(mdd-BASE[name]["mdd"]) < 0.002
    print(f"BASELINE87 {name} med={ [round(x,4) for x in meds] } p10={p10:.4f} p90={p90:.4f} "
          f"mdd_exit_or_mtm={mdd:.4f} target_med={BASE[name]['med']} match={ok}")
    assert ok, name

# sleeve daily returns seed,day,cost,sleeve
SR = np.zeros((NSEED, ND, len(COSTS), len(SLEEVES)))
for j, name in enumerate(SLEEVES):
    cv = CUR[name]; prev = np.concatenate([np.ones((NSEED,1,len(COSTS))), cv[:, :-1]], axis=1)
    SR[:, :, :, j] = cv/prev-1
bench_r = mret[s:e+1].copy(); bench_r[0] = mret[s]  # bench curve from day s return
bench_curve = np.cumprod(1+bench_r)
print(f"BENCH87 mainboard_ew_gross fin={bench_curve[-1]:.4f} "
      f"mdd={float((bench_curve/np.maximum.accumulate(bench_curve)-1).min()):.4f} "
      f"note=56口径cumprod(mret[s+1:e+1])=1.346,此处含首日")

# ---------- unified linear score: sleeve weights, rolling estimation ----------
# Primary (pre-stated): shrunk tangency on prior-3y daily sleeve returns (0.5% cost),
# Sigma_shrunk=0.5*Sigma+0.5*diag(Sigma), w ~ Sigma^-1 mu, clip [0,0.50], renormalise.
# Sensitivity (not selection): invvol, mean_over_sd. Burn-in 2021-23 equal6.
# Monthly rebalance to target; rebal cost not charged (turnover printed, as 57).
NS=len(SLEEVES)
def capw(w,lo=0.0,hi=0.50):
    w=np.array(w,float)
    if not np.isfinite(w).all() or w.sum()<=0: return np.full(NS,1/NS)
    w=np.clip(w,lo,None); 
    if w.sum()<=0: return np.full(NS,1/NS)
    w=w/w.sum()
    for _ in range(100):
        w2=np.clip(w,lo,hi)
        if w2.sum()<=0: return np.full(NS,1/NS)
        w2=w2/w2.sum()
        if np.max(np.abs(w2-w))<1e-12: w=w2; break
        w=w2
    return w
def est_weights(X,mode):
    mu=X.mean(0); sd=X.std(0,ddof=1)
    if mode=="invvol": return capw(1/np.maximum(sd,1e-9))
    if mode=="mean_over_sd": return capw(np.maximum(mu,0)/np.maximum(sd,1e-9))
    if mode=="tangency":
        Sig=np.cov(X,rowvar=False); Ss=0.5*Sig+0.5*np.diag(np.diag(Sig))+np.eye(NS)*1e-10
        try: w=np.linalg.solve(Ss,mu)
        except np.linalg.LinAlgError: w=np.maximum(mu,0)/np.maximum(sd,1e-9)**2
        return capw(w)
    raise ValueError(mode)
month_start=[i for i in range(ND) if i==0 or ddays[i][:7]!=ddays[i-1][:7]]
def combo_curves(w_by_year_seed,ci):
    curves=np.zeros((NSEED,ND)); turns=[]
    for sd_ in range(NSEED):
        cap=np.full(NS,1/NS); 
        for i in range(ND):
            if i in month_start:
                w=w_by_year_seed[sd_][int(ddays[i][:4])]
                if i>0: turns.append(float(np.abs(w-cap/cap.sum()).sum()/2))
                cap=cap.sum()*w
            cap=cap*(1+SR[sd_,i,ci,:]); curves[sd_,i]=cap.sum()
    return curves,(float(np.mean(turns)) if turns else 0.0)
def fixed_weights(w):
    return [{y:np.array(w,float) for y in range(2021,2027)} for _ in range(NSEED)]
def rolling_weights(mode):
    out=[]
    for sd_ in range(NSEED):
        d={}
        for Y in range(2021,2027):
            if Y<=2023: d[Y]=np.full(NS,1/NS)
            else:
                idx=[i for i,x in enumerate(ddays) if Y-3<=int(x[:4])<=Y-1]
                d[Y]=est_weights(SR[sd_,idx,1,:],mode)
        out.append(d)
    return out
def insample_weights(mode="tangency"):
    return [{y:est_weights(SR[sd_,:,1,:],mode) for y in range(2021,2027)} for sd_ in range(NSEED)]

def wk_returns(curve1d):
    lr=np.diff(np.log(np.concatenate([[1.0],curve1d]))); wk={}
    for i,ds in enumerate(ddays):
        k=dt.date.fromisoformat(ds).isocalendar()[:2]; wk[k]=wk.get(k,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
_,bench_wk=wk_returns(bench_curve)
# week year label for OOS weekly t (first date in week)
wk_year={}
for ds in ddays:
    k=dt.date.fromisoformat(ds).isocalendar()[:2]
    if k not in wk_year: wk_year[k]=int(ds[:4])
wk_years=np.array([wk_year[k] for k in sorted(wk_year)])
def tstat(d):
    d=np.asarray(d,float); return float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))) if len(d)>2 and d.std(ddof=1)>0 else float("nan")
def curve_stats(curves_by_cost):
    meds=[float(np.median(c[:,-1])) for c in curves_by_cost]; c=curves_by_cost[1]
    mdd=float(np.median((c/np.maximum.accumulate(c,1)-1).min(1)))
    def seg_ratio(lo,hi):
        idx=[i for i,x in enumerate(ddays) if lo<=x<=hi]; i0=idx[0]-1
        base=c[:,i0] if i0>=0 else np.ones(NSEED)
        return float(np.median(c[:,idx[-1]]/base))
    yr={y:seg_ratio(f"{y}-01-01",f"{y}-12-31") for y in range(2021,2027)}
    oos_yr={y:yr[y] for y in (2024,2025,2026)}
    ts=[]; tas=[]; ts_oos=[]
    for sd_ in range(NSEED):
        _,wk=wk_returns(c[sd_]); d_=wk-bench_wk
        ts.append(tstat(d_)); tas.append(tstat(wk)); ts_oos.append(tstat(d_[wk_years>=2024]))
    months=sorted(set(x[:7] for x in ddays)); top3=[]; worst=[]; longdd=[]
    for sd_ in range(NSEED):
        ml=[]
        for mo in months:
            idx=[i for i,x in enumerate(ddays) if x[:7]==mo]
            base=c[sd_,idx[0]-1] if idx[0]>0 else 1.0
            ml.append(np.log(c[sd_,idx[-1]]/base))
        ml=np.array(ml); tot=ml.sum()
        top3.append(float(np.sort(ml)[-3:].sum()/tot) if tot>0 else np.nan)
        worst.append(float(np.exp(ml.min())-1))
        pk=np.maximum.accumulate(c[sd_]); run=mx=0
        for u in (c[sd_]<pk):
            run=run+1 if u else 0; mx=max(mx,run)
        longdd.append(mx)
    x=np.array(COSTS); y=np.log(meds); slope,intercept=np.polyfit(x,y,1)
    be=float(-intercept/slope) if slope<0 else float("nan")
    return dict(med_cost0025=round(meds[0],4),med_cost005=round(meds[1],4),med_cost01=round(meds[2],4),
        p10_005=round(float(np.quantile(c[:,-1],.1)),4),p90_005=round(float(np.quantile(c[:,-1],.9)),4),
        mdd_mtm_005=round(mdd,4),seg2021_23_curve=round(seg_ratio("2021-01-01","2023-12-31"),4),
        seg2024_26_curve=round(seg_ratio("2024-01-01","2026-12-31"),4),
        yearly_curve={str(k):round(v,4) for k,v in yr.items()},
        oos2024_26_product=round(float(np.prod(list(oos_yr.values()))),4),
        weekly_t_vs_bench_med=round(float(np.median(ts)),3),
        weekly_t_vs_bench_oos2024_26_med=round(float(np.median(ts_oos)),3),
        weekly_t_abs_med=round(float(np.median(tas)),3),n_weeks=len(bench_wk),
        top3_month_share_med=round(float(np.nanmedian(top3)),4),
        worst_month_med=round(float(np.median(worst)),4),
        longest_dd_days_med=int(np.median(longdd)),breakeven_cost_approx=round(be,4))
RES=[]
def emit(name,curves_by_cost,extra=""):
    r=dict(name=name,**curve_stats(curves_by_cost),extra=extra); RES.append(r)
    print("RESULT87 "+json.dumps(r,ensure_ascii=False),flush=True); return r
for name in SLEEVES:
    emit(f"sleeve_{name}",[CUR[name][:,:,ci] for ci in range(3)])
COMBOS={}
def emit_combo(name,wseed,extra=""):
    cs=[]; turns=[]
    for ci in range(3):
        cv,tn=combo_curves(wseed,ci); cs.append(cv); turns.append(tn)
    COMBOS[name]=cs
    return emit(name,cs,extra=f"{extra} monthly_turnover_mean_cost005={turns[1]:.4f} rebal_cost_not_charged")
emit_combo("combo_equal3_57",fixed_weights([1/3,1/3,1/3,0,0,0]),"57replication")
emit_combo("combo_equal6",fixed_weights([1/6]*6))
for mode in ("tangency","invvol","mean_over_sd"):
    wseed=rolling_weights(mode)
    for Y in (2024,2025,2026):
        medw=[round(float(np.median([wseed[sd_][Y][j] for sd_ in range(NSEED)])),4) for j in range(NS)]
        print(f"WEIGHTS87 mode={mode} test_year={Y} median_over_seeds={medw} sleeves={SLEEVES}")
    emit_combo(f"combo_roll_{mode}",wseed,"burnin2021_23_equal6;weights_prior3y_cost005")
w_in=insample_weights("tangency")
print(f"WEIGHTS87 mode=tangency_insample_fullperiod median_over_seeds={[round(float(np.median([w_in[sd_][2024][j] for sd_ in range(NSEED)])),4) for j in range(NS)]}")
emit_combo("combo_insample_tangency",w_in,"事后全样本权重,仅对照过拟合")
# paired weekly t primary vs equal6 / equal3, full and OOS
for ref in ("combo_equal6","combo_equal3_57"):
    for lab,mask in (("full",wk_years>=2021),("oos2024_26",wk_years>=2024)):
        ts=[]
        for sd_ in range(NSEED):
            _,a=wk_returns(COMBOS["combo_roll_tangency"][1][sd_]); _,b=wk_returns(COMBOS[ref][1][sd_])
            ts.append(tstat((a-b)[mask]))
        print(f"PAIRED87 roll_tangency_vs_{ref} {lab} weekly_t_med={float(np.median(ts)):.3f} p10={float(np.quantile(ts,.1)):.3f} p90={float(np.quantile(ts,.9)):.3f} n_weeks={int(mask.sum())}")
# random Dirichlet6 control
rng=np.random.default_rng(12345); rand_caps=[]; rand_oos=[]
for draw in range(30):
    w=rng.dirichlet([1]*6); cv,_=combo_curves(fixed_weights(w),1)
    rand_caps.append(float(np.median(cv[:,-1])))
    prod=1.0
    for Y in (2024,2025,2026):
        idx=[i for i,x in enumerate(ddays) if int(x[:4])==Y]
        prod*=float(np.median(cv[:,idx[-1]]/cv[:,idx[0]-1]))
    rand_oos.append(prod)
print(f"RANDOM87 dirichlet6 med_of_meds={float(np.median(rand_caps)):.4f} p10={float(np.quantile(rand_caps,.1)):.4f} p90={float(np.quantile(rand_caps,.9)):.4f} oos2024_26_med={float(np.median(rand_oos)):.4f} oos_p10={float(np.quantile(rand_oos,.1)):.4f} oos_p90={float(np.quantile(rand_oos,.9)):.4f} n_draws=30")
print(f"BENCH87 fin={bench_curve[-1]:.4f} yearly="+json.dumps({y:round(float(bench_curve[[i for i,x in enumerate(ddays) if int(x[:4])==y][-1]]/(bench_curve[[i for i,x in enumerate(ddays) if int(x[:4])==y][0]-1] if y>2021 else 1.0)),4) for y in range(2021,2027)}))
print("TRIALS87 sleeves=6 inherited params zero search; estimators=3(tangency primary pre-stated,invvol,mean_over_sd sensitivity) x test_years3 weight sets x costs3; comparators equal3/equal6/insample1; random_dirichlet6=30 draws control; sleeve selection itself post-hoc from ~15000 prior param sets (LESSONS), rolling weights do not remove sleeve-selection bias")
with open(f"{OUT}/results.csv","w",newline="") as fh:
    keys=list(RES[0].keys()); w=csv.DictWriter(fh,fieldnames=keys); w.writeheader()
    for r in RES: w.writerow(r)
json.dump(dict(results=RES,sleeves=SLEEVES,bench_fin=float(bench_curve[-1]),
    random_dirichlet6=dict(med=float(np.median(rand_caps)),p10=float(np.quantile(rand_caps,.1)),p90=float(np.quantile(rand_caps,.9)),
                           oos_med=float(np.median(rand_oos)),oos_p10=float(np.quantile(rand_oos,.1)),oos_p90=float(np.quantile(rand_oos,.9)))),
    open(f"{OUT}/results.json","w"),indent=1,ensure_ascii=False)
med_curves=pd.DataFrame({"date":ddays,"bench_ew_gross":bench_curve,
    **{f"sleeve_{n}_med005":np.median(CUR[n][:,:,1],axis=0) for n in SLEEVES},
    **{f"{m}_med005":np.median(COMBOS[m][1],axis=0) for m in COMBOS}})
med_curves.to_csv(f"{OUT}/daily_curves_median.csv",index=False)
print("DONE87")
