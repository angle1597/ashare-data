#!/usr/bin/env python3
"""HELPER_TODO #90: TRUE out-of-sample 2018-2020 formal judgment (vs #89 stress).

Distinction from #89: #89 = extreme-window stress (2018/2024early, variants);
#90 = formal OOS verdict. Parameters frozen from 2021-26 finalisation, NO tuning
on 2018-20 (variants below are robustness record only, never selection):
 COLD62: amt20 pct<=0.2, off60 pct<=0.2, r20 pct>0.6, EW>MA20 gate, K=8,
  hold10, lag1 T+1 close buy (62 D+gate lag1).
 PANIC88: COLD62 + 88 panic leg only (signal-day limit-down-ish count>=50,
  main/traded/non-ST/R<=-9.5%, next-day gate bypass, lag1 close; thr50 frozen,
  no score filter - 88 showed filter adds nothing).
 W4: T-1 limit-up, T-2 not, rp60<=0.5, T open in [96%,97%] prev close, exit
  next close, 1w CNY 100-share lot.
Pre-declared OOS pass (all, 2018-2020 combined, 0.5% cost): median>1, >EW,
 >same-shape random, breakeven cost>=1.5% (GUIDE fragile line), weekly t vs EW
 >0, maxDD >-25%, >=2 of 3 years median>1. Fail any = not OOS-passed.
Windows: 2018/2019/2020/2018-2020 (entry windows; exits spill <=hold, cold
 forced-marked at end) + replication 2021-26, 2021-23, 2024-26 for P2.
Data: cache_full5_9y.npz + bs_aligned_9y.npz (2018-01-02..2026-12-08,
 2167x3446). Panel-caliber audit vs v2 panel printed (PANEL_AUDIT).
Caveats: 3446-name panel built later -> names delisted before construction
 absent in 2018-20, survivorship bias optimistic, magnitude 未核实; cold
 nhist>=120 from 2018-01-02 truncates 2018H1; earnings filter not in (62).
baostock: ONE login retry in subprocess (89: reset 10002007, 0 rows); on
 failure stop, no bypass/retry; 9y panel is the baostock-aligned cache.
Costs 0.25/0.5/1% roundtrip. 30 seeds. EW bench + same-shape random, weekly t
 vs EW and vs random, breakeven grid, concentration, best/worst trades.
"""
import json, os, sys, subprocess, datetime as dt, math
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

# ---- baostock one login retry (subprocess so its deps cannot shadow ours) ----
probe = (
 "import sys; sys.path.insert(0,'/tmp/baostock_pkg')\n"
 "try:\n import baostock as bs\n lg=bs.login()\n"
 " print('login error_code=%s error_msg=%s'%(lg.error_code,lg.error_msg))\n"
 " if lg.error_code=='0':\n"
 "  rs=bs.query_history_k_data_plus('sh.600000','date,close',start_date='2018-01-02',end_date='2018-01-31',frequency='d',adjustflag='3')\n"
 "  rows=[]\n"
 "  while rs.error_code=='0' and rs.next(): rows.append(rs.get_row_data())\n"
 "  print('query sh.600000 2018-01 rows=%d first=%s'%(len(rows),rows[:1]))\n"
 "  bs.logout()\n"
 "except Exception as e:\n print('exception %r'%e)\n")
try:
    pr = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=90)
    print("BAOSTOCK_RETRY_ONCE rc=%d out=%s err=%s" % (pr.returncode, pr.stdout.strip()[:500], pr.stderr.strip()[-300:]))
except Exception as e:
    print("BAOSTOCK_RETRY_ONCE timeout/exception %r; stopped, no bypass" % e)

d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA 9y: T={T} N={N} days {days[0]}..{days[-1]}")
for y in range(2018, 2021):
    idx = [i for i, x in enumerate(days) if x[:4] == str(y)]
    tr = np.isfinite(C[idx]) & (np.nan_to_num(V[idx]) > 0)
    print(f"COVERAGE {y}: {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)} traded_per_day_med={int(np.median(tr.sum(1)))} ever_traded={int(tr.any(0).sum())}")

