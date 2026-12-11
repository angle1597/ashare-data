#!/usr/bin/env python3
"""380: W4 + industry / market-cap-proxy filters: terminal-value change.

W4 engine verbatim item 359 (anchor): t-1 limit-up (>=9.5%), t-2 not LU,
rp60<=0.5, main board, PIT non-ST at t-1, prev close>=3, entry t open with
open/prevclose in [0.96,0.97], exit close en+1 (defer missing/limit-down),
single stock 10000 yuan, 100-share lot, sequential (free=exit+1), pick
uniformly among that day's candidates; entry t<2026-11-30. Anchor check:
baseline integers seed=359001, 10000 draws, must reproduce 359 median
3.6649 @0.5%. Filter arms: candidate list per entry day is filtered; a day
whose candidates are all filtered out is skipped (free day unchanged).
All filter arms + paired baseline share one uniform stream per entry day
(common random numbers, seed=380001, u drawn for every one of the 186
entry days in every arm) so arm-vs-subset-baseline diffs are paired.

FILTER DIRECTIONS FROZEN BEFORE RUNNING (no ex-post picking):
 Industry (Sina48 current snapshot 2026-12-11 proxy, NON-PIT, Shenwan L1
  UNVERIFIED; cf 346 coverage only ~35.1% of item-62 entries): industry
  arms run ONLY inside the mapped subset and are compared ONLY against
  IND_BASE (mapped-only baseline), never against the full-sample baseline.
   IND_BASE mapped only; IND_EXCL_LARGEST mapped excl. largest industry
   by W4 candidate count (rule frozen, identity data-derived, diagnostic);
   IND_EXCL_TOP3 mapped excl. top-3 by count; IND_ONLY_LARGEST (variant);
   UNMAPPED_ONLY (variant diagnostic, unmapped is not an industry).
 Market cap: true float cap UNVERIFIED; proxy from 351/373:
  fcap ~= amt/(turn/100) on signal day t-1 (amt=bs amount CNY,
  turn=turnover %). PIT percentile within signal-day W4-eligible universe
  (main & valid[t-1] & PIT non-ST & close>=3 & cap_ok); no future quantiles.
  Cap arms require finite pct (missing counted, excluded); compared vs
  CAP_BASE (finite-pct subset baseline).
   CAP_EXCL_BOT20 keep pct>0.2; CAP_EXCL_TOP20 keep pct<=0.8;
   CAP_MID_20_80 keep 0.2<pct<=0.8; variants EXCL_BOT10/TOP10/BOT30/TOP30,
   ONLY_BOT20, ONLY_TOP20.
 Combo: COMBO_BASE mapped&cap-finite; COMBO_EXCL_LARGEST_BOT20 = combo
  base excl largest industry and cap pct<=0.2.
Primary pre-frozen comparisons (3): IND_EXCL_LARGEST vs IND_BASE,
CAP_EXCL_BOT20 vs CAP_BASE, CAP_EXCL_TOP20 vs CAP_BASE. All other arms
exploratory. Trials = arms x 3 costs counted in output (multiple testing).
Universe main board incl delisted, PIT isST daily, T+1 executable.
Costs 0.25/0.5/1% round-trip per trade. Paper only, no orders."""
import os, hashlib, math, time
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/turn_aligned_v2.npz", IND_CSV):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} "
          f"bytes={os.path.getsize(f)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
