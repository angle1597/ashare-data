#!/usr/bin/env python3
"""374: 62 cold-pool (D+gate lag1) split by listing age at signal day.
Age from local meta.csv ipoDate (true listing date) when available; 49/3446 syms
missing ipoDate -> 'unknown' bucket (diagnostic only), plus panel-first-traded
proxy variant. Buckets: <2y, 2-5y, >5y (age_days/365.25 at signal day s=t-1,
PIT: ipoDate known at s). Engine identical to 62_deep/run.py anchor:
K8 H10, thresholds r20 top40%/amt20 bottom20%/off60 bottom20%, gate=main-board
EW level >20d MA evaluated on ENTRY day t, entry t close with elig[t] recheck
-- i.e. anchor 2.535 contains the same-day timing misalignment identified in
item 348 (gate+elig use t close while buying t close). Clean variant: gate at
signal day s, no elig[t] recheck (348 CLOSE style). T+1, PIT isST, delisted
included, exit t+10 close, limit-down/suspension deferral, flat round-trip cost.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (~/workspace/18w-work/) + data/meta.csv.
"""
import hashlib, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for p in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"):
    print(f"SHA256 {hashlib.sha256(open(p,'rb').read()).hexdigest()}  {p}", flush=True)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
ipo_of = {r.code.replace(".", ""): r.ipoDate for r in meta.itertuples()}
print(f"DATA T={T} N={N} days {days[0]}..{days[-1]} meta_rows={len(meta)}", flush=True)

# ---- listing age ----
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
ipo_ord = np.full(N, np.nan); ipo_str = [None]*N
for i, s in enumerate(syms):
    v = ipo_of.get(s)
    if isinstance(v, str) and len(v) == 10:
        ipo_ord[i] = dt.date.fromisoformat(v).toordinal(); ipo_str[i] = v
n_known = int(np.isfinite(ipo_ord).sum())
print(f"IPO known {n_known}/{N} missing {N-n_known} (missing syms sample {[syms[i] for i in range(N) if not np.isfinite(ipo_ord[i])][:10]})", flush=True)
age_days = day_ord[:, None] - ipo_ord[None, :]          # NaN if unknown
age_y = age_days / 365.25
# panel-first-traded proxy for missing
traded0 = np.isfinite(C) & (np.nan_to_num(V) > 0)
first_idx = np.where(traded0.any(0), np.argmax(traded0, 0), -1)
proxy_ord = np.where(np.isfinite(ipo_ord), ipo_ord,
                     np.where(first_idx >= 0, day_ord[np.maximum(first_idx, 0)], np.nan))
age_y_proxy = (day_ord[:, None] - proxy_ord[None, :]) / 365.25
miss = ~np.isfinite(ipo_ord)
print(f"PROXY missing syms traded rows in panel: {int(traded0[:, miss].sum())} finite-close rows {int(np.isfinite(C[:, miss]).sum())} "
      f"(all {int(miss.sum())} missing are empty columns, never elig/mask); proxy fills {int((miss & np.isfinite(proxy_ord)).sum())}", flush=True)
# calendar-anniversary thresholds
def add_years_ord(o, y):
    if not np.isfinite(o): return np.nan
    dd = dt.date.fromordinal(int(o))
    try: return dd.replace(year=dd.year + y).toordinal()
    except ValueError: return dd.replace(year=dd.year + y, day=28).toordinal()
thr2 = np.array([add_years_ord(o, 2) for o in ipo_ord]); thr5 = np.array([add_years_ord(o, 5) for o in ipo_ord])

# ---- features identical to 62 ----
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = traded0
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days)", flush=True)

BUCKETS = ["lt2", "2to5", "gt5", "unknown"]
def bucket_mask(age, name, lo=2.0, hi=5.0):
    if name == "lt2": return np.isfinite(age) & (age < lo)
    if name == "2to5": return np.isfinite(age) & (age >= lo) & (age <= hi)
    if name == "gt5": return np.isfinite(age) & (age > hi)
    return ~np.isfinite(age)
