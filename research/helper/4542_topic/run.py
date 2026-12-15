#!/usr/bin/env python3
"""4542 62 candidate-pool turnover + industry concentration, segmented.

Frozen 62 burst-day variant engine copied in calibre from 4539/4534:
signal t-1 close (elig: mainboard, traded, nhist>=120, price>=3, PIT isST<0.5,
bad60==0; pct ranks r20>0.6, amt20<=0.2, off60<=0.2), burst days
(mask count at t-1 >20) skipped, entry t close if traded/elig/not sealed
limit-up, 8 slots random among candidates (30 seeds), exit (t+10) close
(deferred on sealed limit-down), per-leg round-trip cost deduction.
Audit only: turnover-rate distribution (turn_aligned_v2, unit=percent) and
pool churn for candidate stock-days and entry legs vs PIT mainboard
equal-weight bench stock-days; SW L1 industry concentration (HHI) using
the local static recipe of 2892 (max-VARYDATE F004V, VARYDATE semantics
unverified, not strict PIT). Segments 2021-23 / 2024-26 by entry/cand date.
No new rule/threshold search, trials_new=0, formal_pass=0.
Run: python3 run.py > output.txt
"""
import pathlib, datetime, warnings, csv, glob, json, os
from collections import Counter, defaultdict
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
tn = np.load(W / "18w-work/turn_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] == [str(x)[:10] for x in tn['days']]
assert syms == [str(s) for s in bs['syms']] == [str(s) for s in tn['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); TURN = tn['turn'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} turn_finite={np.isfinite(TURN).mean():.4f} "
      f"isST_missing_marker=none_bool_panel(fail-closed_not_testable_unverified) trials_new=0")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
hi60 = np.full_like(C, np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
t23 = max(i for i, x in enumerate(days) if x <= '2023-12-31'); L_ = e - s + 1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel")
print(f"FUNNEL panel_stocks={N} mainboard={int(main.sum())} window_days={L_}")
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')

# ---- PIT equal-weight benchmark / control pool (4539 canonical) ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid)
elig_b[1:] = (main[None, :] & valid[:-1] & (ISST[:-1] < 0.5) & (Cf[:-1] >= 3) & valid[1:])
cnt_b = elig_b.sum(1)
r_b = np.where(cnt_b > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt_b, 1), 0.0)
print(f"BENCH_FUNNEL elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} "
      f"min={int(cnt_b[s:e+1].min())} max={int(cnt_b[s:e+1].max())}")
months = {}
for t in range(s, e):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def bench_nav(rate):
    nav = np.zeros(L_); eq = 1.0
    for k, t in enumerate(range(s, e+1)):
        eq *= (1 + r_b[t])
        if t == e or days[t+1][:7] != days[t][:7]: eq *= (1 - rate*months.get(days[t][:7], 0.0))
        nav[k] = eq
    return nav
COSTS = (0.0025, 0.005, 0.01)
bench = {r: bench_nav(r) for r in (0.0,) + COSTS}
for rate in (0.0,) + COSTS:
    b = bench[rate]
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} "
          f"seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1] - 1.3380) < 0.00005 and abs(bench[0.005][-1] - 1.2434) < 0.00005
print(f"REPLICA_OK bench gross={bench[0.0][-1]:.4f} cost05={bench[0.005][-1]:.4f}")

# ---- 62 frozen engine ----
def pct_mats(price_floor=3.0):
    elig = main & traded & (nhist >= 120) & (Cf >= price_floor) & (ISST < 0.5) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o + 0.5)/len(ii)
        return Pp
    return elig, pct(r20), pct(amt20), pct(off60)
elig, pr, pa, po = pct_mats()
mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
del pr, pa, po, amt20, r20, hi60, off60, Hf, Lf, O, H, L, V, AMT, bad60, nhist
cv = {}; burst_days = 0; mask_sd = 0
for t in range(s, e):
    mask_sd += int(mask[t-1].sum())
    if int(mask[t-1].sum()) > 20:
        burst_days += 1; continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cv[t] = ii
