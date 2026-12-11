#!/usr/bin/env python3
"""Item 10: cold-pool version D/A/B/C rebuilt on v2 data (real point-in-time isST).
Own implementation; repo core.py/final.py/rob.py/wf.py read as reference only, never executed.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz (1500d x 3446 syms, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (real isST, amt) + full5_last_traded_v2.npy.
Window 2021-01-04..2026-11-30. Seeds 0..29 (per-sim rng). Costs 0.25%/0.5%/1% flat round-trip,
applied per slot capital exactly as old core.py: slot *= (1 + r - cost).
CHANGE vs old report: eligibility uses REAL isST (per-day) INSTEAD OF the suspected-ST
proxy (st_cnt<3). A sensitivity variant keeps the proxy on top of real isST.
Everything else identical to old core.py: main-board prefixes, traded, listed>=120d,
price>=3, no |R|>25% day in prior 60d, r20/off60 finite, amt20>0, percentiles within
eligible set, (rank+0.5)/n, day skipped if <300 eligible; candidates r20p>0.6, amtp<=0.2,
offp<=0.2; buy at close (lag0) or next close (lag1, re-check elig/traded/not-limit-up-sealed
on entry day); hold 10 trading days, sell at close, defer if limit-down-sealed or not
traded; |R|>25% days zeroed in holding returns (Rc).
Prints full stdout (saved as output.txt) and writes results.json + csvs.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
AMT_BS = bs["amt"].astype(float)
last_traded = np.load(f"{W}/full5_last_traded_v2.npy")
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]} syms {syms[0]}..{syms[-1]}")
print(f"isST share overall {ISST.mean():.4f}; on 2026-11-30 {ISST[days.index('2026-11-30')].mean():.4f}")

# ---------- features (mirror old core.py) ----------
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
lu = traded & (R >= 0.095)
st5 = traded & (np.abs(R) >= 0.048) & (np.abs(R) <= 0.052) & (((R > 0) & (Cf >= Hf * 0.999)) | ((R < 0) & (Cf <= Lf * 1.001)))

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
st_cnt = rsum(st5, 250); lu20 = rsum(lu, 20); bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
# v2 eligibility: REAL isST replaces proxy st_cnt<3
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_proxy = elig & (st_cnt < 3)          # sensitivity: proxy kept on top of real isST
elig_old = main & traded & (nhist >= 120) & (Cf >= 3) & (st_cnt < 3) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)  # old rule, for diagnostics only

def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
r20p_px = pct(r20, elig_proxy); amtp_px = pct(amt20, elig_proxy); offp_px = pct(off60, elig_proxy)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
mask_proxy = elig_proxy & (r20p_px > 0.6) & (amtp_px <= 0.2) & (offp_px <= 0.2)
mask_old = elig_old & (pct(r20, elig_old) > 0.6) & (pct(amt20, elig_old) <= 0.2) & (pct(off60, elig_old) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
# benchmark: main-board equal weight (same definition as old core.py: main & traded & ~bad)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
m2 = main & traded & ~bad & (~ISST) & (np.arange(T)[:, None] > 0)
mret_ns = np.array([Rc[t, m2[t]].mean() if m2[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]}  ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# ---------- diagnostics: funnel + proxy-vs-real ST ----------
for y in range(2021, 2027):
    yy = [t for t in range(s, e + 1) if days[t][:4] == str(y)]
    cn = [int(mask[t].sum()) for t in yy]
    el = [int(elig[t].sum()) for t in yy]
    missed = [int((elig_old[t] & ISST[t]).sum()) for t in yy]   # proxy-eligible but really ST
    wrongout = [int((elig[t] & (st_cnt[t] >= 3)).sum()) for t in yy]  # really non-ST but proxy excluded
    print(f"FUNNEL {y}: eligible/day med {np.median(el):.0f} | candidates/day med {np.median(cn):.0f} mean {np.mean(cn):.1f} p10 {np.percentile(cn,10):.0f} zero-days {sum(1 for c in cn if c==0)} | proxy-missed-ST/day med {np.median(missed):.0f} | proxy-wrongly-excluded/day med {np.median(wrongout):.0f}")
cn_all = [int(mask[t].sum()) for t in range(s, e + 1)]
print(f"FUNNEL ALL: candidates/day med {np.median(cn_all):.0f} mean {np.mean(cn_all):.1f} zero-days {sum(1 for c in cn_all if c==0)} of {len(cn_all)}")
print(f"FUNNEL proxy-kept mask: candidates/day med {np.median([int(mask_proxy[t].sum()) for t in range(s, e+1)]):.0f}")

# ---------- slot engine (mirror old core.run; per-sim seeds 0..29) ----------
def run(mask_, K=8, Hd=10, entry="all", lag=0, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, allow=None, curve=False, collect=False):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    wd = np.array([dt.date.fromisoformat(x).weekday() for x in days])
    okday = np.ones(T, bool) if entry == "all" else (wd == int(entry))
    if allow is not None:
        if isinstance(allow, dict):
            if "or" in allow: okday = okday | allow["or"]
            if "and" in allow: okday = okday & allow["and"]
        else: okday = okday | allow
    cands = [None] * T
    for t in range(s0, e0):
        if not okday[t]:
            continue
        mm = mask_[t - lag] & traded[t] & ~luS[t]
        if lag:
            mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e0 - s0 + 1, nc)); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - np.array(costs)); hold[j] = -1; tl.append((ent[j], t, i, r))
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * P[t, i] / P[ent[j], i]
            eq[t - s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect and k == 0: trades = tl
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; d = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in d])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr

def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1 + mret[s0 + 1:e0 + 1]); lv_ns = np.cumprod(1 + mret_ns[s0 + 1:e0 + 1])
    pk = np.maximum.accumulate(lv)
    d = np.array(days[s0:e0 + 1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in d[1:]])[0]
        if len(idx) == 0: continue
        v = lv[idx[-1]]; by[y] = round(float(v / prev - 1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), fin_nonST=round(float(lv_ns[-1]), 3),
                mdd=round(float((lv / pk - 1).min()), 3), by_year=by)

def weekly_ttest(o, ci=1):
    """Paired t-test: median-curve weekly log returns vs benchmark weekly log returns."""
    cur = np.median(o["curves"][:, :, ci], axis=0)
    d = np.array(days[o["s"]:o["e"] + 1])
    lr = np.diff(np.log(cur)); br = mret[o["s"] + 1:o["e"] + 1]
    wk = {}
    for i, dd in enumerate(d[1:]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    keys = sorted(wk)
    a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(t), 2), p=round(float(p), 4),
                mean_wk_strat=round(float(np.mean(a)), 4), mean_wk_bench=round(float(np.mean(b)), 4))

# ---------- main versions ----------
RES = {}
VERSIONS = {
    "D_daily_K8_H10": dict(K=8, Hd=10, entry="all"),
    "A_daily_K5_H10": dict(K=5, Hd=10, entry="all"),
    "B_A+gate20d": dict(K=5, Hd=10, entry="all", allow={"and": above}),
    "C_Fri_K5_H10": dict(K=5, Hd=10, entry="4"),
}
for name, p in VERSIONS.items():
    for lag in (0, 1):
        o = run(mask, lag=lag, nsim=30, curve=True, collect=(name.startswith("D")), **p)
        r = {}
        for ci, c in enumerate((0.0025, 0.005, 0.01)):
            r[f"cost{c}"] = summ(o, ci)
        r["yearly_0.5%"] = yearly(o, 1)
        r["weekly_ttest_0.5%"] = weekly_ttest(o, 1)
        for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
            q = dict(p); q.update(kw)
            r[seg] = summ(run(mask, lag=lag, nsim=30, **q), 1)
        RES[f"{name}|lag{lag}"] = r
        print(f"MAIN {name} lag{lag}: 0.25%={r['cost0.0025']} 0.5%={r['cost0.005']} 1%={r['cost0.01']}", flush=True)
        print(f"  yearly={r['yearly_0.5%']} seg21-23={r['2021-23']} seg24-26={r['2024-26']} weekly_t={r['weekly_ttest_0.5%']}", flush=True)
        if name.startswith("D") and lag == 1:
            o1 = o  # keep D lag1 curves for trade audit below (trades collected)
            D1_trades = o["trades"]
        if name.startswith("D") and lag == 0:
            D0_trades = o["trades"]

BENCH = bench_stats()
print(f"BENCH main-board EQW (old def, incl ST): fin={BENCH['fin']} mdd={BENCH['mdd']} by_year={BENCH['by_year']}", flush=True)
print(f"BENCH main-board EQW non-ST only: fin={BENCH['fin_nonST']}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}", flush=True)

# ---------- sensitivity: proxy kept on top of real isST ----------
for lag in (0, 1):
    o = run(mask_proxy, K=8, Hd=10, entry="all", lag=lag, nsim=30)
    print(f"SENS proxy-kept D lag{lag}: 0.5%={summ(o,1)} 0.25%={summ(o,0)} 1%={summ(o,2)}", flush=True)
    RES[f"D_proxykept|lag{lag}"] = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}

# ---------- neighbourhood variants (D lag1 base, 0.5% cost) ----------
def cand_mask2(a=0.4, b=0.2, c=0.2):
    return elig & (r20p > 1 - a) & (amtp <= b) & (offp <= c)
VAR = {}
def go(tag, m_, **kw):
    p = dict(K=8, Hd=10, entry="all", lag=1, nsim=30); p.update(kw)
    o = run(m_, **p)
    VAR[tag] = dict(ntr=int(np.median(o["ntr"])), med25=round(float(np.median(o["fin"][:, 0])), 2),
                    med50=round(float(np.median(o["fin"][:, 1])), 2), p10_50=round(float(np.percentile(o["fin"][:, 1], 10)), 2),
                    p90_50=round(float(np.percentile(o["fin"][:, 1], 90)), 2), mdd50=round(float(np.median(o["mdd"][:, 1])), 3))
    print(f"VAR {tag}: {VAR[tag]}", flush=True)
for a in (0.3, 0.5): go(f"r20_top{int(a*100)}%", cand_mask2(a=a))
for b in (0.15, 0.25): go(f"amt_le{int(b*100)}%", cand_mask2(b=b))
for c in (0.15, 0.25): go(f"off_le{int(c*100)}%", cand_mask2(c=c))
for K in (3, 5): go(f"K={K}", mask, K=K)
for Hd in (5, 15, 20): go(f"H={Hd}", mask, Hd=Hd)
go("base_D_lag1", mask)
go("base_D_lag0", mask, lag=0)

# ---------- random control: same slots, random main-board non-ST stocks ----------
o_rc = run(elig, K=8, Hd=10, entry="all", lag=1, nsim=30)
print(f"RANDOM-CONTROL D-shape lag1 (random elig stocks): 0.5%={summ(o_rc,1)} 0.25%={summ(o_rc,0)} 1%={summ(o_rc,2)}", flush=True)
RES["random_control_Dshape_lag1"] = {f"cost{c}": summ(o_rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
# selection contribution: D lag1 median minus random-control median (0.5%)
print(f"SELECTION-CONTRIBUTION (D lag1 med 0.5% minus random med): {RES['D_daily_K8_H10|lag1']['cost0.005']['med'] - RES['random_control_Dshape_lag1']['cost0.005']['med']:.3f}", flush=True)

# ---------- trade audit (seed 0) ----------
def audit_trades(tl, tag):
    rows = []
    for (en, ex, i, r) in tl:
        sym = syms[i]
        became_st = bool(ISST[en + 1:ex + 1, i].any()) if ex > en else False
        seg = Cf[en:ex + 1, i]
        maxdd = float(np.min(seg / seg[0] - 1)) if len(seg) else 0.0
        n_ld = int(dnS[en + 1:ex + 1, i].sum()) if ex > en else 0
        stuck = bool(last_traded[i] >= 0 and ex > last_traded[i])
        deferred = (ex - en) > 10
        if r - 0.005 < 0:
            if stuck: cause = "退市冻结价（exit日晚于最后交易日）"
            elif became_st: cause = "持有期变ST"
            elif deferred and n_ld > 0: cause = "跌停顺延出场"
            elif maxdd < -0.15: cause = "持有期深跌"
            else: cause = "温和下跌"
        else:
            cause = ""
        rows.append(dict(sym=sym, entry=days[en], exit=days[ex], hold=ex - en, r_gross=round(float(r), 4),
                         r_net05=round(float(r - 0.005), 4), close_en=round(float(Cf[en, i]), 2),
                         amt_en=float(AMT_BS[en, i]) if np.isfinite(AMT_BS[en, i]) else None,
                         amt_ex=float(AMT_BS[ex, i]) if ex < T and np.isfinite(AMT_BS[ex, i]) else None,
                         maxdd_hold=round(maxdd, 4), n_limitdown_hold=n_ld, became_ST=became_st,
                         deferred=deferred, stuck=stuck, delisted=bool(last_traded[i] < T - 1 and last_traded[i] >= 0 and days[int(last_traded[i])] < "2026-12-08"),
                         last_traded=days[int(last_traded[i])] if last_traded[i] >= 0 else None,
                         loss_cause=cause))
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/trades_{tag}_seed0.csv", index=False)
    print(f"\nTRADES {tag} seed0: n={len(df)} mean_net {df['r_net05'].mean():.4f} median_net {df['r_net05'].median():.4f} win {(df['r_net05']>0).mean():.3f} "
          f"avg_hold {df['hold'].mean():.1f} max_hold {df['hold'].max()} deferred {int(df['deferred'].sum())} "
          f"became_ST {int(df['became_ST'].sum())} stuck {int(df['stuck'].sum())} delisted {int(df['delisted'].sum())}", flush=True)
    print(f"  BEST 10:\n{df.nlargest(10, 'r_net05')[['sym','entry','exit','hold','r_net05']].to_string(index=False)}", flush=True)
    print(f"  WORST 10:\n{df.nsmallest(10, 'r_net05')[['sym','entry','exit','hold','r_net05','maxdd_hold','n_limitdown_hold','became_ST','stuck','loss_cause']].to_string(index=False)}", flush=True)
    los = df[df["r_net05"] < 0]
    print(f"  LOSS CAUSES (n={len(los)}): {los['loss_cause'].value_counts().to_dict()}", flush=True)
    return df
audit_trades(D1_trades, "D_lag1")
audit_trades(D0_trades, "D_lag0")

# ---------- rolling out-of-sample (wf replication, v2) ----------
import itertools
masks27 = {(a, b, c): cand_mask2(a=a, b=b, c=c) for a in (0.3, 0.4, 0.5) for b in (0.15, 0.2, 0.25) for c in (0.15, 0.2, 0.25)}
grid = list(itertools.product(("0", "1", "2", "3", "4", "all"), (5, 10), (5,), list(masks27), (False, True)))
WF = {}
for y in (2023, 2024, 2025, 2026):
    tr0, tr1 = f"{y-2}-01-01", f"{y-1}-12-31"
    te0, te1 = f"{y}-01-01", ("2026-11-30" if y == 2026 else f"{y}-12-31")
    sc = []
    for en, Hd, K, mk, g in grid:
        o = run(masks27[mk], K=K, Hd=Hd, entry=en, allow=({"and": above} if g else None), nsim=10, start=tr0, end=tr1)
        sc.append((float(np.median(o["fin"][:, 1])), en, Hd, K, mk, g))
    sc.sort(key=lambda x: -x[0])
    best = sc[0]
    en, Hd, K, mk, g = best[1:]
    o = run(masks27[mk], K=K, Hd=Hd, entry=en, allow=({"and": above} if g else None), nsim=30, start=te0, end=te1)
    s_ = summ(o, 1)
    o2 = run(masks27[(0.4, 0.2, 0.2)], K=5, Hd=10, entry="all", nsim=30, start=te0, end=te1); s2 = summ(o2, 1)
    o3 = run(masks27[(0.4, 0.2, 0.2)], K=5, Hd=10, entry="all", allow={"and": above}, nsim=30, start=te0, end=te1); s3 = summ(o3, 1)
    WF[y] = dict(chosen=dict(entry=en, H=Hd, K=K, abc=mk, gate=g, train_med=round(best[0], 2)),
                 test_med=s_["med"], test_p10=s_["p10"], test_mdd=s_["mdd_med"],
                 fixedA_med=s2["med"], fixedA_p10=s2["p10"], fixedAgate_med=s3["med"], fixedAgate_p10=s3["p10"],
                 top5=[dict(train=round(x[0], 2), entry=x[1], H=x[2], K=x[3], abc=x[4], gate=x[5]) for x in sc[:5]])
    print(f"WF {y}: {WF[y]}", flush=True)
cum = 1.0
for y in (2023, 2024, 2025, 2026):
    cum *= WF[y]["test_med"]
print(f"WF rolling-OOS cumulative 2023-26 (chosen params): {cum:.3f}", flush=True)
cum2 = 1.0
for y in (2023, 2024, 2025, 2026):
    cum2 *= WF[y]["fixedA_med"]
print(f"WF rolling-OOS cumulative 2023-26 (fixed A): {cum2:.3f}", flush=True)

RES["benchmark"] = BENCH
RES["variants"] = VAR
RES["wf"] = WF
RES["wf_cum_chosen"] = round(cum, 3)
RES["wf_cum_fixedA"] = round(cum2, 3)
RES["meta"] = dict(data="cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08) + bs_aligned_v2.npz real isST + full5_last_traded_v2.npy",
                   window="2021-01-04..2026-11-30", seeds="0..29 per-sim rng", costs="0.25%/0.5%/1% flat round-trip per slot capital (old core.py convention)",
                   change_vs_old="eligibility uses real per-day isST INSTEAD OF suspected-ST proxy st_cnt<3; all other rules identical to old core.py",
                   slippage="未核实：无全池分钟数据，滑点数字未测；0.5%成本口径为判定口径，0.25%/1%为敏感性")
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json", flush=True)
