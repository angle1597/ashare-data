#!/usr/bin/env python3
"""925: W4 fund capacity. Position per trade <= 2%/5% of entry-day estimated
turnover (amount_est = V*100*C_entry; panel V is in lots/手, verified vs
data-3y amount on 2025-06-03 below; estimate, unverified for full period -
panel cache_full5_v2.npz has OCHLV only, no amount; local data-3y amount
starts 2023-12-12 so cannot cover 2021-2023). Excess stays idle cash (0%).
Capital 1e6/5e6/2e7 CNY, roundtrip cost 0.5% on position (0.25%/1% also
printed for P2 table). W4 verbatim 911/116: prev-day LU R>=0.095, no LU
prior 2nd day, main-board valid non-ST price>=3, rp60(t-1)<=0.5, open band
[0.96,0.97]; buy open t, sell close t+1 (defer past limit-down/invalid),
single stock sequential, 30 seeds random pick among same-day signals,
capital compounds (position cap vs current equity). Entry-day turnover is
ex-post (full-day amount unknown at open) - capacity proxy only.
trials: 3 capitals x 2 caps = 6 scenarios + unconstrained baseline, no
parameter search. Paper only."""
import os, hashlib, gzip, csv
from collections import Counter
from datetime import date
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
EXP = {"cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
       "bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print(f"MANIFEST {os.path.basename(f)} sha256={h} match_original={h == EXP[os.path.basename(f)]}")
    assert h == EXP[os.path.basename(f)]
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} keys={sorted(d.files)}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
sig = {}
for t in range(max(2, s0), e0):
    a = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = keep.astype(int)
total = sum(len(v) for v in sig.values())
yc = Counter()
for t, idx in sig.items(): yc[days[t][:4]] += len(idx)
print(f"ANCHOR signals={total} days={len(sig)} orig=247/186 match={total==247 and len(sig)==186}")
assert total == 247 and len(sig) == 186
print(f"ANCHOR yearly={[yc[str(y)] for y in range(2021,2027)]} orig=[27,64,12,33,26,85]")
assert [yc[str(y)] for y in range(2021,2027)] == [27,64,12,33,26,85]
weeks = {(date.fromisoformat(days[t]).isocalendar()[0],
          date.fromisoformat(days[t]).isocalendar()[1]) for t in sig}
print(f"SAMPLE signals={total} signal_days={len(sig)} independent_iso_weeks={len(weeks)} "
      f"entry_window={days[s0]}..{days[e0-1]}")

# --- amount estimate validation vs local data-3y (amount from 2023-12-12) ---
amt_est = V * 100.0 * C  # V in lots (手); x100 = shares; x close = est turnover CNY
chk_day = "2025-06-03"; tc = days.index(chk_day); sym_i = {s: i for i, s in enumerate(syms)}
ratios = []
p3y = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
if os.path.exists(p3y):
    with gzip.open(p3y, 'rt') as fh:
        for row in csv.DictReader(fh):
            if row['date'] > chk_day: break
            if row['date'] == chk_day and row['amount'] and row['symbol'] in sym_i:
                est = amt_est[tc, sym_i[row['symbol']]]
                if np.isfinite(est) and est > 0:
                    ratios.append(float(row['amount']) / est)
ratios = np.array(ratios)
print(f"AMOUNT_EST amount_est=V*100*C_entry (estimate, unverified full period) "
      f"check_day={chk_day} n={len(ratios)} median_amount_over_est="
      f"{np.median(ratios):.4f} p10={np.percentile(ratios,10):.4f} p90={np.percentile(ratios,90):.4f} "
      f"source=data-3y amount (2023-12-12.. only, cannot cover 2021-2023)")
sig_amt = np.array([amt_est[t, i] for t, idx in sig.items() for i in idx], float)
sig_amt = sig_amt[np.isfinite(sig_amt)]
print(f"SIGNAL_AMOUNT_EST n={len(sig_amt)}/{total} median={np.median(sig_amt):.0f} "
      f"p10={np.percentile(sig_amt,10):.0f} p25={np.percentile(sig_amt,25):.0f} "
      f"p75={np.percentile(sig_amt,75):.0f} p90={np.percentile(sig_amt,90):.0f} CNY")