tu = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
assert list(tu["days"]) == days and list(tu["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
TURN = tu["turn"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003")
                 for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (t<2026-11-30 as 359) days={e0-s0+1} "
      f"isST_stockdays_main_window={int((ISST[s0:e0] & main).sum())}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

# EW bench as 359
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
ew_r[0] = 0.0

# industry proxy map (346 method)
mem = pd.read_csv(IND_CSV, dtype=str)
mem_all = len(mem); mem = mem[mem.sector_name != "次新股"].copy()
sectors = sorted(mem.sector_name.unique()); sec_i = {s: k for k, s in enumerate(sectors)}
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
ind = np.full(N, -1); dup = 0
for r in mem.itertuples():
    j = sym_i.get(r.code)
    if j is None: continue
    if ind[j] >= 0: dup += 1; continue
    ind[j] = sec_i[r.sector_name]
print(f"INDUSTRY proxy=Sina48_current_snapshot_2026-12-11_nonPIT shenwan_L1=UNVERIFIED "
      f"rows={mem_all} excl_xingu={len(mem)} sectors={len(sectors)} "
      f"panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.4f}) dup_ignored={dup}")

# cap proxy + PIT percentile on signal day
cap_ok = np.isfinite(AMT_BS) & (AMT_BS > 0) & np.isfinite(TURN) & (TURN > 0)
with np.errstate(invalid="ignore", divide="ignore"):
    FCAP = np.where(cap_ok, AMT_BS/(TURN/100.0), np.nan)
cap_univ = main & valid & ~ISST & (Cf >= 3) & cap_ok
cap_pct = np.full_like(C, np.nan)
for t in range(T):
    idx = np.where(cap_univ[t])[0]
    if len(idx) < 300: continue
    o = np.argsort(np.argsort(np.log(FCAP[t, idx])))
    cap_pct[t, idx] = (o + 0.5)/len(idx)
print("CAP_PROXY true_float_cap=UNVERIFIED formula=amt/(turn/100) signal_day=t-1 "
      "pct_universe=main&valid&PITnonST&close>=3&cap_ok (PIT, no future quantiles)")

# W4 signals + funnel stages
sig = {}; stage = dict(lu_fresh=0, elig=0, rp60=0, band=0)
for t in range(2, T):
    if t < s0 or t >= e0: continue
    a = LU[t-1] & ~LU[t-2]
    stage["lu_fresh"] += int((a & main).sum())
    b = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stage["elig"] += int(b.sum())
    cand = np.where(b & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    stage["rp60"] += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        stage["band"] += len(keep)
        if len(keep): sig[t] = keep.astype(int)
all_days = sorted(sig)
nsig = sum(len(v) for v in sig.values())
print(f"FUNNEL main_LU_fresh_stockdays={stage['lu_fresh']} after_PITnonST_valid_ge3={stage['elig']} "
      f"after_rp60le0.5={stage['rp60']} after_lowopen_band[0.96,0.97]={stage['band']} "
      f"entry_days={len(sig)} cand_per_day_mean={nsig/len(sig):.3f}")
sig_sym = np.concatenate([sig[t] for t in all_days])
sig_day = np.concatenate([np.full(len(sig[t]), t) for t in all_days])
mapped_mask = ind[sig_sym] >= 0
cap_p = cap_pct[sig_day-1, sig_sym]
print(f"COVERAGE W4_signals={nsig} industry_mapped={int(mapped_mask.sum())} "
      f"({mapped_mask.mean():.4f}) unmapped={int((~mapped_mask).sum())} "
      f"cap_pct_finite={int(np.isfinite(cap_p).sum())} missing={int((~np.isfinite(cap_p)).sum())} "
      f"mapped_and_cap={int((mapped_mask & np.isfinite(cap_p)).sum())}")
print(f"CAP_PCT of W4 signals: p10={np.nanpercentile(cap_p,10):.4f} med={np.nanmedian(cap_p):.4f} "
      f"p90={np.nanpercentile(cap_p,90):.4f} share_bot20={np.nanmean(cap_p<=0.2):.4f} "
      f"share_top20={np.nanmean(cap_p>0.8):.4f} fcap_proxy_med={np.nanmedian(FCAP[sig_day-1,sig_sym]):.3g}")
ind_counts = pd.Series([sectors[g] for g in ind[sig_sym][mapped_mask]]).value_counts()
print("INDUSTRY candidate counts (mapped subset, desc): " +
      "; ".join(f"{k}={v}" for k, v in ind_counts.items()))
largest = ind_counts.index[0]; top3 = list(ind_counts.index[:3])
print(f"LARGEST_TIE counts_top2={int(ind_counts.iloc[0])}/{int(ind_counts.iloc[1])} tie_break=value_counts_order (not pre-frozen); IND_EXCL_LARGEST_TIE2 exploratory sensitivity excl second tied industry")
print(f"LARGEST_INDUSTRY by W4 candidate count: {largest} n={int(ind_counts.iloc[0])} "
      f"share_of_mapped={ind_counts.iloc[0]/mapped_mask.sum():.4f}; top3={','.join(top3)} "
      f"n={int(ind_counts.iloc[:3].sum())}")

def prep(cand_by_day):
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en+1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) |
                             (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any(): break
            x = np.where(bad, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T-1)
        r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0)
        p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0),
                      (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out

# arm candidate dicts: filter applied per candidate (signal day t-1 attrs)
def filt(fn):
    out = {}
    for t in all_days:
        idx = sig[t]
        keep = np.array([fn(t, i) for i in idx], dtype=bool)
        if keep.any(): out[t] = idx[keep]
    return out

def cp(t, i): return cap_pct[t-1, i]
ARMS = [
    ("PAIRED_BASE", sig, None),
    ("IND_BASE", filt(lambda t, i: ind[i] >= 0), None),
    ("IND_EXCL_LARGEST", filt(lambda t, i: ind[i] >= 0 and sectors[ind[i]] != largest), "IND_BASE"),
    ("IND_EXCL_LARGEST_TIE2", filt(lambda t, i: ind[i] >= 0 and sectors[ind[i]] != ind_counts.index[1]), "IND_BASE"),
    ("IND_EXCL_TOP3", filt(lambda t, i: ind[i] >= 0 and sectors[ind[i]] not in top3), "IND_BASE"),
    ("IND_ONLY_LARGEST", filt(lambda t, i: ind[i] >= 0 and sectors[ind[i]] == largest), "IND_BASE"),
    ("UNMAPPED_ONLY", filt(lambda t, i: ind[i] < 0), None),
    ("CAP_BASE", filt(lambda t, i: np.isfinite(cp(t, i))), None),
    ("CAP_EXCL_BOT20", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) > 0.2), "CAP_BASE"),
    ("CAP_EXCL_TOP20", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) <= 0.8), "CAP_BASE"),
    ("CAP_MID_20_80", filt(lambda t, i: np.isfinite(cp(t, i)) and 0.2 < cp(t, i) <= 0.8), "CAP_BASE"),
    ("CAP_EXCL_BOT10", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) > 0.1), "CAP_BASE"),
    ("CAP_EXCL_TOP10", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) <= 0.9), "CAP_BASE"),
    ("CAP_EXCL_BOT30", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) > 0.3), "CAP_BASE"),
    ("CAP_EXCL_TOP30", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) <= 0.7), "CAP_BASE"),
    ("CAP_ONLY_BOT20", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) <= 0.2), "CAP_BASE"),
    ("CAP_ONLY_TOP20", filt(lambda t, i: np.isfinite(cp(t, i)) and cp(t, i) > 0.8), "CAP_BASE"),
    ("COMBO_BASE", filt(lambda t, i: ind[i] >= 0 and np.isfinite(cp(t, i))), None),
    ("COMBO_EXCL_LARGEST_BOT20",
     filt(lambda t, i: ind[i] >= 0 and sectors[ind[i]] != largest
          and np.isfinite(cp(t, i)) and cp(t, i) > 0.2), "COMBO_BASE"),
]
KEY = {"PAIRED_BASE", "IND_BASE", "IND_EXCL_LARGEST", "CAP_BASE",
       "CAP_EXCL_BOT20", "CAP_EXCL_TOP20", "CAP_MID_20_80"}
