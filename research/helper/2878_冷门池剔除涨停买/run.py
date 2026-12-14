"""2878 cold-pool: sealed limit-up entry skip (no substitute pend) vs frozen 62.
Engine verbatim from 2801 (1645 frozen 62 single-slot); only change: cold_run
skip_lu=True => if picked stock is sealed limit-up (luS) on entry day, skip that
trade entirely, no pend substitute, cash waits for next signal day. All else same.
Anchors asserted first: 8slot 2.1868 / FULL1 2.3442 / ODD 2.0377 / EVEN 1.5890.
Variant applied identically to strat/random/resample for five lines. Diagnostic
only, formal_pass=0, no threshold scan, no rule change. Main cost 0.5%, seeds 0-29.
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

def cold_run(cands_, a=s0, K=8, Hd=10, nsim=30, seed_off=0, skip_lu=False):
    """1632 Leg A cold_run verbatim; seed_off only for resample line."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e0-a+1, nc))
        ntr = att = blk = sub = nosub = skip = 0; entries = []; hold_days = pend_days = 0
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
                            if skip_lu: skip += 1
                            elif rest: pend[j] = rest.pop(0); sub += 1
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
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, skip=skip,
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
          f"nosub_med={np.median([x['nosub'] for x in fst]):.0f} skip_med={np.median([x['skip'] for x in fst]):.0f} "
          f"entries_med={np.median([x['entries'] for x in fst]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in fst]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in fst]):.0f} "
          f"pend_days_med={np.median([x['pend_days'] for x in fst]):.0f}")


# ---------- 2878 driver ----------
def five(name, strat, rand, res):
    incr = strat["med"]-rand["med"]
    lines = [("L1", strat["med"]>1.44), ("L2", strat["segs"][0]>1 and strat["segs"][1]>1),
             ("L3", strat["p10"]>1), ("L4", incr>0.2), ("L5", res["p10"]>1)]
    n = sum(ok for _,ok in lines)
    print(f"FIVELINE {name} " + " ".join(f"{a}={'PASS' if ok else 'FAIL'}" for a,ok in lines) +
          f" TOTAL {n}/5 med={strat['med']:.4f} segs={strat['segs'][0]:.4f}/{strat['segs'][1]:.4f} "
          f"p10={strat['p10']:.4f} rand_med={rand['med']:.4f} incr={incr:.4f} resample_p10={res['p10']:.4f}")
    return dict(lines={a:bool(ok) for a,ok in lines}, total=int(n), incr=float(incr))

def stat_summary(st):
    keys = ["att","blk","sub","nosub","skip","entries","ntr","hold_days","pend_days"]
    out = {}
    for kk in keys:
        v = np.array([x[kk] for x in st], float)
        out[kk] = dict(med=float(np.median(v)), p10=float(np.percentile(v,10)),
                       p90=float(np.percentile(v,90)), min=float(v.min()), max=float(v.max()),
                       total=float(v.sum()))
    att = np.array([x["att"] for x in st], float)
    blk = np.array([x["blk"] for x in st], float)
    skip = np.array([x["skip"] for x in st], float)
    share_blk = blk/np.maximum(att,1); share_skip = skip/np.maximum(att,1)
    out["blk_share_per_seed"] = dict(med=float(np.median(share_blk)),
        p10=float(np.percentile(share_blk,10)), p90=float(np.percentile(share_blk,90)),
        pooled=float(blk.sum()/att.sum()))
    out["skip_share_per_seed"] = dict(med=float(np.median(share_skip)),
        p10=float(np.percentile(share_skip,10)), p90=float(np.percentile(share_skip,90)),
        pooled=float(skip.sum()/att.sum()))
    out["idle_days_med"] = float(np.median([(e0-s0+1)-x["hold_days"] for x in st]))
    return out

RESULTS = {"task":"2878_冷门池剔除涨停买","formal_pass":0,
  "definition":"variant skip_lu: picked stock sealed limit-up (luS) on entry day t => skip trade, no pend substitute, cash waits next signal; all else frozen 62 verbatim; variant applied identically to strat/random/resample",
  "groups":{}}

