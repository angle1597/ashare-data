#!/usr/bin/env python3
"""4548 62 worst-20-week drawdown attribution (industry / stock / market env).

Frozen 62 burst-day variant, calibre copied from 4541/4542 (4539 engine):
mainboard incl. in-panel delisted, PIT isST<0.5, price>=3, nhist>=120,
bad60==0, r20 pct>0.6 / amt20 pct<=0.2 / off60 pct<=0.2, burst days
(mask>20 at t-1) skipped, entry t close (not sealed limit-up), 8 slots
random (30 seeds), exit t+10 close deferred on sealed limit-down,
per-leg round-trip cost. T+1-executable (signal t-1, entry t close).

Worst weeks: ISO-week simple return of the 30-seed median daily curve
(302 weekly intervals, same week ends as 4542), base cost 0.5%.
Attribution identity per seed per day: eq[t]-eq[t-1] decomposed by slot
(held: cap*(P[t]-P[t-1])/ent; exit day: cap*(gross-cost)-cap*P[t-1]/ent,
split price vs -cost*cap; entry day/cash: 0). Weekly stock/industry
contribution = mean over 30 seeds of sum(daily contrib)/eq[prev week end];
sums to mean-seed weekly simple return (reported beside median-curve
return; arithmetic pp sums over 20 weeks ignore compounding, labelled).
Industry: local SW L1 static recipe of 2892/4542 (max-VARYDATE F004V,
VARYDATE semantics unverified, NOT strict PIT; UNMAPPED kept separate).
Market env: PIT mainboard equal-weight bench (4542 canonical), breadth,
down-days, realised vol. Audit only, trials_new=0, formal_pass=0.
Run: python3 run.py > output.txt
"""
import pathlib, datetime, warnings, csv, glob, json, os
from collections import Counter, defaultdict
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} isST_missing_marker=none_bool_panel(fail-closed_not_testable_unverified) trials_new=0")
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

# ---- PIT equal-weight benchmark / control (4542 canonical) ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid)
elig_b[1:] = (main[None, :] & valid[:-1] & (ISST[:-1] < 0.5) & (Cf[:-1] >= 3) & valid[1:])
cnt_b = elig_b.sum(1)
r_b = np.where(cnt_b > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt_b, 1), 0.0)
print(f"BENCH_FUNNEL elig_stockdays={int(elig_b[s:e+1].sum())} per_day_mean={cnt_b[s:e+1].mean():.1f} min={int(cnt_b[s:e+1].min())} max={int(cnt_b[s:e+1].max())}")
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
    print(f"BENCH rate={rate:.4f} term={b[-1]:.4f} dd={np.min(b/np.maximum.accumulate(b)-1):.4f} seg1={b[t23-s]:.4f} seg2={b[-1]/b[t23-s]:.4f}")
assert abs(bench[0.0][-1]-1.3380) < 0.00005 and abs(bench[0.005][-1]-1.2434) < 0.00005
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
cv = {}; burst_days = 0; mask_sd = 0; burst_set = set()
for t in range(s, e):
    mask_sd += int(mask[t-1].sum())
    if int(mask[t-1].sum()) > 20:
        burst_days += 1; burst_set.add(t); continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cv[t] = ii
cand_total = sum(len(v) for v in cv.values())
print(f"FUNNEL elig_stockdays_window={int(elig[s:e].sum())} mask_stockdays_signal={mask_sd} burst_days_skipped={burst_days} cand_days={len(cv)}")
print(f"CAND62 total={cand_total} cand_days={len(cv)}")
assert cand_total == 6258 and len(cv) == 1182
print("REPLICA_OK cand62 total=6258 cand_days=1182")

# week intervals (4542 week ends); interval i>=1: k in (wk_endk[i-1], wk_endk[i]]
wk_keys = []; wk_endk = []; seen = {}
for k, t in enumerate(range(s, e+1)):
    key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen:
        seen[key] = len(wk_keys); wk_keys.append(key); wk_endk.append(k)
    else:
        wk_endk[seen[key]] = k
wk_endk = np.array(wk_endk); NW = len(wk_endk) - 1
week_of_k = np.full(L_, -1, int)
for i in range(1, len(wk_endk)):
    week_of_k[wk_endk[i-1]+1:wk_endk[i]+1] = i
print(f"WEEKS intervals={NW} first_end={days[s+wk_endk[0]]} last_end={days[s+wk_endk[-1]]} partial_first_days={wk_endk[0]+1}")

