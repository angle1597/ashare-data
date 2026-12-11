#!/usr/bin/env python3
"""458: 432 industry concentration exploratory recompute with 452 SW PIT map + bounds.

Terminal-value definition (identical to 432, stated explicitly): single-position
sequential compounding. Capital 10000 yuan, 100-share lots, at most one open
position; on each entry day, if free (free = previous exit day + 1) pick uniformly
among that day's candidate signals; buy at entry open, sell at en+1 close
(deferred if missing/limit-down); per-trade factor = 1 + f*(r - cost) where
f = lot-rounded invested fraction of 10000, r = exit_close/entry_open - 1,
cost in {0.25%,0.5%,1%} round-trip. 10000 draws, common uniform stream
seed=432001 paired across arms (u drawn for every signal day in order, as 432).
This is NOT an event-layer equal-weight average; event-layer stats are reported
separately and labelled as such.

Industry: 452 signals_pit.csv pit_menlei (strict PIT: SW row VARYDATE <= entry).
Coverage 211/247 = 0.8543 < 90% => bounds only, no industry conclusion.
Unknown under strict PIT = 36 signals = 27 with no SW row ever + 9 whose first
SW row is after entry. The task text said "uncovered 27"; that matches the
ever-covered definition (220/247, menlei_last from sw_signal_map.csv, non-PIT
for those 9). Both definitions are computed; PIT is primary.

Bounds for excl-largest terminal: extreme-assignment scenarios, NOT a proof
over all subsets (sequential replacement makes terminal non-monotone in the
excluded subset). Scenarios: (a) no unknown belongs to the known-largest
industry (excl known-largest only, keep unknown); (b) all unknown belong to
industry X for each of the 31 known industries X (then X is the true largest,
excl X-known + all unknown). Report min/max of median terminal across (a)+(b)
per cost, with the attaining scenario named. Same for ever-27 definition
(none / all-to-known-largest only, secondary).

W4 engine identical to 432/452 (anchor asserted): main board incl delisted,
PIT non-ST at t-1, prev close>=3, t-1 LU>=9.5% & t-2 not LU, rp60<=0.5,
entry t open/prevclose in [0.96,0.97], t<2026-11-30. Signals joined to
signals_pit.csv on (entry_date, code), must match 247/247. BASE must reproduce
432 FULL_BASE medians. Paper only, local only, no repo push."""
import os, hashlib, math, time, csv, collections
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
D452 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-20261212-0707/452_sw_signal_map")
OUTDIR = os.path.dirname(os.path.abspath(__file__))
NSIM = 10000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{D452}/signals_pit.csv", f"{D452}/sw_signal_map.csv"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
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
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (t<2026-11-30) days={e0-s0+1}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(axis=1)/np.maximum(cnt, 1), 0.0)
ew_r[0] = 0.0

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
print(f"FUNNEL main_LU_fresh={stage['lu_fresh']} after_PITnonST_valid_ge3={stage['elig']} "
      f"after_rp60le0.5={stage['rp60']} after_band={stage['band']} entry_days={len(sig)}")
assert (stage['lu_fresh'], stage['elig'], stage['rp60'], stage['band'], len(sig)) == (61470, 58272, 13001, 247, 186), stage

