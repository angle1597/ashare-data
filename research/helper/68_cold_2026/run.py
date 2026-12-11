#!/usr/bin/env python3
"""68: why did cold-pool strategies lose in 2026? Monthly decomposition vs
small/liquidity, turnover and style proxies.
Reuses exact engine/features of 62-deep (D+gate lag1, 8 slots, hold10,
thresholds 0.4/0.2/0.2, T signal -> T+1 close, gate=main-board EW > MA20).
Baseline must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
Local data has NO index series and NO market-cap: CSI1000/CSI300 = unverified.
Proxies (labelled as such): low-amt20 quintile EW = small/cold-liquidity proxy,
high-amt20 quintile EW = large/liquid proxy, their spread; style quintile
spreads (momentum r20, deep-off60, low-price) formed on t-1 pct, return t,
eligible main-board non-ST universe. Market turnover = sum of AMT_BS over
main-board traded names in panel (not whole-market turnover).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz.
Window 2021-01-04..2026-11-30. No new parameter search in this item.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
print("INDEX/MKTCAP: no CSI1000/CSI300 series and no shares/mktcap in local panel -> unverified, proxies below")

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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig); pricep = pct(Cf, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")

def run(mask_=None, K=8, Hd=10, gate=True, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i,x in enumerate(days) if x <= end)
    okday = above if gate else np.ones(T, bool); cands = [None]*T
    for t in range(s0, e0):
        if not okday[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1,nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e0):
                    r = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), amt_en=float(AMT_BS[ent[j],i])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + P[t,i]/P[ent[j],i]-1)
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq,0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:,ci]; med = np.median(f)
    return dict(med=round(float(med),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), cagr=round(float(med**(1/o["yrs"])-1),3),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),3), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:,:,ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021,2027):
        idx = np.where([x[:4]==str(y) for x in dd])[0]
        if len(idx)==0: continue
        i0 = max(idx[0]-1,0); rr = cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i,x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021,2027):
        idx = np.where([x[:4]==str(y) for x in dd[1:]])[0]
        if len(idx)==0: continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),3); prev = v
    return dict(fin=round(float(lv[-1]),3), mdd=round(float((lv/pk-1).min()),3), by_year=by)
def weekly_log(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(vals)); wk = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    return np.array([wk[k] for k in sorted(wk)])
def weekly_t(o, ci=1, other=None):
    a = weekly_log(np.median(o["curves"][:,:,ci],axis=0), o["s"], o["e"])
    if other is None:  # same bench-weekly convention as 62-deep (simple mret sums)
        dd = np.array(days[o["s"]:o["e"]+1]); wk = {}
        for i, ds in enumerate(dd[1:]):
            key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+mret[o["s"]+1+i]
        b = np.array([wk[k] for k in sorted(wk)])
    else:
        b = weekly_log(np.median(other["curves"][:,:,ci],axis=0), other["s"], other["e"])
    tt = stats.ttest_rel(a,b)
    return dict(n_weeks=len(a), mean_wk_excess=round(float((a-b).mean()),4),
                t=round(float(tt.statistic),2), p=round(float(tt.pvalue),4))

RES = {}
base = run(curve=True, collect=2)
B = dict(cost025=summ(base,0), cost05=summ(base,1), cost10=summ(base,2), yearly05=yearly(base,1),
         weekly_vs_bench=weekly_t(base,1))
for seg, kw in (("2021-23",dict(end="2023-12-29")), ("2024-26",dict(start="2024-01-02"))):
    B[seg] = summ(run(costs=(0.005,), **kw), 0)
print(f"BASE D+gate lag1: {B}", flush=True); RES["base"] = {k:(str(v) if k=='yearly05' else v) for k,v in B.items()}
BENCH = bench_stats(); print(f"BENCH main-board EQW: {BENCH}"); RES["bench"] = BENCH
rand = run(mask_=elig, curve=True)
RND = dict(cost05=summ(rand,1), weekly_strat_vs_rand=weekly_t(base,1,rand))
print(f"RANDOM-CONTROL gated elig lag1: {RND}", flush=True); RES["random"] = RND
nogate = run(gate=False, curve=True)
print(f"NO-GATE full: cost05={summ(nogate,1)} yearly={yearly(nogate,1)}", flush=True)
# empty-start calendar years (fixed params, walk-forward style) + 2026 cost scan
wf = {}
for y in (2024,2025,2026):
    o = run(costs=(0.005,), start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30"); wf[y] = summ(o,0)
    print(f"EMPTY-START {y} gated cost05: {wf[y]}", flush=True)
print(f"EMPTY-START cumulative 2024-26 fixed: {round(float(np.prod([wf[y]['med'] for y in wf])),3)}")
o26 = run(costs=(0.0,0.0025,0.005,0.01,0.015), start="2026-01-01", end="2026-11-30")
print("EMPTY-START 2026 cost-scan med: " + str({c: round(float(np.median(o26['fin'][:,i])),3) for i,c in enumerate((0.0,0.0025,0.005,0.01,0.015))}), flush=True)
_meds=[float(np.median(o26['fin'][:,i])) for i in range(5)]; _cs=[0.0,0.0025,0.005,0.01,0.015]
_be=[_cs[i]+(_cs[i+1]-_cs[i])*(_meds[i]-1)/(_meds[i]-_meds[i+1]) for i in range(4) if _meds[i]>=1>=_meds[i+1]]
print(f"EMPTY-START 2026 breakeven round-trip cost (interp med=1): {_be[0]:.4f}" if _be else "EMPTY-START 2026 breakeven: none in scan")
o26ng = run(gate=False, costs=(0.005,), start="2026-01-01", end="2026-11-30")
print(f"EMPTY-START 2026 NO-GATE cost05: {summ(o26ng,0)}", flush=True)
RES["empty_start"] = {str(k):v for k,v in wf.items()}

# ---- style / size proxies: t-1 quintile, return t, elig universe ----
def factor_daily(cond):
    out = np.zeros(T)
    for t in range(1,T):
        idx = np.where(cond[t-1] & traded[t] & ~bad[t])[0]
        out[t] = Rc[t,idx].mean() if len(idx) else 0.0
    return out
fac = {
 "lowamt_q1": factor_daily(elig & (amtp <= 0.2)),
 "hiamt_q5": factor_daily(elig & (amtp >= 0.8)),
 "mom_hi": factor_daily(elig & (r20p >= 0.8)),
 "mom_lo": factor_daily(elig & (r20p <= 0.2)),
 "deep_off": factor_daily(elig & (offp <= 0.2)),
 "shallow_off": factor_daily(elig & (offp >= 0.8)),
 "lowprice": factor_daily(elig & (pricep <= 0.2)),
 "highprice": factor_daily(elig & (pricep >= 0.8)),
}
fac["small_liq_spread"] = fac["lowamt_q1"]-fac["hiamt_q5"]
fac["mom_spread"] = fac["mom_hi"]-fac["mom_lo"]
fac["deep_spread"] = fac["deep_off"]-fac["shallow_off"]
fac["lowprice_spread"] = fac["lowprice"]-fac["highprice"]
# market turnover proxy: sum AMT_BS, main-board traded in panel
turn = np.nansum(np.where(main & traded, AMT_BS, 0.0), axis=1)
dd = np.array(days[s:e+1]); months = sorted(set(x[:7] for x in dd))
cur_med = np.median(base["curves"][:,:,1], axis=0); expo_med = np.median(base["expo"], axis=0)
tr = pd.DataFrame(base["trades"]); tr["entry_day"] = [days[t] for t in tr["ent"]]
tr["r_net05"] = tr["r"]-0.005
def compound(daily, idx): return float(np.prod(1+daily[idx])-1)
rows = []
prev_cur = 1.0
for mo in months:
    idx_local = np.where([x[:7]==mo for x in dd])[0]; idx = idx_local + s
    strat = float(cur_med[idx_local[-1]]/prev_cur-1); prev_cur = cur_med[idx_local[-1]]
    ty = tr[tr["entry_day"].str[:7]==mo]
    # candidate fwd10 by entry-month, gate state on entry day
    cand = {}
    for gstate in (True, False):
        vals = []
        for t in range(s, e-11):
            en = t+1
            if days[en][:7] != mo or bool(above[en]) != gstate: continue
            ii = np.where(mask[t] & traded[en] & ~luS[en] & elig[en])[0]
            if len(ii): vals.extend((P[en+10,ii]/P[en,ii]-1-0.005).tolist())
        cand[gstate] = (len(vals), float(np.mean(vals)) if vals else np.nan,
                        float(np.mean(np.array(vals)>0)) if vals else np.nan)
    rows.append(dict(month=mo, strat=round(strat,4), bench=round(compound(mret,idx),4),
        lowamt=round(compound(fac["lowamt_q1"],idx),4), hiamt=round(compound(fac["hiamt_q5"],idx),4),
        small_liq_spread=round(float(np.sum(fac["small_liq_spread"][idx])),4),
        mom_spread=round(float(np.sum(fac["mom_spread"][idx])),4),
        deep_spread=round(float(np.sum(fac["deep_spread"][idx])),4),
        lowprice_spread=round(float(np.sum(fac["lowprice_spread"][idx])),4),
        turn_bn_day=round(float(np.mean(turn[idx])/1e9),1),
        gate_above_share=round(float(np.mean(above[idx])),3),
        expo=round(float(np.mean(expo_med[idx_local])),3),
        cand_per_day=round(float(np.mean([mask[t].sum() for t in idx])),2),
        trades_per_seed=round(len(ty)/30,1),
        trade_mean_net05=round(float(ty["r_net05"].mean()),4) if len(ty) else None,
        trade_win=round(float((ty["r_net05"]>0).mean()),3) if len(ty) else None,
        cand_fwd_gateabove_n=cand[True][0],
        cand_fwd_gateabove_mean=round(cand[True][1],4) if cand[True][0] else None,
        cand_fwd_gatebelow_n=cand[False][0],
        cand_fwd_gatebelow_mean=round(cand[False][1],4) if cand[False][0] else None))
M = pd.DataFrame(rows)
M["turn_pctile_71m"] = M["turn_bn_day"].rank(pct=True).round(3)
M.to_csv(f"{OUT}/monthly_2026.csv", index=False)
print("MONTHLY 2026 (strat/bench/lowamt/hiamt proxies, spreads=sum daily diff, turn=panel main-board bn CNY/day):")
print(M[M.month.str.startswith("2026")].to_string(index=False), flush=True)
# yearly factors + turnover
yrows = []
for y in range(2021,2027):
    idx = np.array([t for t in range(s,e+1) if days[t][:4]==str(y)])
    yrows.append(dict(year=y, bench=round(compound(mret,idx),4),
        lowamt=round(compound(fac["lowamt_q1"],idx),4), hiamt=round(compound(fac["hiamt_q5"],idx),4),
        small_liq_spread=round(float(np.sum(fac["small_liq_spread"][idx])),4),
        mom_spread=round(float(np.sum(fac["mom_spread"][idx])),4),
        deep_spread=round(float(np.sum(fac["deep_spread"][idx])),4),
        lowprice_spread=round(float(np.sum(fac["lowprice_spread"][idx])),4),
        turn_bn_day=round(float(np.mean(turn[idx])/1e9),1),
        gate_above_share=round(float(np.mean(above[idx])),3)))
Y = pd.DataFrame(yrows); Y.to_csv(f"{OUT}/factors_yearly.csv", index=False)
print("YEARLY factors/turnover:"); print(Y.to_string(index=False), flush=True)
# 2026 subperiods from monthly rows
def sub(mos):
    q = M[M.month.isin(mos)]
    return dict(months=mos, strat=round(float(np.prod(1+q.strat)-1),4),
                bench=round(float(np.prod(1+q.bench)-1),4), lowamt=round(float(np.prod(1+q.lowamt)-1),4),
                hiamt=round(float(np.prod(1+q.hiamt)-1),4),
                turn_bn_day=round(float(q.turn_bn_day.mean()),1),
                gate_above_share=round(float(q.gate_above_share.mean()),3),
                expo=round(float(q.expo.mean()),3))
subs = {k: sub(v) for k,v in {
  "2026-01_02": ["2026-01","2026-02"], "2026-03_05": ["2026-03","2026-04","2026-05"],
  "2026-06_07": ["2026-06","2026-07"], "2026-08_11": ["2026-08","2026-09","2026-10","2026-11"],
  "2026-03_11": [f"2026-{i:02d}" for i in range(3,12)],
  "2026-01_11": [f"2026-{i:02d}" for i in range(1,12)]}.items()}
for k,v in subs.items(): print(f"SUBPERIOD {k}: {v}")
RES["subperiods_2026"] = subs
# concentration within 2026
q26 = M[M.month.str.startswith("2026")]; log26 = np.log1p(q26.strat.values)
conc26 = dict(total_log=round(float(log26.sum()),4), janfeb_log=round(float(log26[:2].sum()),4),
              janfeb_share_of_log=round(float(log26[:2].sum()/log26.sum()),3) if log26.sum()!=0 else None,
              factor_without_janfeb=round(float(np.exp(log26[2:].sum())),4),
              pos_months=int((q26.strat>0).sum()), zero_months=int((q26.strat==0).sum()),
              worst_month=q26.loc[q26.strat.idxmin(),"month"], worst=float(q26.strat.min()))
print(f"CONC-2026: {conc26}"); RES["conc2026"] = conc26
# monthly correlations strat excess vs factors (descriptive, n small in 2026)
M["excess"] = M.strat-M.bench
for label, q in (("2021-04..2026-11", M[M.month>="2021-04"]), ("2026 only n=11", q26.assign(excess=q26.strat-q26.bench))):
    cors = {c: round(float(np.corrcoef(q.excess, q[c])[0,1]),3)
            for c in ["bench","lowamt","small_liq_spread","mom_spread","deep_spread","lowprice_spread","turn_bn_day","gate_above_share","expo"]}
    print(f"CORR strat-excess vs factor [{label} n={len(q)}]: {cors}")
# 2026 monthly means vs 2021-25
pre = M[(M.month>="2021-04") & (M.month<="2025-12")]
cmp26 = {c: (round(float(pre[c].mean()),4), round(float(q26[c].mean()),4))
         for c in ["strat","bench","lowamt","hiamt","small_liq_spread","mom_spread","deep_spread","lowprice_spread","turn_bn_day","gate_above_share","expo","cand_per_day"]}
print(f"MONTHLY-MEAN 2021-04..2025-12 vs 2026: {cmp26}"); RES["monthly_mean_cmp"] = {k:list(v) for k,v in cmp26.items()}
# trade quality by entry year (pooled seeds)
tr["entry_year"] = tr["entry_day"].str[:4].astype(int)
for y in range(2021,2027):
    ty = tr[tr.entry_year==y]
    print(f"TRADE-YEAR {y}: n/seed {len(ty)/30:.1f} mean_net05 {ty.r_net05.mean():.4f} median {ty.r_net05.median():.4f} win {(ty.r_net05>0).mean():.3f}")
lowamt_mask = elig & (amtp <= 0.2)
for y in range(2021,2027):
    idx=np.array([t for t in range(s,e+1) if days[t][:4]==str(y)])
    share=float(np.nansum(np.where(lowamt_mask[idx],AMT_BS[idx],0))/np.nansum(np.where(main&traded,AMT_BS,0)[idx]))
    ty=tr[tr.entry_year==y]
    print(f"TURN-SHARE {y}: lowamt-quintile share of panel turnover {share:.4f} | entry amt med CNY {ty.amt_en.median():.0f} p10 {ty.amt_en.quantile(0.1):.0f}")
print("TRIALS: inherited rule from ~15000 prior screened combos (62 report); this item 0 new parameter search, "
      "diagnostic cuts only: gate on/off x continuous/empty-start, 5-point 2026 cost scan, 4 style spreads + lowamt/hiamt proxies, 6 subperiods, monthly corr (2 windows)")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("SAVED monthly_2026.csv factors_yearly.csv results.json")
