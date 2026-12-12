#!/usr/bin/env python3
"""496 未覆盖新方向提案: 3个此前未试方向, 预注册各一格最小验证, 不扫参.

Novelty check (2026-12-12, HELPER_TODO.md full text grep): 隔夜=0, 半方差=0,
吸收=0, 量价背离=0 hits. Distinct from 316 (锤子线/缩量新高/低MAX) and from
证伪清单 (冷门/W4/R1/R2/恐慌/龙虎榜/北向/融资/股东/打分/涨停追买/放量/公告六类).

PREREGISTRATION (frozen before run):
Universe: main board 600/601/603/605/000/001/002/003 incl delisted, PIT isST
excluded on signal day, close>=3, >=120 traded days hist, no |ret|>25% prior 60d.
Entry: signal t close -> buy t+1 open (T+1 executable); skip if t+1 not traded,
open gap>=+9.5% vs prev close, or t+1 sealed limit-up.
Exit: close of entry+H-1; sealed limit-down extends day by day (max+5, then
force at fwd-filled close; halted/delisted exit at last close, 0 while halted).
Costs round-trip 0.25/0.5/1% at exit. Portfolio: each entry cohort 1/H capital,
equal weight inside, cash when no cohort. Random control: same entry days &
cohort sizes, random eligible+buyable, 30 seeds.
Benchmark: 472 canonical PIT main-board EW (gross 1.3380, 0.5% cost 1.2434).
ALIVE (最小验证判据, frozen): 0.5% cost weekly excess log-ret vs random
(seed-mean) t>2 AND both segments 2021-23/2024-26 terminal>1 AND terminal>
benchmark 0.5% terminal. Else DEAD for this item, no retuning.
正式过线另需 0.5%终值中位>=2 + 两段赚 + 滚动样本外成立 (本项不预设能过).

D1 隔夜-日内分解持续性: Fri top decile of score20 = sum20 log(O/Cprev)
   - sum20 log(C/O). Hypothesis: overnight (informed/auction) strength persists,
   intraday (retail noise) strength does not; long the overnight-dominant.
   Falsify: ALIVE criterion fails. H=5.
D2 下行半方差占比溢价: Fri top decile of 60d downside share
   = sum(min(R,0)^2)/sum(R^2). Hypothesis: downside-risk concentration earns
   a premium distinct from vol level (58低波) and MAX (316).
   Falsify: ALIVE criterion fails. H=5.
D3 量价吸收: daily event V>=2x mean(V prior20) AND |R_t|<=1% AND 20d ret<0,
   not sealed limit either way. Hypothesis: heavy volume with no price move
   after a decline = absorption/accumulation, not distribution (generic 放量
   chasing was falsified; price-flat condition is the new part).
   Falsify: ALIVE criterion fails. H=10.
Trials: 3 directions x 1 frozen grid each (x3 costs reported) = 3.
Rolling OOS: rule frozen, no refit; report 2024/2025/2026 single-year terminals
as pseudo-OOS years. Bootstrap: weekly log-ret resample 1000 (seed 496) for
terminal p10/p50/p90.
"""
import hashlib, os
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, Hh, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")
print("TRIALS 3 directions x 1 frozen grid (x3 costs reported), no tuning")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(Hh), Hh, Cf); Lf = np.where(np.isfinite(L), L, Cf)
Of = np.where(np.isfinite(O) & (O > 0), O, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
nhist = np.cumsum(traded, 0)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0)
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")
print(f"FUNNEL main={int(main.sum())} elig_stockdays_window={int(elig[S:E+1].sum())}")

# 472 canonical PIT benchmark: elig_b[t]=main & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3 & valid[t]
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid)
elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt_b = elig_b.sum(axis=1)
mret = np.where(cnt_b > 0, np.where(elig_b, R, 0).sum(axis=1)/np.maximum(cnt_b, 1), 0.0)

buyable = np.zeros_like(traded)
gap = np.zeros_like(C); gap[1:] = Of[1:]/Cf[:-1]-1
buyable[1:] = traded[1:] & (gap[1:] < 0.095) & ~luS[1:]