# per-signal exit/return/lot fraction (432 prep, once per signal)
SIG = []  # dict per signal, order = all_days then panel order within day
for en in all_days:
    idx = sig[en]
    x = np.full(len(idx), en+1, dtype=int)
    for _ in range(T):
        xc = np.minimum(x, T-1)
        bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
        if not bad.any(): break
        x = np.where(bad, x+1, x)
    ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
    xc = np.minimum(x, T-1)
    r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0)
    p = O[en, idx]
    sh = np.where(np.isfinite(p) & (p > 0), (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
    f = np.where(sh > 0, sh*p/10000.0, 0.0)
    for k, i in enumerate(idx):
        SIG.append(dict(en=en, entry_date=days[en], yr=int(yrs[en]), code=syms[i][-6:],
                        exit_idx=int(x[k]), exit_date=days[min(int(x[k]), T-1)],
                        r=float(r[k]), f=float(f[k]), ok=bool(ok[k])))
assert len(SIG) == 247
entry_weeks = sorted({date(*map(int, s['entry_date'].split('-'))).isocalendar()[:2] for s in SIG})
print(f"SIGNALS n=247 unique_stocks={len({s['code'] for s in SIG})} entry_range={SIG[0]['entry_date']}..{SIG[-1]['entry_date']} "
      f"entry_days=186 independent_entry_ISO_weeks={len(entry_weeks)} ok={sum(s['ok'] for s in SIG)}")

# join 452 PIT + ever map
pit = {(r['entry_date'], r['code']): r for r in csv.DictReader(open(f"{D452}/signals_pit.csv"))}
ever = {r['code']: r for r in csv.DictReader(open(f"{D452}/sw_signal_map.csv"))}
assert len(pit) == 247 and len(ever) == 231
for s in SIG:
    pr = pit[(s['entry_date'], s['code'])]  # KeyError = join failure, abort
    s['pit_ind'] = pr['pit_menlei'] or None
    s['first_sw'] = pr['first_sw_varydate'] or None
    s['ever_ind'] = ever[s['code']]['menlei_last'] or None
    s['net05'] = s['r'] - 0.005
n_pit = sum(s['pit_ind'] is not None for s in SIG)
n_ever = sum(s['ever_ind'] is not None for s in SIG)
n_norow = sum(s['first_sw'] is None for s in SIG)
n_post = sum(s['pit_ind'] is None and s['first_sw'] is not None for s in SIG)
print(f"JOIN signals_pit matched=247/247 pit_known={n_pit}/247={n_pit/247:.4f} pit_unknown={247-n_pit} "
      f"(no_sw_row_ever={n_norow} first_row_after_entry={n_post}) ever_known={n_ever}/247={n_ever/247:.4f} ever_unknown={247-n_ever}")
assert (n_pit, n_norow, n_post, n_ever) == (211, 27, 9, 220)
print("COVERAGE_RULE pit 0.8543<0.90 and ever 0.8907<0.90 => bounds only, no industry conclusion")
for lab, yset in (("2021-23", {2021,2022,2023}), ("2024-26", {2024,2025,2026}),
                  *((str(y), {y}) for y in range(2021, 2027))):
    sub = [s for s in SIG if s['yr'] in yset]
    k = sum(s['pit_ind'] is not None for s in sub)
    print(f"COVERAGE_SEG {lab} n={len(sub)} pit_known={k} pit_cov={k/len(sub):.4f} unknown={len(sub)-k}")

ev_r = np.array([s['r'] for s in SIG]); ev_net = np.array([s['net05'] for s in SIG])
print(f"EVENT n=247 mean={ev_r.mean():.4f} median={np.median(ev_r):.4f} win={np.mean(ev_r>0):.3f} "
      f"t={ev_r.mean()/(ev_r.std(ddof=1)/math.sqrt(247)):.2f} net05_mean={ev_net.mean():.4f} net05_sum={ev_net.sum():.4f}")

def dist_report(key, lab):
    known = [s for s in SIG if s[key] is not None]
    unk = [s for s in SIG if s[key] is None]
    by = collections.defaultdict(list)
    for s in known: by[s[key]].append(s)
    rows = sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    nm, nu = len(known), len(unk)
    shares_m = np.array([len(v)/nm for _, v in rows])
    hhi_m = float((shares_m**2).sum())
    hhi_lo = float(sum((len(v)/247)**2 for _, v in rows))            # unknown infinitely split
    top_n = len(rows[0][1])
    hhi_hi = hhi_lo - (top_n/247)**2 + ((top_n+nu)/247)**2           # all unknown to known-largest
    hhi_hi_own = hhi_lo + (nu/247)**2                                # unknown as own industry
    print(f"DIST_{lab} known={nm} unknown={nu} industries_present={len(rows)} largest={rows[0][0]} n={top_n} "
          f"share_known={top_n/nm:.4f} share_full_knownonly={top_n/247:.4f} "
          f"largest_share_bounds=[{top_n/247:.4f},{(top_n+nu)/247:.4f}] "
          f"top3_share_known={shares_m[:3].sum():.4f} top5_share_known={shares_m[:5].sum():.4f} "
          f"HHI_known_renorm={hhi_m:.4f} eff_N={1/hhi_m:.2f} HHI_full_bounds=[{hhi_lo:.4f},{hhi_hi:.4f}] "
          f"HHI_unknown_as_own={hhi_hi_own:.4f}")
    tot_net = ev_net.sum(); unk_net = sum(s['net05'] for s in unk)
    for name, v in rows:
        rr = np.array([s['r'] for s in v]); ns = sum(s['net05'] for s in v)
        print(f" DIST_{lab} {name} n={len(v)} share_known={len(v)/nm:.4f} share_full={len(v)/247:.4f} "
              f"mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f} "
              f"net05_sum={ns:.4f} net05_share={ns/tot_net:.4f} stocks={len({s['code'] for s in v})}")
    if unk:
        rr = np.array([s['r'] for s in unk])
        print(f" DIST_{lab} UNKNOWN(not_industry) n={nu} share_full={nu/247:.4f} mean={rr.mean():.4f} "
              f"med={np.median(rr):.4f} win={np.mean(rr>0):.3f} net05_sum={unk_net:.4f} "
              f"net05_share={unk_net/tot_net:.4f} stocks={len({s['code'] for s in unk})}")
    # revenue-share bounds for known-largest and max attainable
    ln, lv = rows[0]; lnet = sum(s['net05'] for s in lv)
    lo_s, hi_s = sorted([lnet/tot_net, (lnet+unk_net)/tot_net])
    best_name, best_v = max(rows, key=lambda kv: sum(s['net05'] for s in kv[1]))
    best_net = sum(s['net05'] for s in best_v)
    print(f"REV_BOUNDS_{lab} known_largest={ln} net05_share_none_unknown=[{lnet/tot_net:.4f}] "
          f"net05_share_all_unknown_to_it={(lnet+unk_net)/tot_net:.4f} interval=[{lo_s:.4f},{hi_s:.4f}] "
          f"max_known_net_industry={best_name} net05_sum={best_net:.4f} share={best_net/tot_net:.4f} "
          f"max_attainable_share_all_unknown_to_it={(best_net+unk_net)/tot_net:.4f} unknown_net05_sum={unk_net:.4f}")
    return rows

pit_rows = dist_report('pit_ind', 'PIT')
ever_rows = dist_report('ever_ind', 'EVER')
pit_largest = pit_rows[0][0]; ever_largest = ever_rows[0][0]
print(f"LARGEST pit_known={pit_largest} n={len(pit_rows[0][1])} second={pit_rows[1][0]} n={len(pit_rows[1][1])} "
      f"ever_known={ever_largest} n={len(ever_rows[0][1])} second={ever_rows[1][0]} n={len(ever_rows[1][1])} "
      f"(432 sina proxy largest was 化工行业/电子器件 tie n=16 each, coverage 151/247)")

# arms: name -> set of kept signal indices
def arm_keep(pred):
    return {i for i, s in enumerate(SIG) if pred(s)}
ARMS = {}
ARMS['BASE'] = arm_keep(lambda s: True)
ARMS['PIT_EXCL_NONE'] = arm_keep(lambda s: s['pit_ind'] != pit_largest)  # keep unknown36
ARMS['PIT_EXCL_ALL'] = arm_keep(lambda s: s['pit_ind'] is not None and s['pit_ind'] != pit_largest)
ARMS['PIT_KNOWN_BASE'] = arm_keep(lambda s: s['pit_ind'] is not None)
ARMS['PIT_UNKNOWN_ONLY'] = arm_keep(lambda s: s['pit_ind'] is None)
ARMS['EVER_EXCL_NONE'] = arm_keep(lambda s: s['ever_ind'] != ever_largest)  # keep unknown27
ARMS['EVER_EXCL_ALL'] = arm_keep(lambda s: s['ever_ind'] is not None and s['ever_ind'] != ever_largest)
scenario_names = ['PIT_EXCL_NONE']
for name, _ in pit_rows:
    if name == pit_largest:
        scenario_names.append('PIT_EXCL_ALL'); continue
    an = f'PIT_ALLTO_{name}'
    ARMS[an] = arm_keep(lambda s, nm=name: s['pit_ind'] is not None and s['pit_ind'] != nm)
    scenario_names.append(an)
print(f"TRIALS main_arms=7 scenario_arms={len(scenario_names)} (incl PIT_EXCL_NONE/PIT_EXCL_ALL) "
      f"total_arms={len(ARMS)} x costs=3 = {len(ARMS)*3} cells; largest identity data-derived, diagnostic not filter; "
      f"exploratory bounds, no selection claim")
for name, keep in ARMS.items():
    if name.startswith('PIT_ALLTO_'): continue
    print(f"ARM_CAND {name}: signals={len(keep)} share={len(keep)/247:.4f} "
          f"entry_days={len({SIG[i]['en'] for i in keep})}/186")

cand_by_arm = {}
for name, keep in ARMS.items():
    cb = collections.defaultdict(list)
    for i in sorted(keep): cb[SIG[i]['en']].append(i)
    cand_by_arm[name] = dict(cb)

wk_key = {}
for t in range(s0, e0+1):
    wk_key[t] = date(*map(int, days[t].split('-'))).isocalendar()[:2]
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, e0+1):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1+ew_r[s0:e0+1])); ew_eq = np.cumprod(1+ew_r[s0:e0+1])
print(f"BENCH main-board EW terminal={ew_term:.4f} mdd={float((ew_eq/np.maximum.accumulate(ew_eq)-1).min()):.4f} weeks={len(weeks)}")