# ---- panel caliber audit vs v2 (89 difference check) ----
try:
    dv = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
    bsv = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
    vd = [str(x)[:10] for x in dv["days"]]; vs = [str(s) for s in dv["syms"]]
    common_d = [x for x in vd if x in set(days)]
    i9 = [days.index(x) for x in common_d]; iv = [vd.index(x) for x in common_d]
    same_syms = (vs == syms)
    print(f"PANEL_AUDIT v2: T={len(vd)} N={len(vs)} {vd[0]}..{vd[-1]} same_syms_order={same_syms} common_days={len(common_d)} {common_d[0]}..{common_d[-1]}")
    if same_syms:
        for k in "OCHLV":
            a, b = d[k][i9].astype(float), dv[k][iv].astype(float)
            both = np.isfinite(a) & np.isfinite(b)
            rel = np.abs(a[both]-b[both])/np.maximum(np.abs(b[both]), 1e-9)
            print(f"PANEL_AUDIT {k}: both_finite={int(both.sum())} finite9_only={int((np.isfinite(a)&~np.isfinite(b)).sum())} finitev2_only={int((~np.isfinite(a)&np.isfinite(b)).sum())} max_rel_diff={rel.max():.3e} cells_rel>1e-6={int((rel>1e-6).sum())}")
        st9, stv = ISST[i9], bsv["isST"].astype(bool)[iv]
        print(f"PANEL_AUDIT isST: diff_cells={int((st9!=stv).sum())} st9_cells={int(st9.sum())} stv2_cells={int(stv.sum())}")
    del dv, bsv
except Exception as e:
    print(f"PANEL_AUDIT failed {e!r} 未核实")
traded_all = np.isfinite(C) & (np.nan_to_num(V) > 0)
first_tr = np.where(traded_all.any(0), np.argmax(traded_all, axis=0), -1)
for y in (2018, 2019, 2020, 2021):
    print(f"PANEL_AUDIT first_trade_in_{y}={int(sum(1 for i in first_tr if i>=0 and days[i][:4]==str(y)))} never_traded={int((first_tr<0).sum())} traded_in_2018={int(traded_all[[i for i,x in enumerate(days) if x[:4]=='2018']].any(0).sum())}")
print("PANEL_AUDIT note: names delisted before 3446-panel construction are absent entirely; count/magnitude 未核实 (no delisted roster in panel)")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = traded_all
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
panic_cnt = (main[None, :] & traded & (~ISST) & (R <= -0.095)).sum(axis=1)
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
code6 = [x[-6:] for x in syms]
def widx(start, end):
    return days.index(next(x for x in days if x >= start)), max(i for i, x in enumerate(days) if x <= end)

def cold_run(mask_=None, K=8, Hd=10, gate=True, panic_thr=None, costs=(0.0025, 0.005, 0.01),
             start="2018-01-02", end="2020-12-31", nsim=30, curve=False, collect=False):
    mask_ = mask if mask_ is None else mask_
    s0, e0 = widx(start, end)
    cands = {}; panic_entry = {}
    for t in range(s0, e0):
        pan = panic_thr is not None and panic_cnt[t-1] >= panic_thr
        if gate and not (above[t] or pan): continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx; panic_entry[t] = bool(panic_cnt[t-1] >= 50)
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; pf = [False]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), panic=bool(pf[j])))
                    hold[j] = -1
            if t < e0 and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pf[j] = panic_entry[t]
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + (P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect: trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, trades=trades, cand_days=len(cands),
               cand_per_day=float(np.mean([len(v) for v in cands.values()])) if cands else 0.0,
               first_cand=days[min(cands)] if cands else None,
               gate_share=float(np.mean(above[s0:e0+1])),
               panic_days=int((panic_cnt[s0:e0] >= 50).sum()),
               panic_bypass_days=int(sum(1 for t in range(s0, e0) if panic_cnt[t-1] >= 50 and not above[t])))
    if curve: out["curves"] = np.array(curves)
    return out

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60)/(H60-L60)
def w4_signals(rp_thr, s0, e0, lo=0.96, hi=0.97):
    sig = {}; pool = {}
    for t in range(max(s0, 2), e0):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= rp_thr))[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= lo) & (op <= hi)]
            if len(keep): sig[t] = [int(i) for i in keep]
        pool[t] = [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]]
    return sig, pool