for name, cand, _ in ARMS:
    n = sum(len(v) for v in cand.values())
    print(f"ARM_CAND {name}: signals={n} share_of_W4={n/nsig:.4f} entry_days={len(cand)}/{len(all_days)}")
print(f"TRIALS arms={len(ARMS)} x costs=3 = {len(ARMS)*3} cells + segments/yearly/event diagnostics; "
      f"primary_prefrozen_comparisons=3 (IND_EXCL_LARGEST vs IND_BASE, CAP_EXCL_BOT20 vs CAP_BASE, "
      f"CAP_EXCL_TOP20 vs CAP_BASE); rest exploratory; Bonferroni alpha05/{len(ARMS)*3}={0.05/(len(ARMS)*3):.5f} "
      f"per cell (W4 rule itself full-sample chosen, search not corrected)")

wk_key = {}
for t in range(s0, e0+1):
    y, m, dd = map(int, days[t].split("-"))
    wk_key[t] = date(y, m, dd).isocalendar()[:2]
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0+1):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1+ew_r[s0:e0+1]))
ew_eq = np.cumprod(1+ew_r[s0:e0+1])
print(f"BENCH main-board EW (359 def) terminal={ew_term:.4f} "
      f"mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")

PREP = {name: prep(cand) for name, cand, _ in ARMS}
CAND = {name: cand for name, cand, _ in ARMS}