fridays = set()
for t in range(S, E):
    if pd.Timestamp(days[t]).isocalendar()[:2] != pd.Timestamp(days[t+1]).isocalendar()[:2]:
        fridays.add(t)

def cohorts_from_signal(sig, hold, fri_only=False):
    out = []
    for t in range(S, E):
        if fri_only and t not in fridays:
            continue
        idx = np.where(sig[t] & elig[t] & buyable[t+1])[0]
        if len(idx) and t+1+hold-1 <= E:
            out.append((t+1, idx))
    return out

def run_cohorts(cohorts, hold):
    gross = np.zeros(E-S+1); drag = np.zeros(E-S+1); ntr = 0; trade_rets = []
    for e, idx in cohorts:
        w = 1.0/(hold*len(idx))
        for i in idx:
            x = e+hold-1; ext = 0
            while x < E and dnS[x, i] and ext < 5:
                x += 1; ext += 1
            gross[e-S] += w*(Cf[e, i]/Of[e, i]-1)
            if x > e:
                gross[e+1-S:x+1-S] += w*Rc[e+1:x+1, i]
            drag[x-S] += w; ntr += 1
            trade_rets.append(Cf[x, i]/Of[e, i]-1)
    return gross, drag, ntr, np.array(trade_rets)

wk_key = pd.factorize([pd.Timestamp(days[t]).isocalendar()[:2] for t in range(S, E+1)])[0]
def weekly(daily):
    s = pd.Series(np.log1p(np.clip(daily, -0.99, None)))
    return s.groupby(wk_key).sum().values
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return float("nan")
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def seg_term(daily, a, b):
    idx = [t-S for t in range(S, E+1) if a <= days[t] <= b]
    return float(np.prod(1+daily[idx])) if idx else float("nan")
def maxdd(daily):
    eq = np.cumprod(1+daily); return float((eq/np.maximum.accumulate(eq)-1).min())

bench_daily = mret[S:E+1]
bench_term = float(np.prod(1+bench_daily))
print(f"BENCH472 canon_PIT_EW gross_term={bench_term:.4f} maxdd={maxdd(bench_daily):.4f} "
      f"seg21_23={seg_term(bench_daily,'2021-01-01','2023-12-31'):.4f} "
      f"seg24_26={seg_term(bench_daily,'2024-01-01','2026-12-31'):.4f} "
      f"weekly_t={tstat(weekly(bench_daily)):.3f} (472: gross1.3380, 0.5%cost1.2434)")

# ---- signals ----
# D1 overnight minus intraday, 20d sums (only where traded & not bad)
with np.errstate(invalid="ignore", divide="ignore"):
    on = np.zeros_like(C); on[1:] = np.log(Of[1:]/Cf[:-1])
    intra = np.log(Cf/Of)
ok = traded & ~bad & (Of > 0)
on = np.where(ok & np.isfinite(on), on, 0.0); intra = np.where(ok & np.isfinite(intra), intra, 0.0)
score1 = rsum(on - intra, 20)
nok20 = rsum(ok, 20)
sig1 = np.zeros_like(elig)
for t in fridays:
    idx = np.where(elig[t] & (nok20[t] >= 18) & np.isfinite(score1[t]))[0]
    if len(idx) < 300: continue
    thr = np.quantile(score1[t, idx], 0.90)
    sig1[t, idx[score1[t, idx] >= thr]] = True

# D2 downside semivariance share 60d
down2 = np.where(Rc < 0, Rc**2, 0.0); tot2 = Rc**2
share2 = np.full_like(C, np.nan)
num = rsum(np.where(traded, down2, 0.0), 60); den = rsum(np.where(traded, tot2, 0.0), 60)
nok60 = rsum(traded, 60)
with np.errstate(invalid="ignore", divide="ignore"):
    share2 = np.where((den > 0) & (nok60 >= 50), num/np.maximum(den, 1e-12), np.nan)
sig2 = np.zeros_like(elig)
for t in fridays:
    idx = np.where(elig[t] & np.isfinite(share2[t]))[0]
    if len(idx) < 300: continue
    thr = np.quantile(share2[t, idx], 0.90)
    sig2[t, idx[share2[t, idx] >= thr]] = True