BM = {b: bucket_mask(age_y, b) for b in BUCKETS}
assert (sum(BM[b].astype(int) for b in BUCKETS) == 1).all()

# ---- funnel ----
win = slice(s, e+1)
print(f"FUNNEL window stock-days: elig {int(elig[win].sum())} | G1 r20p>0.6 {int((elig & (r20p>0.6))[win].sum())} "
      f"| G2 amtp<=0.2 {int((elig & (amtp<=0.2))[win].sum())} | G3 offp<=0.2 {int((elig & (offp<=0.2))[win].sum())} "
      f"| mask62 {int(mask[win].sum())} ({mask[win].sum()/(e-s+1):.2f}/day)", flush=True)
for b in BUCKETS:
    mb = mask & BM[b]
    print(f"FUNNEL bucket {b}: elig_stockdays {int((elig & BM[b])[win].sum())} mask_stockdays {int(mb[win].sum())} "
          f"share_of_mask {mb[win].sum()/max(mask[win].sum(),1):.4f} uniq_syms_mask {int(mb[win].any(0).sum())} "
          f"mask_days_with_cand {int((mb[win].sum(1)>0).sum())}/{e-s+1}", flush=True)
# entry-candidate funnel (anchor): t in window, gate[t], mask[t-1]&elig[t]&traded&~lu
ent_cand = np.zeros_like(mask)
for t in range(s, e):
    if above[t]: ent_cand[t] = mask[t-1] & elig[t] & traded[t] & ~luS[t]
print(f"FUNNEL anchor entry candidates {int(ent_cand.sum())} on {int((ent_cand.sum(1)>0).sum())} days; gate_above_days {int(above[s:e].sum())}/{e-s}", flush=True)
for b in BUCKETS:
    # age bucket at signal day t-1
    cnt = sum(int((ent_cand[t] & BM[b][t-1]).sum()) for t in range(s, e))
    wk = len({dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(s, e) if (ent_cand[t] & BM[b][t-1]).any()})
    print(f"FUNNEL anchor entry cand bucket {b}: {cnt} share {cnt/max(ent_cand.sum(),1):.4f} indep_weeks_with_cand {wk}", flush=True)
# age distribution of mask / elig by year
for y in range(2021, 2027):
    idx = [t for t in range(s, e+1) if days[t][:4] == str(y)]
    sh = {b: round(float((mask[idx] & BM[b][idx]).sum()/max(mask[idx].sum(),1)), 3) for b in BUCKETS}
    print(f"MASK-SHARE {y}: n={int(mask[idx].sum())} {sh}", flush=True)