def run62(seed, cost, record=False):
    K = 8; rng = np.random.default_rng(seed)
    cap = np.full(K, 0.125); hold_i = np.full(K, -1); ent_f = np.ones(K); exd = np.zeros(K, int)
    eq = np.zeros(L_); legs = 0; leg_list = []; open_leg = [None]*K
    contrib = defaultdict(float); cost_c = defaultdict(float)   # (week,stock)->raw, week->raw cost
    entries_w = Counter(); exits_w = Counter(); hold_snap = {}   # k -> [(stock, value)]
    prev_val = np.full(K, 0.125)  # slot value at prev close (cash=cap)
    for t in range(s, e+1):
        k = t - s; wi = week_of_k[k]
        for j in range(K):
            if hold_i[j] >= 0 and t >= exd[j] and ((traded[t, hold_i[j]] and not dnS[t, hold_i[j]]) or t == e):
                gross = float(P[t, hold_i[j]]/ent_f[j])
                if record and wi > 0:
                    contrib[(wi, int(hold_i[j]))] += cap[j]*(gross - cost) - prev_val[j]
                    cost_c[wi] += -cost*cap[j]
                if record and wi > 0: exits_w[wi] += 1
                cap[j] *= float(gross - cost); legs += 1
                lg = open_leg[j]; lg['exit_t'] = t; lg['gross'] = gross; lg['net'] = gross - cost
                leg_list.append(lg); open_leg[j] = None; hold_i[j] = -1
        if t < e and t in cv:
            free = [j for j in range(K) if hold_i[j] < 0]
            held = set(h for h in hold_i if h >= 0)
            cl = [i for i in cv[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                tot = float(sum(cap[kk]*(P[t, hold_i[kk]]/ent_f[kk] if hold_i[kk] >= 0 else 1.0) for kk in range(K)))
                for j, i in zip(free, pick):
                    hold_i[j] = int(i); exd[j] = t + 10; ent_f[j] = P[t, i]
                    open_leg[j] = dict(seed=seed, slot=j, stock=int(i), sym=syms[int(i)], entry_t=t,
                                       w_entry=float(cap[j]/tot), cap_entry=float(cap[j]))
                    if record and wi > 0: entries_w[wi] += 1
        v = cap.copy()
        for j in range(K):
            if hold_i[j] >= 0:
                v[j] = cap[j]*P[t, hold_i[j]]/ent_f[j]
                # held-through contribution (not exit day: slot freed/re-entered has prev=cash or new entry value=cap)
                if record and wi > 0 and open_leg[j] is not None and open_leg[j]['entry_t'] < t:
                    contrib[(wi, int(hold_i[j]))] += v[j] - prev_val[j]
        eq[k] = v.sum()
        if record and k in set(wk_endk.tolist()):
            hold_snap[k] = [(int(hold_i[j]), float(v[j])) for j in range(K) if hold_i[j] >= 0]
        prev_val = v.copy()
    for j in range(K):
        if open_leg[j] is not None:
            lg = open_leg[j]; lg['exit_t'] = e+1
            lg['gross'] = float(P[e, hold_i[j]]/ent_f[j]); lg['net'] = lg['gross'] - cost
            leg_list.append(lg)
    return eq, legs, leg_list, contrib, cost_c, entries_w, exits_w, hold_snap

def weekly_simple(nav): return nav[wk_endk[1:]]/nav[wk_endk[:-1]] - 1
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
term_med = {}; med_curves = {}
for cost in COSTS:
    rr = [run62(sd, cost) for sd in range(30)]
    eqs = np.array([x[0] for x in rr]); term_med[cost] = float(np.median(eqs[:, -1]))
    med = np.median(eqs, axis=0); med_curves[cost] = med
    y = weekly_log(med); x = weekly_log(bench[cost])
    dd = float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    print(f"COST62 cost={cost:.4f} term_med={term_med[cost]:.4f} p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_med={dd:.4f} seg1_med={np.median(eqs[:,t23-s]):.4f} seg2_med={np.median(eqs[:,-1]/eqs[:,t23-s]):.4f} "
          f"week_t={tstat(y):.3f} excess_week_t={tstat(y-x):.3f} bench_term={bench[cost][-1]:.4f} weeks={len(y)}")
assert abs(term_med[0.005]-2.7307) < 0.00005 and abs(term_med[0.0025]-3.5975) < 0.00005 and abs(term_med[0.01]-1.5725) < 0.00005
print(f"REPLICA_OK 4539 term_med 0.25pct={term_med[0.0025]:.4f} 0.5pct={term_med[0.005]:.4f} 1pct={term_med[0.01]:.4f}")

# base cost 0.5% with attribution recording (same seeds -> same picks)
rr = [run62(sd, 0.005, record=True) for sd in range(30)]
eqs = np.array([x[0] for x in rr]); med = np.median(eqs, axis=0)
assert np.allclose(med, med_curves[0.005])
wk_med = weekly_simple(med); wk_bench_g = weekly_simple(bench[0.0]); wk_bench_c = weekly_simple(bench[0.005])
wk_seed = np.array([weekly_simple(eq) for eq in eqs])          # 30 x NW
wk_mean_seed = wk_seed.mean(0)
order = np.argsort(wk_med); worst = order[:20]; best = order[-20:]
print(f"WEEKRET n={NW} med_curve mean={wk_med.mean():.4f} med={np.median(wk_med):.4f} sd={wk_med.std(ddof=1):.4f} "
      f"neg_share={(wk_med<0).mean():.4f} worst={wk_med[order[0]]:.4f} best={wk_med[order[-1]]:.4f} "
      f"bench_gross_mean={wk_bench_g.mean():.4f} corr_med_bench={np.corrcoef(wk_med,wk_bench_g)[0,1]:.4f} "
      f"beta={np.cov(wk_med,wk_bench_g)[0,1]/np.var(wk_bench_g,ddof=1):.4f}")
# identity check: mean-seed weekly return vs summed contributions
contrib_mean = defaultdict(float); cost_mean = defaultdict(float)
for sd, x in enumerate(rr):
    eq = x[0]
    for (wi, stk), val in x[3].items():
        contrib_mean[(wi, stk)] += val/eq[wk_endk[wi-1]]/30
    for wi, val in x[4].items():
        cost_mean[wi] += val/eq[wk_endk[wi-1]]/30
chk = []
for i in range(NW):
    tot = sum(v for (wi, _), v in contrib_mean.items() if wi == i+1)
    chk.append(abs(tot - wk_mean_seed[i]))
print(f"ATTRIB_IDENTITY max_abs_diff={max(chk):.2e} mean_abs_diff={np.mean(chk):.2e} (contrib sum vs mean-seed weekly simple return)")

# ---- industry map (4542 recipe verbatim) ----
WS = os.path.expanduser("~/workspace")
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""), "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items()) for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
for _f in sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") + glob.glob(f"{WS}/helper*/out/sw_rows_*.csv")):
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen_src = set()
for _label, _rows in sw_sources:
    _seen_src |= set(r["code"] for r in _rows)
    for r in _rows:
        if r["F004V"]: sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] for c, rs in sw_rows_by_code.items()}
