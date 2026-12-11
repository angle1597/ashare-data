#!/usr/bin/env python3
"""305: entry-delay decay for all live signals (262/290: 62, W4, 41-observation).
Frozen original cohort; delay d=0/1/2 trading days relative to ORIGINAL entry;
same price type (62 close, W4/41 open), holding length unchanged (exit shifts by d),
all T+1-executable. Delayed entry must still be tradable (see per-signal checks);
attrition reported, no replacement picks. Engines reused: 292 (62), 299 (W4), 303 (41).
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs-derived PIT isST) + ann shards (41).
Costs 0.25/0.5/1% round-trip per trade. No parameter search: 3 signals x 3 delays
(41 x 3 fixed horizons) x 3 costs, 30 seeds where the original engine is randomised.
"""
import glob, json, math, os, re, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) original-entry window; delayed exits may pass E")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
P = np.cumprod(1+Rc, axis=0)
COSTS = (0.0025, 0.005, 0.01)

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 1 else float("nan")
def wk_t(vals, entry_idx):
    """week-mean (ISO week of original entry) iid t."""
    s = pd.DataFrame({"v": np.asarray(vals, float),
                      "w": [dt.date.fromisoformat(days[int(t)]).isocalendar()[:2] for t in entry_idx]}
                     ).dropna().groupby("w").v.mean()
    return len(s), float(s.mean()) if len(s) else float("nan"), tstat(s.to_numpy())
def ev_stats(tag, gross, entry_idx):
    gross = np.asarray(gross, float); entry_idx = np.asarray(entry_idx)
    out = dict(n=int(len(gross)), gross_mean=round(float(gross.mean()),4) if len(gross) else None,
               median=round(float(np.median(gross)),4) if len(gross) else None,
               net025=round(float(gross.mean()-0.0025),4) if len(gross) else None,
               net05=round(float(gross.mean()-0.005),4) if len(gross) else None,
               net10=round(float(gross.mean()-0.01),4) if len(gross) else None,
               win_net05=round(float((gross-0.005>0).mean()),3) if len(gross) else None,
               t_event=round(tstat(gross-0.005),2))
    nw, wm, wt = wk_t(gross-0.005, entry_idx)
    out.update(weeks=nw, wk_mean_net05=round(wm,4), t_week=round(wt,2))
    print(f"{tag} {json.dumps(out)}")
    yrs = {}
    for y in range(2021, 2027):
        m = np.array([days[int(t)][:4] == str(y) for t in entry_idx])
        if m.sum(): yrs[y] = (int(m.sum()), round(float(gross[m].mean()-0.005),4))
    seg = {}
    for lab, ys in (("2021-23",(2021,2022,2023)), ("2024-26",(2024,2025,2026))):
        m = np.array([int(days[int(t)][:4]) in ys for t in entry_idx])
        seg[lab] = (int(m.sum()), round(float(gross[m].mean()-0.005),4)) if m.sum() else (0,None)
    print(f"{tag}_SEG net05 (n,mean) {seg} YEARLY net05 (n,mean) {yrs}")
    return out

# ================= 62 (292 engine) =================
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
print("== 62 cold D+gate lag1: orig entry t close (signal mask[t-1], gate above[t]), hold10 close; "
      "delay d: entry t+d close, exit t+d+10 close (dnS/missing extend), frozen pool+gate, "
      "delayed day must be elig/traded/not sealed-LU ==")
def run62(delay, K=8, Hd=10, nsim=30, start=S, end=E):
    cand = [None]*T
    for t in range(start, end):  # t = original entry day
        if not above[t]: continue
        e = t + delay
        if e >= end: continue
        idx = np.where(mask[t-1] & traded[e] & ~luS[e] & elig[e])[0]
        if len(idx): cand[e] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; tl.append((ent[j], t, i, r))
            if t < end and cand[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cand[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        curves.append(eq); trades.append(tl)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), trades=trades)
def summ62(o, ci):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),
                mdd_med=round(float(np.median(o["mdd"][:,ci])),3), ntr=int(np.median(o["ntr"])))
# event layer 62: every frozen candidate on gate-open days (deterministic, overlapping)
for delay in (0, 1, 2):
    gross, ent_idx, cohort = [], [], 0
    for t in range(S, E):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        cohort += len(idx); e = t+delay; x = e+10
        if x >= T: continue
        for i in idx:
            if traded[e, i] and not luS[e, i] and elig[e, i]:
                xx = x
                while xx < T-1 and not (traded[xx, i] and not dnS[xx, i]): xx += 1
                gross.append(P[xx, i]/P[e, i]-1); ent_idx.append(t)
    print(f"62_EVENT_COHORT delay={delay} cohort_candidates={cohort} retained={len(gross)}")
    ev_stats(f"62_EVENT delay={delay}", gross, ent_idx)