def simulate(name, entry_days=None, seed=432001, want_weekly=False, want_yearly=False, anchor_integers=False):
    rng = np.random.default_rng(seed); n = NSIM
    free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if want_weekly else None
    yr_log = np.zeros((n, 6)) if want_yearly else None
    cb = cand_by_arm[name]
    for en in all_days:
        u = rng.random(n) if not anchor_integers else None
        if entry_days is not None and en not in entry_days: continue
        if en not in cb: continue
        lst = cb[en]
        j = rng.integers(len(lst), size=n) if anchor_integers else np.minimum((u*len(lst)).astype(int), len(lst)-1)
        sel = [lst[k] for k in j]
        x = np.array([SIG[i]['exit_idx'] for i in sel]); r = np.array([SIG[i]['r'] for i in sel])
        f = np.array([SIG[i]['f'] for i in sel]); ok = np.array([SIG[i]['ok'] for i in sel])
        active = (en >= free) & ok
        if not active.any(): continue
        free = np.where(active, x+1, free)
        rec = active & (f > 0)
        if rec.any():
            fac = 1 + f[:, None]*(r[:, None]-COSTS[None, :])
            fac = np.where(rec[:, None], fac, 1.0)
            logterm += np.log(fac); eq *= fac
            peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
            ntr += rec
            if want_weekly: wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
            if want_yearly: yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, wk=wk,
                yr=np.exp(yr_log) if want_yearly else None)