# D3 absorption event
csV = np.cumsum(np.nan_to_num(V), 0)
v20prior = np.full_like(C, np.nan)
v20prior[20:] = (csV[19:-1]-np.vstack([np.zeros((1, N)), csV[:-21]]))/20
sig3 = (np.nan_to_num(V) >= 2.0*v20prior) & (v20prior > 0) & (np.abs(Rc) <= 0.01) \
       & (r20 < 0) & ~luS & ~dnS

print(f"FUNNEL sig1={int(sig1.sum())} sig2={int(sig2.sum())} sig3_raw={int(sig3.sum())} fridays={len(fridays)}")
for name, sig, hold, fri in [("D1_overnight_minus_intraday_topdecile_H5", sig1, 5, True),
                             ("D2_downside_semivar_share_topdecile_H5", sig2, 5, True),
                             ("D3_volume_absorption_event_H10", sig3, 10, False)]:
    cohorts = cohorts_from_signal(sig, hold, fri)
    gross, drag, ntr, trets = run_cohorts(cohorts, hold)
    print(f"\n== {name} cohorts={len(cohorts)} trades={ntr} "
          f"cohort_size_med={np.median([len(c[1]) for c in cohorts]):.0f} "
          f"trade_gross_mean={trets.mean():.4f} median={np.median(trets):.4f} win={(trets>0).mean():.4f}")
    rand_terms = {c: [] for c in (0.0025, 0.005, 0.01)}; rand_wk = []
    for seed in range(30):
        rng = np.random.default_rng(496000+seed); rc = []
        for e, idx in cohorts:
            pool = np.where(elig[e-1] & buyable[e])[0]
            rc.append((e, rng.choice(pool, min(len(idx), len(pool)), replace=False)))
        rg, rd, _, _ = run_cohorts(rc, hold)
        for c in rand_terms: rand_terms[c].append(np.prod(1+rg-rd*c))
        rand_wk.append(weekly(rg-rd*0.005))
    rand_wk_mean = np.mean(rand_wk, axis=0)
    for c in (0.0025, 0.005, 0.01):
        net = gross-drag*c; rt = np.array(rand_terms[c])
        print(f" cost={c} term={np.prod(1+net):.4f} maxdd={maxdd(net):.4f} "
              f"seg21_23={seg_term(net,'2021-01-01','2023-12-31'):.4f} seg24_26={seg_term(net,'2024-01-01','2026-12-31'):.4f} "
              f"rand_term_med={np.median(rt):.4f} p10={np.percentile(rt,10):.4f} p90={np.percentile(rt,90):.4f}")
    net5 = gross-drag*0.005; wk = weekly(net5); bwk = weekly(bench_daily)
    yrs = {y: round(seg_term(net5, f"{y}-01-01", f"{y}-12-31"), 4) for y in range(2021, 2027)}
    print(f" weekly n={len(wk)} t_vs0={tstat(wk):.3f} t_vs_bench={tstat(wk-bwk):.3f} t_vs_random={tstat(wk-rand_wk_mean):.3f}")
    print(f" yearly_0.5pct {yrs}")
    print(f" rolling_pseudoOOS_frozen_rule y2024={yrs[2024]} y2025={yrs[2025]} y2026={yrs[2026]}")
    rng = np.random.default_rng(496)
    boot = np.exp(np.array([rng.choice(wk, len(wk), replace=True).sum() for _ in range(1000)]))
    print(f" bootstrap_weekly1000 term_p10={np.percentile(boot,10):.4f} p50={np.percentile(boot,50):.4f} p90={np.percentile(boot,90):.4f}")
    alive = (tstat(wk-rand_wk_mean) > 2 and seg_term(net5,'2021-01-01','2023-12-31') > 1
             and seg_term(net5,'2024-01-01','2026-12-31') > 1 and np.prod(1+net5) > 1.2434)
    print(f" VERDICT {'ALIVE' if alive else 'DEAD'} (frozen criterion; 正式过线另需终值中位>=2)")
print("\nDONE 3 directions, no tuning, no retry")