def w4_exit(en, i, hold):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_frac(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_run(sig, hold, cost, s0, e0, seed0=0):
    runs = []
    for sd in range(seed0, seed0+30):
        rng = np.random.default_rng(sd); tl = []; free = s0
        for en in sorted(sig):
            if en < s0 or en >= e0 or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = w4_exit(en, i, hold)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=int(i))); free = x+1
        taken = []; free2 = s0
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2: continue
            f = lot_frac(O[en, i])
            if f <= 0: continue
            taken.append(dict(seed=sd, en=en, ex=x, i=int(i), r=float(C[x, i]/O[en, i]-1), f=float(f)))
            free2 = x+1
        eq = 1.0; peak = 1.0; mdd = 0.0
        for tr in taken:
            eq *= 1+tr["f"]*(tr["r"]-cost); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        runs.append(dict(seed=sd, terminal=float(eq), mdd=float(mdd), trades=taken))
    return runs

def bench(start, end):
    s0, e0 = widx(start, end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]), 4), mdd=round(float((lv/pk-1).min()), 4), ndays=e0-s0+1)
def weekly_from_curve(vals, s0, e0):
    dd = days[s0:e0+1]; lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
    return wk
def ew_weekly(s0, e0):
    wk = {}; dd = days[s0:e0+1]
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+mret[s0+1+i]
    return wk
def t_of(diff):
    if len(diff) < 3 or diff.std(ddof=1) == 0: return dict(n_weeks=len(diff), t=None)
    t, p = stats.ttest_1samp(diff, 0)
    return dict(n_weeks=len(diff), mean_wk_excess=round(float(diff.mean()), 5), t=round(float(t), 3), p=round(float(p), 4))