res62 = {}
for delay in (0, 1, 2):
    o = run62(delay); res62[delay] = o
    print(f"62_PORT delay={delay}: 0.25%={summ62(o,0)} 0.5%={summ62(o,1)} 1%={summ62(o,2)}")
    for seg, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
        s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
        print(f"62_SEG {seg} delay={delay} standalone 0.5%: {summ62(run62(delay,start=s0,end=e0),1)}")
    dd = np.array(days[S:E+1]); cur = o["curves"][:, :, 1]; yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        i0 = max(idx[0]-1, 0); rr = cur[:, idx[-1]]/cur[:, i0]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"62_YEARLY delay={delay} 0.5% med/p10 {yr}")
    # weekly t vs EW (292 method, seed-mean log curve)
    lr = np.diff(np.log(cur), axis=1); wk = {}; br = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk[key] = wk.get(key, 0)+lr[:, i]; br[key] = br.get(key, 0)+mret[S+1+i]
    diff = np.array([wk[k].mean()-br[k] for k in sorted(wk)])
    tt, pp = stats.ttest_1samp(diff, 0)
    print(f"62_WEEKLY delay={delay} vs_EW n={len(diff)} mean_diff={diff.mean():.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH62 main EW fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f} (292: 1.346/-0.308)")

# ================= W4 (299 engine) =================
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return (sh*p/10000) if sh > 0 else 0.0
def preopen_cand(t):
    return np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
sig = {}
for t in range(max(S, 2), E):
    cand = preopen_cand(t)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
print(f"== W4: orig entry t open (t-1 LU, t-2 not, rp60<=0.5, open 0.96-0.97 prev close), exit t+1 close "
      f"(dn/missing extend); delay d: entry t+d open, exit t+d+1 close, frozen cohort, delayed open must be "
      f"finite, gap vs prev close in (-9.5%,+9.5%), prev close>=3, non-ST at t+d-1 ==")
print(f"W4_SIGNALS {sum(len(v) for v in sig.values())} days {len(sig)} (299: 247/186)")
def w4_ret(en, i, delay):
    e = en+delay
    if e+1 >= T or not np.isfinite(O[e, i]) or O[e, i] <= 0: return None
    if delay > 0:
        if not np.isfinite(Cf[e-1, i]) or Cf[e-1, i] < 3 or ISST[e-1, i]: return None
        gap = O[e, i]/Cf[e-1, i]-1
        if not (-0.095 < gap < 0.095): return None
    x = exit_day(e, i, 1)
    if x is None or x <= e: return None
    return e, x, float(C[x, i]/O[e, i]-1)
for delay in (0, 1, 2):
    gross, ent_idx, cohort = [], [], 0
    for en, idxs in sig.items():
        for i in idxs:
            cohort += 1; r = w4_ret(en, i, delay)
            if r: gross.append(r[2]); ent_idx.append(en)
    print(f"W4_EVENT_COHORT delay={delay} cohort={cohort} retained={len(gross)}")
    ev_stats(f"W4_EVENT delay={delay}", gross, ent_idx)
def run_w4(delay, cost, s_period=S, e_period=E, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = s_period
        for en in sorted(sig):
            if en < s_period or en >= e_period: continue
            e = en+delay
            if e < free: continue
            opts = [(i, w4_ret(en, i, delay)) for i in sig[en]]
            opts = [(i, r) for i, r in opts if r]
            if not opts: continue
            i = int(rng.choice([j for j, _ in opts])); ee, x, r = dict(opts)[i]
            free = x+1  # 299: slot blocked even if lot_fraction==0 (finish_w4 drops it later)
            f = lot_fraction(O[ee, i])
            if f <= 0: continue
            tl.append(dict(en=ee, ex=x, i=int(i), entry=days[en], r=r, f=float(f),
                           cost=float(cost), yr=int(days[en][:4])))
        eq = 1.0
        for tr in tl: eq *= 1+tr["f"]*(tr["r"]-tr["cost"])
        runs.append(dict(seed=int(sd), terminal=float(eq), trades=tl))
    return runs
def summ_w4(runs):
    terms = np.array([r["terminal"] for r in runs])
    med_i = int(np.argsort(terms)[len(terms)//2]); tr = runs[med_i]["trades"]
    eq = peak = 1.0; mdd = 0.0
    for t in tr:
        eq *= 1+t["f"]*(t["r"]-t["cost"]); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    def seg_prod(years):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] in years]))
                if any(t["yr"] in years for t in r["trades"]) else 1.0 for r in runs]
        return round(float(np.median(vals)), 4)
    return dict(terminal_median=round(float(np.median(terms)),4),
                terminal_p10=round(float(np.percentile(terms,10)),4),
                terminal_p90=round(float(np.percentile(terms,90)),4),
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                maxdd_median_seed=round(float(mdd),4),
                seg_21_23=seg_prod({2021,2022,2023}), seg_24_26=seg_prod({2024,2025,2026}),
                per_year_median={str(y): seg_prod({y}) for y in range(2021,2027)})
for delay in (0, 1, 2):
    for c in COSTS:
        print(f"W4_PORT delay={delay} cost={c} {json.dumps(summ_w4(run_w4(delay,c)))}"
              + (" (299 med 5.3617/3.7996/1.9034)" if delay == 0 else ""), flush=True)
