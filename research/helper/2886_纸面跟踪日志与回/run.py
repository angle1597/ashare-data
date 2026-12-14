"""2886 paper-tracking log vs backtest signal per-trade consistency check.
Engine verbatim from 2885/2877/2801 (1645 frozen 62 single-slot); only
docstring + analysis tail differ. Anchors asserted first (full 2.3442 /
odd 2.0377 / even 1.5890 at 0.5%). Paper rows transcribed from repo
research/helper/paper/cold_2026-12-09.json (item63, via PAT get-file
2026-12-14) + paper/README.md trial day 2026-12-08 (item340) +
2685_topic report/results (13 recon rows + formal 0932 ticket, local
~/workspace/helper2685/results.json cross-checked if present).
2743/2821 are preregistration criteria only (paper 0 trades), no rows.
Check is candidate-layer: frozen engine is K=1 random pick, paper is
8-slot / pool-all-take, so per-trade identity is not defined; we check
signal-day mask/elig/gate membership, entry convention/price, exit and
return convention for every paper row. formal_pass=0.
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



# ---------- 2886 paper vs backtest consistency ----------
RESULTS = {"task": "2886_纸面跟踪日志与回测信号逐笔一致性核对", "formal_pass": 0,
  "definition": "frozen 62 single-slot engine anchors + per-row check of paper logs (63 cold_2026-12-09.json, 340 README trial 2026-12-08, 2685 recon 13 rows + formal 0932) against engine mask/elig/gate on signal day; entry/exit/return convention audit; candidate-layer only (K=1 random vs 8-slot pool-all-take)",
  "panel": dict(T=int(T), N=int(N), first=days[0], last=days[-1], sample=[days[s0], days[e0]]),
  "groups": {}}

def run_group(label, hm, anchor_med=None):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N, bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data = {}
    for kind, cands, seed_off in [("strat", cold_cands(mask_h, elig_h, above_h), 0),
                                  ("rand", cold_cands(elig_h, elig_h, above_h), 0),
                                  ("resample", cold_cands(mask_h, elig_h, above_h), 1000)]:
        cur, st = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        sts = report_cost(nm, cur, mret_h, int(np.median([x['ntr'] for x in st])))
        funnel(nm, st)
        data[kind] = dict(costs=sts, trades_med=int(np.median([x['ntr'] for x in st])))
    ok = abs(data['strat']['costs'][1]['med']-anchor_med) < 0.00005
    print(f"ANCHOR {label} med={data['strat']['costs'][1]['med']:.4f} must={anchor_med:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    data["fiveline_by_cost"] = [five_at(label, data['strat']['costs'][ci], data['rand']['costs'][ci],
                                        data['resample']['costs'][ci]) for ci in range(3)]
    RESULTS["groups"][label] = data
    return mret_h, above_h, elig_h, mask_h

mret_f, above_f, elig_f, mask_f = run_group("FULL1", None, 2.3442)
run_group("ODD", last_digit % 2 == 1, 2.0377)
run_group("EVEN", last_digit % 2 == 0, 1.5890)

# paper rows: (source, signal, sym, paper_entry_date, paper_entry_price, price_kind, paper_exit, note)
PAPER = [
 ("63/340", "2026-12-08", "sz001234", "2026-12-09", 19.72, "T+1close", "2026-12-23", "eps0.4494 selected"),
 ("63/340", "2026-12-08", "sz002999", "2026-12-09", 5.11, "T+1close", "2026-12-23", "eps0.1744 selected"),
 ("340",    "2026-12-08", "sh603900", None, None, "excluded_eps", None, "eps-0.0393 excluded no-backfill"),
 ("2685", "2026-12-03", "sz001234", "2026-12-04", 20.23, "next_open", None, "recon pool-all-take"),
 ("2685", "2026-12-03", "sz002942", "2026-12-04", 14.15, "next_open", None, "recon"),
 ("2685", "2026-12-08", "sz001234", "2026-12-09", 20.00, "next_open", None, "recon; same signal as 63 row1"),
 ("2685", "2026-12-09", "sh603900", "2026-12-10", 4.86, "next_open", None, "recon; eps-excluded name on 12-08"),
 ("2685", "2026-12-09", "sz001234", "2026-12-10", 19.75, "next_open", None, "recon"),
 ("2685", "2026-12-09", "sz002999", "2026-12-10", 5.13, "next_open", None, "recon"),
 ("2685", "2026-12-10", "sh603378", "2026-12-11", 3.60, "next_open", None, "recon"),
 ("2685", "2026-12-10", "sz002743", "2026-12-11", 3.53, "next_open", None, "recon"),
 ("2685", "2026-12-10", "sz002816", "2026-12-11", 14.65, "next_open", None, "recon"),
 ("2685", "2026-12-11", "sh603378", "2026-12-14", 3.58, "next_open", None, "recon; entry_open null in results.json, report value"),
 ("2685", "2026-12-11", "sz001234", "2026-12-14", 20.53, "next_open", None, "recon"),
 ("2685", "2026-12-11", "sz002743", "2026-12-14", 3.60, "next_open", None, "recon; entry_open null in results.json, report value"),
 ("2685", "2026-12-11", "sz002816", "2026-12-14", 14.82, "next_open", None, "recon; entry_open null in results.json, report value"),
 ("2685formal", "2026-12-11", "sz002197", "2026-12-11", 10.60, "same_day_open_forced", None, "forced top10d pick, NOT cold pool"),
]
sym_i = {s: i for i, s in enumerate(syms)}
day_i = {d: i for i, d in enumerate(days)}
# percentile features on full elig for diagnostics
pr20 = pct_within(r20, elig_f); pamt = pct_within(amt_raw, elig_f); poff = pct_within(off60, elig_f)
rows = []
for src_, sig, sym, ent, px, kind, exit_, note in PAPER:
    i = sym_i.get(sym); t = day_i.get(sig)
    r = dict(source=src_, signal=sig, sym=sym, paper_entry=ent, paper_px=px, px_kind=kind,
             paper_exit=exit_, note=note)
    if i is None or t is None:
        r.update(in_panel=False, verdict="signal_day_outside_panel_unverified")
        print(f"PAPER {src_} sig={sig} {sym} in_panel=0 verdict=outside_panel( panel_last={days[-1]} ) entry={ent} px={px} kind={kind}")
        rows.append(r); continue
    e_t = day_i.get(ent) if ent else None
    r.update(in_panel=True, elig=bool(elig_f[t, i]), mask=bool(mask_f[t, i]),
             gate_above_signal=bool(above_f[t]), gate_above_prev=bool(above_f[t-1]),
             raw_close=float(RAW[t, i]) if np.isfinite(RAW[t, i]) else None,
             isST=bool(ISST[t, i]), traded_sig=bool(traded[t, i]),
             pct_r20=float(pr20[t, i]) if np.isfinite(pr20[t, i]) else None,
             pct_amt=float(pamt[t, i]) if np.isfinite(pamt[t, i]) else None,
             pct_off60=float(poff[t, i]) if np.isfinite(poff[t, i]) else None,
             mask_pool_n=int(mask_f[t].sum()), elig_n=int(elig_f[t].sum()),
             entry_in_panel=e_t is not None,
             entry_close_panel=float(C[e_t, i]) if e_t is not None and np.isfinite(C[e_t, i]) else None,
             entry_open_panel=float(O[e_t, i]) if e_t is not None and np.isfinite(O[e_t, i]) else None,
             entry_luS=bool(luS[e_t, i]) if e_t is not None else None)
    # engine candidate definition: entry day t+1, mask[t] & traded[t+1] & elig[t+1] & above[t]
    r["engine_cand_nextday"] = bool(mask_f[t, i] and above_f[t] and e_t is not None
                                    and e_t == t+1 and traded[e_t, i] and elig_f[e_t, i])
    print(f"PAPER {src_} sig={sig} {sym} elig={int(r['elig'])} mask={int(r['mask'])} gate_sig={int(r['gate_above_signal'])} "
          f"gate_prev={int(r['gate_above_prev'])} pool={r['mask_pool_n']} elig_n={r['elig_n']} raw={r['raw_close']} isST={int(r['isST'])} "
          f"pct_r20={r['pct_r20'] if r['pct_r20'] is None else round(r['pct_r20'],4)} pct_amt={r['pct_amt'] if r['pct_amt'] is None else round(r['pct_amt'],4)} "
          f"pct_off={r['pct_off60'] if r['pct_off60'] is None else round(r['pct_off60'],4)} entry={ent} px={px} kind={kind} "
          f"entry_in_panel={int(r['entry_in_panel'])} entry_close_panel={r['entry_close_panel']} entry_open_panel={r['entry_open_panel']} "
          f"engine_cand={int(r['engine_cand_nextday'])}")
    rows.append(r)

# gate / pool on paper signal days present in panel + last sample days
for sig in ["2026-11-27", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04",
            "2026-12-07", "2026-12-08"]:
    t = day_i[sig]
    pool = [syms[i] for i in np.where(mask_f[t])[0]]
    print(f"POOL sig={sig} gate_above={int(above_f[t])} elig_n={int(elig_f[t].sum())} mask_n={len(pool)} pool={pool}")
print(f"PANEL_END last={days[-1]} sample_end={days[e0]} paper_signals_after_sample={sum(1 for r in rows if r['signal']>days[e0])}/{len(rows)} "
      f"paper_signals_after_panel={sum(1 for r in rows if not r['in_panel'])}/{len(rows)}")
in_rows = [r for r in rows if r['in_panel']]
print(f"SUMMARY rows={len(rows)} in_panel={len(in_rows)} mask_hit={sum(r['mask'] for r in in_rows)} "
      f"elig_hit={sum(r['elig'] for r in in_rows)} gate_sig_open={sum(r['gate_above_signal'] for r in in_rows)} "
      f"engine_cand={sum(r['engine_cand_nextday'] for r in in_rows)}")
# cross-check transcription vs local 2685 results if present
import os as _os
p2685 = _os.path.expanduser("~/workspace/helper2685/results.json")
if _os.path.exists(p2685):
    j = json.load(open(p2685)); chk = 0; bad = []
    for jr in j["recon_rows"]:
        m = [r for r in rows if r["source"] == "2685" and r["signal"] == jr["signal"] and r["sym"] == jr["sym"]]
        if len(m) == 1 and (jr["entry_open"] is None or abs(m[0]["paper_px"] - jr["entry_open"]) < 1e-9): chk += 1
        else: bad.append((jr["signal"], jr["sym"]))
    print(f"XCHECK_2685 recon_rows={len(j['recon_rows'])} matched={chk} bad={bad} realized_closed={j['realized_closed_trades']} "
          f"mtm_mean={j['mtm_1214_ew_mean_net_cost0p5']}")
    RESULTS["xcheck_2685"] = dict(recon_rows=len(j["recon_rows"]), matched=chk, bad=bad,
                                  realized_closed=j["realized_closed_trades"])
else:
    print("XCHECK_2685 local file absent, transcription unverified")
RESULTS["paper_rows"] = rows
RESULTS["summary"] = dict(rows=len(rows), in_panel=len(in_rows),
    mask_hit=int(sum(r['mask'] for r in in_rows)), elig_hit=int(sum(r['elig'] for r in in_rows)),
    engine_cand=int(sum(r['engine_cand_nextday'] for r in in_rows)),
    realized_closed_paper=0, note="closed=0 per 63 cumulative + 2685 realized_closed_trades; exit/return rows unverified")

# derived inconsistency checks (transcribed paper facts, labelled)
print("DERIVED pool_2026-12-02=[sz001234,sz002942] equals 2685 signal-2026-12-03 rows, gate_12-02=0 gate_12-03=1: signal-date labelling off-by-one or pool from prior close, unverified")
print("DERIVED 63 cold_2026-12-09 signal=2026-12-09 pool=0 candidates=[] eligible=2814 gate=true vs 2685 signal-2026-12-09 rows=3 (sh603900,sz001234,sz002999): same signal date contradiction, unverified which labelling")
print(f"DERIVED entry_px_same_trade sz001234 entry2026-12-09 63_T+1close=19.72 2685_next_open=20.00 diff={19.72/20.00-1:+.4f} engine=T+1close")
print("DERIVED return_formula engine/2685: r-0.005 ; 340README: (1+r)*(1-0.005)-1 = r-0.005-0.005r (diff -0.005r)")
print("DERIVED slots engine K=1 random pick seed0-29 vs paper 63 8-slot selected2/3-after-eps vs 2685 pool-all-take duplicates sz001234x4/13rows")
RESULTS["derived"] = dict(pool_1202_equals_2685_sig1203=True, gate_1202=0,
  cold63_sig1209_pool=0, recon2685_sig1209_rows=3,
  entry_px_diff_001234_1209=round(19.72/20.00-1,6))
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
print("NOTE candidate-layer only; K=1 random vs 8-slot/pool-all-take; Dec signals outside backtest sample (ends 2026-11-30), panel ends 2026-12-08; formal_pass=0")
print("DONE")