def run_one(label, kind, cands, mret_h, seed_off, skip_lu):
    cur, st = cold_run(cands, K=1, seed_off=seed_off, skip_lu=skip_lu)
    nm = f"{label} {kind}" + ("_SKIPLU" if skip_lu else "")
    r = report(nm, cur, mret_h, int(np.median([x['ntr'] for x in st]))); funnel(nm, st)
    ss = stat_summary(st)
    print(f"SKIPSTAT {nm} att_med={ss['att']['med']:.0f} blk_med={ss['blk']['med']:.0f} "
          f"blk_share_med={ss['blk_share_per_seed']['med']:.4f} blk_share_pooled={ss['blk_share_per_seed']['pooled']:.4f} "
          f"skip_med={ss['skip']['med']:.0f} skip_p10={ss['skip']['p10']:.1f} skip_p90={ss['skip']['p90']:.1f} "
          f"skip_min={ss['skip']['min']:.0f} skip_max={ss['skip']['max']:.0f} "
          f"skip_share_med={ss['skip_share_per_seed']['med']:.4f} "
          f"skip_share_p10={ss['skip_share_per_seed']['p10']:.4f} skip_share_p90={ss['skip_share_per_seed']['p90']:.4f} "
          f"skip_share_pooled={ss['skip_share_per_seed']['pooled']:.4f} "
          f"entries_med={ss['entries']['med']:.0f} trades_med={ss['ntr']['med']:.0f} "
          f"hold_days_med={ss['hold_days']['med']:.0f} pend_days_med={ss['pend_days']['med']:.0f} "
          f"idle_days_med={ss['idle_days_med']:.0f}")
    if skip_lu:
        assert all(x["pend_days"]==0 and x["sub"]==0 and x["skip"]==x["blk"] for x in st), nm
    cost_meds = [float(np.median(cur[:,-1,ci])) for ci in range(3)]
    print(f"COSTMED {nm} 025/05/10=" + "/".join(f"{x:.4f}" for x in cost_meds))
    return dict(report=r, stats=ss, cost_meds=cost_meds,
                trades_med=int(np.median([x['ntr'] for x in st])))

def run_group(label, hm, anchor_med):
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & (np.ones(N,bool) if hm is None else hm)).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    cands_strat = cold_cands(mask_h, elig_h, above_h)
    cands_rand = cold_cands(elig_h, elig_h, above_h)
    data = {}
    for kind, cands, seed_off in [("strat", cands_strat, 0), ("rand", cands_rand, 0),
                                  ("resample", cands_strat, 1000)]:
        data[kind] = run_one(label, kind, cands, mret_h, seed_off, False)
        data[kind+"_skiplu"] = run_one(label, kind, cands, mret_h, seed_off, True)
    ok = abs(data['strat']['report']['med']-anchor_med) < 0.00005
    print(f"ANCHOR {label} med={data['strat']['report']['med']:.4f} must={anchor_med:.4f} match={ok}")
    assert ok, f"replication fail {label}"
    o, v = data['strat']['report'], data['strat_skiplu']['report']
    print(f"DIFF {label} strat SKIPLU-ORIG med {o['med']:.4f}->{v['med']:.4f} d={v['med']-o['med']:+.4f} "
          f"ratio={v['med']/o['med']:.4f} p10 {o['p10']:.4f}->{v['p10']:.4f} d={v['p10']-o['p10']:+.4f} "
          f"p90 {o['p90']:.4f}->{v['p90']:.4f} d={v['p90']-o['p90']:+.4f} "
          f"mdd_med {o['mdd_med']:.4f}->{v['mdd_med']:.4f} d={v['mdd_med']-o['mdd_med']:+.4f} "
          f"mdd_worst {o['mdd_worst']:.4f}->{v['mdd_worst']:.4f}")
    print(f"DIFFSEG {label} 2021-23 {o['segs'][0]:.4f}->{v['segs'][0]:.4f} d={v['segs'][0]-o['segs'][0]:+.4f} "
          f"2024-26 {o['segs'][1]:.4f}->{v['segs'][1]:.4f} d={v['segs'][1]-o['segs'][1]:+.4f} " +
          " ".join(f"{2021+i} {o['yrs'][i]:.4f}->{v['yrs'][i]:.4f} d={v['yrs'][i]-o['yrs'][i]:+.4f}" for i in range(6)))
    print(f"DIFFT {label} wk_t_vsEQW {o['t_eqw_med']:.3f}->{v['t_eqw_med']:.3f} d={v['t_eqw_med']-o['t_eqw_med']:+.3f} "
          f"wk_t_vs0 {o['t0_med']:.3f}->{v['t0_med']:.3f} d={v['t0_med']-o['t0_med']:+.3f} nweeks={o['nwk']} "
          f"eqw_term={o['eqw_term']:.4f}")
    print(f"DIFFCOST {label} orig=" + "/".join(f"{x:.4f}" for x in data['strat']['cost_meds']) +
          " skiplu=" + "/".join(f"{x:.4f}" for x in data['strat_skiplu']['cost_meds']) +
          " d=" + "/".join(f"{data['strat_skiplu']['cost_meds'][i]-data['strat']['cost_meds'][i]:+.4f}" for i in range(3)))
    f_orig = five(label+"_ORIG", data['strat']['report'], data['rand']['report'], data['resample']['report'])
    f_var = five(label+"_SKIPLU", data['strat_skiplu']['report'], data['rand_skiplu']['report'],
                 data['resample_skiplu']['report'])
    g = dict(data); g["fiveline_orig"]=f_orig; g["fiveline_skiplu"]=f_var
    RESULTS["groups"][label] = g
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
print("NOTE diagnostic only; formal_pass=0; no rule/threshold/split change; skip_lu applied to strat/rand/resample alike")
print("DONE")