def weekly_t_curve(o, other=None, ci=1):
    A = weekly_from_curve(np.median(o["curves"][:, :, ci], axis=0), o["s"], o["e"])
    B = ew_weekly(o["s"], o["e"]) if other is None else weekly_from_curve(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    ks = sorted(set(A) & set(B))
    return t_of(np.array([A[k]-B[k] for k in ks]))
def w4_weekly_map(runs, cost):
    terms = np.array([r["terminal"] for r in runs])
    med = runs[int(np.argsort(terms)[len(terms)//2])]
    A = {}
    for tr in med["trades"]:
        k = dt.date.fromisoformat(days[tr["en"]]).isocalendar()[:2]
        A[k] = A.get(k, 0.0)+math.log(max(1e-12, 1+tr["f"]*(tr["r"]-cost)))
    return A, med
def weekly_t_w4(runs, cost, s0, e0, other_runs=None):
    A, med = w4_weekly_map(runs, cost)
    B = ew_weekly(s0, e0) if other_runs is None else w4_weekly_map(other_runs, cost)[0]
    ks = sorted(set(A) & set(B))
    out = t_of(np.array([A[k]-B[k] for k in ks])); out["median_seed"] = med["seed"]
    return out
def csumm(fin, mdd):
    return {str(c): dict(med=round(float(np.median(fin[:, ci])), 4), p10=round(float(np.percentile(fin[:, ci], 10)), 4),
                         p90=round(float(np.percentile(fin[:, ci], 90)), 4), mdd_med=round(float(np.median(mdd[:, ci])), 4))
            for ci, c in enumerate((0.0025, 0.005, 0.01))}

WINDOWS = [("2018", "2018-01-02", "2018-12-31"), ("2019", "2019-01-01", "2019-12-31"),
           ("2020", "2020-01-01", "2020-12-31"), ("2018-2020", "2018-01-02", "2020-12-31"),
           ("2021-2026_repl", "2021-01-04", "2026-11-30"),
           ("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")]
RES = {}; rows = []; trade_frames = []
for name, st, en in WINDOWS:
    b = bench(st, en); s0, e0 = widx(st, en)
    rec = dict(window=[st, en], bench_ew=b)
    # cold + panic + shared random (gated elig; panic random also bypasses)
    rand = cold_run(mask_=elig, start=st, end=en, curve=True)
    rand_p = cold_run(mask_=elig, panic_thr=50, start=st, end=en, curve=True)
    for arm, kw, rnd in [("cold62", {}, rand), ("panic88", dict(panic_thr=50), rand_p)]:
        o = cold_run(start=st, end=en, curve=True, collect=True, **kw)
        tr = pd.DataFrame(o["trades"])
        r = dict(costs=csumm(o["fin"], o["mdd"]), ntr_med=int(np.median(o["ntr"])),
                 cand_days=o["cand_days"], cand_per_day=round(o["cand_per_day"], 2),
                 first_cand=o["first_cand"], gate_share=round(o["gate_share"], 4),
                 panic_days=o["panic_days"], panic_bypass_days=o["panic_bypass_days"],
                 weekly_t_vs_ew=weekly_t_curve(o), weekly_t_vs_random=weekly_t_curve(o, other=rnd),
                 random_med_005=round(float(np.median(rnd["fin"][:, 1])), 4),
                 trade_mean_net005=round(float((tr.r-0.005).mean()), 5) if len(tr) else None,
                 trade_win_net005=round(float(((tr.r-0.005) > 0).mean()), 4) if len(tr) else None,
                 panic_trade_share=round(float(tr.panic.mean()), 4) if len(tr) else None,
                 panic_trade_mean_net005=round(float((tr[tr.panic].r-0.005).mean()), 5) if len(tr) and tr.panic.any() else None)
        rec[arm] = r
        print(f"WINDOW {name} {arm}: costs={r['costs']} ntr_med={r['ntr_med']} first_cand={r['first_cand']} gate_share={r['gate_share']} "
              f"panic_days={r['panic_days']} bypass={r['panic_bypass_days']} wt_ew={r['weekly_t_vs_ew']} wt_rand={r['weekly_t_vs_random']} "
              f"random005={r['random_med_005']} mean_net005={r['trade_mean_net005']} win={r['trade_win_net005']} panic_share={r['panic_trade_share']} panic_mean={r['panic_trade_mean_net005']}", flush=True)
        if name == "2018-2020":
            tt = tr.copy(); tt["arm"] = arm
            tt["entry_day"] = [days[t] for t in tt.ent]; tt["exit_day"] = [days[t] for t in tt.ex]
            tt["code"] = [code6[i] for i in tt.i]
            trade_frames.append(tt[["arm", "seed", "entry_day", "exit_day", "code", "r", "panic"]])
    sig, pool = w4_signals(0.5, s0, e0)
    ws = {}; w4_wt = w4_wtr = None; med_run = None
    rruns = w4_run({t: pool[t] for t in sig}, 1, 0.005, s0, e0, seed0=1000)
    for c in (0.0025, 0.005, 0.01):
        runs = w4_run(sig, 1, c, s0, e0)
        terms = np.array([r["terminal"] for r in runs])
        ws[str(c)] = dict(med=round(float(np.median(terms)), 4), p10=round(float(np.percentile(terms, 10)), 4),
                          p90=round(float(np.percentile(terms, 90)), 4),
                          mdd_med=round(float(np.median([r["mdd"] for r in runs])), 4),
                          ntr_med=int(np.median([len(r["trades"]) for r in runs])))
        if c == 0.005:
            w4_wt = weekly_t_w4(runs, c, s0, e0); w4_wtr = weekly_t_w4(runs, c, s0, e0, other_runs=rruns)
            med_run = runs[int(np.argsort(terms)[len(terms)//2])]
            alltr = [t for r in runs for t in r["trades"]]
            w4_mean = round(float(np.mean([t["r"]-0.005 for t in alltr])), 5) if alltr else None
            w4_win = round(float(np.mean([(t["r"]-0.005) > 0 for t in alltr])), 4) if alltr else None
    rec["w4"] = dict(costs=ws, signal_days=len(sig), signals=int(sum(len(v) for v in sig.values())),
                     weekly_t_vs_ew=w4_wt, weekly_t_vs_random=w4_wtr,
                     random_med_005=round(float(np.median([r["terminal"] for r in rruns])), 4),
                     trade_mean_net005=w4_mean, trade_win_net005=w4_win)
    print(f"WINDOW {name} benchEW={b}")
    print(f"WINDOW {name} w4: costs={ws} sig_days={len(sig)} signals={rec['w4']['signals']} wt_ew={w4_wt} wt_rand={w4_wtr} "
          f"random005={rec['w4']['random_med_005']} mean_net005={w4_mean} win={w4_win}", flush=True)
    if name == "2018-2020":
        for t in med_run["trades"]:
            trade_frames.append(pd.DataFrame([dict(arm="w4_medianseed", seed=t["seed"], entry_day=days[t["en"]],
                                                   exit_day=days[t["ex"]], code=code6[t["i"]], r=t["r"], panic=False)]))
    RES[name] = rec
    rows.append(dict(window=name, bench_fin=b["fin"], bench_mdd=b["mdd"],
                     **{f"{a}_med_{c}": rec[a]["costs"][c]["med"] for a in ("cold62", "panic88", "w4") for c in ("0.0025", "0.005", "0.01")},
                     **{f"{a}_p10_005": rec[a]["costs"]["0.005"]["p10"] for a in ("cold62", "panic88", "w4")},
                     **{f"{a}_mdd_005": rec[a]["costs"]["0.005"]["mdd_med"] for a in ("cold62", "panic88", "w4")},
                     **{f"{a}_wt_ew": rec[a]["weekly_t_vs_ew"].get("t") for a in ("cold62", "panic88", "w4")},
                     **{f"{a}_random005": rec[a]["random_med_005"] for a in ("cold62", "panic88", "w4")}))

# breakeven + concentration + robustness variants (record only, no selection)
grid = tuple(round(0.001*i, 4) for i in range(0, 41))
def be_from(vals, g):
    for i in range(len(g)-1):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            return round(float(g[i]+(1-vals[i])*(g[i+1]-g[i])/(vals[i+1]-vals[i])), 4)
    return None
BE = {}
for arm, kw in [("cold62", {}), ("panic88", dict(panic_thr=50))]:
    o = cold_run(start="2018-01-02", end="2020-12-31", costs=grid, curve=True, **kw)
    vals = np.array([np.median(o["fin"][:, ci]) for ci in range(len(grid))])
    BE[arm] = be_from(vals, grid)
    print(f"BREAKEVEN 2018-2020 {arm}: med=1 at cost {BE[arm]} (med@0={vals[0]:.4f} @0.5%={vals[5]:.4f} @1%={vals[10]:.4f} @2%={vals[20]:.4f})")
    cur = np.median(o["curves"][:, :, 5], axis=0); dd = days[o["s"]:o["e"]+1]  # grid[5]=0.005
    lm = {}; prev = 1.0
    for mo in sorted(set(x[:7] for x in dd)):
        idx = [i for i, x in enumerate(dd) if x[:7] == mo]
        lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONCENTRATION {arm} 2018-2020: total_log={tot:.4f} top3={[(a, round(b, 4)) for a, b in top3]} "
          f"share={sum(b for _, b in top3)/tot if tot else float('nan'):.4f} worst_month={min(lm.items(), key=lambda kv: kv[1])} pos_months={sum(1 for v in lm.values() if v > 0)}/{len(lm)}")
s0, e0 = widx("2018-01-02", "2020-12-31")
sig, _ = w4_signals(0.5, s0, e0)
wvals = [float(np.median([r["terminal"] for r in w4_run(sig, 1, c, s0, e0)])) for c in grid[::2]]
BE["w4"] = be_from(wvals, grid[::2])
print(f"BREAKEVEN 2018-2020 w4: med=1 at cost {BE['w4']} (med@0={wvals[0]:.4f} @0.6%={wvals[3]:.4f} @1%={wvals[5]:.4f} @2%={wvals[10]:.4f})")
for tag, kw in [("cold_hold5", dict(Hd=5)), ("cold_hold20", dict(Hd=20)),
                ("panic_thr30", dict(panic_thr=30)), ("panic_thr80", dict(panic_thr=80))]:
    o = cold_run(start="2018-01-02", end="2020-12-31", **kw)
    print(f"VARIANT_ROBUSTNESS_ONLY {tag}: med005={np.median(o['fin'][:,1]):.4f} p10={np.percentile(o['fin'][:,1],10):.4f} mdd_med={np.median(o['mdd'][:,1]):.4f} ntr_med={int(np.median(o['ntr']))}")
for tag, rp in [("w4_rp04", 0.4), ("w4_rp06", 0.6)]:
    sg, _ = w4_signals(rp, s0, e0)
    runs = w4_run(sg, 1, 0.005, s0, e0); terms = np.array([r["terminal"] for r in runs])
    print(f"VARIANT_ROBUSTNESS_ONLY {tag}: med005={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} signals={sum(len(v) for v in sg.values())}")

# formal OOS verdict (pre-declared criteria in docstring)
comb = RES["2018-2020"]
for arm in ("cold62", "panic88", "w4"):
    med = comb[arm]["costs"]["0.005"]["med"]; yrs = [RES[y][arm]["costs"]["0.005"]["med"] for y in ("2018", "2019", "2020")]
    checks = dict(med_gt1=med > 1, gt_ew=med > comb["bench_ew"]["fin"], gt_random=med > comb[arm]["random_med_005"],
                  breakeven_ge_1p5=(BE[arm] is not None and BE[arm] >= 0.015),
                  wt_ew_gt0=(comb[arm]["weekly_t_vs_ew"].get("t") or -9) > 0,
                  mdd_gt_m25=comb[arm]["costs"]["0.005"]["mdd_med"] > -0.25,
                  years_ge2of3=sum(1 for v in yrs if v > 1) >= 2)
    print(f"OOS_VERDICT {arm}: med005={med} years={yrs} breakeven={BE[arm]} checks={checks} PASS={all(checks.values())}")
    RES.setdefault("verdict", {})[arm] = dict(med005=med, years=yrs, breakeven=BE[arm], checks=checks, PASS=bool(all(checks.values())))
# 89 cross-check
print(f"CROSSCHECK_89 cold62_2018-2020_med005={comb['cold62']['costs']['0.005']['med']} (89: 1.0315) w4={comb['w4']['costs']['0.005']['med']} (89: 2.147) "
      f"cold2018={RES['2018']['cold62']['costs']['0.005']['med']} (89: 0.9257) w4_2018={RES['2018']['w4']['costs']['0.005']['med']} (89: 1.4775)")

tf = pd.concat(trade_frames); tf.to_csv(f"{OUT}/trades_2018-2020.csv", index=False)
for arm in ("cold62", "panic88", "w4_medianseed"):
    sub = tf[tf.arm == arm].drop_duplicates(["entry_day", "code"])
    print(f"TRADES {arm} rows={len(tf[tf.arm==arm])} best10={sub.nlargest(10,'r')[['entry_day','code','r']].values.tolist()}")
    print(f"TRADES {arm} worst10={sub.nsmallest(10,'r')[['entry_day','code','r']].values.tolist()}")
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv", index=False)
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("TRIALS: 3 frozen arms x 7 windows x 3 costs (same sims) + 6 robustness variants + breakeven grids; "
      "NO parameter search/tuning on 2018-20; params frozen from 2021-26 (prior ~15000-set search inherited)")
print("DONE")