def exit_next_close(en, i):
    x = en + 1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def run(cap0, cap_frac, cost=0.005, seeds=range(30)):
    """cap_frac=None -> unconstrained (full equity). Position=min(equity,
    cap_frac*amt_est[entry]); idle excess earns 0. Lot rounding ignored
    (capital>=1e6, note in report)."""
    out = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        eq = float(cap0); free = s0; trades = []
        for en in sorted(sig):
            if en < free or en >= e0: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_next_close(en, i)
            if x is None or x <= en: continue
            r = float(C[x, i] / O[en, i] - 1)
            amt = float(amt_est[en, i])
            pos = eq if cap_frac is None else min(eq, cap_frac * amt)
            f = pos / eq if eq > 0 else 0.0
            trades.append(dict(en=en, yr=int(days[en][:4]), r=r, f=f, amt=amt,
                               restricted=int(f < 0.999)))
            eq *= (1 + f * (r - cost)); free = x + 1
        out.append(dict(term=eq / cap0, trades=trades))
    return out

def summ(label, runs):
    terms = np.array([r['term'] for r in runs])
    med_i = int(np.argsort(terms)[15]); tr = runs[med_i]['trades']
    # max drawdown on trade-step equity (median seed)
    eqs = np.cumprod([1.0] + [1 + t['f'] * (t['r'] - COST) for t in tr])
    mdd = float(np.min(eqs / np.maximum.accumulate(eqs) - 1))
    seg = {}
    for nm, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
        vals = [float(np.prod([1 + t['f'] * (t['r'] - COST) for t in r['trades'] if m(t['yr'])]))
                if any(m(t['yr']) for t in r['trades']) else np.nan for r in runs]
        seg[nm] = float(np.nanmedian(vals))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1 + t['f'] * (t['r'] - COST) for t in r['trades'] if t['yr'] == y]))
                if any(t['yr'] == y for t in r['trades']) else np.nan for r in runs]
        yr[y] = float(np.nanmedian(vals))
    restr = np.array([np.mean([t['restricted'] for t in r['trades']]) for r in runs])
    favg = np.array([np.mean([t['f'] for t in r['trades']]) for r in runs])
    ntr = np.array([len(r['trades']) for r in runs])
    print(f"RESULT {label} cost={COST} term_median={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"maxDD_medianseed={mdd:.4f} seg2021-23={seg['2021-23']:.4f} seg2024-26={seg['2024-26']:.4f} "
          f"trades_median={np.median(ntr):.0f} restricted_share_median={np.median(restr):.4f} "
          f"restricted_share_p10={np.percentile(restr,10):.4f} p90={np.percentile(restr,90):.4f} "
          f"avg_position_frac_median={np.median(favg):.4f}")
    print(f"YEARLY {label} " + " ".join(f"{y}={yr[y]:.4f}" for y in range(2021, 2027))
          + " (median across seeds of within-year product; 2026 incomplete)")
    return terms

COST = 0.005
base = run(1_000_000, None)
summ("unconstrained", base)
for cap0 in (1_000_000, 5_000_000, 20_000_000):
    for cf in (0.02, 0.05):
        summ(f"capital={cap0} cap={cf:.0%}", run(cap0, cf))
# cost tiers for P2 table (unconstrained + tightest/largest scenario)
for c in (0.0025, 0.01):
    COST = c
    summ(f"unconstrained_cost{c}", run(1_000_000, None, cost=c))
    summ(f"capital=20000000_cap2%_cost{c}", run(20_000_000, 0.02, cost=c))
COST = 0.005
# weekly t on unconstrained median seed (log factor per ISO week of entry)
terms = np.array([r['term'] for r in base]); tr = base[int(np.argsort(terms)[15])]['trades']
wk = {}
for t in tr:
    k = date.fromisoformat(days[t['en']]).isocalendar()[:2]
    wk[k] = wk.get(k, 0.0) + np.log(1 + t['f'] * (t['r'] - COST))
wv = np.array(list(wk.values()))
print(f"WEEKLY_T unconstrained_medianseed weeks_with_trades={len(wv)} "
      f"mean_log={wv.mean():.4f} t={wv.mean()/(wv.std(ddof=1)/np.sqrt(len(wv))):.3f}")
# main-board equal-weight daily-rebalanced reference over entry window
ew = np.nanmean(np.where(valid & main[None, :] & ~ISST, R, np.nan), axis=1)
ew_term = float(np.prod(1 + ew[s0:e0]))
print(f"CONTROL mainboard_equalweight_dailyrebal term={ew_term:.4f} window={days[s0]}..{days[e0-1]} "
      f"(no cost; diff t unverified/not computed)")
print("DONE trials=6 scenarios (3 capitals x 2 caps) + unconstrained baseline, "
      "no parameter search, paper only")
