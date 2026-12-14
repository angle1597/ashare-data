"""2898 industry-exclusion pool-reconstruction decomposition (2892 excl. light industry).
Engine verbatim from 2885/2877/2801 (1645 frozen 62 single-slot); only docstring +
analysis tail differ, plus cold_run_log = cold_run copy with per-trade logging
(anchor asserted). SW L1 industry (F004V) from local canonical recipe
(2672 recipe + 2681/2686/2692 rows): 2565 cache + 2582 csv + 15 local
sw_rows csv + 1560/1565 (F004V_menlei). Static latest-VARYDATE row per code
(VARYDATE semantics unverified; NOT strict PIT). Unmapped listed separately.
Sequential decomposition A0 baseline -> A1 direct contribution (baseline path,
light-industry trades replaced by cash, no substitute) -> A2 substitute effect
(baseline elig/mask/gate frozen, light removed from candidate lists only, rerun)
-> A3 full pool reconstruction half_setup(~light) (=2892 X2, anchor asserted).
Ex-post diagnostic, not a rule, no five-line judgement on stages. formal_pass=0.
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

RESULTS = {"task": "2898_行业剔除池重构分解_剔轻工制造", "formal_pass": 0,
  "definition": "SW L1 F004V static latest-VARYDATE (2892 map verbatim, VARYDATE semantics unverified, not strict PIT); sequential decomposition of 2892 excl-light-industry median 2.3442->1.2332 at 0.5% cost: A1 direct=no-substitute cash replacement on frozen baseline path; A2 substitute=baseline elig/mask/gate/cands frozen minus light candidates, rerun same seeds; A3 reconstruction=half_setup(~light) recomputing elig percentiles/gate/mask (=2892 X2 anchor); ex-post diagnostic not a rule",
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


# ---------- 2898 decomposition: excl light industry (轻工制造) ----------
TARGET = "轻工制造"
light = ind_arr == TARGET
print(f"TARGET industry={TARGET} panel_n={int(light.sum())} "
      f"base_seed_trades_light={sum(1 for seed in base_trades for tr in seed if light[tr['sym']])}"
      f"/{sum(len(seed) for seed in base_trades)}")
assert int(light.sum()) == 122

def term_from_trades(trades_l, ci=1, drop_light=False):
    out = []
    for seed in trades_l:
        f = 1.0
        for tr in seed:
            if drop_light and light[tr["sym"]]:
                continue  # cash factor 1.0, no cost, slot idle, path frozen
            f *= (1 + tr["r"] - COSTS[ci])
        out.append(f)
    return np.array(out)

def stage_stats(name, term):
    print(f"STAGE {name} cost05 med={np.median(term):.4f} p10={np.percentile(term,10):.4f} "
          f"p90={np.percentile(term,90):.4f} mean={np.mean(term):.4f} "
          f"logmed={np.log(np.median(term)):.4f} meanlog={np.mean(np.log(term)):.4f}")
    return dict(med=float(np.median(term)), p10=float(np.percentile(term,10)),
                p90=float(np.percentile(term,90)), mean=float(np.mean(term)),
                mean_log=float(np.mean(np.log(term))),
                term_by_seed=[float(x) for x in term])

# A0 baseline terminal from trade log (must match anchor median)
term0 = term_from_trades(base_trades)
assert abs(np.median(term0) - 2.3442) < 0.00005, np.median(term0)
# A1 direct contribution, no substitute
term1 = term_from_trades(base_trades, drop_light=True)
light_per_seed = np.array([sum(1 for tr in seed if light[tr["sym"]]) for seed in base_trades])
light_r = np.array([tr["r"] for seed in base_trades for tr in seed if light[tr["sym"]]])
direct_factor = term0 / term1  # per-seed product of (1+r-cost) over light trades
print(f"DIRECT light_trades_per_seed med={np.median(light_per_seed):.0f} "
      f"min={light_per_seed.min()} max={light_per_seed.max()} total={int(light_per_seed.sum())} "
      f"r_med={np.median(light_r):.4f} r_mean={np.mean(light_r):.4f} win={(light_r>0).mean():.4f} "
      f"direct_factor_med={np.median(direct_factor):.4f} p10={np.percentile(direct_factor,10):.4f} "
      f"p90={np.percentile(direct_factor,90):.4f}")
# A1 medians at other costs (diagnostic supplement)
for ci in range(3):
    t1c = term_from_trades(base_trades, ci=ci, drop_light=True)
    t0c = term_from_trades(base_trades, ci=ci)
    print(f"A1_COST cost={COSTS[ci]} base_med={np.median(t0c):.4f} direct_med={np.median(t1c):.4f} "
          f"ratio={np.median(t1c)/np.median(t0c):.4f}")

# A2 substitute effect: frozen baseline elig/mask/gate, light removed from cands only
cands_f = cold_cands(mask_f, elig_f, above_f)
cand_days_f = sum(1 for t in range(s0, e0) if cands_f[t] is not None)
cand_sd_f = sum(len(cands_f[t]) for t in range(s0, e0) if cands_f[t] is not None)
light_cand_sd = sum(int(light[cands_f[t]].sum()) for t in range(s0, e0) if cands_f[t] is not None)
cands_a2 = [None]*T; cand_days_a2 = 0; cand_sd_a2 = 0; days_all_light = 0
for t in range(s0, e0):
    if cands_f[t] is not None:
        keep = cands_f[t][~light[cands_f[t]]]
        if len(keep):
            cands_a2[t] = keep; cand_days_a2 += 1; cand_sd_a2 += len(keep)
        else:
            days_all_light += 1
print(f"CANDS frozen base_days={cand_days_f} base_stockdays={cand_sd_f} "
      f"light_stockdays={light_cand_sd} a2_days={cand_days_a2} a2_stockdays={cand_sd_a2} "
      f"days_all_light_lost={days_all_light}")
cur2, st2, trades2 = cold_run_log(cands_a2, K=1)
sts2 = report_cost("A2_SUBSTITUTE_FROZENPOOL", cur2, mret_f,
                   int(np.median([x['ntr'] for x in st2])))
funnel("A2_SUBSTITUTE_FROZENPOOL", st2)
term2 = term_from_trades(trades2)
assert abs(np.median(term2) - sts2[1]['med']) < 1e-9
assert sum(1 for seed in trades2 for tr in seed if light[tr["sym"]]) == 0
RESULTS["groups"]["A2_SUBSTITUTE_FROZENPOOL"] = dict(
    strat=dict(costs=sts2, trades_med=int(np.median([x['ntr'] for x in st2]))))

# A3 full reconstruction = 2892 X2 (anchor asserted)
mret_x, above_x, elig_x, mask_x = half_setup(~light)
print(f"FUNNEL_POOL A3_RECONSTRUCT stocks_main={int((main & ~light).sum())} "
      f"elig_days_med={np.median(elig_x[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_x[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above_x[s0:e0].sum())}/{e0-s0}")
cands_x = cold_cands(mask_x, elig_x, above_x)
cur3, st3, trades3 = cold_run_log(cands_x, K=1)
sts3 = report_cost("A3_RECONSTRUCT_EXCL_LIGHT", cur3, mret_x,
                   int(np.median([x['ntr'] for x in st3])))
funnel("A3_RECONSTRUCT_EXCL_LIGHT", st3)
term3 = term_from_trades(trades3)
assert abs(np.median(term3) - 1.2332) < 0.00005, np.median(term3)
assert sum(1 for seed in trades3 for tr in seed if light[tr["sym"]]) == 0
RESULTS["groups"]["A3_RECONSTRUCT_EXCL_LIGHT"] = dict(
    strat=dict(costs=sts3, trades_med=int(np.median([x['ntr'] for x in st3]))),
    diag_vs_base=dict(industry=TARGET, excluded_n=int(light.sum()),
                      med_delta=float(np.median(term3)-np.median(term0)),
                      med_ratio=float(np.median(term3)/np.median(term0))))

# ---------- pool-reconstruction diagnostics (A3 vs frozen) ----------
elig_f_nl = elig_f & ~light
print(f"RECON_ELIG nonlight_elig_stockdays_frozen={int(elig_f_nl[s0:e0].sum())} "
      f"recon={int(elig_x[s0:e0].sum())} diff={int(elig_x[s0:e0].sum()-elig_f_nl[s0:e0].sum())} "
      f"(elig_b unchanged for non-light by construction; only percentile denominators move)")
mask_f_nl = mask_f & ~light
inter = int((mask_f_nl[s0-1:e0-1] & mask_x[s0-1:e0-1]).sum())
gained = int((~mask_f_nl[s0-1:e0-1] & mask_x[s0-1:e0-1]).sum())
lost = int((mask_f_nl[s0-1:e0-1] & ~mask_x[s0-1:e0-1]).sum())
union = inter + gained + lost
print(f"RECON_MASK stockdays_frozen_nonlight={int(mask_f_nl[s0-1:e0-1].sum())} "
      f"recon={int(mask_x[s0-1:e0-1].sum())} inter={inter} gained={gained} lost={lost} "
      f"jaccard={inter/union:.4f} mask_day_med_frozen={np.median(mask_f[s0:e0].sum(1)):.0f} "
      f"frozen_nonlight={np.median(mask_f_nl[s0:e0].sum(1)):.0f} recon={np.median(mask_x[s0:e0].sum(1)):.0f} "
      f"mask_day_mean_frozen={mask_f[s0:e0].sum(1).mean():.3f} "
      f"frozen_nonlight={mask_f_nl[s0:e0].sum(1).mean():.3f} recon={mask_x[s0:e0].sum(1).mean():.3f}")
gate_diff = np.where(above_f[s0:e0] != above_x[s0:e0])[0]
print(f"RECON_GATE days_frozen={int(above_f[s0:e0].sum())} recon={int(above_x[s0:e0].sum())} "
      f"diff_days={len(gate_diff)} recon_only_on={int((~above_f[s0:e0] & above_x[s0:e0]).sum())} "
      f"frozen_only_on={int((above_f[s0:e0] & ~above_x[s0:e0]).sum())}")
cand_x_days = sum(1 for t in range(s0, e0) if cands_x[t] is not None)
cand_x_sd = sum(len(cands_x[t]) for t in range(s0, e0) if cands_x[t] is not None)
cand_inter = cand_a2_only = cand_x_only = 0
for t in range(s0, e0):
    a = set(int(i) for i in cands_a2[t]) if cands_a2[t] is not None else set()
    b = set(int(i) for i in cands_x[t]) if cands_x[t] is not None else set()
    cand_inter += len(a & b); cand_a2_only += len(a - b); cand_x_only += len(b - a)
print(f"RECON_CANDS a2_days={cand_days_a2} a2_stockdays={cand_sd_a2} recon_days={cand_x_days} "
      f"recon_stockdays={cand_x_sd} inter={cand_inter} a2_only={cand_a2_only} recon_only={cand_x_only} "
      f"jaccard={cand_inter/(cand_inter+cand_a2_only+cand_x_only):.4f}")

def trade_overlap(ta, tb):
    """Exact (sym,entry) match share, pooled over seeds (same seed index)."""
    tot = hit = 0
    for sa, sb in zip(ta, tb):
        ka = set((tr["sym"], tr["entry"]) for tr in sa)
        kb = set((tr["sym"], tr["entry"]) for tr in sb)
        tot += len(kb); hit += len(ka & kb)
    return hit, tot, (hit/tot if tot else float("nan"))
for nm, ta, tb in [("A2_vs_A0", base_trades, trades2), ("A3_vs_A2", trades2, trades3),
                   ("A3_vs_A0", base_trades, trades3)]:
    h, tot, rate = trade_overlap(ta, tb)
    print(f"OVERLAP {nm} exact_sym_entry_hit={h}/{tot} rate={rate:.4f}")
for nm, trs in [("A0", base_trades), ("A2", trades2), ("A3", trades3)]:
    n = [len(seed) for seed in trs]
    rr = np.array([tr["r"] for seed in trs for tr in seed])
    print(f"TRADES {nm} per_seed_med={np.median(n):.0f} total={sum(n)} "
          f"r_med={np.median(rr):.4f} r_mean={np.mean(rr):.4f} win={(rr>0).mean():.4f}")

# ---------- reconciliation: median telescoping + per-seed paired logs ----------
stages = {}
for nm, term in [("A0_BASE", term0), ("A1_DIRECT_NOSUB", term1),
                 ("A2_SUBSTITUTE", term2), ("A3_RECONSTRUCT", term3)]:
    stages[nm] = stage_stats(nm, term)
meds = [np.median(t) for t in (term0, term1, term2, term3)]
labels = ["direct_A1-A0", "substitute_A2-A1", "reconstruct_A3-A2"]
total_dmed = meds[3] - meds[0]; total_dlogmed = np.log(meds[3]/meds[0])
decomp = {}
for i, lab in enumerate(labels):
    dmed = meds[i+1] - meds[i]; dlog = np.log(meds[i+1]/meds[i])
    paired = np.log([term1, term2, term3][i] / [term0, term1, term2][i])
    decomp[lab] = dict(d_median=float(dmed), ratio_median=float(meds[i+1]/meds[i]),
                       d_log_median=float(dlog),
                       share_of_total_dlog_median=float(dlog/total_dlogmed),
                       paired_log_med=float(np.median(paired)),
                       paired_log_mean=float(np.mean(paired)),
                       paired_log_p10=float(np.percentile(paired,10)),
                       paired_log_p90=float(np.percentile(paired,90)),
                       paired_pos_share=float((paired>0).mean()))
    print(f"DECOMP {lab} d_med={dmed:+.4f} ratio_med={meds[i+1]/meds[i]:.4f} "
          f"d_log_med={dlog:+.4f} share_total_dlog={dlog/total_dlogmed:+.4f} "
          f"paired_log_med={np.median(paired):+.4f} paired_log_mean={np.mean(paired):+.4f} "
          f"paired_p10={np.percentile(paired,10):+.4f} paired_p90={np.percentile(paired,90):+.4f} "
          f"paired_pos={(paired>0).mean():.4f}")
chk_med = sum(meds[i+1]-meds[i] for i in range(3)) - total_dmed
chk_log = sum(np.log(meds[i+1]/meds[i]) for i in range(3)) - total_dlogmed
paired_total = np.log(term3/term0)
chk_paired = float(np.max(np.abs(
    np.log(term1/term0)+np.log(term2/term1)+np.log(term3/term2)-paired_total)))
print(f"RECONCILE total_d_med={total_dmed:+.4f} (2.3442->1.2332 anchor) "
      f"total_d_log_med={total_dlogmed:+.4f} sum_parts_minus_total_med={chk_med:.2e} "
      f"log={chk_log:.2e} paired_max_abs_err={chk_paired:.2e} "
      f"paired_total_log_med={np.median(paired_total):+.4f} mean={np.mean(paired_total):+.4f}")
assert abs(chk_med) < 1e-12 and abs(chk_log) < 1e-12 and chk_paired < 1e-12
RESULTS["decomposition"] = dict(
    target=TARGET, panel_n=int(light.sum()), stages=stages, parts=decomp,
    total=dict(d_median=float(total_dmed), d_log_median=float(total_dlogmed),
               ratio_median=float(meds[3]/meds[0]),
               paired_log_med=float(np.median(paired_total)),
               paired_log_mean=float(np.mean(paired_total))),
    direct=dict(light_trades_total=int(light_per_seed.sum()),
                light_per_seed_med=float(np.median(light_per_seed)),
                r_med=float(np.median(light_r)), r_mean=float(np.mean(light_r)),
                win=float((light_r>0).mean()),
                factor_med=float(np.median(direct_factor))),
    pool=dict(cand_days_frozen=cand_days_f, cand_sd_frozen=cand_sd_f,
              light_cand_sd=light_cand_sd, cand_days_a2=cand_days_a2,
              cand_sd_a2=cand_sd_a2, days_all_light_lost=days_all_light,
              mask_inter=inter, mask_gained=gained, mask_lost=lost,
              mask_jaccard=float(inter/union),
              gate_frozen=int(above_f[s0:e0].sum()), gate_recon=int(above_x[s0:e0].sum()),
              gate_diff_days=int(len(gate_diff)),
              cand_days_recon=cand_x_days, cand_sd_recon=cand_x_sd,
              cand_inter=cand_inter, cand_a2_only=cand_a2_only, cand_recon_only=cand_x_only))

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
