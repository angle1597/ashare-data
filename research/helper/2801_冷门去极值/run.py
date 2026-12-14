"""2801 cold-pool R1 concentration: frozen 62 single-slot (1645 engine verbatim)
replication anchors first, then remove top-10% daily-NAV-return trading days
within 2024-2025 (per seed, per cost; k=ceil(0.10*485)=49, ties earlier date;
removed day return set to 0, other days unchanged) and recompute segment/full
terminal, weekly t, five lines, odd/even split-half. Diagnostic only,
formal_pass=0, no rule/threshold/split change. Random and resample curves get
the identical removal procedure for L4/L5. Main cost 0.5%, seeds 0-29.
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


# ---------- 2801 adjustment helpers ----------
DTS = days[s0:e0+1]
SEG_IDX = [i for i,x in enumerate(DTS) if 2024 <= int(x[:4]) <= 2025]
K_REMOVE = math.ceil(0.10*len(SEG_IDX))
print(f"SEG2425 days={len(SEG_IDX)} {DTS[SEG_IDX[0]]}..{DTS[SEG_IDX[-1]]} k_remove={K_REMOVE} "
      f"definition=per-seed per-cost top-{K_REMOVE} daily NAV returns in segment, set to 0")
def adjust(curves):
    """curves (nsim, ndays, nc) -> adjusted curves, removed idx list per (seed,cost0.5)."""
    adj = np.empty_like(curves); removed05 = []
    for k in range(len(curves)):
        for ci in range(curves.shape[2]):
            eq = curves[k,:,ci]
            prev = np.concatenate([[1.0], eq[:-1]])
            fac = eq/prev
            rseg = fac[SEG_IDX]-1
            order = sorted(range(len(SEG_IDX)), key=lambda j: (-rseg[j], SEG_IDX[j]))
            rem = [SEG_IDX[j] for j in order[:K_REMOVE]]
            if ci == 1: removed05.append(rem)
            fac2 = fac.copy(); fac2[rem] = 1.0
            adj[k,:,ci] = np.cumprod(fac2)
    return adj, removed05
def weekly_seg_t(cur05, mret_):
    """Weekly t within 2024-25 only, per seed, vs 0 and vs local EQW segment."""
    dts = [DTS[i] for i in SEG_IDX]; groups = wk_groups(dts)
    eqw = np.cumprod(1+mret_[s0:e0+1])
    def wk(cur):
        base = cur[SEG_IDX[0]-1] if SEG_IDX[0] > 0 else 1.0
        ext = np.concatenate([[base], cur[SEG_IDX]])
        return np.array([ext[g[-1]+1]/ext[g[0]]-1 for g in groups])
    we = wk(eqw); t0=[]; te=[]; wm=[]
    for k in range(len(cur05)):
        w = wk(cur05[k]); wm.append(w.mean())
        t0.append(stats.ttest_1samp(w,0).statistic)
        te.append(stats.ttest_rel(w,we).statistic)
    return dict(nweeks=len(groups), t0_med=float(np.median(t0)), teqw_med=float(np.median(te)),
                wk_mean_med=float(np.median(wm)), eqw_seg=float(eqw[SEG_IDX[-1]]/eqw[SEG_IDX[0]-1]))
def concentration(name, curves, adj, removed05):
    cur, ad = curves[:,:,1], adj[:,:,1]
    b = SEG_IDX[0]-1; e = SEG_IDX[-1]
    seg_b = cur[:,e]/cur[:,b]; seg_a = ad[:,e]/ad[:,b]
    shares=[]; thr=[]; npos=[]; top_sum=[]
    for k in range(len(cur)):
        prev = np.concatenate([[1.0], cur[k,:-1]]); r = cur[k]/prev-1
        rseg = r[SEG_IDX]; rem_local = [SEG_IDX.index(i) for i in removed05[k]]
        tot_log = np.log1p(rseg).sum(); top_log = np.log1p(rseg[rem_local]).sum()
        shares.append(top_log/tot_log if tot_log > 0 else np.nan)
        thr.append(rseg[rem_local].min()); npos.append(int((rseg>0).sum())); top_sum.append(rseg[rem_local].sum())
    out = dict(seg_before_med=float(np.median(seg_b)), seg_before_p10=float(np.percentile(seg_b,10)),
               seg_before_p90=float(np.percentile(seg_b,90)),
               seg_after_med=float(np.median(seg_a)), seg_after_p10=float(np.percentile(seg_a,10)),
               seg_after_p90=float(np.percentile(seg_a,90)),
               frac_seeds_seg_after_gt1=float((seg_a>1).mean()),
               top_log_share_med=float(np.nanmedian(shares)), n_seeds_seg_log_pos=int(np.sum(~np.isnan(shares))),
               threshold_min_removed_ret_med=float(np.median(thr)),
               n_positive_days_med=float(np.median(npos)), top_ret_sum_med=float(np.median(top_sum)))
    print(f"CONC {name} seg2425_before_med={out['seg_before_med']:.4f} p10={out['seg_before_p10']:.4f} p90={out['seg_before_p90']:.4f} "
          f"after_ex10_med={out['seg_after_med']:.4f} p10={out['seg_after_p10']:.4f} p90={out['seg_after_p90']:.4f} "
          f"frac_after>1={out['frac_seeds_seg_after_gt1']:.4f} top49_log_share_med={out['top_log_share_med']:.4f} "
          f"(seeds_log_pos={out['n_seeds_seg_log_pos']}/30) thr_med={out['threshold_min_removed_ret_med']:.4f} "
          f"npos_days_med={out['n_positive_days_med']:.0f} top_ret_sum_med={out['top_ret_sum_med']:.4f}")
    return out
def five(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _,ok in lines)
    print(f"FIVELINE {name} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a,ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(lines={a:bool(ok) for a,ok in lines}, total=int(n), incr=float(incr))
RESULTS = {"task":"2801_冷门去极值","formal_pass":0,
  "definition":"per-seed per-cost: within 2024-01-02..2025-12-31 (485 trading days) rank single-slot daily NAV returns (0.5% main, cost embedded on exit day), remove top k=ceil(49) days by setting that day return to 0; all other days/years unchanged; ties earlier date; identical procedure on random/resample curves",
  "segment_days":len(SEG_IDX),"k_remove":K_REMOVE,"groups":{}}
def run_group(label, hm, anchor_med=None):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N,bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    data={}
    for kind, cands, seed_off in [("strat", cold_cands(mask_h,elig_h,above_h), 0),
                                  ("rand", cold_cands(elig_h,elig_h,above_h), 0),
                                  ("resample", cold_cands(mask_h,elig_h,above_h), 1000)]:
        cur, st = cold_run(cands, K=1, seed_off=seed_off)
        nm = f"{label} {kind}"
        orig = report(nm, cur, mret_h, int(np.median([x['ntr'] for x in st]))); funnel(nm, st)
        adj, rem = adjust(cur)
        adjr = report(nm+"_EX10", adj, mret_h, int(np.median([x['ntr'] for x in st])))
        conc = concentration(nm, cur, adj, rem) if kind=="strat" else None
        wseg_b = weekly_seg_t(cur[:,:,1], mret_h); wseg_a = weekly_seg_t(adj[:,:,1], mret_h)
        print(f"WKSEG2425 {nm} before t0_med={wseg_b['t0_med']:.3f} tEQW_med={wseg_b['teqw_med']:.3f} wk_mean_med={wseg_b['wk_mean_med']:.5f} "
              f"after t0_med={wseg_a['t0_med']:.3f} tEQW_med={wseg_a['teqw_med']:.3f} wk_mean_med={wseg_a['wk_mean_med']:.5f} "
              f"nweeks={wseg_b['nweeks']} eqw_seg={wseg_b['eqw_seg']:.4f}")
        data[kind]=dict(orig=orig, adj=adjr, conc=conc, wkseg_before=wseg_b, wkseg_after=wseg_a,
                        trades_med=int(np.median([x['ntr'] for x in st])),
                        cost_meds=[float(np.median(cur[:,-1,ci])) for ci in range(3)],
                        cost_meds_adj=[float(np.median(adj[:,-1,ci])) for ci in range(3)],
                        removed05=rem if kind=="strat" else None)
        print(f"COSTMED {nm} orig025/05/10=" + "/".join(f"{x:.4f}" for x in data[kind]['cost_meds']) +
              " ex10=" + "/".join(f"{x:.4f}" for x in data[kind]['cost_meds_adj']))
    if anchor_med is not None:
        ok = abs(data['strat']['orig']['med']-anchor_med) < 0.00005
        print(f"ANCHOR {label} med={data['strat']['orig']['med']:.4f} must={anchor_med:.4f} match={ok}")
        assert ok, f"replication fail {label}"
    f_orig = five(label+"_ORIG", data['strat']['orig'], data['rand']['orig'], data['resample']['orig'])
    f_adj = five(label+"_EX10", data['strat']['adj'], data['rand']['adj'], data['resample']['adj'])
    # most frequently removed dates across seeds (strat, 0.5%)
    from collections import Counter
    cnt = Counter(DTS[i] for rem in data['strat']['removed05'] for i in rem)
    top_dates = cnt.most_common(10)
    print(f"REMOVED_DATES {label} distinct={len(cnt)} top10=" + ",".join(f"{d}:{c}" for d,c in top_dates))
    g = {k:{kk:vv for kk,vv in v.items() if kk!="removed05"} for k,v in data.items()}
    g["fiveline_orig"]=f_orig; g["fiveline_ex10"]=f_adj
    g["removed_distinct_dates"]=len(cnt); g["removed_top10"]=top_dates
    RESULTS["groups"][label]=g
    return data

# ---------- anchor 8-slot (1645) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
anc_cur, anc_st = cold_run(cold_cands(mask_f, elig_f, above_f))
anc = report("ANCHOR_FULL8 62full", anc_cur, mret_f, int(np.median([x["ntr"] for x in anc_st])))
funnel("ANCHOR_FULL8 62full", anc_st)
print(f"ANCHOR 62full8 med={anc['med']:.4f} must=2.1868 match={abs(anc['med']-2.1868)<0.00005}")
assert abs(anc['med']-2.1868) < 0.00005
RESULTS["anchor_8slot_med"]=anc['med']
run_group("FULL1", None, anchor_med=2.3442)
run_group("ODD", last_digit % 2 == 1, anchor_med=2.0377)
run_group("EVEN", last_digit % 2 == 0, anchor_med=1.5890)
def clean(o):
    if isinstance(o, dict): return {k:clean(v) for k,v in o.items()}
    if isinstance(o, (list,tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return round(float(o),6)
    if isinstance(o, float): return round(o,6)
    if isinstance(o, (np.integer,)): return int(o)
    return o
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"results.json"),"w") as f:
    json.dump(clean(RESULTS), f, ensure_ascii=False, indent=1)
print("NOTE diagnostic removal only; formal_pass=0; no rule/threshold/split change; EQW weekly benchmark unadjusted")
print("DONE")