def simulate(name, entry_days, seed=380001, want_weekly=False, want_yearly=False,
             anchor_integers=False):
    rng = np.random.default_rng(seed); n = NSIM
    free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if want_weekly else None
    yr_log = np.zeros((n, 6)) if want_yearly else None
    for en in all_days:  # always iterate all 186 days: common stream alignment
        u = rng.random(n) if not anchor_integers else None
        if en not in entry_days or en not in CAND[name]:
            if anchor_integers and en in entry_days and en in CAND[name]:
                pass
            else:
                continue
        idx = CAND[name][en]
        x, r, f, ok = PREP[name][en]
        j = rng.integers(len(idx), size=n) if anchor_integers else \
            np.minimum((u*len(idx)).astype(int), len(idx)-1)
        active = (en >= free) & ok[j]
        if not active.any(): continue
        free = np.where(active, x[j]+1, free)
        rec = active & (f[j] > 0)
        if rec.any():
            fac = 1 + f[j][:, None]*(r[j][:, None]-COSTS[None, :])
            fac = np.where(rec[:, None], fac, 1.0)
            logterm += np.log(fac); eq *= fac
            peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
            ntr += rec
            if want_weekly: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yearly: yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, wk=wk,
                yr=np.exp(yr_log) if want_yearly else None)

# anchor: 359 method exactly (integers, seed 359001, entry days = sig days)
# NOTE anchor loop must draw integers only on sig days in order = all_days here.
anch = simulate("PAIRED_BASE", set(all_days), seed=359001, anchor_integers=True)
print(f"ANCHOR359 baseline integers seed=359001 nsim={NSIM} ntr_med={np.median(anch['ntr']):.0f} " +
      " ".join(f"fin{CLAB[ci]}med={np.median(anch['term'][:,ci]):.4f}" for ci in range(3)) +
      f" MDDmed05={np.median(anch['mdd'][:,1]):.4f} (359 cited: 5.1714/3.6649/1.8365, MDD05=-0.3309, ntr=150)")

res = {}
for name, cand, base in ARMS:
    res[name] = simulate(name, set(all_days), want_weekly=name in KEY,
                         want_yearly=name in KEY)
    o = res[name]
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} "
          f"ntr_p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        v = o["term"][:, ci]
        print(f"ARM {name} cost={CLAB[ci]} FIN med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} mean={v.mean():.4f} share>1={np.mean(v>1):.4f} "
              f"share>2={np.mean(v>2):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f} "
              f"MDDp10={np.percentile(o['mdd'][:,ci],10):.4f}")
    if base:
        b = res[base]["term"][:, 1]; v = o["term"][:, 1]
        print(f"PAIRED {name} vs {base} cost=0.5%: med_ratio={np.median(v)/np.median(b):.4f} "
              f"paired_ratio_med={np.median(v/b):.4f} share_sims_above={np.mean(v>b):.4f} "
              f"ntr_med_diff={np.median(o['ntr'])-np.median(res[base]['ntr']):.0f}")

