#!/usr/bin/env python3
"""434 K3: recompute main-board equal-weight 2021-01..2026-11, reconcile vs K2
and vs 359/371/417/418/419/423/425 reported values, decomposing differences:
endpoint, ST/delisted inclusion, price>=3 (PIT t-1 vs contemporaneous t),
adjustment (panel C vs bs close_bs), suspension/bad-day handling, rebalance freq.
Canonical (359 calibre): elig[t]=main & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3
& valid[t]; valid=finite C & |R|<=0.25; R from forward-filled Cf; daily
equal-weight mean return, compounded, no cost. Window returns
2021-01-04..2026-11-30 inclusive (1431d). Paper/research only.
npz allow_pickle=False; no .pkl touched."""
import os, hashlib, math
from datetime import date
import numpy as np
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("TRIALS 1 canonical + predeclared one-at-a-time calibre variants (no parameter search/selection)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); CB = bs["close_bs"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")

def ffill(X):
    Xf = X.copy()
    for t in range(1, T):
        Xf[t] = np.where(np.isfinite(Xf[t]), Xf[t], Xf[t-1])
    return Xf
Cf = ffill(C); CBf = ffill(CB)
def rets(Xf):
    R = np.zeros_like(Xf); R[1:] = Xf[1:]/Xf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
    return R
R = rets(Cf); RB = rets(CBf)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
bad = np.abs(R) > 0.25
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)

S = di["2021-01-04"]; E = di["2026-11-30"]   # inclusive return days S..E
print(f"WINDOW returns {days[S]}..{days[E]} ndays={E-S+1} base_close={days[S-1]}")

