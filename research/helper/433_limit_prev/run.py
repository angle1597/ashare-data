#!/usr/bin/env python3
"""433: W4 prior-day (t-1) limit-up type stratification: one-word / turnover / tail-board proxy.
W4 frozen (same as 421): t-1 limit-up (valid & R>=9.5%), no LU t-2, main board,
valid t-1, PIT non-ST t-1, close t-1>=3, rp60(t-1)<=0.5, entry t open with
open/prevclose in [0.96,0.97]; exit en+1 close (T+1 earliest), deferred while
exit day has no price or is sealed limit-down (valid & R<=-9.5%). Single-stock
sequential, 10000 CNY, 100-share lot fill fraction, free=exit_day+1, uniform
pick among same-day candidates (common uniform stream, paired across arms).
Costs 0.25/0.5/1% round-trip on filled fraction. Entry 2021-01-04..2026-11-30
(t<2026-11-30), panel to 2026-12-08 only serves deferred exits. Paper only.

Type classification on t-1 (frozen before looking at returns by layer; only
layer counts/feature distributions were inspected to set proxy thresholds):
  limit-price proxy lim = round(prevclose*1.10, 2); sealed-close proxy:
  R>=9.5% and C/lim-1 >= -0.5% (rounding/adjustment tolerance).
  YIZI (one-word): (H-L)/prevclose <= 0.1% and O >= 0.999*C  [O=H=L=limit proxy]
  HUANSHOU (turnover board): not YIZI, L < 0.999*C (opened intraday below the
    sealed close) and sealed-close proxy holds.
  RESIDUAL: anything else (reported, never dropped silently).
  TAIL_PROXY (subset of HUANSHOU, DAILY PROXY ONLY, first-seal time unverified
    - no minute panel covering the 247 signals locally): open_gap<=2% and
    amplitude (H-L)/prevclose >=8% and vol_ratio5 = V[t-1]/median(V[t-6:t-1])
    >=2.0. Rationale: low open + wide range + volume surge = long climb to the
    board, consistent with (not proof of) a late first seal. An early fast
    seal after a low open has the same daily footprint: misclassification is
    expected and unquantified.
  HUAN_NONTAIL = HUANSHOU minus TAIL_PROXY.
  Sensitivity (event layer only): TAIL_STRICT open_gap<=0 & amp>=10% & volr>=3;
  STRONG_OPEN open_gap>=7% (near-limit open, subset of HUANSHOU unless YIZI).
Arms (candidate filter per arm, same uniform stream): BASE, YIZI, HUANSHOU,
TAIL_PROXY, HUAN_NONTAIL, EXCL_TAIL (=BASE minus TAIL_PROXY).
Anchor: BASE with 421 draws (integers, seed=399000, NSIM=5000) must reproduce
421 A_close 0.5% terminal median 3.6525.
Primary family for multiplicity: event net05 mean tests of HUANSHOU/TAIL_PROXY/
HUAN_NONTAIL/EXCL_TAIL + Welch TAIL_PROXY vs HUAN_NONTAIL = 5 tests,
Bonferroni alpha=0.01. YIZI n is expected tiny: no test.
"""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
turn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=False)["turn"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} data_cutoff={days[-1]}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf - L60) / (H60 - L60)

stages = dict.fromkeys(["lu_prev", "no_lu_prev2", "main_valid_nonST_price3", "rp60_le05", "open_band_096_097"], 0)
sig = {}
for t in range(max(2, s0), e0):
    a = LU[t - 1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t - 2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t - 1] & ~ISST[t - 1] & (Cf[t - 1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5); stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand] / Cf[t - 1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]; stages["open_band_096_097"] += int(len(keep))
        if len(keep): sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()) +
      f" signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}")

