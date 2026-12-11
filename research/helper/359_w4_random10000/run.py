#!/usr/bin/env python3
"""359: W4 random baseline extended to 10000 draws; percentile of W4 terminal.

Same method as helper-280 W4 placebo (1000 draws), extended to 10000:
  W4: t-1 limit-up (>=9.5%), t-2 not limit-up, rp60<=0.5, main board,
      PIT non-ST at t-1, prev close>=3, entry t open with open/prevclose
      in [0.96,0.97], exit close en+1 (defer missing/limit-down), single
      stock 10000 yuan, 100-share lot, sequential (free day = exit+1).
  Random A (eligibility-matched): same entry-day set; draw one random
      main/PIT-non-ST/prev>=3/valid(t-1) stock with finite open and gap
      in (-9.5%,+9.5%); buy open, same exit/lot/sequential engine.
  Random B (shape-matched): same, but drawn stock must also open in the
      [0.96,0.97] low-open band that day, excluding true W4 candidates.
Candidate-count structure: W4 is single-stock; on entry day t there are
K_t true candidates (247 signals / 186 days) and the baseline picks one
uniformly. Drawing K_t random stocks then picking one uniformly is
distributionally identical to drawing one, so each random arm draws one
per entry day (280 method); entry-day set, K_t scarcity rhythm, free-day
skipping, lot filter, exit deferral and costs are identical. Only the
identity of the picked stock is randomised.
Baseline W4 itself is also drawn 10000 times (pick among true candidates).
Percentile headline: share of 10000 random terminals below the W4 median
terminal; also one-sided p=(1+#random>=W4med)/10001, per-draw percentiles
of all 10000 W4 draws, and pairwise P(random>=W4 draw).
Segments 2021-23 / 2024-26: independent restarts (entry days restricted),
10000 draws per arm per segment. Yearly: continuous full-run factor by
entry year (0.5%). Weekly t: all calendar weeks in window, strategy log
return attributed to entry week, vs main-board EW weekly log return (280
EW definition); reported for median-terminal draw and as distribution
over draws. Costs 0.25/0.5/1% round-trip deducted per trade.
Vectorised over simulations; equivalence to 280 scalar two-pass engine:
pass-2 lot filter only drops f<=0 trades (next pass-1 entry is >= prev
exit+1, so pass-2 overlap never binds), free day advances on the pick
regardless of lot. Anchors vs 280 (1000 draws) printed for comparison.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (sha256 printed). Paper only.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]

for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(f"MANIFEST {f} sha256={h} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim_per_arm={NSIM} arms=baseline/A_eligibility/B_lowopen_band "
      f"segments_independent_restart=2 trials=1 fixed rule, no parameter search; "
      f"seeds baseline=359001 A=359002 B=359003 (segment seeds +100/+200)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (entry t<2026-11-30 as 241/280) days={e0-s0+1}")

H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

# EW bench as 280/241
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0

sig = {}; poolA = {}; poolB = {}
for t in range(2, T):
    if t < s0 or t >= e0:
        continue
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        op = O[t, cand] / Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep):
            sig[t] = keep.astype(int)
for t in sorted(sig):
    base_pool = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                         & np.isfinite(O[t]))[0]
    gap = O[t, base_pool] / Cf[t-1, base_pool] - 1
    poolA[t] = base_pool[(gap > -0.095) & (gap < 0.095)]
    band = base_pool[(gap >= -0.04) & (gap <= -0.03)]
    poolB[t] = np.array([i for i in band if i not in set(sig[t].tolist())], dtype=int)
nsig = sum(len(v) for v in sig.values())
Kt = np.array([len(sig[t]) for t in sorted(sig)])
print(f"W4 signals={nsig} entry_days={len(sig)} cand_per_day mean={Kt.mean():.3f} med={np.median(Kt):.0f} "
      f"max={Kt.max()} days_K1={int((Kt==1).sum())} "
      f"poolA_mean={np.mean([len(v) for v in poolA.values()]):.1f} poolA_min={min(len(v) for v in poolA.values())} "
      f"poolB_mean={np.mean([len(v) for v in poolB.values()]):.1f} poolB_min={min(len(v) for v in poolB.values())} "
      f"poolB_empty_days={sum(1 for v in poolB.values() if len(v)==0)}")

def prep(cand_by_day):
    """Per entry day: arrays exit_day, gross return, lot fraction, valid-exit mask."""
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en + 1, dtype=int)
        # defer while exit close missing or limit-down (280 exit_day)
        for _ in range(T):
            xc = np.minimum(x, T - 1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any():
                break
            x = np.where(bad, x + 1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T - 1)
        r = np.where(ok, C[xc, idx] / O[en, idx] - 1, 0.0)
        p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0), (10000.0 // (np.where(p > 0, p, np.nan) * 100)) * 100, 0)
        f = np.where(sh > 0, sh * p / 10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out

PREP = {"baseline": prep(sig), "A": prep(poolA), "B": prep(poolB)}
CAND = {"baseline": sig, "A": poolA, "B": poolB}
for lab in PREP:
    tot = sum(len(v[0]) for v in PREP[lab].values())
    inv = sum(int((~v[3]).sum()) for v in PREP[lab].values())
    f0 = sum(int((v[2] <= 0).sum()) for v in PREP[lab].values())
    print(f"PREP {lab}: cand_entries={tot} no_valid_exit={inv} lot_f0={f0}")

# calendar weeks over window
wk_key = {}
for t in range(s0, e0 + 1):
    y, m, dd = map(int, days[t].split("-"))
    wk_key[t] = date(y, m, dd).isocalendar()[:2]
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0 + 1):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1 + ew_r[s0:e0+1]))
ew_eq = np.cumprod(1 + ew_r[s0:e0+1]); ew_mdd = float((ew_eq / np.maximum.accumulate(ew_eq) - 1).min())
print(f"BENCH main-board EW (280 def) terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)}")

def simulate(arm, seed, entry_days, want_weekly=False, want_yearly=False):
    rng = np.random.default_rng(seed)
    n = NSIM
    free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3)); mdd = np.zeros((n, 3))
    ntr = np.zeros(n, dtype=int); picked = np.zeros(n, dtype=int); dropped_lot = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if want_weekly else None
    yr_log = np.zeros((n, 6)) if want_yearly else None  # 2021..2026, cost 0.5%
    for en in entry_days:
        idx = CAND[arm][en]
        if len(idx) == 0:
            continue
        x, r, f, ok = PREP[arm][en]
        j = rng.integers(len(idx), size=n)
        active = (en >= free) & ok[j]
        if not active.any():
            continue
        picked += active
        free = np.where(active, x[j] + 1, free)
        rec = active & (f[j] > 0)
        dropped_lot += active & (f[j] <= 0)
        if rec.any():
            fac = 1 + f[j][:, None] * (r[j][:, None] - COSTS[None, :])
            fac = np.where(rec[:, None], fac, 1.0)
            logterm += np.log(fac); eq *= fac
            peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq / peak - 1)
            ntr += rec
            if want_weekly:
                wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yearly:
                yr_log[:, yrs[en] - 2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, picked=picked,
                dropped_lot=dropped_lot, wk=wk, yr=np.exp(yr_log) if want_yearly else None)

def q(v, ps=(1, 5, 10, 25, 50, 75, 90, 95, 99)):
    v = np.asarray(v, float)
    return " ".join(f"p{p}={np.percentile(v, p):.4f}" for p in ps) + \
           f" mean={v.mean():.4f} sd={v.std(ddof=1):.4f} min={v.min():.4f} max={v.max():.4f}"

def pctile_report(base_term, rand_term, label):
    for ci in range(3):
        b, rr = base_term[:, ci], rand_term[:, ci]
        med = float(np.median(b)); ge = int((rr >= med).sum())
        srt = np.sort(rr)
        per_draw = 100.0 * np.searchsorted(srt, b, side="left") / len(rr)
        pair = float(np.mean(np.searchsorted(srt, b, side="left") / len(rr)))  # P(rand<b); P(rand>=b)=1-this approx
        print(f"PERCENTILE {label} cost={CLAB[ci]} W4med={med:.4f} pctile_in_random={100*np.mean(rr<med):.2f} "
              f"n_random_ge={ge}/{len(rr)} p_raw={ge/len(rr):.5f} p_plus1={(ge+1)/(len(rr)+1):.5f} "
              f"W4p10={np.percentile(b,10):.4f} pctile_of_W4p10={100*np.mean(rr<np.percentile(b,10)):.2f} "
              f"per_draw_pctile med={np.median(per_draw):.2f} p10={np.percentile(per_draw,10):.2f} "
              f"share_draws_pctile>=95={np.mean(per_draw>=95):.4f} share>=99={np.mean(per_draw>=99):.4f} "
              f"pairwise_P_random_ge_W4draw={1-pair:.5f}")

all_days = sorted(sig)
res = {}
for arm, seed in (("baseline", 359001), ("A", 359002), ("B", 359003)):
    res[arm] = simulate(arm, seed, all_days, want_weekly=True, want_yearly=True)
    o = res[arm]
    print(f"ARM {arm} nsim={NSIM} seed={seed} ntr med={np.median(o['ntr']):.0f} mean={o['ntr'].mean():.1f} "
          f"p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f} "
          f"picked_med={np.median(o['picked']):.0f} lot_dropped_mean={o['dropped_lot'].mean():.2f}")
    for ci in range(3):
        print(f"ARM {arm} cost={CLAB[ci]} FIN {q(o['term'][:,ci])} share>1={np.mean(o['term'][:,ci]>1):.4f} "
              f"share>2={np.mean(o['term'][:,ci]>2):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f} "
              f"MDDp10={np.percentile(o['mdd'][:,ci],10):.4f}")
for arm in ("A", "B"):
    pctile_report(res["baseline"]["term"], res[arm]["term"], f"W4_vs_random{arm}")

print("ANCHOR280 (1000 draws, cited): baseline med 5.2459/3.7182/1.8618 mdd05=-0.3312 ntr_med=150; "
      "placA med05=0.6493 p95=1.2427 p99=1.6882 max=2.2359 ge=0/1000; "
      "placB med05=0.6559 p95=1.9260 p99=2.9551 max=5.2259 ge=4/1000")

# segments: independent restarts
for si, (lab, yset) in enumerate((("2021-23", {2021, 2022, 2023}), ("2024-26", {2024, 2025, 2026}))):
    edays = [t for t in all_days if yrs[t] in yset]
    seg = {}
    for arm, seed in (("baseline", 359101), ("A", 359102), ("B", 359103)):
        seg[arm] = simulate(arm, seed + 100 * si, edays)
        o = seg[arm]
        print(f"SEGMENT {lab} independent arm={arm} entry_days={len(edays)} ntr_med={np.median(o['ntr']):.0f} "
              + " ".join(f"fin{CLAB[ci]}med={np.median(o['term'][:,ci]):.4f}" for ci in range(3))
              + f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
    for arm in ("A", "B"):
        pctile_report(seg["baseline"]["term"], seg[arm]["term"], f"SEG{lab}_W4_vs_random{arm}")

# yearly continuous factors (0.5%), percentile of W4 median yearly factor
for yi, y in enumerate(range(2021, 2027)):
    b = res["baseline"]["yr"][:, yi]
    line = f"YEARLY {y} cost=0.5% W4 factor med={np.median(b):.4f} p10={np.percentile(b,10):.4f} p90={np.percentile(b,90):.4f}"
    for arm in ("A", "B"):
        rr = res[arm]["yr"][:, yi]
        line += (f" | rand{arm} med={np.median(rr):.4f} W4med_pctile={100*np.mean(rr<np.median(b)):.1f} "
                 f"n_ge={int((rr>=np.median(b)).sum())}/{NSIM}")
    print(line)

# weekly t vs EW: distribution over draws + median-terminal draw
for arm in ("baseline", "A", "B"):
    diff = res[arm]["wk"] - ew_wk[None, :]
    ts = diff.mean(1) / (diff.std(1, ddof=1) / math.sqrt(len(weeks)))
    med_i = int(np.argsort(res[arm]["term"][:, 1])[NSIM // 2])
    t_med, p_med = stats.ttest_1samp(diff[med_i], 0)
    print(f"WEEKLY arm={arm} cost=0.5% weeks={len(weeks)} per-draw t vs EW: {q(ts, (10, 50, 90))} "
          f"share_t>1.96={np.mean(ts>1.96):.4f} median_terminal_draw mean_diff={diff[med_i].mean():.5f} "
          f"t={t_med:.2f} p={p_med:.4f}")
# W4 vs random weekly: median-terminal draws difference
for arm in ("A", "B"):
    bi = int(np.argsort(res["baseline"]["term"][:, 1])[NSIM // 2])
    ri = int(np.argsort(res[arm]["term"][:, 1])[NSIM // 2])
    dd_ = res["baseline"]["wk"][bi] - res[arm]["wk"][ri]
    tt, pp = stats.ttest_1samp(dd_, 0)
    print(f"WEEKLY W4med_draw minus random{arm}med_draw cost=0.5%: mean_diff={dd_.mean():.5f} t={tt:.2f} p={pp:.4f} weeks={len(weeks)}")

# event layer (all 247 signals)
ev = []
for en, idx in sig.items():
    x, r, f, ok = PREP["baseline"][en]
    ev += [float(rr) for rr, o in zip(r, ok) if o]
ev = np.array(ev)
print(f"EVENT n={len(ev)} mean={ev.mean():.4f} median={np.median(ev):.4f} win={np.mean(ev>0):.3f} "
      f"t={ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev))):.2f} net05_mean={ev.mean()-0.005:.4f}")

print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE percentile conditional on W4 rule as given (full-sample chosen; search across helper "
      "items not corrected), entry-day set and sequential engine; auction fill / slippage 未核实; "
      "no true rolling OOS (segments/yearly are within-sample splits). Paper only, no orders.")