code6 = [x[-6:] for x in syms]
ind = [ind_of_code.get(c, "UNMAPPED") for c in code6]
print(f"SW sources={len(sw_sources)} union_codes={len(_seen_src)} industries={len(set(ind_of_code.values()))} "
      f"panel_mapped={sum(1 for x in ind if x!='UNMAPPED')}/{N} static_latest_VARYDATE_not_strict_PIT_unverified")

# ---- market environment per week ----
def week_env(i):  # i: 0-based weekly index, interval wi=i+1
    k0, k1 = wk_endk[i], wk_endk[i+1]; t0, t1 = s+k0, s+k1
    uni = main & valid[t0] & (ISST[t0] < 0.5) & (Cf[t0] >= 3)
    wr = P[t1, uni]/P[t0, uni] - 1
    daily = r_b[t0+1:t1+1]
    return dict(n_uni=int(uni.sum()), breadth_pos=float((wr > 0).mean()), breadth_med=float(np.median(wr)),
                breadth_p10=float(np.percentile(wr, 10)), down_days=int((daily < 0).sum()), ndays=int(t1-t0),
                vol=float(daily.std(ddof=1)*np.sqrt(5)) if len(daily) > 1 else float('nan'),
                burst=int(sum(1 for t in range(t0+1, t1+1) if t in burst_set)),
                cand=int(sum(len(cv[t]) for t in range(t0+1, t1+1) if t in cv)),
                dn_share=float(dnS[t0+1:t1+1][:, uni].mean()), lu_share=float(luS[t0+1:t1+1][:, uni].mean()))
env = [week_env(i) for i in range(NW)]