# ---- per-signal exit (en+1 close, deferral) + t-1 type features ----
rows = []  # one per signal
for en in sorted(sig):
    for j in sig[en]:
        buy = O[en, j]; x = en + 1
        while x < T and (not np.isfinite(C[x, j]) or (valid[x, j] and R[x, j] <= -0.095)): x += 1
        ok = x < T and np.isfinite(C[min(x, T - 1), j]) and x > en
        r = C[x, j] / buy - 1 if ok else np.nan
        sh = (10000.0 // (buy * 100)) * 100 if np.isfinite(buy) and buy > 0 else 0
        fill = sh * buy / 10000.0 if sh > 0 else 0.0
        p = en - 1; prev = Cf[p - 1, j]; lim = round(prev * 1.10, 2)
        vol_hist = V[p - 5:p, j]; vol_hist = vol_hist[np.isfinite(vol_hist) & (vol_hist > 0)]
        volr = V[p, j] / np.median(vol_hist) if len(vol_hist) >= 3 and np.isfinite(V[p, j]) else np.nan
        rows.append(dict(en=en, j=int(j), day=days[en], sym=syms[j], yr=int(yrs[en]),
                         x=int(x), r=r, fill=fill, ok=bool(ok), buy=buy,
                         prev=prev, lim=lim, o=O[p, j], h=H[p, j], l=L[p, j], c=C[p, j],
                         open_gap=O[p, j] / prev - 1, amp=(H[p, j] - L[p, j]) / prev,
                         volr=volr, turn=turn[p, j], c_dev=C[p, j] / lim - 1,
                         l_dev=L[p, j] / lim - 1, o_dev=O[p, j] / lim - 1))
df = pd.DataFrame(rows)
df["sealed"] = df.c_dev >= -0.005
df["yizi"] = (df.amp <= 0.001) & (df.o >= 0.999 * df.c)
df["huanshou"] = (~df.yizi) & (df.l < 0.999 * df.c) & df.sealed
df["residual"] = ~(df.yizi | df.huanshou)
df["tail_proxy"] = df.huanshou & (df.open_gap <= 0.02) & (df.amp >= 0.08) & (df.volr >= 2.0)
df["huan_nontail"] = df.huanshou & ~df.tail_proxy
df["tail_strict"] = df.huanshou & (df.open_gap <= 0) & (df.amp >= 0.10) & (df.volr >= 3.0)
df["strong_open"] = df.open_gap >= 0.07
df["layer"] = np.where(df.yizi, "YIZI", np.where(df.huanshou, "HUANSHOU", "RESIDUAL"))
print(f"EXIT ok={int(df.ok.sum())}/{len(df)} defer_days_total={int((df.x-df.en-1)[df.ok].sum())} "
      f"volr_missing={int(df.volr.isna().sum())} sealed_proxy={int(df.sealed.sum())}/{len(df)}")
for lab, m in [("YIZI", df.yizi), ("HUANSHOU", df.huanshou), ("RESIDUAL", df.residual),
               ("TAIL_PROXY", df.tail_proxy), ("HUAN_NONTAIL", df.huan_nontail),
               ("TAIL_STRICT", df.tail_strict), ("STRONG_OPEN", df.strong_open)]:
    sub = df[m]
    if len(sub):
        print(f"CLASS {lab} n={len(sub)} share={len(sub)/len(df):.4f} days={sub.en.nunique()} "
              f"open_gap_med={sub.open_gap.median():+.4f} amp_med={sub.amp.median():.4f} "
              f"volr_med={sub.volr.median():.3f} turn_med={sub.turn.median():.3f} "
              f"c_dev_min={sub.c_dev.min():+.4f} by_year={ {int(y): int((sub.yr==y).sum()) for y in range(2021,2027)} }")
    else:
        print(f"CLASS {lab} n=0 share=0.0000")
print("YIZI_DETAIL " + "; ".join(
    f"{r.day} {r.sym} prev={r.prev:.2f} lim={r.lim:.2f} O={r.o:.2f} H={r.h:.2f} L={r.l:.2f} C={r.c:.2f} r={r.r:+.4f}"
    for r in df[df.yizi].itertuples()) if df.yizi.any() else "YIZI_DETAIL none")
if df.residual.any():
    print("RESIDUAL_DETAIL " + "; ".join(
        f"{r.day} {r.sym} c_dev={r.c_dev:+.4f} amp={r.amp:.4f} r={r.r:+.4f}" for r in df[df.residual].itertuples()))

# ---- event layer + contribution ----
def event(lab, m):
    sub = df[m & df.ok]; ev = sub.r.to_numpy(); net = ev - 0.005
    if len(ev) == 0:
        print(f"EVENT {lab} n=0"); return sub
    tt = net.mean() / (net.std(ddof=1) / math.sqrt(len(net))) if len(net) > 1 and net.std(ddof=1) > 0 else float("nan")
    pv = 2 * stats.t.sf(abs(tt), len(net) - 1) if np.isfinite(tt) else float("nan")
    seg = {}
    for slab, sm in [("2021-23", sub.yr <= 2023), ("2024-26", sub.yr >= 2024)]:
        s = sub[sm]; seg[slab] = (len(s), (s.r - 0.005).mean() if len(s) else float("nan"))
    print(f"EVENT {lab} n={len(ev)} mean_gross={ev.mean():+.4f} median_gross={np.median(ev):+.4f} "
          f"win_gross={np.mean(ev>0):.3f} net05_mean={net.mean():+.4f} t_net05={tt:.2f} p_net05={pv:.4f} "
          f"p10={np.percentile(ev,10):+.4f} p90={np.percentile(ev,90):+.4f} "
          f"seg2021-23 net05={seg['2021-23'][1]:+.4f}(n={seg['2021-23'][0]}) "
          f"seg2024-26 net05={seg['2024-26'][1]:+.4f}(n={seg['2024-26'][0]}) "
          + " ".join(f"{y}:net05={(sub[sub.yr==y].r-0.005).mean():+.4f}(n={int((sub.yr==y).sum())})"
                     if (sub.yr == y).any() else f"{y}:n=0" for y in range(2021, 2027)))
    return sub

LAYERS = [("BASE", np.ones(len(df), bool)), ("YIZI", df.yizi.to_numpy()),
          ("HUANSHOU", df.huanshou.to_numpy()), ("RESIDUAL", df.residual.to_numpy()),
          ("TAIL_PROXY", df.tail_proxy.to_numpy()), ("HUAN_NONTAIL", df.huan_nontail.to_numpy()),
          ("EXCL_TAIL", (~df.tail_proxy).to_numpy()),
          ("TAIL_STRICT", df.tail_strict.to_numpy()), ("STRONG_OPEN", df.strong_open.to_numpy())]
subs = {lab: event(lab, m) for lab, m in LAYERS}
tot_gross = df[df.ok].r.sum(); tot_net = (df[df.ok].r - 0.005).sum()
print(f"CONTRIB_TOTAL gross_sum={tot_gross:+.4f} net05_sum={tot_net:+.4f} n={int(df.ok.sum())}")
for lab in ["YIZI", "HUANSHOU", "RESIDUAL", "TAIL_PROXY", "HUAN_NONTAIL", "EXCL_TAIL"]:
    s = subs[lab]
    print(f"CONTRIB {lab} n_share={len(s)/len(df):.4f} gross_sum={s.r.sum():+.4f} "
          f"gross_share={s.r.sum()/tot_gross:+.4f} net05_sum={(s.r-0.005).sum():+.4f} "
          f"net05_share={(s.r-0.005).sum()/tot_net:+.4f}")

# ---- group tests ----
a = (subs["TAIL_PROXY"].r - 0.005).to_numpy(); b = (subs["HUAN_NONTAIL"].r - 0.005).to_numpy()
tw, pw = stats.ttest_ind(a, b, equal_var=False)
groups = [g for g in [a, b] if len(g) > 1]
fa, pa = stats.f_oneway(*groups); kw, pk = stats.kruskal(*groups)
print(f"TEST welch_TAIL_vs_NONTAIL diff_net05={a.mean()-b.mean():+.4f} t={tw:.2f} p={pw:.4f} "
      f"anova_F={fa:.3f} p={pa:.4f} kruskal_H={kw:.3f} p={pk:.4f} "
      f"primary_family=5 bonferroni_alpha=0.0100")

# ---- sequential single-stock simulation, common uniform stream ----
ARMS = ["BASE", "YIZI", "HUANSHOU", "TAIL_PROXY", "HUAN_NONTAIL", "EXCL_TAIL"]
arm_mask = {"BASE": np.ones(len(df), bool), "YIZI": df.yizi.to_numpy(),
            "HUANSHOU": df.huanshou.to_numpy(), "TAIL_PROXY": df.tail_proxy.to_numpy(),
            "HUAN_NONTAIL": df.huan_nontail.to_numpy(), "EXCL_TAIL": (~df.tail_proxy).to_numpy()}
by_day = {en: df[df.en == en] for en in sorted(sig)}
rng = np.random.default_rng(433001)
UNI = {en: rng.random(NSIM) for en in sorted(sig)}
# EW bench + weeks (421 calibre)
elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0); ew_r[0] = 0
eq_ew = np.cumprod(1 + ew_r[s0:e0 + 1])
print(f"BENCH_EW full terminal={eq_ew[-1]:.4f} mdd={(eq_ew/np.maximum.accumulate(eq_ew)-1).min():.4f} window={days[s0]}..{days[e0]}")
wk_key = {t: date(*map(int, days[t].split("-"))).isocalendar()[:2] for t in range(s0, T)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0 + 1): ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
AR = np.arange(NSIM)