# segments independent restart, key arms, paired stream per segment
for lab, yset in (("2021-23", {2021, 2022, 2023}), ("2024-26", {2024, 2025, 2026})):
    edays = {t for t in all_days if yrs[t] in yset}
    for name in sorted(KEY):
        o = simulate(name, edays, seed=380101 if lab == "2021-23" else 380201)
        print(f"SEGMENT {lab} {name} entry_days_arm={len([t for t in edays if t in CAND[name]])} "
              f"ntr_med={np.median(o['ntr']):.0f} " +
              " ".join(f"fin{CLAB[ci]}med={np.median(o['term'][:,ci]):.4f}" for ci in range(3)) +
              f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")

for yi, y in enumerate(range(2021, 2027)):
    print(f"YEARLY {y} cost=0.5% " + " ".join(
        f"{name}={np.median(res[name]['yr'][:,yi]):.4f}" for name in sorted(KEY)))

for name in sorted(KEY):
    diff = res[name]["wk"] - ew_wk[None, :]
    ts = diff.mean(1)/(diff.std(1, ddof=1)/math.sqrt(len(weeks)))
    med_i = int(np.argsort(res[name]["term"][:, 1])[NSIM//2])
    t_med, p_med = stats.ttest_1samp(diff[med_i], 0)
    print(f"WEEKLY {name} vs EW cost=0.5% weeks={len(weeks)} per-draw t med={np.median(ts):.2f} "
          f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} share_t>1.96={np.mean(ts>1.96):.4f} "
          f"median_terminal_draw mean_diff={diff[med_i].mean():.5f} t={t_med:.2f} p={p_med:.4f}")
for name, base in (("IND_EXCL_LARGEST", "IND_BASE"), ("CAP_EXCL_BOT20", "CAP_BASE"),
                   ("CAP_EXCL_TOP20", "CAP_BASE"), ("CAP_MID_20_80", "CAP_BASE")):
    diff = res[name]["wk"] - res[base]["wk"]
    sd = diff.std(1, ddof=1); sd[sd == 0] = np.nan
    ts = diff.mean(1)/(sd/math.sqrt(len(weeks)))
    print(f"WEEKLY_PAIRED {name} minus {base} cost=0.5%: mean_diff_med={np.median(diff.mean(1)):.5f} "
          f"per-draw t med={np.nanmedian(ts):.2f} p10={np.nanpercentile(ts,10):.2f} "
          f"p90={np.nanpercentile(ts,90):.2f} share_t>1.96={np.nanmean(ts>1.96):.4f} "
          f"share_t<-1.96={np.nanmean(ts<-1.96):.4f}")

# event layer: all signals
ev_rows = []
for t in all_days:
    x, r, f, ok = PREP["PAIRED_BASE"][t]
    for k, i in enumerate(sig[t]):
        if ok[k]:
            ev_rows.append(dict(date=days[t], sym=syms[i], r=float(r[k]),
                                net05=float(r[k]-0.005), exit=days[x[k]],
                                ind=sectors[ind[i]] if ind[i] >= 0 else "UNMAPPED",
                                cap_pct=float(cap_pct[t-1, i]),
                                fcap=float(FCAP[t-1, i]),
                                gap=float(O[t, i]/Cf[t-1, i]-1),
                                rp60=float(rp60[t-1, i])))
ev = pd.DataFrame(ev_rows)
print(f"EVENT n={len(ev)} mean={ev.r.mean():.4f} median={ev.r.median():.4f} "
      f"win={np.mean(ev.r>0):.3f} t={ev.r.mean()/(ev.r.std(ddof=1)/math.sqrt(len(ev))):.2f} "
      f"net05_mean={ev.net05.mean():.4f}")
ev["capq"] = pd.cut(ev.cap_pct, [-1, .2, .4, .6, .8, 2],
                    labels=["Q1<=.2", "Q2", "Q3", "Q4", "Q5>.8"])
for q, g in ev.groupby("capq", observed=True):
    print(f"EVENT_CAP {q}: n={len(g)} share={len(g)/len(ev):.4f} mean={g.r.mean():.4f} "
          f"med={g.r.median():.4f} win={np.mean(g.r>0):.3f} net05_mean={g.net05.mean():.4f} "
          f"t={g.r.mean()/(g.r.std(ddof=1)/math.sqrt(len(g))) if len(g)>1 else float('nan'):.2f}")
for lab, m in (("mapped", ev.ind != "UNMAPPED"), ("unmapped", ev.ind == "UNMAPPED"),
               ("largest", ev.ind == largest), ("excl_largest_mapped",
                (ev.ind != "UNMAPPED") & (ev.ind != largest)),
               ("bot20", ev.cap_pct <= 0.2), ("excl_bot20", ev.cap_pct > 0.2),
               ("top20", ev.cap_pct > 0.8), ("excl_top20", ev.cap_pct <= 0.8)):
    g = ev[m]
    print(f"EVENT_SUB {lab}: n={len(g)} mean={g.r.mean():.4f} med={g.r.median():.4f} "
          f"win={np.mean(g.r>0):.3f} net05_mean={g.net05.mean():.4f}")
g_ind = ev[ev.ind != "UNMAPPED"].groupby("ind").agg(
    n=("r", "size"), mean=("r", "mean"), med=("r", "median"),
    win=("r", lambda x: (x > 0).mean())).sort_values("n", ascending=False)
print("EVENT_INDUSTRY mapped only, by n desc:")
for name, r in g_ind.iterrows():
    print(f" IND {name}: n={int(r.n)} mean={r['mean']:.4f} med={r.med:.4f} win={r.win:.3f}")
for lab, g in (("BEST10", ev.nlargest(10, "net05")), ("WORST10", ev.nsmallest(10, "net05"))):
    print(lab + " (event layer, net05):")
    for r in g.itertuples():
        print(f" {lab} {r.date} {r.sym} ind={r.ind} cap_pct={r.cap_pct:.3f} "
              f"fcap_proxy={r.fcap:.3g} gap={r.gap:.4f} rp60={r.rp60:.3f} "
              f"r={r.r:.4f} net05={r.net05:.4f} exit={r.exit}")

print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE industry proxy non-PIT snapshot, Shenwan L1 UNVERIFIED, unmapped share large: "
      "industry arms compared only within mapped subset vs IND_BASE; true float cap UNVERIFIED "
      "(amt/turn proxy); W4 rule full-sample chosen, filter cells counted as trials, search "
      "across helper items not corrected; auction fill/slippage UNVERIFIED; no true rolling OOS. "
      "Paper only, no orders.")