def agg_weeks(idxs):
    stk = defaultdict(float); indc = defaultdict(float); weeks_present = defaultdict(set)
    for i in idxs:
        for (wi, st), v in contrib_mean.items():
            if wi == i+1:
                stk[st] += v; indc[ind[st]] += v; weeks_present[st].add(i)
    return stk, indc, weeks_present

for label, idxs in [('WORST20', worst), ('BEST20', best), ('ALL', np.arange(NW))]:
    idxs = list(idxs)
    print(f"AGG {label} n_weeks={len(idxs)} med_curve_ret_sum={wk_med[idxs].sum():.4f} mean_seed_ret_sum={wk_mean_seed[idxs].sum():.4f} "
          f"bench_gross_sum={wk_bench_g[idxs].sum():.4f} bench_cost05_sum={wk_bench_c[idxs].sum():.4f} "
          f"excess_meanseed_vs_benchgross_sum={wk_mean_seed[idxs].sum()-wk_bench_g[idxs].sum():.4f} "
          f"cost_drag_sum={sum(cost_mean[i+1] for i in idxs):.4f} "
          f"bench_neg_weeks={int((wk_bench_g[idxs]<0).sum())}/{len(idxs)} "
          f"breadth_pos_mean={np.mean([env[i]['breadth_pos'] for i in idxs]):.4f} "
          f"breadth_med_mean={np.mean([env[i]['breadth_med'] for i in idxs]):.4f} "
          f"down_days_mean={np.mean([env[i]['down_days'] for i in idxs]):.2f} vol_mean={np.nanmean([env[i]['vol'] for i in idxs]):.4f} "
          f"burst_mean={np.mean([env[i]['burst'] for i in idxs]):.2f} cand_mean={np.mean([env[i]['cand'] for i in idxs]):.1f} "
          f"dn_share_mean={np.mean([env[i]['dn_share'] for i in idxs]):.4f}")
    yrs = Counter(days[s+wk_endk[i+1]][:4] for i in idxs)
    seg1 = sum(1 for i in idxs if s+wk_endk[i+1] <= t23)
    print(f"AGG {label} by_year=" + ",".join(f"{y}:{yrs[y]}" for y in sorted(yrs)) + f" seg1_2021_23={seg1} seg2_2024_26={len(idxs)-seg1}")

# holdings at start of worst weeks (prev week end, mean weight across seeds)
def start_weights(idxs):
    w_ind = defaultdict(float); w_cash = []; n_hold = []
    for i in idxs:
        k0 = wk_endk[i]
        for sd, x in enumerate(rr):
            snap = x[7].get(k0, []); eq0 = x[0][k0]
            w_cash.append(1 - sum(v for _, v in snap)/eq0); n_hold.append(len(snap))
            for st, v in snap: w_ind[ind[st]] += v/eq0/30/len(idxs)
    return w_ind, float(np.mean(w_cash)), float(np.mean(n_hold))
for label, idxs in [('WORST20', list(worst)), ('ALL', list(range(NW)))]:
    wi_, cash, nh = start_weights(idxs)
    top = sorted(wi_.items(), key=lambda kv: -kv[1])[:6]
    print(f"STARTW {label} cash_mean={cash:.4f} nhold_mean={nh:.2f} top_ind=" + ",".join(f"{k}:{v:.4f}" for k, v in top))

print("WORST20_TABLE rank week_start_excl week_end med_ret mean_seed_ret bench_gross bench_cost05 excess_vs_benchg cost_drag breadth_pos breadth_med down_days/ndays vol burst cand top_neg_industry:pp top_neg_stock:pp:industry n_stocks_contrib entries_per_seed exits_per_seed")
for rank, i in enumerate(worst, 1):
    stk_i = {st: v for (wi, st), v in contrib_mean.items() if wi == i+1}
    ind_i = defaultdict(float)
    for st, v in stk_i.items(): ind_i[ind[st]] += v
    t_ind = min(ind_i.items(), key=lambda kv: kv[1]); t_stk = min(stk_i.items(), key=lambda kv: kv[1])
    ent = np.mean([x[5][i+1] for x in rr]); exi = np.mean([x[6][i+1] for x in rr])
    en = env[i]
    print(f"WORST rank={rank} start={days[s+wk_endk[i]]} end={days[s+wk_endk[i+1]]} med_ret={wk_med[i]:.4f} mean_seed_ret={wk_mean_seed[i]:.4f} "
          f"seed_ret_p10={np.percentile(wk_seed[:,i],10):.4f} seed_ret_p90={np.percentile(wk_seed[:,i],90):.4f} "
          f"bench_gross={wk_bench_g[i]:.4f} bench_cost05={wk_bench_c[i]:.4f} excess={wk_mean_seed[i]-wk_bench_g[i]:.4f} cost_drag={cost_mean[i+1]:.4f} "
          f"breadth_pos={en['breadth_pos']:.4f} breadth_med={en['breadth_med']:.4f} down={en['down_days']}/{en['ndays']} vol={en['vol']:.4f} "
          f"burst={en['burst']} cand={en['cand']} dn_share={en['dn_share']:.4f} "
          f"top_neg_ind={t_ind[0]}:{t_ind[1]:.4f} top_neg_stock={syms[t_stk[0]]}:{t_stk[1]:.4f}:{ind[t_stk[0]]} "
          f"n_stocks={len(stk_i)} entries_per_seed={ent:.2f} exits_per_seed={exi:.2f}")

