#!/usr/bin/env python3
"""HELPER_TODO #78 long range breakout: 120/250d amplitude <30% then first volume breakout, hold 10/20/60.

Pre-declared definitions (fixed before running):
 Mechanism: a long low-amplitude range means supply/demand balanced and holders'
  cost basis concentrated; a close above the range top on >=2x volume signals new
  demand absorbing overhead supply, momentum/attention follow-through. Money from
  range-top sellers exhausted + breakout chasers / underweight institutions.
  Failure regime: false breakout in bear/liquidity crunch, one-day news spike,
  distribution disguised as breakout, ex-dividend/split price jumps in coarse panel.
 Signal day t (only data <=t):
  - Range window = prior W trading days [t-W, t-1] (W=120 main, 250 variant),
    amplitude = max(H)/min(L)-1 < 30% (variants 20%/40%), panel coarse-adjusted
    prices (small cash dividends not credited; unadjusted ex-div/split jumps can
    inflate amplitude / distort breakout close -- limitation, counted via bad jumps).
  - Breakout: C[t] > max close over [t-W, t-1].
  - Volume: amt[t] > 2.0 x mean amt over prior 20 days [t-20, t-1] (variants 1.5/3.0),
    amt = bs_aligned_v2 real turnover (CNY).
  - First: no raw breakout (same range+close+volume condition) in prior 60 days [t-60, t-1].
  - Eligibility at t: main board, traded, real isST=False, close>=3, >=100 traded
    days in range window (W=120; >=200 for W=250), >=15 traded in prior 20d.
 Entry/exit: buy T+1 open; skip if entry day not traded, isST, or one-word limit-up
  (sealed: return>=9.5% and close>=high*0.999, house proxy). Exit close at
  entry+H (H=10/20/60); if exit day not traded or sealed limit-down, defer to next
  tradable non-limit-down day; forced mark at window end in portfolio layer.
  Event layer excludes events whose scheduled exit exceeds 2026-11-30 (censored, counted).
 Costs: roundtrip 0.25%/0.5%/1% deducted from gross return. No gate, no leverage.
 Controls: main-board equal-weight (daily mean of main traded non-bad-jump returns,
  incl. ST/delisted as in house bench) over identical entry->exit window;同期 random:
  20 random eligible stocks (main, traded, non-ST, price>=3 at signal, entry tradable
  non-sealed) per event, same entry/hold/exit rules, averaged per event.
 Portfolio: 8 slots, each slot 1/8 capital, events fill free slots on entry day
  (random among that day's events if more than free, 30 seeds), idle cash 0%,
  daily mark close/entry-open. Random portfolio control: same mechanics/hold20 but
  picks random eligible stocks on days when main events occur.
 Trials counted in output. Universe: 1500d x 3446 main-board panel incl. delisted,
  daily real isST (cache_full5_v2 + bs_aligned_v2). Window 2021-01-04..2026-11-30.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
code6 = [s[-6:] for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, np.nan); Lf = np.where(np.isfinite(L), L, np.nan)
luS = traded & (R >= 0.095) & (Cf >= np.where(np.isfinite(H), H, Cf)*0.999)
dnS = traded & (R <= -0.095) & (Cf <= np.where(np.isfinite(L), L, Cf)*1.001)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f}) main_syms={int(main.sum())}/{N}")

# bench main-board EQW
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)  # lvl[t] after day t return

def roll_extreme(x, w, fn):
    """out[t] = fn over [t-w, t-1]; nan if t<w. x may contain nan (ignored)."""
    out = np.full_like(x, np.nan)
    with np.errstate(all="ignore"):
        out[w:] = fn(sw(x, w, axis=0), axis=2)[:T-w]
    return out
def roll_sum_prior(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = np.full((T, x.shape[1]), np.nan)
    out[w:] = cs[w-1:-1] - np.vstack([np.zeros((1, x.shape[1])), cs[:-w-1] if T-w-1 > 0 else np.zeros((0, x.shape[1]))])[:T-w] if w < T else np.nan
    # simpler recompute below overwritten
    out[:] = np.nan
    csp = np.vstack([np.zeros((1, x.shape[1])), cs])  # csp[k]=sum x[:k]
    out[w:] = csp[w:T] - csp[0:T-w]  # sum [t-w, t-1] for t=w..T-1 -> csp[t]-csp[t-w]
    return out

amt_ok = np.where(traded & np.isfinite(AMT) & (AMT > 0), AMT, 0.0)
amt20_prior = roll_sum_prior(amt_ok, 20)/20.0
traded20_prior = roll_sum_prior(traded.astype(float), 20)

CONFIGS = {
    "MAIN_W120_A30_V2": dict(Wd=120, amp=0.30, vol=2.0),
    "W250_A30_V2": dict(Wd=250, amp=0.30, vol=2.0),
    "W120_A20_V2": dict(Wd=120, amp=0.20, vol=2.0),
    "W120_A40_V2": dict(Wd=120, amp=0.40, vol=2.0),
    "W120_A30_V1.5": dict(Wd=120, amp=0.30, vol=1.5),
    "W120_A30_V3": dict(Wd=120, amp=0.30, vol=3.0),
}
_cache = {}
def signal_mask(Wd, amp_thr, vol_thr):
    key = (Wd, amp_thr, vol_thr)
    if key in _cache: return _cache[key]
    hiH = roll_extreme(Hf, Wd, np.nanmax); loL = roll_extreme(Lf, Wd, np.nanmin)
    hiC = roll_extreme(np.where(traded, C, np.nan), Wd, np.nanmax)
    ntr_w = roll_sum_prior(traded.astype(float), Wd)
    amplitude = hiH/loL - 1
    volratio = np.where(amt20_prior > 0, amt_ok/np.where(amt20_prior > 0, amt20_prior, 1), np.nan)
    raw = (amplitude < amp_thr) & (C > hiC) & (volratio > vol_thr) & traded & np.isfinite(amplitude)
    prior60 = roll_sum_prior(raw.astype(float), 60)
    min_tr = 100 if Wd == 120 else 200
    elig_sig = main & traded & (~ISST) & (Cf >= 3) & (ntr_w >= min_tr) & (traded20_prior >= 15)
    sig = raw & elig_sig & (prior60 == 0)
    funnel = dict(raw_breakout_all=int(raw[s:e+1].sum()), elig_sig_cells=int(elig_sig[s:e+1].sum()),
                  raw_and_elig=int((raw & elig_sig)[s:e+1].sum()), first60_signals=int(sig[s:e+1].sum()),
                  signal_days=int((sig[s:e+1].sum(1) > 0).sum()),
                  max_per_day=int(sig[s:e+1].sum(1).max()))
    out = dict(sig=sig, raw=raw, amplitude=amplitude, volratio=volratio, hiC=hiC, funnel=funnel)
    _cache[key] = out
    return out

# gross return matrices per hold: entry day e_idx -> exit close / entry open -1
HOLDS = (10, 20, 60)
GROSS, EXITD, DEFER = {}, {}, {}
for Hd in HOLDS:
    g = np.full((T, N), np.nan); xd = np.full((T, N), -1, dtype=int)
    for en in range(T):
        x = min(en+Hd, T-1)
        # defer while not tradable exit
        xx = np.full(N, x)
        for _ in range(60):
            bad_exit = (~traded[xx, np.arange(N)] | dnS[xx, np.arange(N)]) & (xx < T-1)
            if not bad_exit.any(): break
            xx = np.where(bad_exit, xx+1, xx)
        ok = np.isfinite(O[en]) & (O[en] > 0) & np.isfinite(Cf[xx, np.arange(N)])
        g[en] = np.where(ok, Cf[xx, np.arange(N)]/np.where(ok, O[en], 1)-1, np.nan)
        xd[en] = xx
    GROSS[Hd], EXITD[Hd] = g, xd
    DEFER[Hd] = xd - (np.arange(T)[:, None] + Hd)

entry_ok = traded & (~ISST) & (~luS) & np.isfinite(O) & (O > 0)
elig_entry_univ = main & traded & (~ISST) & (Cf >= 3)  # signal-day eligibility for random pool

def weekly_t(dates_idx, vals):
    wk = {}
    for t, v in zip(dates_idx, vals):
        if not np.isfinite(v): continue
        k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk.setdefault(k, []).append(v)
    keys = sorted(wk); means = np.array([np.mean(wk[k]) for k in keys])
    if len(means) < 3 or means.std(ddof=1) == 0: return dict(n_weeks=len(keys), mean=float(np.mean(means)) if len(means) else None, t=None, p=None)
    tt, p = stats.ttest_1samp(means, 0.0)
    return dict(n_weeks=len(keys), mean=round(float(np.mean(means)),5), t=round(float(tt),3), p=round(float(p),4))

def event_study(tag, cfg, Hd, n_rand=20, seed=78):
    sm = signal_mask(cfg["Wd"], cfg["amp"], cfg["vol"]); sig = sm["sig"]
    ts, js = np.where(sig[s:e+1]); ts = ts + s
    keep, censored, skip_entry = [], 0, 0
    for t, j in zip(ts, js):
        en = t+1
        if en+Hd > e: censored += 1; continue
        if not entry_ok[en, j]: skip_entry += 1; continue
        keep.append((t, j))
    rng = np.random.default_rng(seed)
    rows = []
    # random pools per signal day (cache)
    pool_cache = {}
    for t, j in keep:
        en = t+1; x = int(EXITD[Hd][en, j])
        gross = float(GROSS[Hd][en, j])
        bench = float(lvl[x]/lvl[en-1]-1) if en >= 1 else np.nan  # bench from entry day open approx: close-to-close incl entry day
        # random同期
        if t not in pool_cache:
            pool = np.where(elig_entry_univ[t] & entry_ok[en])[0]
            pool_cache[t] = pool
        pool = pool_cache[t]
        pool = pool[pool != j]
        if len(pool):
            draws = rng.choice(pool, size=min(n_rand, len(pool)), replace=len(pool) < n_rand)
            rg = GROSS[Hd][en, draws]; rg = rg[np.isfinite(rg)]
            rand_gross = float(np.mean(rg)) if len(rg) else np.nan
        else:
            rand_gross = np.nan
        rows.append(dict(signal_day=days[t], t=int(t), entry_day=days[en], exit_day=days[x],
                         code=code6[j], j=int(j), gross=round(gross,6),
                         net_025=round(gross-0.0025,6), net_05=round(gross-0.005,6), net_1=round(gross-0.01,6),
                         bench_same=round(bench,6), rand_gross=round(rand_gross,6) if np.isfinite(rand_gross) else None,
                         amplitude=round(float(sm["amplitude"][t, j]),4), volratio=round(float(sm["volratio"][t, j]),3),
                         sig_ret=round(float(R[t, j]),4), entry_amt=float(AMT[en, j]) if np.isfinite(AMT[en, j]) else None,
                         defer=int(DEFER[Hd][en, j]), year=int(days[t][:4])))
    df = pd.DataFrame(rows)
    rec = dict(config=tag, hold=Hd, signals=int(len(ts)), censored=censored, skip_entry=skip_entry, n=len(df))
    if len(df):
        for cst, col in ((0.0025,"net_025"),(0.005,"net_05"),(0.01,"net_1")):
            rec[f"mean_net_{cst}"] = round(float(df[col].mean()),5)
            rec[f"median_net_{cst}"] = round(float(df[col].median()),5)
            rec[f"win_{cst}"] = round(float((df[col] > 0).mean()),4)
        rec["weekly_t_net05"] = weekly_t(df.t.values, df.net_05.values)
        rec["weekly_t_excess_bench"] = weekly_t(df.t.values, (df.net_05-df.bench_same).values)
        rec["weekly_t_excess_rand"] = weekly_t(df.t.values, (df.net_05-(df.rand_gross-0.005)).values)
        rec["bench_mean_same"] = round(float(df.bench_same.mean()),5)
        rec["rand_mean_net05"] = round(float((df.rand_gross-0.005).mean()),5)
        rec["seg_2021_23"] = dict(n=int((df.year <= 2023).sum()),
            mean_net05=round(float(df[df.year <= 2023].net_05.mean()),5) if (df.year <= 2023).any() else None,
            weekly_t=weekly_t(df[df.year <= 2023].t.values, df[df.year <= 2023].net_05.values))
        rec["seg_2024_26"] = dict(n=int((df.year >= 2024).sum()),
            mean_net05=round(float(df[df.year >= 2024].net_05.mean()),5) if (df.year >= 2024).any() else None,
            weekly_t=weekly_t(df[df.year >= 2024].t.values, df[df.year >= 2024].net_05.values))
        rec["by_year"] = {int(y): dict(n=int((g.year == y).sum()), mean_net05=round(float(g.net_05.mean()),5),
                                       win=round(float((g.net_05 > 0).mean()),4))
                          for y, g in df.groupby("year")}
        rec["defer_share"] = round(float((df.defer > 0).mean()),4)
        rec["entry_amt_med"] = int(df.entry_amt.median()) if df.entry_amt.notna().any() else None
        # trim best 5%
        k = max(1, int(np.ceil(0.05*len(df))))
        rec["ex_best5pct"] = dict(k=k, mean_net05=round(float(df.nsmallest(len(df)-k, "net_05").net_05.mean()),5),
                                  weekly_t=weekly_t(df.nsmallest(len(df)-k, "net_05").t.values,
                                                    df.nsmallest(len(df)-k, "net_05").net_05.values))
    return rec, df

RES = {"funnels": {}, "events": {}, "portfolio": {}}
summary_rows = []
main_dfs = {}
for tag, cfg in CONFIGS.items():
    sm = signal_mask(cfg["Wd"], cfg["amp"], cfg["vol"])
    RES["funnels"][tag] = sm["funnel"]
    print(f"FUNNEL {tag} cfg={cfg}: {sm['funnel']}", flush=True)
    for Hd in HOLDS:
        rec, df = event_study(tag, cfg, Hd)
        RES["events"][f"{tag}_H{Hd}"] = rec
        summary_rows.append({k: v for k, v in rec.items() if not isinstance(v, (dict, list))})
        print(f"EVENT {tag} H{Hd}: n={rec['n']} signals={rec['signals']} cens={rec['censored']} skip={rec['skip_entry']} "
              f"mean_net05={rec.get('mean_net_0.005')} med={rec.get('median_net_0.005')} win={rec.get('win_0.005')} "
              f"wk_t={rec.get('weekly_t_net05')} excess_bench_t={rec.get('weekly_t_excess_bench')} excess_rand_t={rec.get('weekly_t_excess_rand')} "
              f"bench_mean={rec.get('bench_mean_same')} rand_mean_net05={rec.get('rand_mean_net05')} "
              f"seg21-23={rec.get('seg_2021_23')} seg24-26={rec.get('seg_2024_26')} exbest5={rec.get('ex_best5pct')}", flush=True)
        if tag == "MAIN_W120_A30_V2":
            main_dfs[Hd] = df
            df.drop(columns=["t","j"]).to_csv(f"{OUT}/trades_main_H{Hd}.csv", index=False)

# ---------- portfolio 8-slot ----------
def portfolio(Hd, start="2021-01-04", end="2026-11-30", costs=(0.0025,0.005,0.01), nsim=30, random_mode=False, curve=False):
    sm = signal_mask(120, 0.30, 2.0); sig = sm["sig"]
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = {}
    for t in range(s0, e0):
        en = t+1
        if en > e0: continue
        if random_mode:
            if sig[t].sum() == 0: continue  # only act on main event days
            idx = np.where(elig_entry_univ[t] & entry_ok[en])[0]
        else:
            idx = np.where(sig[t] & entry_ok[en])[0]
        if len(idx): cands[en] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(1000+k)
        cap = np.full((8, nc), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); cnt = 0
        for t in range(s0, e0+1):
            for jj in range(8):
                i = hold[jj]
                if i >= 0 and t >= exd[jj] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    gross = Cf[t, i]/O[ent[jj], i]-1
                    cap[jj] *= (1+gross-np.array(costs)); hold[jj] = -1; cnt += 1
            if t in cands and t < e0:
                free = [jj for jj in range(8) if hold[jj] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, min(len(free), len(cl)), replace=False))
                        for jj, i in zip(free, pick):
                            hold[jj] = i; ent[jj] = t; exd[jj] = t+Hd
            v = cap.copy()
            for jj in range(8):
                if hold[jj] >= 0: v[jj] = cap[jj]*(Cf[t, hold[jj]]/O[ent[jj], hold[jj]])
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/8
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = cnt
        if curve: curves.append(eq); expo.append(ex_daily)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, yrs=(e0-s0)/243)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = float(np.median(f))
    return dict(med=round(med,4), p10=round(float(np.percentile(f,10)),4), p90=round(float(np.percentile(f,90)),4),
                cagr=round(float(med**(1/o["yrs"])-1),4) if med > 0 else None,
                mdd_med=round(float(np.median(md)),4), ntr_med=int(np.median(o["ntr"])))
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),4); prev = v
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), by_year=by)
def yearly_curve(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0)
        yr[y] = round(float(cur[idx[-1]]/cur[i0]-1),4) if y > 2021 else round(float(cur[idx[-1]]-1),4)
    return yr
def weekly_port_t(o, ci=1, other=None):
    def wk_series(vals, s0, e0):
        dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
        for i, dstr in enumerate(dd[1:]):
            k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
        return [wk[k] for k in sorted(wk)]
    a = np.array(wk_series(np.median(o["curves"][:, :, ci], axis=0), o["s"], o["e"]))
    if other is None:
        wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+mret[o["s"]+1+i]
        b = np.array([wk[k] for k in sorted(wk)])
    else:
        b = np.array(wk_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"]))
    n = min(len(a), len(b)); tt, p = stats.ttest_rel(a[:n], b[:n])
    return dict(n_weeks=int(n), mean_wk_excess=round(float(np.mean(a[:n]-b[:n])),5), t=round(float(tt),3), p=round(float(p),4))

port_runs = {}
for Hd in HOLDS:
    o = portfolio(Hd, curve=True); port_runs[Hd] = o
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_05_median_curve"] = yearly_curve(o, 1)
    rec["seg_2021_23_05"] = summ(portfolio(Hd, end="2023-12-29"), 1)
    rec["seg_2024_26_05"] = summ(portfolio(Hd, start="2024-01-02"), 1)
    rec["weekly_t_vs_bench_05"] = weekly_port_t(o, 1)
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    rec["rolling_fixed_years_05"] = {y: summ(portfolio(Hd, start=f"{y}-01-01",
        end=f"{y}-12-31" if y < 2026 else "2026-11-30"), 1) for y in (2022,2023,2024,2025,2026)}
    RES["portfolio"][f"MAIN_H{Hd}"] = rec
    print(f"PORT MAIN H{Hd} 8slot30seeds: {rec}", flush=True)
    summary_rows.append(dict(config=f"PORT_MAIN_H{Hd}", hold=Hd, n=rec["cost0.005"]["ntr_med"],
                             mean_net_0_005=rec["cost0.005"]["med"]))
rnd = portfolio(20, random_mode=True, curve=True)
RES["portfolio"]["RANDOM_H20"] = {f"cost{c}": summ(rnd, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
RES["portfolio"]["RANDOM_H20"]["weekly_t_main_vs_random"] = weekly_port_t(port_runs[20], 1, other=rnd)
print(f"PORT RANDOM H20: {RES['portfolio']['RANDOM_H20']}", flush=True)
print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
RES["bench"] = dict(full=bench_stats(), seg21_23=bench_stats(end="2023-12-29"), seg24_26=bench_stats(start="2024-01-02"))

# breakeven + concentration (main H20, also H10/H60 breakeven=1)
grid = tuple(round(0.001*i, 4) for i in range(0, 41))
def breakeven(Hd, target=1.0):
    o = portfolio(Hd, costs=grid); vals = np.array([np.median(o["fin"][:, ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for Hd in HOLDS:
    be1, beb = breakeven(Hd, 1.0), breakeven(Hd, RES["bench"]["full"]["fin"])
    RES["portfolio"][f"MAIN_H{Hd}"]["breakeven_cost_med1"] = be1
    RES["portfolio"][f"MAIN_H{Hd}"]["breakeven_cost_med_bench"] = beb
    print(f"BREAKEVEN H{Hd}: med=1 at cost {be1}, med=bench({RES['bench']['full']['fin']}) at {beb}")
cur = np.median(port_runs[20]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
for mo in months:
    idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(max(cur[idx[-1]],1e-12)/prev)); prev = cur[idx[-1]]
top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
conc = dict(total_log=round(tot,4), top3=[(a, round(b,4)) for a,b in top3],
            share=round(float(sum(b for _,b in top3)/tot),4) if tot != 0 else None,
            terminal_wo_top3=round(float(np.exp(tot-sum(b for _,b in top3))),4),
            pos_months=f"{sum(1 for v in lm.values() if v>0)}/{len(months)}",
            worst_month=(min(lm.items(), key=lambda kv: kv[1])[0], round(min(lm.values()),4)))
RES["concentration_H20"] = conc
print(f"CONCENTRATION H20: {conc}")

# best/worst 10 + failure regimes (main H20)
df = main_dfs[20].copy()
# in-hold min drawdown vs entry open
mins = []
for r_ in df.itertuples():
    en = r_.t+1; x = int(EXITD[20][en, r_.j])
    mins.append(float(np.nanmin(Cf[en:x+1, r_.j])/O[en, r_.j]-1))
df["hold_min_ret"] = np.round(mins,4)
cols = ["signal_day","entry_day","exit_day","code","net_05","bench_same","amplitude","volratio","sig_ret","entry_amt","defer","hold_min_ret"]
print("BEST10 H20:\n" + df.nlargest(10, "net_05")[cols].to_string(index=False))
print("WORST10 H20:\n" + df.nsmallest(10, "net_05")[cols].to_string(index=False))
RES["best10_H20"] = df.nlargest(10, "net_05")[cols].to_dict("records")
RES["worst10_H20"] = df.nsmallest(10, "net_05")[cols].to_dict("records")
for name, sub in [("bench_window_neg", df[df.bench_same < 0]), ("bench_window_pos", df[df.bench_same >= 0]),
                  ("volratio_2_3", df[df.volratio <= 3]), ("volratio_gt3", df[df.volratio > 3]),
                  ("amp_lt15pct", df[df.amplitude < 0.15]), ("amp_15_30pct", df[df.amplitude >= 0.15]),
                  ("sig_ret_ge5pct", df[df.sig_ret >= 0.05]), ("sig_ret_lt5pct", df[df.sig_ret < 0.05])]:
    print(f"REGIME {name}: n={len(sub)} mean_net05={sub.net_05.mean():.5f} win={(sub.net_05>0).mean():.4f} bench_mean={sub.bench_same.mean():.5f}")
    RES.setdefault("regimes_H20", {})[name] = dict(n=int(len(sub)), mean_net05=round(float(sub.net_05.mean()),5),
        win=round(float((sub.net_05>0).mean()),4), bench_mean=round(float(sub.bench_same.mean()),5))
print(f"CHECK bad_jump_cells_window={int(bad[s:e+1].sum())} luS_share_entry_days_main={float(luS[s:e+1][:,main].mean()):.5f}")
print("TRIALS: 6 configs x 3 holds = 18 event evaluations (incl. main 3 holds; ex-best5% is re-slice of each), "
      "3 portfolio holds + 1 random portfolio, segments/years/rolling/breakeven/concentration/regimes are re-slices of same fixed rule; "
      "no parameter search beyond pre-declared variants; prior literature/house searches not counted here (未核实 total family-wise trials)")
pd.DataFrame(summary_rows).to_csv(f"{OUT}/summary.csv", index=False)
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("DONE")