# ---- slot engine (62 anchor + clean option) ----
def run(mask_=None, K=8, Hd=10, gate=True, clean=False, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if clean:
            if gate and not above[t-1]: continue
            mm = mask_[t-1] & traded[t] & ~luS[t]
        else:
            if gate and not above[t]: continue
            mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + P[t, hold[j]]/P[ent[j], hold[j]]-1)
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)),3), p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3), mdd=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),3), mdd=round(float((lv/pk-1).min()),3))
def weekly(curve_vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(np.maximum(curve_vals,1e-12))); wk = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_t(o, other=None, ci=1):
    keys, a = weekly(np.median(o["curves"][:,:,ci],axis=0), o["s"], o["e"])
    if other is None:
        wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, ds in enumerate(dd[1:]):
            key = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+mret[o["s"]+1+i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly(np.median(other["curves"][:,:,ci],axis=0), other["s"], other["e"])
    t_, p_ = stats.ttest_rel(a, b)
    return dict(nwk=len(keys), mean_wk_excess=round(float(np.mean(a-b)),4), t=round(float(t_),2), p=round(float(p_),4))

TRIALS = 0
def counted_run(tag, **kw):
    global TRIALS; TRIALS += 1
    o = run(**kw); print(f"RUN {tag}: " + " ".join(f"c{c}={summ(o,ci)}" for ci,c in enumerate(kw.get('costs',(0.0025,0.005,0.01)))) , flush=True)
    return o

# ---- base reproduction ----
base = counted_run("BASE62_anchor", curve=True, collect=2)
print(f"BASE-CHECK anchor 0.5% med {summ(base,1)['med']} vs 62 anchor 2.535 (contains 348 same-day misalignment: gate/elig at entry-day close)", flush=True)
BENCH = bench_stats(); print(f"BENCH main-EW {BENCH} seg21-23 {bench_stats(end='2023-12-29')} seg24-26 {bench_stats(start='2024-01-02')}", flush=True)
print(f"WEEKLY-T base vs bench {weekly_t(base)}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    counted_run(f"BASE_seg{seg}", **kw)

# ---- main buckets: slot engine restricted ----
runs = {}
for b in BUCKETS:
    o = counted_run(f"BUCKET_{b}", mask_=mask & BM[b], curve=True, collect=2)
    runs[b] = o
    print(f"WEEKLY-T bucket {b} vs bench {weekly_t(o)} | vs base {weekly_t(o, other=base)} | avg_expo {np.median(o['expo'],axis=0).mean():.3f}", flush=True)
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        counted_run(f"BUCKET_{b}_seg{seg}", mask_=mask & BM[b], **kw)
    yr = {}
    for y in range(2021, 2027):
        oo = run(mask_=mask & BM[b], start=f"{y}-01-01", end=("2026-11-30" if y==2026 else f"{y}-12-31"))
        TRIALS += 1; yr[y] = summ(oo,1)["med"]
    print(f"YEARLY-RESET bucket {b} 0.5% med {yr}", flush=True)
for a, bb in (("lt2","gt5"),("2to5","gt5"),("lt2","2to5")):
    print(f"WEEKLY-T {a} vs {bb} {weekly_t(runs[a], other=runs[bb])}", flush=True)

# random same-shape control per bucket (elig restricted to bucket, gated anchor)
for b in ("lt2","2to5","gt5"):
    o = counted_run(f"RANDOM_{b}", mask_=elig & BM[b], curve=True)
    print(f"WEEKLY-T bucket {b} vs its random {weekly_t(runs[b], other=o)} | selection_contrib_med {summ(runs[b],1)['med']-summ(o,1)['med']:.3f}", flush=True)

# ---- candidate event layer (all anchor entry candidates, fwd10, overlapping) ----
print("EVENT candidate fwd10 net0.5% (exit t+10 close, no deferral; overlapping, descriptive):", flush=True)
for b in BUCKETS + ["ALL"]:
    vals, yrs = [], {}
    for t in range(s, e-10):
        if not ent_cand[t].any(): continue
        sel = ent_cand[t] if b=="ALL" else (ent_cand[t] & BM[b][t-1])
        idx = np.where(sel)[0]
        if len(idx):
            v = (P[t+10, idx]/P[t, idx]-1-0.005).tolist(); vals.extend(v)
            yrs.setdefault(days[t][:4], []).extend(v)
    v = np.array(vals)
    if len(v):
        print(f"EVENT {b}: n={len(v)} mean {v.mean():.4f} median {np.median(v):.4f} win {(v>0).mean():.3f} "
              f"p10 {np.percentile(v,10):.4f} p90 {np.percentile(v,90):.4f} | by_year_mean " +
              str({y: (len(u), round(float(np.mean(u)),4)) for y,u in sorted(yrs.items())}), flush=True)
    else:
        print(f"EVENT {b}: n=0", flush=True)
# pooled slot trades by bucket
for b in BUCKETS:
    tr = pd.DataFrame(runs[b]["trades"])
    if len(tr):
        rn = tr["r"]-0.005
        print(f"TRADES pooled {b}: n={len(tr)} per_seed {len(tr)/30:.1f} mean_net {rn.mean():.4f} median_net {rn.median():.4f} "
              f"win {(rn>0).mean():.3f} deferred_share {(tr['ex']-tr['ent']>10).mean():.4f} "
              f"top5pct_share_of_net {rn.nlargest(max(int(0.05*len(rn)),1)).sum()/rn.sum() if rn.sum()!=0 else float('nan'):.3f}", flush=True)

# ---- variants >=5 ----
print("VARIANTS (0.5% focus, all 3 costs printed):", flush=True)
# V1 thresholds 1/3y ; V2 thresholds 3/7y ; V3 calendar anniversary; V4 proxy-filled age;
# V5 clean timing (gate at s, no elig[t]); V6 no gate; V7 H5; V8 H15
for tag, age_, lo, hi in (("V1_thr1_3y", age_y, 1, 3), ("V2_thr3_7y", age_y, 3, 7)):
    for nm, cond in (("young", np.isfinite(age_) & (age_ < lo)),
                     ("mid", np.isfinite(age_) & (age_ >= lo) & (age_ <= hi)),
                     ("old", np.isfinite(age_) & (age_ > hi))):
        counted_run(f"{tag}_{nm}", mask_=mask & cond)
cal = {"lt2": np.isfinite(ipo_ord)[None,:] & (day_ord[:,None] < thr2[None,:]),
       "2to5": np.isfinite(ipo_ord)[None,:] & (day_ord[:,None] >= thr2[None,:]) & (day_ord[:,None] <= thr5[None,:]),
       "gt5": np.isfinite(ipo_ord)[None,:] & (day_ord[:,None] > thr5[None,:])}
for b in ("lt2","2to5","gt5"): counted_run(f"V3_calendar_{b}", mask_=mask & cal[b])
for b in ("lt2","2to5","gt5"): counted_run(f"V4_proxyfill_{b}", mask_=mask & bucket_mask(age_y_proxy, b))
for b in ("lt2","2to5","gt5"): counted_run(f"V5_clean_{b}", mask_=mask & BM[b], clean=True, curve=True)
counted_run("V5_clean_ALL", clean=True)
for b in ("lt2","2to5","gt5"): counted_run(f"V6_nogate_{b}", mask_=mask & BM[b], gate=False)
for b in ("lt2","2to5","gt5"): counted_run(f"V7_H5_{b}", mask_=mask & BM[b], Hd=5)
for b in ("lt2","2to5","gt5"): counted_run(f"V8_H15_{b}", mask_=mask & BM[b], Hd=15)
# leave-one-bucket-out (exclusion value)
for b in ("lt2","2to5","gt5"): counted_run(f"V9_exclude_{b}", mask_=mask & ~BM[b])

# ---- rolling pseudo-OOS: train 3y pick best bucket, test next year ----
print("ROLLING pseudo-OOS (bucket def + 62 params full-sample chosen; only bucket choice is rolling):", flush=True)
cum_chosen = cum_gt5 = 1.0
for y in (2024, 2025, 2026):
    tr_kw = dict(start=f"{y-3}-01-01", end=f"{y-1}-12-31")
    te_kw = dict(start=f"{y}-01-01", end=("2026-11-30" if y==2026 else f"{y}-12-31"))
    train_med, test_med = {}, {}
    for b in ("lt2","2to5","gt5"):
        train_med[b] = summ(run(mask_=mask & BM[b], **tr_kw),1)["med"]; TRIALS += 1
        test_med[b] = summ(run(mask_=mask & BM[b], **te_kw),1)["med"]; TRIALS += 1
    chosen = max(train_med, key=train_med.get)
    cum_chosen *= test_med[chosen]; cum_gt5 *= test_med["gt5"]
    print(f"ROLL {y}: train{tr_kw} med {train_med} chosen {chosen} | test med {test_med} chosen_test {test_med[chosen]}", flush=True)
print(f"ROLL cumulative 2024-26 chosen {cum_chosen:.3f} fixed_gt5 {cum_gt5:.3f}", flush=True)

# ---- failure states: monthly median curve vs bench ----
dd = np.array(days[s:e+1]); months = sorted(set(x[:7] for x in dd))
lv_win = np.cumprod(1+mret[s:e+1]); bench_m = {}; prev = 1.0
for mo in months:
    idx = np.where([x[:7]==mo for x in dd])[0]; bench_m[mo] = float(lv_win[idx[-1]]/prev-1); prev = float(lv_win[idx[-1]])
for b in ("lt2","2to5","gt5"):
    cur = np.median(runs[b]["curves"][:,:,1], axis=0); sm = {}; prev = 1.0
    for mo in months:
        idx = np.where([x[:7]==mo for x in dd])[0]; sm[mo] = float(cur[idx[-1]]/prev-1); prev = float(cur[idx[-1]])
    for gname, mos in (("bench>+2%",[mo for mo in months if bench_m[mo]>0.02]),
                       ("bench-2..2%",[mo for mo in months if -0.02<=bench_m[mo]<=0.02]),
                       ("bench<-2%",[mo for mo in months if bench_m[mo]<-0.02])):
        if mos:
            a = np.array([sm[mo] for mo in mos]); bb = np.array([bench_m[mo] for mo in mos])
            print(f"REGIME {b} {gname}: n_mo {len(mos)} strat_mean {a.mean():.4f} bench_mean {bb.mean():.4f} excess {(a-bb).mean():.4f} pos_share {(a>0).mean():.3f}", flush=True)
    worst = sorted(sm.items(), key=lambda kv: kv[1])[:3]
    print(f"REGIME {b} worst3_months {[(mo, round(v,4), round(bench_m[mo],4)) for mo,v in worst]} pos_months {sum(1 for v in sm.values() if v>0)}/{len(months)}", flush=True)

# ---- best/worst 10 (seed0 base, with age bucket) + per-bucket extremes ----
def bucket_of(t_sig, i):
    a = age_y[t_sig, i]
    if not np.isfinite(a): return "unknown"
    return "lt2" if a < 2 else ("2to5" if a <= 5 else "gt5")
t0 = [tr for tr in base["trades"] if tr["seed"] == 0]
rows = []
for tr in t0:
    en, ex, i = tr["ent"], tr["ex"], tr["i"]
    rows.append(dict(sym=syms[i], name=name_of.get(syms[i],"未核实"), ipo=ipo_str[i] or "未核实",
                     age_y_sig=round(float(age_y[en-1,i]),2) if np.isfinite(age_y[en-1,i]) else None,
                     bucket=bucket_of(en-1,i), entry=days[en], exit=days[ex], hold=ex-en,
                     r_net05=round(tr["r"]-0.005,4),
                     bench_hold=round(float(np.prod(1+mret[en+1:ex+1])-1),4),
                     became_ST=bool(ISST[en+1:ex+1,i].any()) if ex>en else False))
df0 = pd.DataFrame(rows)
print(f"SEED0 base trades n={len(df0)} bucket_counts {df0['bucket'].value_counts().to_dict()}", flush=True)
print("BEST10 seed0:\n"+df0.nlargest(10,"r_net05").to_string(index=False), flush=True)
print("WORST10 seed0:\n"+df0.nsmallest(10,"r_net05").to_string(index=False), flush=True)
for b in ("lt2","2to5","gt5"):
    sub = df0[df0["bucket"]==b]
    if len(sub):
        print(f"SEED0 bucket {b}: n={len(sub)} mean_net {sub['r_net05'].mean():.4f} win {(sub['r_net05']>0).mean():.3f} "
              f"best {sub.nlargest(1,'r_net05')[['sym','name','entry','r_net05']].values.tolist()} "
              f"worst {sub.nsmallest(1,'r_net05')[['sym','name','entry','r_net05']].values.tolist()}", flush=True)
los = df0[df0["r_net05"]<0]
print(f"LOSS-DIAG seed0: n_loss {len(los)} became_ST {int(los['became_ST'].sum())} bench_also_down {int((los['bench_hold']<0).sum())} "
      f"loss_by_bucket {los['bucket'].value_counts().to_dict()}", flush=True)
print(f"TRIALS this run: {TRIALS} slot-engine runs (each 30 seeds x 3 costs unless noted) + event layer; "
      f"62 rule/params inherited from prior ~15000-set search (62 report), bucket thresholds 2/5y pre-specified by task, variants V1-V9 counted above", flush=True)
print("NOTE anchor=62口径含348同日错位(gate/elig用入场日t收盘、t收盘买); V5_clean为干净口径; 真实滑点未核实; ipoDate来源meta.csv本地文件, 其本身准确性未核实", flush=True)