def simulate(arm, day_list, weekly=False, uni=None, nsim=None):
    nsim = NSIM if nsim is None else nsim
    free = np.full(nsim, day_list[0] if day_list else s0, dtype=int)
    eq = np.ones((nsim, 3)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim, dtype=int)
    wk = np.zeros((nsim, len(weeks))) if weekly else None
    mask_all = arm_mask[arm]
    for en in day_list:
        if en not in by_day: continue
        sub = by_day[en]; m = mask_all[sub.index.to_numpy()] & sub.ok.to_numpy()
        cand = sub[m]
        if len(cand) == 0: continue
        if uni is not None:  # anchor mode: integer draws over BASE candidates
            j = uni[en]
        else:
            j = np.minimum((UNI[en] * len(cand)).astype(int), len(cand) - 1)
        x = cand.x.to_numpy()[j]; r = cand.r.to_numpy()[j]; f = cand.fill.to_numpy()[j]
        active = en >= free
        if not active.any(): continue
        free = np.where(active, x + 1, free); rec = active & (f > 0)
        if rec.any():
            fac = np.where(rec[:, None], 1 + f[:, None] * (r[:, None] - COSTS[None, :]), 1.0)
            eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq / peak - 1); ntr += rec
            if weekly:
                widx = np.array([wk_idx[wk_key[min(int(v), T - 1)]] for v in x])
                np.add.at(wk, (AR, widx), np.where(rec, np.log(fac[:, 1]), 0.0))
    return dict(term=eq, mdd=mdd, ntr=ntr, wk=wk)