def ew_series(elig, RR=R):
    cnt = elig.sum(axis=1)
    r = np.where(cnt > 0, np.where(elig, RR, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
    return r, cnt

def stats_of(r, a=S, b=E, label=""):
    seg = r[a:b+1]; term = float(np.prod(1+seg))
    eq = np.cumprod(1+seg); mdd = float((eq/np.maximum.accumulate(eq)-1).min())
    yr = {y: float(np.prod(1+r[(yrs == y) & (np.arange(T) >= a) & (np.arange(T) <= b)]))
          for y in range(2021, 2027)}
    s1 = float(np.prod(1+r[a:di["2023-12-29"]+1])); s2 = term/s1
    print(f"VAR {label} term={term:.4f} mdd={mdd:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f} "
          + " ".join(f"y{y}={yr[y]:.4f}" for y in yr))
    return term, mdd, yr

# ---- canonical 359 calibre ----
elig = np.zeros_like(valid)
elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
r_can, cnt_can = ew_series(elig)
print(f"FUNNEL window stockdays elig={int(elig[S:E+1].sum())} per_day mean={cnt_can[S:E+1].mean():.1f} "
      f"min={cnt_can[S:E+1].min()} max={cnt_can[S:E+1].max()}")
print(f"FUNNEL main_stockdays={int(main.sum())*(E-S+1)} valid_t={int((valid[S:E+1]&main).sum())} "
      f"ST_tminus1_excl={int((valid[S-1:E]&main&ISST[S-1:E]).sum())} "
      f"price_lt3_tminus1_excl={int((valid[S-1:E]&main&~ISST[S-1:E]&(Cf[S-1:E]<3)).sum())} "
      f"susp_or_bad_t_excl={int((valid[S-1:E]&main&~ISST[S-1:E]&(Cf[S-1:E]>=3)&~valid[S:E+1]).sum())}")
term_can, mdd_can, yr_can = stats_of(r_can, label="CANON_359_PIT_t-1_nonST_price3_daily_nocost")

# weekly t (ISO weeks, log returns) for canonical
wk = {}
for t in range(S, E+1):
    k = date(*map(int, days[t].split("-"))).isocalendar()[:2]
    wk[k] = wk.get(k, 0.0) + math.log1p(r_can[t])
wv = np.array(list(wk.values()))
tt, pp = stats.ttest_1samp(wv, 0)
print(f"WEEKLY canon weeks={len(wv)} mean_log={wv.mean():.6f} std={wv.std(ddof=1):.6f} t_vs0={tt:.2f} p={pp:.4f}")

# ---- endpoint variants ----
stats_of(r_can, S, E-1, "END_excl_2026-11-30 (=419 slice s0:e0)")
stats_of(r_can, S+1, E, "END_excl_firstday_2021-01-04 (=371 aligned)")
stats_of(r_can, S, T-1, "END_extend_to_2026-12-08 (=418)")
print(f"END day returns canon 2021-01-04={r_can[S]:+.4%} 2026-11-27={r_can[di['2026-11-27']]:+.4%} "
      f"2026-11-30={r_can[E]:+.4%} 2026-12-01..08_cum={np.prod(1+r_can[E+1:T])-1:+.4%}")

# ---- filter-timing / ST / price variants (all daily, same window) ----
def mk(cond_t, cond_prev=None):
    e = np.zeros_like(valid)
    if cond_prev is None:
        e[:] = main & valid & cond_t
    else:
        e[1:] = main & cond_prev & valid[1:] & cond_t[1:] if cond_t is not None else main & cond_prev & valid[1:]
    return e
# K2 FILT: contemporaneous ~ISST[t] & Cf[t]>=3 & valid[t] (no t-1 conditions)
r_k2, c_k2 = ew_series(mk(~ISST & (Cf >= 3)))
print(f"K2 stockdays={int(mk(~ISST & (Cf>=3))[S:E+1].sum())} per_day={c_k2[S:E+1].mean():.1f}")
stats_of(r_k2, label="K2_FILT_contemp_nonST_price3")
stats_of(ew_series(mk(np.ones_like(valid)))[0], label="K2_ALL_valid_only_noST_noprice (=423 family)")
stats_of(ew_series(mk(~ISST))[0], label="K2_NOST_contemp")
stats_of(ew_series(mk(Cf >= 3))[0], label="K2_PRICE_contemp")
# PIT versions dropping one filter at a time
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & (Cf[:-1] >= 3) & valid[1:]
stats_of(ew_series(e)[0], label="PIT_price3_only_includeST")
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & ~ISST[:-1] & valid[1:]
stats_of(ew_series(e)[0], label="PIT_nonST_only_noprice")
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & valid[1:]
stats_of(ew_series(e)[0], label="PIT_nofilter_validboth")
# mixed timing: price contemporaneous only / ST contemporaneous only
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & ~ISST[:-1] & valid[1:] & (Cf[1:] >= 3)
stats_of(ew_series(e)[0], label="MIX_ST_PIT_price_contemp")
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & (Cf[:-1] >= 3) & valid[1:] & ~ISST[1:]
stats_of(ew_series(e)[0], label="MIX_price_PIT_ST_contemp")
# 349/423/425 family: main & traded & ~bad contemporaneous, Rc bad=0 (m excludes bad)
Rc = np.where(bad, 0.0, R)
r_349, _ = ew_series(main & traded & ~bad, Rc)
stats_of(r_349, label="F349_traded_notbad_contemp_incl_firstday (=423)")
stats_of(r_349, S+1, E, "F349_excl_firstday (=425)")

# ---- suspension / bad-day handling ----
# (a) drop valid[t-1]: resume-day cumulative jump included (filter on Cf/ISST t-1 ffill)
e = np.zeros_like(valid); e[1:] = main & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
stats_of(ew_series(e)[0], label="SUSP_drop_valid_t-1_resume_jump_included")
# (b) hold suspended at 0 in denominator: elig by t-1 only, R=0 when no valid t (Cf ffill gives 0 anyway; bad days raw R kept)
e = np.zeros_like(valid); e[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3)
stats_of(ew_series(e)[0], label="SUSP_hold0_denominator_bad_rawR_kept")
# (c) bad |R|>25% included raw, otherwise canonical
e = np.zeros_like(valid); e[1:] = main & np.isfinite(C[:-1]) & ~ISST[:-1] & (Cf[:-1] >= 3) & np.isfinite(C[1:])
stats_of(ew_series(e)[0], label="BAD_include_raw_absR_gt25")
print(f"BAD stockdays window main={int((bad[S:E+1]&main).sum())} susp_nofiniteC_main={int((~np.isfinite(C[S:E+1])&main).sum())} "
      f"finiteC_noVol_main={int((np.isfinite(C[S:E+1])&~traded[S:E+1]&main).sum())}")

# ---- delisted / ST-ever exclusion (lookahead diagnostic only) ----
last_fin = np.where(np.isfinite(C), np.arange(T)[:, None], -1).max(axis=0)
delisted_proxy = last_fin < E - 20
print(f"DELIST proxy last_finite<E-20 count={int(delisted_proxy.sum())} "
      f"everST_in_window={int(ISST[S:E+1].any(axis=0).sum())}")
stats_of(ew_series(elig & ~delisted_proxy[None, :])[0], label="DELIST_exclude_delisted_proxy_lookahead_diag")
stats_of(ew_series(elig & ~ISST[S:E+1].any(axis=0)[None, :])[0], label="ST_exclude_everST_lookahead_diag")

# ---- adjustment: bs close_bs returns, canonical elig ----
stats_of(ew_series(elig, RB)[0], label="ADJ_close_bs_returns_canon_elig")
ratio = np.where(np.isfinite(C) & np.isfinite(CB) & (CB > 0), C/np.where(CB > 0, CB, np.nan), np.nan)
print(f"ADJ C/close_bs pct1={np.nanpercentile(ratio,1):.4f} pct50={np.nanpercentile(ratio,50):.4f} "
      f"share_ratio_lt0.99={np.nanmean(ratio < 0.99):.4f} (C adjustment basis 未核实)")

# ---- rebalance frequency: weekly / monthly / buy-hold, canonical PIT selection ----
def period_hold(bounds, label):
    """bounds: list of (select_idx, end_idx); buy at close select_idx (elig known
    from select_idx close: main&valid&nonST&Cf>=3 at select), hold to end close
    Cf ffill (suspended/delisted frozen at last price)."""
    term = 1.0; yrs_f = {}
    for a, b in bounds:
        sel = main & valid[a] & ~ISST[a] & (Cf[a] >= 3)
        f = float(np.mean(Cf[b, sel]/Cf[a, sel])); term *= f
        yrs_f[yrs[b]] = yrs_f.get(yrs[b], 1.0)*f
    print(f"REBAL {label} term={term:.4f} periods={len(bounds)} "
          + " ".join(f"y{y}={yrs_f.get(y,float('nan')):.4f}" for y in range(2021, 2027)))
    return term
# weekly: select at prior Friday-ish last day of ISO week, hold to next week last day
week_last = []
for t in range(S-1, E+1):
    k = date(*map(int, days[t].split("-"))).isocalendar()[:2]
    if t == E or date(*map(int, days[t+1].split("-"))).isocalendar()[:2] != k:
        week_last.append(t)
period_hold(list(zip(week_last[:-1], week_last[1:])), "weekly_PIT")
month_last = [t for t in range(S-1, E+1) if t == E or days[t+1][:7] != days[t][:7]]
period_hold(list(zip(month_last[:-1], month_last[1:])), "monthly_PIT")
period_hold([(S-1, E)], "buyhold_from_2020-12-31_PIT_universe_frozen")

# ---- turnover cost (K2 method) on canonical ----
def turnover_cost(elig, r, rates=(0.0025, 0.005, 0.01)):
    months = {}
    for t in range(S, E):  # rebalance after t into t+1; last day no rebalance
        idx = np.where(elig[t])[0]; nxt = np.where(elig[t+1])[0]
        w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r[t])
        tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
        months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
    tot = sum(months.values())
    out = []
    for rate in rates:
        eq = 1.0; peak = 1.0; mdd = 0.0
        for t in range(S, E+1):
            eq *= (1+r[t])
            if t == E or days[t+1][:7] != days[t][:7]:
                eq *= (1-rate*months.get(days[t][:7], 0.0))
            peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        out.append((rate, eq, mdd))
    print(f"TURNOVER canon total_oneway={tot:.4f} months={len(months)} mean_monthly={tot/len(months):.4f} "
          + " ".join(f"cost{rate:.2%} term={eq:.4f} mdd={m:.4f}" for rate, eq, m in out))
turnover_cost(elig, r_can)

# paired diff canon vs K2
diff = r_can[S:E+1] - r_k2[S:E+1]
td, pd_ = stats.ttest_1samp(diff, 0)
print(f"PAIRED canon-K2FILT daily mean={diff.mean()*100:+.4f}%/day t={td:.2f} p={pd_:.4g} ratio={term_can/np.prod(1+r_k2[S:E+1]):.4f}")
print("DONE")
