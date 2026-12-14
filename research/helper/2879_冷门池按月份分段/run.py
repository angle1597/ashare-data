"""2879 cold-pool monthly breakdown: frozen 62 single-slot engine copied
verbatim from helper2801_2805/2801 run.py (1645 engine); only addition is
per-trade recording inside cold_run (entry/exit/symbol/net05, no logic or RNG
change) plus monthly aggregation. Anchors asserted first: single-slot full
2.3442 / odd 2.0377 / even 1.5890 (8-slot 2.1868 also checked).
Caliber (unique): trades grouped by ENTRY month; completed trades only
(exit executed; incomplete at end excluded and counted); net05 = gross
holding return - 0.005 round-trip cost (main cost). Pooled over seeds 0-29
(seeds share signals, not independent). Calendar-month NAV return per seed =
eq[last trading day of month]/eq[last trading day of prior month]-1 (first
month base 1.0), reported as 30-seed median/p10/p90. Attribution columns are
only verifiable quantities: same-month half-local equal-weight return,
median overlapping holding trades, entry-gate open days (above[t-1]).
Descriptive only: formal_pass=0, no rule/threshold/split change.
"""
import os, warnings, json, math
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
last_digit = np.array([int(s[-1]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"SPLIT odd_lastdigit_main={int((main & (last_digit % 2 == 1)).sum())} "
      f"even_lastdigit_main={int((main & (last_digit % 2 == 0)).sum())}")

# ---------- shared features (1625/1632 Leg A verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def half_setup(half_mask):
    """All half-local: mret/gate/EQW, elig, mask. half_mask=None => full."""
    hm = np.ones(N, bool) if half_mask is None else half_mask
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_, a=s0):
    cands = [None]*T
    for t in range(a, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a=s0, K=8, Hd=10, nsim=30, seed_off=0):
    """1632 Leg A cold_run verbatim; seed_off only for resample line."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0; trades = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    trades.append(dict(seed=int(k+seed_off), sym=syms[i], entry_t=int(ent[j]),
                                       exit_t=int(t), gross=float(r), net05=float(r-0.005)))
                    hold[j] = -1; ntr += 1
            if t < e0:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            hold_days += sum(1 for h in hold if h >= 0)
            pend_days += sum(1 for h in pend if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        curves.append(eq); trades_l.append(trades)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days,
                            incomplete=int(sum(1 for h in hold if h >= 0))))
    return np.array(curves), stats_l, trades_l

# ---------- stats ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

def seg_medians(cur05):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        segs.append(float(np.median(cur05[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        yrs.append(float(np.median(cur05[:, idx[-1]]/base)))
    return segs, yrs

def report(name, curves, mret_, trades_med):
    """curves (30, ndays, 3). Prints per-cost lines + weekly t at 0.5%
    vs half-local EQW. Returns dict of 0.5% stats."""
    dts = days[s0:e0+1]
    eqw = np.cumprod(1+mret_[s0:e0+1])
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    out = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        extra = ""
        if ci == 1:
            w, _ = weekly_from(cur, dts)
            t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
            te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
            extra = (f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
                     f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
                     f"nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}")
            segs, yrs = seg_medians(cur)
            out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                       p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                       mdd_worst=float(mdd.min()), segs=segs, yrs=yrs,
                       eqw_term=float(eqw[-1]),
                       eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                                      np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
                       t_eqw_med=float(np.median(te)), t0_med=float(np.median(t0)), nwk=nwk)
        print(f"{name} cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
              f"trades_med={trades_med}" + extra)
    print(f"SEG {name} 2021-23={out['segs'][0]:.4f} 2024-26={out['segs'][1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(out['yrs'])))
    print(f"EQW_LOCAL {name} terminal={out['eqw_term']:.4f} mdd={out['eqw_mdd']:.4f}")
    return out

def funnel(name, fst):
    print(f"FUNNEL {name} att_med={np.median([x['att'] for x in fst]):.0f} "
          f"blk_med={np.median([x['blk'] for x in fst]):.0f} sub_med={np.median([x['sub'] for x in fst]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in fst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in fst]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in fst]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in fst]):.0f} "
          f"pend_days_med={np.median([x['pend_days'] for x in fst]):.0f}")


def five(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _,ok in lines)
    print(f"FIVELINE {name} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a,ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(lines={a:bool(ok) for a,ok in lines}, total=int(n), incr=float(incr))

# ---------- 2879 monthly helpers ----------
DTS = days[s0:e0+1]
MONTHS = sorted(set(x[:7] for x in DTS))
MIDX = {m: [i for i, x in enumerate(DTS) if x[:7] == m] for m in MONTHS}
print(f"MONTHS n={len(MONTHS)} {MONTHS[0]}..{MONTHS[-1]} caliber=entry_month completed_only net05=gross-0.005 pooled_seeds0-29")

def monthly_nav(cur05):
    out = {}
    for m in MONTHS:
        idx = MIDX[m]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        ret = cur05[:, idx[-1]]/base - 1
        out[m] = dict(nav_med=float(np.median(ret)), nav_p10=float(np.percentile(ret, 10)),
                      nav_p90=float(np.percentile(ret, 90)), frac_pos=float((ret > 0).mean()))
    return out

def trade_stats(trades):
    if not trades:
        return dict(n=0, win=None, mean=None, median=None)
    net = np.array([t["net05"] for t in trades])
    return dict(n=int(len(net)), win=float((net > 0).mean()),
                mean=float(net.mean()), median=float(np.median(net)))

RESULTS = {"task": "2879_冷门池按月份分段", "formal_pass": 0,
  "caliber": "entry month; completed trades only; net05=gross-0.005; pooled seeds 0-29 (not independent); month NAV return = eq month-end / eq prior month-end -1, 30-seed median; attribution = half-local EQW month return, median overlapping holding trades, entry-gate days above[t-1]",
  "months": MONTHS, "groups": {}}
GROUP_MONTHLY = {}

def run_group(label, hm, anchor_med):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N,bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}; strat_cur = None; strat_trades = None; strat_st = None
    for kind, cands, seed_off in [("strat", cold_cands(mask_h, elig_h, above_h), 0),
                                  ("rand", cold_cands(elig_h, elig_h, above_h), 0),
                                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]:
        cur, st, trades_l = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        orig = report(nm, cur, mret_h, int(np.median([x['ntr'] for x in st]))); funnel(nm, st)
        print(f"INCOMPLETE {nm} incomplete_med={np.median([x['incomplete'] for x in st]):.0f} "
              f"completed_pooled={sum(len(x) for x in trades_l)}")
        data[kind] = dict(orig=orig, trades_med=int(np.median([x['ntr'] for x in st])),
                          cost_meds=[float(np.median(cur[:, -1, ci])) for ci in range(3)])
        print(f"COSTMED {nm} orig025/05/10=" + "/".join(f"{x:.4f}" for x in data[kind]['cost_meds']))
        if kind == "strat":
            strat_cur, strat_trades, strat_st = cur, trades_l, st
    ok = abs(data['strat']['orig']['med'] - anchor_med) < 0.00005
    print(f"ANCHOR {label} med={data['strat']['orig']['med']:.4f} must={anchor_med:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    f = five(label, data['strat']['orig'], data['rand']['orig'], data['resample']['orig'])
    # ----- monthly breakdown (strat, 0.5%) -----
    nav = monthly_nav(strat_cur[:, :, 1])
    # compounding check: product of per-seed month factors == terminal (median seed check via all seeds)
    pooled = [t for tl in strat_trades for t in tl]
    overall = trade_stats(pooled)
    print(f"TRADE_OVERALL {label} n_pooled={overall['n']} win={overall['win']:.4f} "
          f"net_mean={overall['mean']:.4f} net_median={overall['median']:.4f} "
          f"trades_per_seed_med={np.median([len(x) for x in strat_trades]):.0f} "
          f"incomplete_med={np.median([x['incomplete'] for x in strat_st]):.0f}")
    rows = []
    for m in MONTHS:
        idx = MIDX[m]; t0, t1 = s0+idx[0], s0+idx[-1]
        eqw_ret = float(np.prod(1+mret_h[t0:t1+1]) - 1)
        gate_days = int(sum(1 for i in idx if above_h[s0+i-1]))
        entries_med = float(np.median([sum(1 for t in tl if days[t['entry_t']][:7] == m) for tl in strat_trades]))
        overlap_med = float(np.median([sum(1 for t in tl if t['entry_t'] <= t1 and t['exit_t'] >= t0) for tl in strat_trades]))
        ts = trade_stats([t for t in pooled if days[t['entry_t']][:7] == m])
        row = dict(month=m, trading_days=len(idx), **nav[m], eqw_ret=eqw_ret,
                   gate_days=gate_days, entries_med=entries_med, overlap_med=overlap_med,
                   entry_n=ts['n'], entry_win=ts['win'], entry_mean=ts['mean'], entry_median=ts['median'])
        rows.append(row)
        win_s = f"{ts['win']:.4f}" if ts['win'] is not None else "NA"
        mean_s = f"{ts['mean']:.4f}" if ts['mean'] is not None else "NA"
        med_s = f"{ts['median']:.4f}" if ts['median'] is not None else "NA"
        print(f"MONTH {label} {m} nav_med={row['nav_med']:.4f} nav_p10={row['nav_p10']:.4f} nav_p90={row['nav_p90']:.4f} "
              f"frac_pos={row['frac_pos']:.4f} eqw={eqw_ret:.4f} gate={gate_days}/{len(idx)} "
              f"entries_med={entries_med:.1f} overlap_med={overlap_med:.1f} "
              f"entry_n={ts['n']} entry_win={win_s} entry_mean={mean_s} entry_median={med_s}")
    worst5 = sorted(rows, key=lambda r: r['nav_med'])[:5]
    best5 = sorted(rows, key=lambda r: r['nav_med'], reverse=True)[:5]
    for tag, lst in [("WORST5", worst5), ("BEST5", best5)]:
        for r in lst:
            win_s = f"{r['entry_win']:.4f}" if r['entry_win'] is not None else "NA"
            print(f"{tag} {label} {r['month']} nav_med={r['nav_med']:.4f} nav_p10={r['nav_p10']:.4f} nav_p90={r['nav_p90']:.4f} "
                  f"frac_pos={r['frac_pos']:.4f} eqw={r['eqw_ret']:.4f} gate={r['gate_days']}/{r['trading_days']} "
                  f"entries_med={r['entries_med']:.1f} overlap_med={r['overlap_med']:.1f} entry_n={r['entry_n']} entry_win={win_s}")
    n_neg = sum(1 for r in rows if r['nav_med'] < -1e-12)
    n_zero = sum(1 for r in rows if abs(r['nav_med']) <= 1e-12)
    print(f"MONTH_SUMMARY {label} months={len(rows)} nav_med_negative={n_neg} nav_med_zero={n_zero} nav_med_positive={len(rows)-n_neg-n_zero} "
          f"median_of_month_nav_med={np.median([r['nav_med'] for r in rows]):.4f} "
          f"months_entry_n0={sum(1 for r in rows if r['entry_n']==0)}")
    # month-of-year (seasonal) aggregation by entry month
    moy = {}
    for mm in range(1, 13):
        key = f"{mm:02d}"
        ts = trade_stats([t for t in pooled if days[t['entry_t']][5:7] == key])
        navs = [r['nav_med'] for r in rows if r['month'][5:7] == key]
        eqws = [r['eqw_ret'] for r in rows if r['month'][5:7] == key]
        moy[key] = dict(**ts, nav_med_of_months=float(np.median(navs)), eqw_med_of_months=float(np.median(eqws)),
                        n_years=len(navs))
        print(f"MONTHOFYEAR {label} {key} entry_n={ts['n']} win={ts['win']:.4f} mean={ts['mean']:.4f} median={ts['median']:.4f} "
              f"nav_med_of_months={moy[key]['nav_med_of_months']:.4f} eqw_med_of_months={moy[key]['eqw_med_of_months']:.4f} n_years={len(navs)}")
    GROUP_MONTHLY[label] = dict(rows=rows, moy=moy, overall=overall)
    g = {k: v for k, v in data.items()}
    g["fiveline"] = f; g["trade_overall"] = overall; g["monthly"] = rows
    g["worst5"] = [r['month'] for r in worst5]; g["best5"] = [r['month'] for r in best5]
    g["monthofyear"] = moy
    RESULTS["groups"][label] = g
    return data

# ---------- anchor 8-slot (1645) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
anc_cur, anc_st, _anc_trades = cold_run(cold_cands(mask_f, elig_f, above_f))
anc = report("ANCHOR_FULL8 62full", anc_cur, mret_f, int(np.median([x["ntr"] for x in anc_st])))
funnel("ANCHOR_FULL8 62full", anc_st)
print(f"ANCHOR 62full8 med={anc['med']:.4f} must=2.1868 match={abs(anc['med']-2.1868)<0.00005}")
assert abs(anc['med']-2.1868) < 0.00005
RESULTS["anchor_8slot_med"] = anc['med']
run_group("FULL1", None, anchor_med=2.3442)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890)

# ---------- odd/even monthly win-rate comparison ----------
print("COMPARE_MONTHOFYEAR month full_n full_win odd_n odd_win even_n even_win odd_minus_even full_navmed odd_navmed even_navmed")
for mm in range(1, 13):
    key = f"{mm:02d}"
    fu, od, ev = (GROUP_MONTHLY[g]['moy'][key] for g in ("FULL1", "ODD", "EVEN"))
    print(f"COMPARE_MONTHOFYEAR {key} {fu['n']} {fu['win']:.4f} {od['n']} {od['win']:.4f} {ev['n']} {ev['win']:.4f} "
          f"{od['win']-ev['win']:.4f} {fu['nav_med_of_months']:.4f} {od['nav_med_of_months']:.4f} {ev['nav_med_of_months']:.4f}")
od_rows = {r['month']: r for r in GROUP_MONTHLY['ODD']['rows']}
ev_rows = {r['month']: r for r in GROUP_MONTHLY['EVEN']['rows']}
both = [(od_rows[m]['entry_win'], ev_rows[m]['entry_win']) for m in MONTHS
        if od_rows[m]['entry_n'] >= 10 and ev_rows[m]['entry_n'] >= 10]
if len(both) > 2:
    a = np.array([x[0] for x in both]); b = np.array([x[1] for x in both])
    print(f"COMPARE_YYYYMM_WIN months_both_n>=10={len(both)} corr_odd_even={np.corrcoef(a,b)[0,1]:.4f} "
          f"mean_abs_diff={np.abs(a-b).mean():.4f} odd_higher_months={int((a>b).sum())} even_higher_months={int((b>a).sum())}")
    RESULTS["compare_yyyymm_win"] = dict(months=len(both), corr=float(np.corrcoef(a,b)[0,1]),
                                         mean_abs_diff=float(np.abs(a-b).mean()),
                                         odd_higher=int((a>b).sum()), even_higher=int((b>a).sum()))
for g in ("FULL1", "ODD", "EVEN"):
    o = GROUP_MONTHLY[g]['overall']
    print(f"COMPARE_OVERALL {g} n_pooled={o['n']} win={o['win']:.4f} net_mean={o['mean']:.4f} net_median={o['median']:.4f}")
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as fh:
    json.dump(clean(RESULTS), fh, ensure_ascii=False, indent=1)
print("NOTE descriptive monthly breakdown only; formal_pass=0; no rule/threshold/split change; pooled seeds not independent")
print("DONE")