anch = simulate('BASE', seed=359001, anchor_integers=True)
print(f"ANCHOR359 ntr_med={np.median(anch['ntr']):.0f} " +
      " ".join(f"fin{CLAB[ci]}med={np.median(anch['term'][:,ci]):.4f}" for ci in range(3)) +
      f" MDDmed05={np.median(anch['mdd'][:,1]):.4f} (432 cited 5.1714/3.6649/1.8365 MDD05=-0.3309 ntr=150)")

res = {}
for name in ARMS:
    main_arm = not name.startswith('PIT_ALLTO_')
    res[name] = simulate(name, want_weekly=main_arm, want_yearly=main_arm)
    o = res[name]
    print(f"ARM {name} ntr_med={np.median(o['ntr']):.0f} ntr_p10={np.percentile(o['ntr'],10):.0f} ntr_p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        v = o['term'][:, ci]
        print(f"ARM {name} cost={CLAB[ci]} FIN med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
              f"p90={np.percentile(v,90):.4f} share>1={np.mean(v>1):.4f} share>2={np.mean(v>2):.4f} "
              f"MDDmed={np.median(o['mdd'][:,ci]):.4f}")
base_med = [float(np.median(res['BASE']['term'][:, ci])) for ci in range(3)]
print(f"BASE_VS_432 med={base_med} cited432=[5.1597,3.6568,1.8316] "
      f"max_abs_diff={max(abs(a-b) for a,b in zip(base_med,[5.1597,3.6568,1.8316])):.4f}")
assert max(abs(a-b) for a, b in zip(base_med, [5.1597, 3.6568, 1.8316])) < 0.001

for name in ('PIT_EXCL_NONE','PIT_EXCL_ALL','EVER_EXCL_NONE','EVER_EXCL_ALL','PIT_KNOWN_BASE','PIT_UNKNOWN_ONLY'):
    b = res['BASE']['term'][:, 1]; v = res[name]['term'][:, 1]
    print(f"PAIRED {name} vs BASE cost=0.5%: med_ratio={np.median(v)/np.median(b):.4f} "
          f"paired_ratio_med={np.median(v/b):.4f} share_sims_above={np.mean(v>b):.4f} "
          f"ntr_med_diff={np.median(res[name]['ntr'])-np.median(res['BASE']['ntr']):.0f}")

# scenario bounds per cost
for ci in range(3):
    meds = {nm: float(np.median(res[nm]['term'][:, ci])) for nm in scenario_names}
    lo = min(meds, key=meds.get); hi = max(meds, key=meds.get)
    print(f"BOUNDS_PIT_EXCL_LARGEST cost={CLAB[ci]} scenarios={len(meds)} "
          f"med_terminal_range=[{meds[lo]:.4f}({lo}),{meds[hi]:.4f}({hi})] "
          f"none={meds['PIT_EXCL_NONE']:.4f} all_to_known_largest={meds['PIT_EXCL_ALL']:.4f} "
          f"base={base_med[ci]:.4f} range_over_base=[{meds[lo]/base_med[ci]:.4f},{meds[hi]/base_med[ci]:.4f}]")
    mdds = {nm: float(np.median(res[nm]['mdd'][:, ci])) for nm in scenario_names}
    print(f"BOUNDS_PIT_EXCL_LARGEST_MDD cost={CLAB[ci]} med_mdd_range=[{min(mdds.values()):.4f},{max(mdds.values()):.4f}] "
          f"none={mdds['PIT_EXCL_NONE']:.4f} all={mdds['PIT_EXCL_ALL']:.4f} base={float(np.median(res['BASE']['mdd'][:,ci])):.4f}")
for ci in range(3):
    a = float(np.median(res['EVER_EXCL_NONE']['term'][:, ci])); b = float(np.median(res['EVER_EXCL_ALL']['term'][:, ci]))
    print(f"BOUNDS_EVER_EXCL_LARGEST cost={CLAB[ci]} none={a:.4f} all_to_known_largest={b:.4f} "
          f"range=[{min(a,b):.4f},{max(a,b):.4f}] base={base_med[ci]:.4f}")

for lab, yset, seed in (("2021-23", {2021,2022,2023}, 432101), ("2024-26", {2024,2025,2026}, 432201)):
    edays = {t for t in all_days if yrs[t] in yset}
    for name in ('BASE','PIT_EXCL_NONE','PIT_EXCL_ALL','EVER_EXCL_NONE','EVER_EXCL_ALL'):
        o = simulate(name, entry_days=edays, seed=seed)
        print(f"SEGMENT {lab} {name} ntr_med={np.median(o['ntr']):.0f} " +
              " ".join(f"fin{CLAB[ci]}med={np.median(o['term'][:,ci]):.4f}" for ci in range(3)) +
              f" MDDmed05={np.median(o['mdd'][:,1]):.4f}")
for yi, y in enumerate(range(2021, 2027)):
    print(f"YEARLY {y} cost=0.5% " + " ".join(
        f"{name}={np.median(res[name]['yr'][:,yi]):.4f}"
        for name in ('BASE','PIT_EXCL_NONE','PIT_EXCL_ALL','EVER_EXCL_NONE','EVER_EXCL_ALL')))
for name in ('BASE','PIT_EXCL_NONE','PIT_EXCL_ALL','EVER_EXCL_NONE','EVER_EXCL_ALL'):
    diff = res[name]['wk'] - ew_wk[None, :]
    ts = diff.mean(1)/(diff.std(1, ddof=1)/math.sqrt(len(weeks)))
    med_i = int(np.argsort(res[name]['term'][:, 1])[NSIM//2])
    t_med, p_med = stats.ttest_1samp(diff[med_i], 0)
    print(f"WEEKLY {name} vs EW cost=0.5% weeks={len(weeks)} per-draw t med={np.median(ts):.2f} "
          f"p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} "
          f"median_terminal_draw t={t_med:.2f} p={p_med:.4f}")
for name in ('PIT_EXCL_NONE','PIT_EXCL_ALL','EVER_EXCL_NONE','EVER_EXCL_ALL'):
    diff = res[name]['wk'] - res['BASE']['wk']
    sd = diff.std(1, ddof=1); sd[sd == 0] = np.nan
    ts = diff.mean(1)/(sd/math.sqrt(len(weeks)))
    print(f"WEEKLY_PAIRED {name} minus BASE cost=0.5%: mean_diff_med={np.median(diff.mean(1)):.5f} "
          f"per-draw t med={np.nanmedian(ts):.2f} p10={np.nanpercentile(ts,10):.2f} "
          f"p90={np.nanpercentile(ts,90):.2f}")

# csv outputs
with open(f"{OUTDIR}/bounds.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["arm","signals","ntr_med","cost","fin_med","fin_p10","fin_p90","mdd_med"])
    for name in ARMS:
        for ci in range(3):
            v = res[name]['term'][:, ci]
            w.writerow([name, len(ARMS[name]), f"{np.median(res[name]['ntr']):.0f}", CLAB[ci],
                        f"{np.median(v):.4f}", f"{np.percentile(v,10):.4f}", f"{np.percentile(v,90):.4f}",
                        f"{np.median(res[name]['mdd'][:,ci]):.4f}"])
with open(f"{OUTDIR}/signals_458.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["entry_date","code","exit_date","r_gross","net05","pit_ind","ever_ind","first_sw_varydate"])
    for s in SIG:
        w.writerow([s['entry_date'], s['code'], s['exit_date'], f"{s['r']:.6f}", f"{s['net05']:.6f}",
                    s['pit_ind'] or "", s['ever_ind'] or "", s['first_sw'] or ""])
print(f"CSV bounds.csv arms={len(ARMS)} signals_458.csv rows=247")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE coverage<90% both definitions => bounds only, no industry conclusion; "
      "scenario bounds are extreme-assignment scenarios, not all-subset proof; "
      "largest identity data-derived diagnostic, not a filter; auction fill/slippage UNVERIFIED; "
      "no true rolling OOS. Paper only, local only, no repo push, no HELPER_TODO edit.")
