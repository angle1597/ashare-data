#!/usr/bin/env python3
"""472 主板等权基线再验 (unified control).

Canonical baseline = 359/434 PIT calibre:
  elig[t] = main-board & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3 & valid[t]
  valid = finite close & |R|<=0.25, R from forward-filled Cf.
Daily equal-weight mean return, compounded, returns 2021-01-04..2026-11-30
(base close 2020-12-31). Includes delisted names while valid; ST/price
filters use t-1 only (point-in-time, executable at t-1 close).

Controls for reconciliation vs K2 (1.41-1.44x):
  K2_FILT: main & valid[t] & ~isST[t] & Cf[t]>=3   (contemporaneous filter)
  K2_ALL : main & valid[t]                          (no ST/price filter)
  MIX    : canonical but price filter contemporaneous Cf[t]>=3 (ST still PIT)
Costs: K2 monthly-turnover method, one-way turnover, rates 0.25/0.5/1%.
No parameter search; 1 canonical + 3 predeclared reconciliation calibres.
Paper/research only. npz allow_pickle=False.
"""
import os, hashlib, math
from datetime import date
import numpy as np
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("TRIALS 1 canonical PIT baseline + 3 predeclared reconciliation calibres (K2_FILT/K2_ALL/MIX), no search/selection")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
C = d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")

Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(Cf); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)

S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW returns {days[S]}..{days[E]} ndays={E-S+1} base_close={days[S-1]} years={(E-S+1)/252:.4f}approx")

def ew(elig):
    cnt = elig.sum(axis=1)
    r = np.where(cnt > 0, np.where(elig, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
    return r, cnt

def report(r, cnt, label):
    seg = r[S:E+1]; term = float(np.prod(1+seg))
    eq = np.cumprod(1+seg); mdd = float((eq/np.maximum.accumulate(eq)-1).min())
    yr = {y: float(np.prod(1+r[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)])) for y in range(2021,2027)}
    s1 = float(np.prod(1+r[S:di["2023-12-29"]+1])); s2 = term/s1
    ann = term**(252/(E-S+1))-1
    wk = {}
    for t in range(S, E+1):
        k = date(*map(int, days[t].split("-"))).isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + math.log1p(r[t])
    wv = np.array(list(wk.values())); tt, pp = stats.ttest_1samp(wv, 0)
    print(f"BASE {label} term_gross={term:.4f} ann={ann:+.4%} mdd={mdd:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f} "
          + " ".join(f"y{y}={yr[y]:.4f}" for y in yr))
    print(f"BASE {label} stockdays={int(cnt[S:E+1].sum())} per_day mean={cnt[S:E+1].mean():.1f} min={cnt[S:E+1].min()} max={cnt[S:E+1].max()} "
          f"weekly_log n={len(wv)} mean={wv.mean()*100:.4f}% std={wv.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f}")
    return term, mdd

def turnover_cost(elig, r, label, rates=(0.0025, 0.005, 0.01)):
    months = {}
    for t in range(S, E):
        idx = np.where(elig[t])[0]; nxt = np.where(elig[t+1])[0]
        w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r[t])
        tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
        months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
    tot = sum(months.values()); out = []
    for rate in rates:
        eq = peak = 1.0; mdd = 0.0
        for t in range(S, E+1):
            eq *= (1+r[t])
            if t == E or days[t+1][:7] != days[t][:7]:
                eq *= (1-rate*months.get(days[t][:7], 0.0))
            peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        out.append(f"cost{rate:.2%} term={eq:.4f} mdd={mdd:.4f}")
    print(f"COST {label} total_oneway_turnover={tot:.4f} months={len(months)} mean_monthly={tot/len(months):.4f} " + " ".join(out))

# canonical PIT
elig = np.zeros_like(valid)
elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
r_can, c_can = ew(elig)
print(f"FUNNEL main_stockdays={int(main.sum())*(E-S+1)} valid_t={int((valid[S:E+1]&main).sum())} "
      f"ST_tminus1_excl={int((valid[S-1:E]&main&ISST[S-1:E]).sum())} "
      f"price_lt3_tminus1_excl={int((valid[S-1:E]&main&~ISST[S-1:E]&(Cf[S-1:E]<3)).sum())} "
      f"susp_or_bad_t_excl={int((valid[S-1:E]&main&~ISST[S-1:E]&(Cf[S-1:E]>=3)&~valid[S:E+1]).sum())} "
      f"elig={int(elig[S:E+1].sum())}")
t_can, _ = report(r_can, c_can, "CANON_PIT_t-1_nonST_price3")
turnover_cost(elig, r_can, "CANON_PIT")

# K2 calibres (contemporaneous)
e_filt = main & valid & ~ISST & (Cf >= 3)
r_filt, c_filt = ew(e_filt)
t_filt, _ = report(r_filt, c_filt, "K2_FILT_contemp_nonST_price3")
turnover_cost(e_filt, r_filt, "K2_FILT")

e_all = main & valid
r_all, c_all = ew(e_all)
t_all, _ = report(r_all, c_all, "K2_ALL_valid_only")
turnover_cost(e_all, r_all, "K2_ALL")

# decomposition: only price filter contemporaneous
e_mix = np.zeros_like(valid)
e_mix[1:] = main & valid[:-1] & ~ISST[:-1] & valid[1:] & (Cf[1:] >= 3)
r_mix, c_mix = ew(e_mix)
t_mix, _ = report(r_mix, c_mix, "MIX_ST_PIT_price_contemp")

for name, rr, tt_ in (("K2_FILT", r_filt, t_filt), ("K2_ALL", r_all, t_all), ("MIX", r_mix, t_mix)):
    diff = r_can[S:E+1] - rr[S:E+1]
    td, pd_ = stats.ttest_1samp(diff, 0)
    print(f"PAIRED canon-{name} daily_mean={diff.mean()*100:+.4f}%/day t={td:.2f} p={pd_:.4g} term_ratio={t_can/tt_:.4f} term_diff={t_can-tt_:+.4f}")

gap = t_filt - t_can
print(f"DECOMP K2_FILT-canon gap={gap:+.4f} ({gap/t_can:+.2%} of canon); price_contemp_only contribution={t_mix-t_can:+.4f} "
      f"share_of_gap={(t_mix-t_can)/gap:.2%}; residual_ST_timing_etc={t_filt-t_mix:+.4f}")
print("NOTE K2 1.41-1.44x provenance per K2 report: old-universe ALL gross 1.4387 (~1.44) and, coincidentally, "
      "v2 K2_FILT 0.5% monthly-turnover-cost term (see COST K2_FILT line); neither is the PIT canonical gross.")
print("DONE")