stk_w, ind_w, pres_w = agg_weeks(list(worst))
stk_a, ind_a, _ = agg_weeks(list(range(NW)))
tot_w = sum(stk_w.values()); neg_w = sum(v for v in stk_w.values() if v < 0)
print(f"CONC WORST20 total_contrib={tot_w:.4f} neg_stock_contrib_sum={neg_w:.4f} n_stocks={len(stk_w)}")
for kk in (1, 3, 5, 10, 20):
    topn = sorted(stk_w.values())[:kk]
    print(f"CONC WORST20 top{kk}_neg_stocks_sum={sum(topn):.4f} share_of_total_loss={sum(topn)/tot_w:.4f} share_of_neg={sum(topn)/neg_w:.4f}")
top_ind_neg = sorted(ind_w.items(), key=lambda kv: kv[1])
for kk in (1, 3, 5):
    print(f"CONC WORST20 top{kk}_neg_industries_sum={sum(v for _, v in top_ind_neg[:kk]):.4f} share_of_total_loss={sum(v for _, v in top_ind_neg[:kk])/tot_w:.4f}")
print("INDUSTRY_WORST20 industry contrib_worst20pp contrib_allpp share_of_worst20_loss")
for k, v in sorted(ind_w.items(), key=lambda kv: kv[1]):
    print(f"INDW {k} worst20={v:.4f} all={ind_a.get(k,0):.4f} share_loss={v/tot_w:.4f}")
print("STOCK_WORST20_TOP25 sym industry contrib_pp weeks_present")
for st, v in sorted(stk_w.items(), key=lambda kv: kv[1])[:25]:
    print(f"STKW {syms[st]} {ind[st]} contrib={v:.4f} weeks_present={len(pres_w[st])}")
print("STOCK_WORST20_TOP10_POS sym industry contrib_pp weeks_present")
for st, v in sorted(stk_w.items(), key=lambda kv: -kv[1])[:10]:
    print(f"STKP {syms[st]} {ind[st]} contrib={v:.4f} weeks_present={len(pres_w[st])}")

# cost-tier sensitivity of worst-week identity (median curve)
for cost in COSTS:
    w = weekly_simple(med_curves[cost]); wo = set(np.argsort(w)[:20].tolist())
    print(f"COSTTIER cost={cost:.4f} worst20_sum={w[sorted(wo)].sum():.4f} overlap_with_base05={len(wo & set(worst.tolist()))}/20 "
          f"base_worst20_ret_sum_at_this_cost={w[worst].sum():.4f}")
# segment weekly stats
for label, cond in [('SEG1_2021_23', lambda i: s+wk_endk[i+1] <= t23), ('SEG2_2024_26', lambda i: s+wk_endk[i+1] > t23)]:
    idx = [i for i in range(NW) if cond(i)]
    print(f"SEG {label} weeks={len(idx)} med_ret_mean={wk_med[idx].mean():.4f} neg_share={(wk_med[idx]<0).mean():.4f} "
          f"bench_gross_mean={wk_bench_g[idx].mean():.4f} worst_in_seg={wk_med[idx].min():.4f} worst20_members={sum(1 for i in worst if cond(i))}")
print("NOTE industry static SW L1 not strict PIT (VARYDATE semantics unverified); UNMAPPED separate; "
      "contrib pp are arithmetic sums of weekly simple-return contributions, compounding ignored; "
      "worst-week selection is ex-post descriptive, no rule change/threshold scan")
print("formal_pass=0 (worst-week attribution audit only; frozen rule unchanged, 62 paper-only, no pass claim)")