print(f"EW_W4 no cost {round(float(np.prod(1+ew_r[S:E])),4)} (299: 1.3009)")

# ================= 41 (303 engine) =================
elig41 = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~ISST
mkt41 = np.where(elig41.sum(1) > 0, (R*elig41).sum(1)/np.maximum(elig41.sum(1), 1), 0.0)
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
raw = pd.concat([pd.read_parquet(f, columns=["code","title","type_name","notice_date",
                                              "display_time","ei_time"]) for f in files], ignore_index=True)
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
def signal_date(row):
    ts = ""
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: ts = f"{mm.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]
        ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket
draft[["signal_date", "bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
ci = {s[-6:]: i for i, s in enumerate(syms)}
recs = []
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci: continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T or not (S <= t <= E): continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3 or ISST[t-1, i] or not main[i]: continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    recs.append(dict(code=r.code6, signal_date=sd, year=int(sd[:4]), t0=t, i=i,
                     buyable=bool(np.isfinite(gap) and -0.095 < gap < 0.095)))
ev = pd.DataFrame(recs)
print(f"== 41 incentive-draft (observation): orig entry t0 open (disclosure 09:15 rule), exit t0+h close "
      f"h=20/60/120 missing dropped; delay d: entry t0+d open, exit t0+d+h close, frozen same-stock-"
      f"deoverlapped cohort per h (303 primary), delayed open gap in (-9.5%,+9.5%), prev>=3, non-ST t0+d-1; "
      f"excess vs mkt41 shifted window t0+d..t0+d+h inclusive ==")
print(f"41_EVENTS n={len(ev)} buyable={int(ev.buyable.sum())}")
def ret41(t0, i, h, delay):
    e = t0+delay
    if e+h >= T or not np.isfinite(O[e, i]) or O[e, i] <= 0 or not np.isfinite(C[e+h, i]): return None
    if delay > 0:
        prev = C[e-1, i]
        if not np.isfinite(prev) or prev < 3 or ISST[e-1, i]: return None
        gap = O[e, i]/prev-1
        if not (-0.095 < gap < 0.095): return None
    ret = float(C[e+h, i]/O[e, i]-1)
    bench = float(np.prod(1+mkt41[e:e+h+1])-1)
    return ret, ret-bench
for h in (20, 60, 120):
    base = ev[ev.buyable].copy()
    base = base[[ret41(int(r.t0), int(r.i), h, 0) is not None for r in base.itertuples()]]
    base = base.sort_values(["t0", "code"])
    keep, last_exit = [], {}
    for idx, r in base.iterrows():
        if int(r.t0) > last_exit.get(r.code, -10**9):
            keep.append(idx); last_exit[r.code] = int(r.t0)+h
    ded = base.loc[keep]
    print(f"41_COHORT h={h} dedup_kept={len(ded)} (303 kept 1759/1655/1529 all-years)")
    for delay in (0, 1, 2):
        rets, excs, ent_idx = [], [], []
        for r in ded.itertuples():
            out = ret41(int(r.t0), int(r.i), h, delay)
            if out: rets.append(out[0]); excs.append(out[1]); ent_idx.append(int(r.t0))
        print(f"41_EVENT_COHORT h={h} delay={delay} cohort={len(ded)} retained={len(rets)}")
        ev_stats(f"41_RET h={h} delay={delay}", rets, ent_idx)
        ev_stats(f"41_EXC h={h} delay={delay}", excs, ent_idx)
        # sequential single-stock basket, 30 seeds (303 definition, full window)
        by_day = {}
        for r in ded.itertuples():
            out = ret41(int(r.t0), int(r.i), h, delay)
            if out: by_day.setdefault(int(r.t0)+delay, []).append((int(r.t0)+delay+h, out[0]))
        for c in COSTS:
            caps, dds, tks = [], [], []
            for sd in range(30):
                rng = np.random.default_rng(sd); cap, free, eq, taken = 1.0, -1, [1.0], 0
                for en in sorted(by_day):
                    if en <= free: continue
                    ex, ret = by_day[en][rng.integers(len(by_day[en]))]
                    cap *= (1+ret-c); free = ex; eq.append(cap); taken += 1
                eq = np.array(eq); caps.append(cap)
                dds.append(float((eq/np.maximum.accumulate(eq)-1).min())); tks.append(taken)
            print(f"41_BASKET h={h} delay={delay} cost={c} term_p10={np.quantile(caps,.1):.4f} "
                  f"term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} "
                  f"maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
print("NOTE event layers overlap (62 candidates same-day/10d, 41 calendar overlap, W4 same-day); "
      "event/week t iid = optimistic. Delayed-entry attrition is part of decay (no replacement). "
      "Fixed-exit-date decay NOT tested; holding length held constant. Close/open fill slippage 未核实.")
print("TRIALS: 3 live signals x delay 0/1/2 x costs 0.25/0.5/1% (41 x h20/60/120), no parameter search")
print("DONE 305")