def q3(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"

# anchor vs 421
rng_a = np.random.default_rng(399000)
DRAW_A = {t: rng_a.integers(len(sig[t]), size=5000) for t in sorted(sig)}
anc = simulate("BASE", [t for t in range(s0, e0) if t in sig], uni=DRAW_A, nsim=5000)
print(f"ANCHOR421 BASE integers seed=399000 NSIM=5000 fin0.25% med={np.median(anc['term'][:,0]):.4f} "
      f"fin0.5% med={np.median(anc['term'][:,1]):.4f} fin1% med={np.median(anc['term'][:,2]):.4f} "
      f"MDDmed05={np.median(anc['mdd'][:,1]):.4f} ntr_med={np.median(anc['ntr']):.0f} "
      f"(421 A_close: 5.1540/3.6525/1.8287 MDD -0.3312 ntr 150)")

res = {}
for arm in ARMS:
    o = simulate(arm, [t for t in range(s0, e0) if t in sig], weekly=True); res[arm] = o
    diff = o["wk"] - ew_wk[None, :]; ts = diff.mean(1) / (diff.std(1, ddof=1) / math.sqrt(len(weeks)))
    print(f"FULL {arm} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} ntr_p90={np.percentile(o['ntr'],90):.0f} "
          + " ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])} share>1={np.mean(o['term'][:,i]>1):.3f}" for i in range(3))
          + f" MDDmed05={np.median(o['mdd'][:,1]):.4f} MDDp10_05={np.percentile(o['mdd'][:,1],10):.4f} "
            f"weekly_t_vs_EW_med={np.median(ts):.2f} weeks={len(weeks)}")
