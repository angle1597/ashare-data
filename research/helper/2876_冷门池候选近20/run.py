"""2876 cold-pool last-20d daily table + rolling 20-trade hit rate.
Frozen 62 single-slot engine verbatim from 2801 (1645); anchors asserted.
Daily table = panel last 20 trading days; NAV/DD from same-rule extension
run to panel end (table only; anchor/P2/five-line stay frozen to e0).
Rolling hit = completed trades net>0 at 0.5% cost, 20-trade window per seed.
Diagnostic only, formal_pass=0.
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

def cold_cands(mask_, elig_, above_, a=s0, end=None):
    end = e0 if end is None else end
    cands = [None]*T
    for t in range(a, end):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a=s0, K=8, Hd=10, nsim=30, seed_off=0, end=None):
    end = e0 if end is None else end
    """1632 Leg A cold_run verbatim; seed_off only for resample line."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((end-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; trades = []; hold_days = pend_days = 0
        for t in range(a, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == end):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1; trades.append((t, float(r-0.005)))
            if t < end:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < end and cands_[t] is not None:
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
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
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



# ---------- 2876 helpers ----------
def five(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _,ok in lines)
    print(f"FIVELINE {name} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a,ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(lines={a:bool(ok) for a,ok in lines}, total=int(n), incr=float(incr))

def rolling_hit(label, trades_l):
    """Per seed: completed trades in exit order, net>0 at 0.5% cost;
    rolling 20-trade hit-rate series. Cross-seed medians of last/median/min/max."""
    lasts, meds, mins, maxs, wins, losses, ntrs, last20w = [], [], [], [], [], [], [], []
    tot_w = tot_l = 0
    for tr in trades_l:
        net = np.array([x[1] for x in tr]); win = net > 0
        wins.append(int(win.sum())); losses.append(int((~win).sum())); ntrs.append(len(net))
        tot_w += int(win.sum()); tot_l += int((~win).sum())
        last20w.append(int(win[-20:].sum()))
        ser = np.array([win[i-19:i+1].mean() for i in range(19, len(win))])
        lasts.append(float(ser[-1])); meds.append(float(np.median(ser)))
        mins.append(float(ser.min())); maxs.append(float(ser.max()))
    out = dict(trades_med=float(np.median(ntrs)), wins_med=float(np.median(wins)),
               losses_med=float(np.median(losses)), wins_total=tot_w, losses_total=tot_l,
               hit_overall_total=tot_w/(tot_w+tot_l),
               last20_wins_med=float(np.median(last20w)),
               roll_last_med=float(np.median(lasts)), roll_last_p10=float(np.percentile(lasts,10)),
               roll_last_p90=float(np.percentile(lasts,90)),
               roll_median_med=float(np.median(meds)), roll_min_med=float(np.median(mins)),
               roll_max_med=float(np.median(maxs)),
               roll_last_min_seed=float(np.min(lasts)), roll_last_max_seed=float(np.max(lasts)),
               series_len_med=float(np.median([n-19 for n in ntrs])))
    print(f"ROLLHIT {label} trades_med={out['trades_med']:.0f} wins_med={out['wins_med']:.0f} "
          f"losses_med={out['losses_med']:.0f} wins_total30={tot_w} losses_total30={tot_l} "
          f"hit_overall={out['hit_overall_total']:.4f} last20wins_med={out['last20_wins_med']:.0f}/20 "
          f"roll20_last_med={out['roll_last_med']:.4f} p10={out['roll_last_p10']:.4f} p90={out['roll_last_p90']:.4f} "
          f"seed_range=[{out['roll_last_min_seed']:.4f},{out['roll_last_max_seed']:.4f}] "
          f"roll20_median_med={out['roll_median_med']:.4f} roll20_min_med={out['roll_min_med']:.4f} "
          f"roll20_max_med={out['roll_max_med']:.4f} series_len_med={out['series_len_med']:.0f}")
    return out

RESULTS = {"task": "2876_冷门池候选近20", "formal_pass": 0,
  "definition_daily": "panel last 20 trading days; cand=mask[t-1]&traded[t]&elig[t] if above[t-1] else 0; NAV/DD median across seeds 0.5% from same-rule extension to panel end (table only)",
  "definition_rollhit": "completed trades exit order, net=r-0.005>0, rolling 20-trade hit rate per seed, cross-seed median summaries; odd/even same",
  "groups": {}}
LAST20 = list(range(T-20, T))
print(f"LAST20_PANEL {days[LAST20[0]]}..{days[LAST20[-1]]} ndays=20 frozen_e0={days[e0]}")

def run_group(label, hm, anchor_med):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N,bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}
    for kind, cands, seed_off in [("strat", cold_cands(mask_h,elig_h,above_h), 0),
                                  ("rand", cold_cands(elig_h,elig_h,above_h), 0),
                                  ("resample", cold_cands(mask_h,elig_h,above_h), 1000)]:
        cur, st, tr = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        rep = report(nm, cur, mret_h, int(np.median([x['ntr'] for x in st]))); funnel(nm, st)
        print(f"COSTMED {nm} 025/05/10=" + "/".join(f"{np.median(cur[:,-1,ci]):.4f}" for ci in range(3)))
        data[kind] = dict(rep=rep, trades_med=int(np.median([x['ntr'] for x in st])),
                          cost_meds=[float(np.median(cur[:,-1,ci])) for ci in range(3)])
        if kind == "strat":
            data["rollhit"] = rolling_hit(label, tr)
            data["strat_cur05"] = cur[:, :, 1]
    ok = abs(data['strat']['rep']['med']-anchor_med) < 0.00005
    print(f"ANCHOR {label} med={data['strat']['rep']['med']:.4f} must={anchor_med:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    data["fiveline"] = five(label, data['strat']['rep'], data['rand']['rep'], data['resample']['rep'])
    # daily last-20 table (extension run, strat only, same rules to panel end)
    cands_ext = cold_cands(mask_h, elig_h, above_h, end=T-1)
    cur_ext, st_ext, tr_ext = cold_run(cands_ext, K=1, end=T-1)
    nav = cur_ext[:, :, 1]  # rows s0..T-1
    ext = np.hstack([np.ones((len(nav), 1)), nav])
    dd = ext/np.maximum.accumulate(ext, 1)-1  # dd[:, i+1] for day s0+i
    rows = []
    for t in LAST20:
        i = t-s0
        cand = 0 if cands_ext[t] is None else len(cands_ext[t])
        # entry on last panel day itself is not executed in extension (t<end); cand still defined by formula
        if t == T-1:
            cand = int((mask_h[t-1] & traded[t] & elig_h[t]).sum()) if above_h[t-1] else 0
        row = dict(date=days[t], gate_above_prev=bool(above_h[t-1]), cand=int(cand),
                   mask_prev=int(mask_h[t-1].sum()), elig=int(elig_h[t].sum()),
                   nav_med=float(np.median(nav[:, i])), nav_p10=float(np.percentile(nav[:, i],10)),
                   nav_p90=float(np.percentile(nav[:, i],90)),
                   dd_med=float(np.median(dd[:, i+1])), dd_p10=float(np.percentile(dd[:, i+1],10)))
        rows.append(row)
        print(f"DAILY20 {label} {row['date']} gate={int(row['gate_above_prev'])} cand={row['cand']} "
              f"mask_prev={row['mask_prev']} elig={row['elig']} nav_med={row['nav_med']:.4f} "
              f"nav_p10={row['nav_p10']:.4f} nav_p90={row['nav_p90']:.4f} dd_med={row['dd_med']:.4f} dd_p10={row['dd_p10']:.4f}")
    # frozen vs extension NAV at e0 cross-check
    print(f"EXTCHECK {label} nav_med_at_e0_frozen={np.median(data['strat_cur05'][:,-1]):.4f} "
          f"extension={np.median(nav[:, e0-s0]):.4f} ext_terminal_med={np.median(nav[:,-1]):.4f} "
          f"ext_trades_med={np.median([x['ntr'] for x in st_ext]):.0f}")
    g = {k: v for k, v in data.items() if k != "strat_cur05"}
    g["daily20"] = rows
    RESULTS["groups"][label] = g
    return data

run_group("FULL1", None, 2.3442)
run_group("ODD", last_digit % 2 == 1, 2.0377)
run_group("EVEN", last_digit % 2 == 0, 1.5890)
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o), 6)
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w") as f:
    json.dump(clean(RESULTS), f, ensure_ascii=False, indent=1)
print("NOTE diagnostic only; formal_pass=0; no rule/threshold/split change; extension NAV table-only")
print("DONE")
