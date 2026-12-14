"""2892 cold-pool industry concentration + single-industry exclusion diagnostic.
Engine verbatim from 2885/2877/2801 (1645 frozen 62 single-slot); only docstring +
analysis tail differ, plus cold_run_log = cold_run copy with per-trade logging
(anchor asserted). SW L1 industry (F004V) from local canonical recipe
(2672 recipe + 2681/2686/2692 rows): 2565 cache + 2582 csv + 15 local
sw_rows csv + 1560/1565 (F004V_menlei). Static latest-VARYDATE row per code
(VARYDATE semantics unverified; NOT strict PIT). Unmapped listed separately.
Candidate/trade industry distribution + HHI; diagnostic reruns excluding top<=3
industries by seed-trade share (ex-post diagnostic, not a rule, no five-line
judgement on diagnostics). formal_pass=0.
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
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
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
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l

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




def stats_at(curves, mret_, ci):
    dts = days[s0:e0+1]
    eqw = np.cumprod(1+mret_[s0:e0+1])
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    cur = curves[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w, _ = weekly_from(cur, dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    segs, yrs = seg_medians(cur)
    return dict(cost=float(COSTS[ci]), med=float(np.median(fin)),
                p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs=yrs, eqw_term=float(eqw[-1]),
                eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                               np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
                t_eqw_med=float(np.median(te)), t_eqw_p10=float(np.percentile(te, 10)),
                t_eqw_p90=float(np.percentile(te, 90)), t0_med=float(np.median(t0)),
                nwk=nwk, wk_mean_med=float(np.median(w.mean(1))))

def report_cost(name, curves, mret_, trades_med):
    out = []
    for ci in range(len(COSTS)):
        s = stats_at(curves, mret_, ci); out.append(s)
        print(f"{name} cost={s['cost']} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"mdd_med={s['mdd_med']:.4f} mdd_worst={s['mdd_worst']:.4f} trades_med={trades_med} "
              f"wk_t_vs0_med={s['t0_med']:.3f} wk_t_vsEQW_med={s['t_eqw_med']:.3f} "
              f"wk_t_vsEQW_p10={s['t_eqw_p10']:.3f} wk_t_vsEQW_p90={s['t_eqw_p90']:.3f} "
              f"nweeks={s['nwk']} wk_mean_med={s['wk_mean_med']:.5f}")
        print(f"SEG {name} cost={s['cost']} 2021-23={s['segs'][0]:.4f} 2024-26={s['segs'][1]:.4f} "
              + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(s['yrs'])))
    print(f"EQW_LOCAL {name} terminal={out[1]['eqw_term']:.4f} mdd={out[1]['eqw_mdd']:.4f}")
    return out

def five_at(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _, ok in lines)
    print(f"FIVELINE {name} cost={strat['cost']} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a, ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(cost=strat["cost"], lines={a: bool(ok) for a, ok in lines},
                total=int(n), incr=float(incr))


# ---------- 2892 industry map (2672 canonical recipe + 2681/2686/2692) ----------
import csv, glob
from collections import Counter, defaultdict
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
    _codes = set(r["code"] for r in _rows)
    print(f"SW_SOURCE {_label} rows={len(_rows)} uniq={len(_codes)} "
          f"new={len(_codes-_seen_src)} overlap_prev={len(_codes&_seen_src)}")
    _seen_src |= _codes
    for r in _rows:
        if r["F004V"]:
            sw_rows_by_code[r["code"]].append(r)
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(_seen_src)} "
      f"codes_with_F004V={len(sw_rows_by_code)}")
# static industry = F004V of max-VARYDATE row (ties: last in file order)
ind_of_code = {}
for _c, _rs in sw_rows_by_code.items():
    ind_of_code[_c] = sorted(_rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
multi_ind = {c: sorted(set(r["F004V"] for r in rs))
             for c, rs in sw_rows_by_code.items()
             if len(set(r["F004V"] for r in rs)) > 1}
print(f"SW_STATIC industries={len(set(ind_of_code.values()))} "
      f"codes_multi_F004V_over_time={len(multi_ind)}")
code6 = [s[-6:] for s in syms]
ind = [ind_of_code.get(c, "UNMAPPED") for c in code6]
ind_arr = np.array(ind)
print(f"COVERAGE panel mapped={int((ind_arr!='UNMAPPED').sum())}/{N} "
      f"rate={(ind_arr!='UNMAPPED').mean():.4f} unmapped={int((ind_arr=='UNMAPPED').sum())}")

def cold_run_log(cands_, a=s0, K=1, Hd=10, nsim=30, seed_off=0):
    """cold_run copy + per-trade log (sym, entry t, exit t, gross r). Logic identical."""
    nc = len(COSTS); curves = []; stats_l = []; trades_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []; hold_days = pend_days = 0
        tr = []
        for t in range(a, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    tr.append(dict(sym=int(i), entry=int(ent[j]), exit=int(t), r=float(r)))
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
            pend_days += sum(1 for p in pend if p >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        assert len(tr) == ntr
        curves.append(eq); trades_l.append(tr)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries), hold_days=hold_days, pend_days=pend_days))
    return np.array(curves), stats_l, trades_l

RESULTS = {"task": "2892_冷门池行业集中度与单行业剔除后结果", "formal_pass": 0,
  "definition": "SW L1 F004V static latest-VARYDATE row per code from 2672 canonical recipe +2681/2686/2692 (VARYDATE semantics unverified, not strict PIT); candidate stock-days + seed-trades industry distribution & HHI (incl UNMAPPED category and mapped-only); diagnostic reruns excluding top<=3 industries by seed-trade share via half_setup(~excl), ex-post diagnostic not a rule, no five-line judgement on diagnostics",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "sw": dict(sources=[s[0] for s in sw_sources], union_codes=len(_seen_src),
             codes_with_F004V=len(sw_rows_by_code),
             panel_mapped=int((ind_arr != "UNMAPPED").sum()),
             industries=sorted(set(ind_of_code.values())),
             codes_multi_F004V=len(multi_ind)),
  "groups": {}}

def run_group(label, hm, anchor_med=None, full_lines=False):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}; strat_trades = None
    kinds = [("strat", cold_cands(mask_h, elig_h, above_h), 0)]
    if full_lines:
        kinds += [("rand", cold_cands(elig_h, elig_h, above_h), 0),
                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]
    for kind, cands, seed_off in kinds:
        if kind == "strat":
            cur, st, strat_trades = cold_run_log(cands, K=1, seed_off=seed_off)
        else:
            cur, st = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        sts = report_cost(nm, cur, mret_h, int(np.median([x['ntr'] for x in st])))
        funnel(nm, st)
        data[kind] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])))
    if anchor_med is not None:
        ok = abs(data['strat']['costs'][1]['med']-anchor_med) < 0.00005
        print(f"ANCHOR {label} med={data['strat']['costs'][1]['med']:.4f} must={anchor_med:.4f} match={ok}")
        assert ok, f"replication fail {label}"
    g = dict(data)
    if full_lines:
        g["fiveline_by_cost"] = [five_at(label, data['strat']['costs'][ci], data['rand']['costs'][ci],
                                         data['resample']['costs'][ci]) for ci in range(3)]
    RESULTS["groups"][label] = g
    return data, (mret_h, above_h, elig_h, mask_h), strat_trades

# ---------- baseline (anchors asserted) ----------
full_data, (mret_f, above_f, elig_f, mask_f), base_trades = run_group("FULL1", None, anchor_med=2.3442, full_lines=True)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377, full_lines=True)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890, full_lines=True)

# ---------- industry distribution: elig / mask / cands / trades ----------
cands_f = cold_cands(mask_f, elig_f, above_f)
cand_ever = np.zeros(N, bool); cand_sd_by_ind = Counter(); cand_days = 0
for t in range(s0, e0):
    if cands_f[t] is not None:
        cand_days += 1
        cand_ever[cands_f[t]] = True
        cand_sd_by_ind.update(ind[i] for i in cands_f[t])
elig_ever = elig_f[s0:e0].any(0); mask_ever = mask_f[s0-1:e0-1].any(0)
all_tr = [tr for seed in base_trades for tr in seed]
trade_by_ind = Counter(ind[tr["sym"]] for tr in all_tr)
traded_syms = sorted(set(tr["sym"] for tr in all_tr))
traded_uniq_by_ind = Counter(ind[i] for i in traded_syms)
cand_uniq_by_ind = Counter(ind[i] for i in np.where(cand_ever)[0])
panel_by_ind = Counter(ind)
elig_by_ind = Counter(ind[i] for i in np.where(elig_ever)[0])
mask_by_ind = Counter(ind[i] for i in np.where(mask_ever)[0])
# per-industry seed-trade gross return (diagnostic context only)
ret_by_ind = defaultdict(list)
for tr in all_tr:
    ret_by_ind[ind[tr["sym"]]].append(tr["r"])

def hhi(counter, mapped_only=False):
    items = [(k, v) for k, v in counter.items() if not (mapped_only and k == "UNMAPPED")]
    tot = sum(v for _, v in items)
    return float(sum((v/tot)**2 for _, v in items)) if tot else float("nan")

print(f"DIST cand_days={cand_days} cand_stockdays={sum(cand_sd_by_ind.values())} "
      f"cand_uniq={int(cand_ever.sum())} seed_trades={len(all_tr)} traded_uniq={len(traded_syms)}")
print(f"COVERAGE elig_ever mapped={int((elig_ever & (ind_arr!='UNMAPPED')).sum())}/{int(elig_ever.sum())} "
      f"mask_ever mapped={int((mask_ever & (ind_arr!='UNMAPPED')).sum())}/{int(mask_ever.sum())} "
      f"cand_uniq mapped={int((cand_ever & (ind_arr!='UNMAPPED')).sum())}/{int(cand_ever.sum())} "
      f"cand_stockdays mapped={sum(cand_sd_by_ind.values())-cand_sd_by_ind['UNMAPPED']}/{sum(cand_sd_by_ind.values())} "
      f"traded_uniq mapped={len(traded_syms)-traded_uniq_by_ind['UNMAPPED']}/{len(traded_syms)} "
      f"seed_trades mapped={len(all_tr)-trade_by_ind['UNMAPPED']}/{len(all_tr)}")
for nm, ctr in [("cand_stockdays", cand_sd_by_ind), ("cand_uniq", cand_uniq_by_ind),
                ("seed_trades", trade_by_ind), ("traded_uniq", traded_uniq_by_ind)]:
    tot = sum(ctr.values()); top = ctr.most_common(3)
    print(f"HHI {nm} incl_unmapped={hhi(ctr):.4f} mapped_only={hhi(ctr, True):.4f} "
          f"eff_n_incl={1/hhi(ctr):.2f} eff_n_mapped={1/hhi(ctr, True):.2f} "
          f"top3=" + ",".join(f"{k}:{v/tot:.4f}" for k, v in top) +
          f" unmapped_share={ctr['UNMAPPED']/tot:.4f} n_cat={len(ctr)}")
inds_sorted = sorted(set(ind), key=lambda k: -trade_by_ind.get(k, 0))
print("IND_TABLE industry panel elig_ever mask_ever cand_uniq cand_stockdays traded_uniq seed_trades trade_share trade_r_med trade_r_mean")
dist_rows = []
for k in inds_sorted:
    rs = ret_by_ind.get(k, [])
    row = dict(industry=k, panel=panel_by_ind.get(k, 0), elig_ever=elig_by_ind.get(k, 0),
               mask_ever=mask_by_ind.get(k, 0), cand_uniq=cand_uniq_by_ind.get(k, 0),
               cand_stockdays=cand_sd_by_ind.get(k, 0),
               traded_uniq=traded_uniq_by_ind.get(k, 0),
               seed_trades=trade_by_ind.get(k, 0),
               trade_share=trade_by_ind.get(k, 0)/len(all_tr),
               cand_sd_share=cand_sd_by_ind.get(k, 0)/sum(cand_sd_by_ind.values()),
               trade_r_med=float(np.median(rs)) if rs else None,
               trade_r_mean=float(np.mean(rs)) if rs else None)
    dist_rows.append(row)
    print(f"IND {k} panel={row['panel']} elig={row['elig_ever']} mask={row['mask_ever']} "
          f"cand_uniq={row['cand_uniq']} cand_sd={row['cand_stockdays']} "
          f"traded_uniq={row['traded_uniq']} seed_trades={row['seed_trades']} "
          f"trade_share={row['trade_share']:.4f} cand_sd_share={row['cand_sd_share']:.4f} "
          f"r_med={row['trade_r_med'] if row['trade_r_med'] is None else round(row['trade_r_med'],4)} "
          f"r_mean={row['trade_r_mean'] if row['trade_r_mean'] is None else round(row['trade_r_mean'],4)}")
# PIT-at-entry sensitivity: industry from latest VARYDATE <= entry date
pit_diff = pit_nomap = 0
for tr in all_tr:
    c = code6[tr["sym"]]; ed = days[tr["entry"]]
    rs = [r for r in sw_rows_by_code.get(c, []) if r["VARYDATE"] <= ed]
    pit = sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] if rs else "UNMAPPED_PIT"
    if pit == "UNMAPPED_PIT" and ind[tr["sym"]] != "UNMAPPED":
        pit_nomap += 1
    elif pit != ind[tr["sym"]]:
        pit_diff += 1
print(f"PIT_SENS seed_trades={len(all_tr)} static_vs_pit_at_entry_diff={pit_diff} "
      f"pit_unmapped_but_static_mapped={pit_nomap} (VARYDATE semantics unverified)")
RESULTS["distribution"] = dict(
    cand_days=cand_days, cand_stockdays=int(sum(cand_sd_by_ind.values())),
    cand_uniq=int(cand_ever.sum()), seed_trades=len(all_tr),
    traded_uniq=len(traded_syms),
    hhi={nm: dict(incl_unmapped=hhi(ctr), mapped_only=hhi(ctr, True))
         for nm, ctr in [("cand_stockdays", cand_sd_by_ind), ("cand_uniq", cand_uniq_by_ind),
                         ("seed_trades", trade_by_ind), ("traded_uniq", traded_uniq_by_ind)]},
    rows=dist_rows, pit_diff=pit_diff, pit_nomap=pit_nomap)

# ---------- diagnostic single-industry exclusions (top<=3 by trade share) ----------
base_med = full_data['strat']['costs'][1]['med']; base_p10 = full_data['strat']['costs'][1]['p10']
top_inds = [k for k, _ in trade_by_ind.most_common() if k != "UNMAPPED"][:3]
print(f"TOP_INDUSTRIES_BY_TRADE_SHARE {top_inds}")
for rank, k in enumerate(top_inds, 1):
    excl = ind_arr == k
    label = f"X{rank}_EXCL_{k}"
    print(f"DIAG {label} excluded_panel_n={int(excl.sum())} trade_share={trade_by_ind[k]/len(all_tr):.4f} "
          f"ex_post_diagnostic=1 not_a_rule=1")
    data, _, trs = run_group(label, ~excl)
    s = data['strat']['costs'][1]
    left = sum(1 for seed in trs for tr in seed if ind[tr["sym"]] == k)
    print(f"DIAG_RESULT {label} med05={s['med']:.4f} vs_base={base_med:.4f} delta={s['med']-base_med:+.4f} "
          f"ratio={s['med']/base_med:.4f} p10={s['p10']:.4f} vs_base_p10={base_p10:.4f} "
          f"segs={s['segs'][0]:.4f}/{s['segs'][1]:.4f} trades_med={data['strat']['trades_med']} "
          f"excl_industry_trades_remaining={left}")
    RESULTS["groups"][label]["diag_vs_base"] = dict(
        industry=k, excluded_n=int(excl.sum()),
        trade_share=float(trade_by_ind[k]/len(all_tr)),
        med_delta=float(s['med']-base_med), med_ratio=float(s['med']/base_med),
        trades_remaining=int(left))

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
print("NOTE static latest-VARYDATE SW L1 (VARYDATE semantics unverified, not strict PIT); "
      "exclusions are ex-post diagnostics, not rules; formal_pass=0; frozen rule unchanged")
print("DONE")