for arm in ARMS[1:]:
    ld = np.log(res[arm]["term"][:, 1]) - np.log(res["BASE"]["term"][:, 1])
    wd = res[arm]["wk"].mean(0) - res["BASE"]["wk"].mean(0)
    tstat, pv = stats.ttest_1samp(wd, 0)
    print(f"PAIRED {arm}_vs_BASE @0.5% logterm_diff med={np.median(ld):+.4f} p10={np.percentile(ld,10):+.4f} "
          f"p90={np.percentile(ld,90):+.4f} share_better={np.mean(ld>0):.3f} weekly_meandiff={wd.mean():+.5f} "
          f"weekly_t={tstat:.2f} p={pv:.4f}")
for lab, a_, b_ in (("2021-23", s0, max(i for i in range(T) if days[i] <= "2023-12-29")),
                    ("2024-26", min(i for i in range(T) if yrs[i] == 2024), e0)):
    for arm in ARMS:
        o = simulate(arm, [t for t in range(a_, b_) if t in sig])
        print(f"SEGMENT {lab} {arm} ntr_med={np.median(o['ntr']):.0f} "
              + " ".join(f"fin{CLAB[i]} {q3(o['term'][:,i])}" for i in range(3))
              + f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for y in range(2021, 2027):
    dl = [t for t in range(s0, e0) if yrs[t] == y and t in sig]
    for arm in ARMS:
        o = simulate(arm, dl)
        print(f"YEAR {y} {arm} ntr_med={np.median(o['ntr']):.0f} fin0.5% {q3(o['term'][:,1])} fin1% med={np.median(o['term'][:,2]):.4f}")

best = df[df.ok].nlargest(10, "r"); worst = df[df.ok].nsmallest(10, "r")
for lab, part in [("BEST10", best), ("WORST10", worst)]:
    print(lab + " " + "; ".join(
        f"{r.day} {r.sym} {r.layer}{' /TAIL' if r.tail_proxy else ''} r={r.r:+.4f} open_gap={r.open_gap:+.3f} amp={r.amp:.3f} volr={r.volr:.2f}"
        for r in part.itertuples()))
print(f"TRIALS 6 arms x 3 costs = 18 cells + segments/years/paired/weekly (same 6 arms) + "
      f"9 event layers + 2 sensitivity layers (TAIL_STRICT/STRONG_OPEN event only); "
      f"primary family 5 tests Bonferroni alpha=0.0100; NSIM={NSIM} common uniform seed=433001; no threshold search on returns")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE tail-board first-seal time unverified: no minute panel covering the 247 signals locally; "
      "TAIL_PROXY is a daily proxy (low open + wide amplitude + vol_ratio5>=2), early fast seals share the same footprint, "
      "misclassification unquantified; limit-price/sealed proxies use round(prevclose*1.10,2) with -0.5% tolerance "
      "(adjusted prices may shift the true limit); auction open fill at 0.96-0.97 band slippage/queue unverified; "
      "same-day candidates correlated, event t optimistic; single-layer arms cut trade count, read terminal with event layer; "
      "2026 partial to 2026-11-30 entry. Paper only.")