cand_total = sum(len(v) for v in cv.values())
print(f"FUNNEL elig_stockdays_window={int(elig[s:e].sum())} mask_stockdays_signal={mask_sd} "
      f"burst_days_skipped={burst_days} cand_days={len(cv)}")
print(f"CAND62 total={cand_total} cand_days={len(cv)}")
assert cand_total == 6258 and len(cv) == 1182, "candidate replica fail"
print("REPLICA_OK cand62 total=6258 cand_days=1182")
def run62(seed, cost):
    K = 8; rng = np.random.default_rng(seed)
    cap = np.full(K, 0.125); hold_i = np.full(K, -1); ent_f = np.ones(K); exd = np.zeros(K, int)
    eq = np.zeros(L_); legs = 0; leg_list = []; open_leg = [None]*K
    for t in range(s, e+1):
        for j in range(K):
            if hold_i[j] >= 0 and t >= exd[j] and ((traded[t, hold_i[j]] and not dnS[t, hold_i[j]]) or t == e):
                gross = float(P[t, hold_i[j]]/ent_f[j]); cap[j] *= float(gross - cost); legs += 1
                lg = open_leg[j]; lg['exit_t'] = t; lg['gross'] = gross; lg['net'] = gross - cost
                leg_list.append(lg); open_leg[j] = None; hold_i[j] = -1
        if t < e and t in cv:
            free = [j for j in range(K) if hold_i[j] < 0]
            held = set(h for h in hold_i if h >= 0)
            cl = [i for i in cv[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                tot = float(sum(cap[k]*(P[t, hold_i[k]]/ent_f[k] if hold_i[k] >= 0 else 1.0) for k in range(K)))
                for j, i in zip(free, pick):
                    hold_i[j] = int(i); exd[j] = t + 10; ent_f[j] = P[t, i]
                    open_leg[j] = dict(seed=seed, slot=j, stock=int(i), sym=syms[int(i)], entry_t=t,
                                       w_entry=float(cap[j]/tot), cap_entry=float(cap[j]))
        v = cap.copy()
        for j in range(K):
            if hold_i[j] >= 0: v[j] = cap[j]*P[t, hold_i[j]]/ent_f[j]
        eq[t-s] = v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg = open_leg[j]; lg['exit_t'] = e+1
            lg['gross'] = float(P[e, hold_i[j]]/ent_f[j]); lg['net'] = lg['gross'] - cost
            leg_list.append(lg)
    return eq, legs, leg_list

wk_keys = []; wk_endk = []; seen = {}
for k, t in enumerate(range(s, e+1)):
    key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key] = len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else:
        wk_endk[seen[key]] = k
wk_endk = np.array(wk_endk); wk_end_dates = [days[s+k] for k in wk_endk]
wk_yr = np.array([int(x[:4]) for x in wk_end_dates[1:]])
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
legs_by_cost = {}; term_med = {}
for cost in COSTS:
    rr = [run62(sd, cost) for sd in range(30)]
    eqs = np.array([x[0] for x in rr]); legs_by_cost[cost] = [x[2] for x in rr]
    term_med[cost] = float(np.median(eqs[:, -1]))
    med = np.median(eqs, axis=0); y = weekly_log(med); x = weekly_log(bench[cost])
    dd = float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    print(f"COST62 cost={cost:.4f} term_med={np.median(eqs[:, -1]):.4f} p10={np.percentile(eqs[:, -1], 10):.4f} "
          f"p90={np.percentile(eqs[:, -1], 90):.4f} dd_med={dd:.4f} seg1_med={np.median(eqs[:, t23-s]):.4f} "
          f"seg2_med={np.median(eqs[:, -1]/eqs[:, t23-s]):.4f} week_t={tstat(y):.3f} "
          f"excess_week_t={tstat(y-x):.3f} bench_term={bench[cost][-1]:.4f} "
          f"legs_med={np.median([x[1] for x in rr]):.0f} weeks={len(y)}")
assert abs(term_med[0.005] - 2.7307) < 0.00005 and abs(term_med[0.0025] - 3.5975) < 0.00005 and abs(term_med[0.01] - 1.5725) < 0.00005
print(f"REPLICA_OK 4539 term_med 0.25pct={term_med[0.0025]:.4f} 0.5pct={term_med[0.005]:.4f} 1pct={term_med[0.01]:.4f}")
legs30 = legs_by_cost[0.005]
all_legs = [lg for seed_legs in legs30 for lg in seed_legs]
print(f"LEGS pooled30={len(all_legs)} per_seed_med={np.median([len(x) for x in legs30]):.0f} "
      f"uniq_stocks={len(set(lg['stock'] for lg in all_legs))}")

# ---- industry map: 2892 local SW L1 static recipe ----
WS = os.path.expanduser("~/workspace")
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen_src = set()
for _label, _rows in sw_sources:
    _codes = set(r["code"] for r in _rows); _seen_src |= _codes
    for r in _rows:
        if r["F004V"]:
            sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
code6 = [x[-6:] for x in syms]
ind = [ind_of_code.get(c, "UNMAPPED") for c in code6]
ind_arr = np.array(ind)
print(f"SW sources={len(sw_sources)} union_codes={len(_seen_src)} industries={len(set(ind_of_code.values()))} "
      f"panel_mapped={int((ind_arr != 'UNMAPPED').sum())}/{N} "
      f"rate={(ind_arr != 'UNMAPPED').mean():.4f} static_latest_VARYDATE_not_strict_PIT")

# ---- turnover helpers ----
# 20d trailing mean turnover incl. signal day t-1: mean over [t-20, t-1]
turn_f = np.where(np.isfinite(TURN), TURN, 0.0); turn_n = np.isfinite(TURN).astype(float)
cs_v = np.cumsum(turn_f, 0); cs_n = np.cumsum(turn_n, 0)
def turn20(t):  # rows t-20..t-1
    hi = t - 1; lo = t - 21
    v = cs_v[hi] - (cs_v[lo] if lo >= 0 else 0.0)
    n = cs_n[hi] - (cs_n[lo] if lo >= 0 else 0.0)
    return np.where(n > 0, v/np.maximum(n, 1), np.nan)
# daily cross-sectional turn percentile among bench-elig stocks (finite turn)
turn_pct = np.full(TURN.shape, np.nan, dtype=np.float32)
for t in range(s, e+1):
    ii = np.where(elig_b[t] & np.isfinite(TURN[t]))[0]
    if len(ii) < 100: continue
    o = np.argsort(np.argsort(TURN[t, ii])); turn_pct[t, ii] = (o + 0.5)/len(ii)

def seg_of(t): return 1 if t <= t23 else 2
def dist(label, vals):
    v = np.asarray(vals, float); fin = v[np.isfinite(v)]
    if len(fin) == 0:
        print(f"TURN {label} n=0"); return None
    q = np.percentile(fin, [10, 25, 50, 75, 90])
    print(f"TURN {label} n={len(v)} finite={len(fin)} cov={len(fin)/len(v):.4f} "
          f"mean={fin.mean():.4f} p10={q[0]:.4f} p25={q[1]:.4f} med={q[2]:.4f} p75={q[3]:.4f} p90={q[4]:.4f} "
          f"lt0.5={(fin < 0.5).mean():.4f} lt1={(fin < 1).mean():.4f} gt3={(fin > 3).mean():.4f} gt5={(fin > 5).mean():.4f}")
    return dict(n=len(v), finite=len(fin), mean=float(fin.mean()), med=float(q[2]),
                p10=float(q[0]), p90=float(q[4]))

# candidate / leg / control stock-day sets: (t_entry, stock)
cand_pairs = [(t, int(i)) for t in sorted(cv) for i in cv[t]]
leg_pairs = [(lg['entry_t'], lg['stock']) for lg in all_legs]
ctrl_mask = elig_b.copy(); ctrl_mask[e:] = False; ctrl_mask[:s] = False
print(f"SETS cand_sd={len(cand_pairs)} cand_uniq={len(set(i for _, i in cand_pairs))} "
      f"leg_pooled={len(leg_pairs)} leg_uniq={len(set(i for _, i in leg_pairs))} ctrl_sd={int(ctrl_mask.sum())}")
# control values via boolean indexing (no pair list): sig=TURN[t-1], entry=TURN[t]
sig_mat = np.vstack([TURN[:1], TURN[:-1]]); pct_sig_mat = np.vstack([turn_pct[:1], turn_pct[:-1]])
t20_mat = np.full(TURN.shape, np.nan, dtype=np.float32)
for _t in range(s, e):
    t20_mat[_t] = turn20(_t)
CTRL_MATS = {'sig': sig_mat, 'entry': TURN, 't20': t20_mat, 'pct_sig': pct_sig_mat}
def ctrl_vals(seg_filter_t, kind):
    rows = np.array([seg_filter_t(_t) for _t in range(T)])
    m = ctrl_mask & rows[:, None]
    return CTRL_MATS[kind][m].astype(float)
t20_cache = {}
def vals_for(pairs, kind):
    out = []
    for t, i in pairs:
        if kind == 'sig': out.append(TURN[t-1, i])
        elif kind == 'entry': out.append(TURN[t, i])
        elif kind == 'pct_sig': out.append(turn_pct[t-1, i])
        elif kind == 't20':
            if t not in t20_cache: t20_cache[t] = turn20(t)
            out.append(t20_cache[t][i])
    return out
res = {}
for seg_label, seg_filter in [('ALL', lambda t: True), ('SEG1_2021_23', lambda t: seg_of(t) == 1),
                              ('SEG2_2024_26', lambda t: seg_of(t) == 2)]:
    for set_label, pairs in [('CAND', cand_pairs), ('LEG', leg_pairs)]:
        pp = [(t, i) for t, i in pairs if seg_filter(t)]
        for kind in ('sig', 'entry', 't20', 'pct_sig'):
            res[(seg_label, set_label, kind)] = dist(f"{seg_label} {set_label} {kind}", vals_for(pp, kind))
    for kind in ('sig', 'entry', 't20', 'pct_sig'):
        res[(seg_label, 'CTRL_EW', kind)] = dist(f"{seg_label} CTRL_EW {kind}", ctrl_vals(seg_filter, kind))
    for kind in ('sig', 't20', 'pct_sig'):
        c, l, k = (res[(seg_label, x, kind)] for x in ('CAND', 'LEG', 'CTRL_EW'))
        if c and l and k:
            print(f"RATIO {seg_label} {kind} cand_med/ctrl_med={c['med']/k['med']:.4f} "
                  f"leg_med/ctrl_med={l['med']/k['med']:.4f} cand_mean/ctrl_mean={c['mean']/k['mean']:.4f} "
                  f"leg_mean/ctrl_mean={l['mean']/k['mean']:.4f}")
# yearly candidate/leg signal-turn median vs control
for yr in range(2021, 2027):
    row = []
    for set_label, pairs in [('CAND', cand_pairs), ('LEG', leg_pairs)]:
        pp = [(t, i) for t, i in pairs if days[t][:4] == str(yr)]
        v = np.array(vals_for(pp, 'sig'), float); v = v[np.isfinite(v)]
        row.append(f"{set_label} n={len(pp)} med={np.median(v):.4f} mean={v.mean():.4f}" if len(v) else f"{set_label} n=0")
    v = ctrl_vals(lambda _t, yr=yr: days[_t][:4] == str(yr), 'sig'); v = v[np.isfinite(v)]
    row.append(f"CTRL_EW n={len(v)} med={np.median(v):.4f} mean={v.mean():.4f}")
    print(f"YEAR {yr} " + " | ".join(row))
# w_entry-weighted leg signal turn
for seg_label, seg_filter in [('ALL', lambda t: True), ('SEG1_2021_23', lambda t: seg_of(t) == 1),
                              ('SEG2_2024_26', lambda t: seg_of(t) == 2)]:
    lgs = [lg for lg in all_legs if seg_filter(lg['entry_t'])]
    v = np.array([TURN[lg['entry_t']-1, lg['stock']] for lg in lgs], float)
    w = np.array([lg['w_entry'] for lg in lgs], float); m = np.isfinite(v)
    print(f"LEG_W {seg_label} n={len(lgs)} wmean_sig_turn={np.sum(v[m]*w[m])/np.sum(w[m]):.4f} "
          f"unweighted_mean={v[m].mean():.4f}")

# pool churn: consecutive candidate days overlap; leg frequency
cand_days_sorted = sorted(cv)
for seg_label, seg_filter in [('ALL', lambda t: True), ('SEG1_2021_23', lambda t: seg_of(t) == 1),
                              ('SEG2_2024_26', lambda t: seg_of(t) == 2)]:
    jac = []; new_share = []; sizes = []
    prev = None
    for t in cand_days_sorted:
        cur = set(int(i) for i in cv[t])
        if seg_filter(t):
            sizes.append(len(cur))
            if prev is not None:
                jac.append(len(cur & prev)/len(cur | prev) if cur | prev else np.nan)
                new_share.append(len(cur - prev)/len(cur) if cur else np.nan)
        prev = cur
    lgs = [lg for lg in all_legs if seg_filter(lg['entry_t'])]
    yrs = 3.0 if seg_label != 'ALL' else (e - s + 1)/243.0
    print(f"CHURN {seg_label} cand_days={len(sizes)} cand_per_day_med={np.median(sizes):.1f} "
          f"mean={np.mean(sizes):.2f} jaccard_prev_candday_med={np.median(jac):.4f} mean={np.mean(jac):.4f} "
          f"new_vs_prev_med={np.median(new_share):.4f} legs_per_seed={len(lgs)/30:.1f} "
          f"legs_per_seed_year={len(lgs)/30/yrs:.1f}")

# ---- industry concentration ----
def hhi(counter, mapped_only=False):
    items = [(k, v) for k, v in counter.items() if not (mapped_only and k == "UNMAPPED")]
    tot = sum(v for _, v in items)
    return float(sum((v/tot)**2 for _, v in items)) if tot else float('nan')
def ind_dist(label, pairs, uniq=False):
    if uniq:
        stocks = sorted(set(i for _, i in pairs)); ctr = Counter(ind[i] for i in stocks); tot = len(stocks)
    else:
        ctr = Counter(ind[i] for _, i in pairs); tot = len(pairs)
    top = [(k, v) for k, v in ctr.most_common() if k != "UNMAPPED"][:5]
    h_in, h_map = hhi(ctr), hhi(ctr, True)
    print(f"INDHHI {label} n={tot} mapped_share={1 - ctr['UNMAPPED']/tot:.4f} unmapped={ctr['UNMAPPED']} "
          f"hhi_incl={h_in:.4f} hhi_mapped={h_map:.4f} eff_n_mapped={1/h_map:.2f} n_cat={len(ctr)} "
          f"top5=" + ",".join(f"{k}:{v/tot:.4f}" for k, v in top) +
          f" top3_share={sum(v for _, v in top[:3])/tot:.4f} top5_share={sum(v for _, v in top)/tot:.4f}")
    return ctr
ind_ctrs = {}
for seg_label, seg_filter in [('ALL', lambda t: True), ('SEG1_2021_23', lambda t: seg_of(t) == 1),
                              ('SEG2_2024_26', lambda t: seg_of(t) == 2)]:
    for set_label, pairs in [('CAND_SD', cand_pairs), ('LEG', leg_pairs)]:
        pp = [(t, i) for t, i in pairs if seg_filter(t)]
        ind_ctrs[(seg_label, set_label)] = ind_dist(f"{seg_label} {set_label}", pp)
    _rows = np.array([seg_filter(_t) for _t in range(T)])
    _m = ctrl_mask & _rows[:, None]
    _codes = np.array([sorted(set(ind)).index(x) for x in ind])
    _bc = np.bincount(np.broadcast_to(_codes, (T, N))[_m], minlength=len(set(ind)))
    _ctr = Counter({k: int(_bc[sorted(set(ind)).index(k)]) for k in set(ind) if _bc[sorted(set(ind)).index(k)] > 0})
    ind_ctrs[(seg_label, 'CTRL_EW')] = _ctr
    _tot = sum(_ctr.values()); _top = [(k, v) for k, v in _ctr.most_common() if k != "UNMAPPED"][:5]
    print(f"INDHHI {seg_label} CTRL_EW n={_tot} mapped_share={1 - _ctr['UNMAPPED']/_tot:.4f} unmapped={_ctr['UNMAPPED']} "
          f"hhi_incl={hhi(_ctr):.4f} hhi_mapped={hhi(_ctr, True):.4f} eff_n_mapped={1/hhi(_ctr, True):.2f} n_cat={len(_ctr)} "
          f"top5=" + ",".join(f"{k}:{v/_tot:.4f}" for k, v in _top) +
          f" top3_share={sum(v for _, v in _top[:3])/_tot:.4f} top5_share={sum(v for _, v in _top)/_tot:.4f}")
    for set_label, pairs in [('CAND_UNIQ', cand_pairs), ('LEG_UNIQ', leg_pairs)]:
        pp = [(t, i) for t, i in pairs if seg_filter(t)]
        ind_dist(f"{seg_label} {set_label}", pp, uniq=True)
# per-industry table (full + segment shares, cand/leg/ctrl)
all_inds = sorted(set(ind), key=lambda k: -ind_ctrs[('ALL', 'LEG')].get(k, 0))
print("INDTABLE industry panel cand_share leg_share ctrl_share cand_seg1 cand_seg2 leg_seg1 leg_seg2 ctrl_seg1 ctrl_seg2")
for k in all_inds:
    def sh(seg, st):
        ctr = ind_ctrs[(seg, st)]; tot = sum(ctr.values())
        return ctr.get(k, 0)/tot if tot else 0.0
    print(f"IND {k} panel={int((ind_arr == k).sum())} cand={sh('ALL','CAND_SD'):.4f} leg={sh('ALL','LEG'):.4f} "
          f"ctrl={sh('ALL','CTRL_EW'):.4f} cand_s1={sh('SEG1_2021_23','CAND_SD'):.4f} cand_s2={sh('SEG2_2024_26','CAND_SD'):.4f} "
          f"leg_s1={sh('SEG1_2021_23','LEG'):.4f} leg_s2={sh('SEG2_2024_26','LEG'):.4f} "
          f"ctrl_s1={sh('SEG1_2021_23','CTRL_EW'):.4f} ctrl_s2={sh('SEG2_2024_26','CTRL_EW'):.4f}")
# PIT-at-entry sensitivity for legs (latest VARYDATE <= entry date vs static)
pit_diff = pit_nomap = 0
for lg in all_legs:
    c = code6[lg['stock']]; ed = days[lg['entry_t']]
    rs = [r for r in sw_rows_by_code.get(c, []) if r["VARYDATE"] <= ed]
    pit = sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] if rs else "UNMAPPED_PIT"
    if pit == "UNMAPPED_PIT" and ind[lg['stock']] != "UNMAPPED": pit_nomap += 1
    elif pit != ind[lg['stock']]: pit_diff += 1
print(f"IND_PIT_SENS legs={len(all_legs)} pit_diff_vs_static={pit_diff} pit_nomap_static_mapped={pit_nomap}")
print("NOTE turn unit=percent (panel values; cross-checked 600000 2023-12-12 =0.0579 in both "
      "turn_aligned_v2 and data-3y turnover column); industry static SW L1, VARYDATE semantics unverified")
print("formal_pass=0 (turnover/industry concentration audit only; frozen rule unchanged, "
      "62 remains paper-only, no pass claim, no odd/even split-half needed for audit)")
