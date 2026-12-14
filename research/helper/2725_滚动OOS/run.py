#!/usr/bin/env python3
"""2725 rolling OOS: 2y train / 6m test windows, R1/R2/R3 win-window rates.

Frozen definitions reused verbatim, zero new parameters, no tuning on any
train or test window (train windows are reported only, never used to select
or adjust anything):
  R1 pool-split S9A (1996): Fri close pool LU40>=6 & r20>=0, PIT non-ST,
     C>=3, R<9.5%, C[t+10] finite (frozen lookahead disclosed); t+1 limit-up
     split -> buy t+2 open (rel in (-9.5%,+9.5%), 10k lot100 f-weighted),
     sell en+5 close (missing/limit-down defer <=60d).
  R2 announcement narrow (1997): ctrl_change+earn_up, T+1 open buy (gap>=9.5%
     limit-up unbuyable excluded, no deferral), hold5 close sell (defer<=60d),
     full-cap basket (f=1) as in 1997.
  R3 W4 (1998): LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~isST[t-1] &
     Cf[t-1]>=3 & rp60[t-1]<=0.5; open[t]/Cf[t-1] in [0.96,0.97] buy,
     sell close[t+1] (defer), 10k lot100 f-weighted, entries <2026-11-30.
Basket: single ticket, 30 seeds random pick among same-entry-day candidates,
next entry only after prior exit (en>prev_ex), trade-level equity product.
Costs roundtrip 0.25/0.5/1% deducted per trade (f*(r-cost) for R1/R3,
r-cost for R2, matching prior items).
Windows: test = 6 calendar months stepping 6m from 2023-01 (8 windows, last
2026-07..2026-12-11 partial), train = preceding 24 calendar months.
Win window (primary, pre-registered here): test factor median @0.5% > 1.
Also reported: > EW same window, > random-control median same window.
HONEST LABEL: all three rules were selected/discovered on the full
2021-2026 sample, so every window is pseudo-OOS, not true OOS; true OOS
starts at the 2026-12-12 freeze. Train windows cannot cure selection bias.
Panel: helper942 v3_ext (2020-09-28..2026-12-11; 12-09..11 isST placeholder
unverified) via helper981 Panel; R2 ann classified table (Dec-2026
unclassified, unused, unverified). Paper only, no orders, offline.
"""
import glob, hashlib, math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from datetime import datetime, date
from run import Panel, mdd

COSTS = (0.0025, 0.005, 0.01)
def sha(f): return hashlib.sha256(open(f, "rb").read()).hexdigest()
def tstat(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) < 2 or a.std(ddof=1) == 0: return len(a), float("nan"), float("nan")
    return len(a), float(a.mean()), float(a.mean() / (a.std(ddof=1) / math.sqrt(len(a))))

ext = os.path.expanduser("~/workspace/helper942")
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files:
    print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
O, C, H, L, Cf, R, isST = p.O, p.C, p.H, p.L, p.Cf, p.R, p.ISST
days, syms, T, N = p.days, p.syms, p.T, p.N
di = p.di
a, b = di["2021-01-04"], di["2026-12-11"]
print(f"ITEM2725 WINDOW {days[a]}..{days[b]} ndays={b-a+1} universe={N} main={int(p.main.sum())}")
jdx = np.arange(N)
def defer_close_vec(ex0):
    ex = np.full(N, ex0, dtype=np.int32)
    for _ in range(60):
        bad = (~np.isfinite(C[ex, jdx])) | (R[ex, jdx] <= -0.095)
        if not bad.any(): break
        ex = np.where(bad, np.minimum(ex + 1, T - 1), ex)
    return ex, np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def exit_one(en, i, hold):
    ex = en + hold
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and R[ex, i] > -0.095: return ex
        ex += 1
    return None
def lot_f(ep):
    sh = int(10_000 // (ep * 100)) * 100
    return sh * ep / 10_000 if sh > 0 else 0.0

# ---------- R1 events (1996 verbatim) ----------
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]
ent = np.array(entries); W = len(entries)
lu40 = np.zeros((W, N), dtype=np.int32); ret20 = np.full((W, N), np.nan)
buyable = np.zeros((W, N), bool)
for w, f in enumerate(entries):
    thr = np.where(isST[f-40:f], 0.048, 0.095)
    lu40[w] = (R[f-40:f] >= thr).sum(axis=0); ret20[w] = Cf[f] / Cf[f-20] - 1
    buyable[w] = np.isfinite(C[f]) & np.isfinite(C[f+10]) & (C[f] >= 3) & (~isST[f])
BASE = buyable & (R[ent] < 0.095)
t1_lu = R[ent+1] >= np.where(isST[ent+1], 0.048, 0.095)
S9 = BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0)
def r1_cand(pool_mask, split):
    cand = {}
    for w, t in enumerate(entries):
        en = t + 2
        m = pool_mask[w] & np.isfinite(C[t+1]) & (t1_lu[w] if split else True)
        sig = np.where(m)[0]; lst = []
        if len(sig):
            o = O[en]; rel = o / C[t+1] - 1
            entry_ok = np.isfinite(o) & (rel > -0.095) & (rel < 0.095)
            ex, ok = defer_close_vec(en + 5); ok &= entry_ok
            for i in sig:
                if not ok[i]: continue
                f_ = lot_f(O[en, i])
                if f_ <= 0: continue
                lst.append(dict(en=en, ex=int(ex[i]), i=int(i), f=float(f_),
                                r=float(C[ex[i], i] / O[en, i] - 1)))
        if lst: cand[en] = lst
    return cand
r1 = r1_cand(S9, True)
r1_rand = r1_cand(BASE, False)
print(f"FUNNEL2725 R1 cand_days={len(r1)} events={sum(len(v) for v in r1.values())} "
      f"rand_cand_days={len(r1_rand)} pool_fridays={W} {days[entries[0]]}..{days[entries[-1]]}")

# ---------- R2 events (1997 verbatim) ----------
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
cl = pd.concat([pd.read_parquet(f) for f in
                sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
               ignore_index=True)
ci = {s[-6:]: i for i, s in enumerate(syms)}
r2_rows, r2_fun = [], dict(raw=0, dedup=0, no_open=0, prev_lt3_or_ST=0, limup=0, exit_void=0)
for cat in ("ctrl_change", "earn_up"):
    e = cl[cl.category == cat].copy(); r2_fun["raw"] += len(e)
    e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    r2_fun["dedup"] += len(e)
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci: continue
        t = di[sd] + 1; i = ci[r.code6]
        if t >= T or not np.isfinite(O[t, i]) or O[t, i] <= 0:
            r2_fun["no_open"] += 1; continue
        prev, o = Cf[t-1, i], O[t, i]
        if not np.isfinite(prev) or prev < 3 or isST[t, i]:
            r2_fun["prev_lt3_or_ST"] += 1; continue
        if o / prev - 1 >= 0.095:
            r2_fun["limup"] += 1; continue
        ex = exit_one(t, i, 5)
        if ex is None:
            r2_fun["exit_void"] += 1; continue
        r2_rows.append(dict(en=t, ex=ex, i=i, f=1.0, r=float(C[ex, i] / o - 1), code=r.code6))
r2_rows = pd.DataFrame(r2_rows).sort_values("en").drop_duplicates(["code", "en"]).to_dict("records")
r2 = {}
for tr in r2_rows: r2.setdefault(tr["en"], []).append(tr)
# R2 random: same entry days, pool main & ~ST[en] & Cf[en-1]>=3 & open gap<9.5%
r2_rand = {}
for en in sorted(r2):
    o = O[en]; gap = o / Cf[en-1] - 1
    pool = np.where(p.main & (~isST[en]) & (Cf[en-1] >= 3) & np.isfinite(o) & (o > 0)
                    & (gap < 0.095) & (gap > -0.095))[0]
    ex, ok = defer_close_vec(en + 5)
    lst = [dict(en=en, ex=int(ex[i]), i=int(i), f=1.0, r=float(C[ex[i], i] / o[i] - 1))
           for i in pool if ok[i]]
    if lst: r2_rand[en] = lst
print(f"FUNNEL2725 R2 {r2_fun} events={len(r2_rows)} cand_days={len(r2)} "
      f"entry {days[min(r2)]}..{days[max(r2)]}")

# ---------- R3 events (1998 verbatim, rp60 trailing60 incl t-1) ----------
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
e_r3 = di["2026-11-30"]
r3, r3_cand_n = {}, 0
for t in range(a + 1, e_r3):
    cand = np.where(LU[t-1] & ~LU[t-2] & p.main & valid[t-1] & ~isST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    r3_cand_n += len(cand)
    if len(cand) == 0: continue
    op = O[t, cand] / Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    lst = []
    for i in keep:
        ex = exit_one(t, int(i), 1)
        if ex is None or ex <= t: continue
        f_ = lot_f(O[t, i])  # keep signal even if lot f=0 (1998 two-pass); basket applies f
        lst.append(dict(en=t, ex=ex, i=int(i), f=float(f_), r=float(C[ex, i] / O[t, i] - 1)))
    if lst: r3[t] = lst
r3_rand = {}
for en in sorted(r3):
    pool = np.where(p.main & valid[en-1] & ~isST[en-1] & (Cf[en-1] >= 3)
                    & np.isfinite(O[en]) & (O[en] > 0))[0]
    lst = []
    for i in pool:
        ex = exit_one(en, int(i), 1)
        if ex is None or ex <= en: continue
        f_ = lot_f(O[en, i])
        if f_ <= 0: continue
        lst.append(dict(en=en, ex=ex, i=int(i), f=float(f_), r=float(C[ex, i] / O[en, i] - 1)))
    if lst: r3_rand[en] = lst
print(f"FUNNEL2725 R3 cand={r3_cand_n} events={sum(len(v) for v in r3.values())} "
      f"cand_days={len(r3)} entry {days[min(r3)]}..{days[max(r3)]}")

LINES = {"R1": (r1, r1_rand), "R2": (r2, r2_rand), "R3": (r3, r3_rand)}

# ---------- EW benchmark ----------
ew_rets = p.mret.copy()  # daily main EW gross (helper981)
def ew_factor(lo, hi):  # product over entry-date range [lo,hi) of daily rets dated in range
    return float(np.prod(1 + ew_rets[lo:hi]))
ew_full = ew_factor(a, b + 1)
import bisect
def first_ge(ds): return min(bisect.bisect_left(days, ds), b + 1)
seg = lambda lo_y, hi_y: ew_factor(max(a, first_ge(f"{lo_y}-01-01")),
                                   min(b + 1, first_ge(f"{hi_y+1}-01-01")))
print(f"EW2725 term_gross={ew_full:.4f} seg21-23={seg(2021,2023):.4f} seg24-26={seg(2024,2026):.4f} "
      + " ".join(f"yr{y}={seg(y,y):.4f}" for y in range(2021, 2027)))
# EW weekly log returns for diff t
def wk_key(t):
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); return (y, w)
ew_wk = {}
for t in range(a, b + 1):
    k = wk_key(t); ew_wk[k] = ew_wk.get(k, 1.0) * (1 + ew_rets[t])

# ---------- basket simulator ----------
def basket(cand, lo, hi, cost, seed):
    rng = np.random.default_rng(seed)
    cap, free, eq, taken = 1.0, lo - 1, [1.0], []
    for en in sorted(cand):
        if not (lo <= en < hi) or en <= free: continue
        tr = cand[en][int(rng.integers(len(cand[en])))]
        cap *= 1 + tr["f"] * (tr["r"] - cost); eq.append(cap)
        free = tr["ex"]; taken.append(tr)
    return cap, mdd(np.array(eq)), taken
def summ(cand, lo, hi, cost, seed0=0):
    runs = [basket(cand, lo, hi, cost, seed0 + s) for s in range(30)]
    terms = np.array([r[0] for r in runs])
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                mdd_med=float(np.median([r[1] for r in runs])),
                ntr_med=float(np.median([len(r[2]) for r in runs])))
def events_in(cand, lo, hi):
    return [tr for en, lst in cand.items() if lo <= en < hi for tr in lst]
def weekly_event_t(cand, lo, hi, cost=0.005):
    wk = {}
    for tr in events_in(cand, lo, hi):
        wk.setdefault(wk_key(tr["en"]), []).append(tr["f"] * (tr["r"] - cost)
                                                  if tr["f"] < 1 else tr["r"] - cost)
    means = {k: float(np.mean(v)) for k, v in wk.items()}
    n, mu, tv = tstat(list(means.values()))
    diffs = [means[k] - (ew_wk[k] - 1) for k in means if k in ew_wk]
    _, dmu, dtv = tstat(diffs)
    return n, mu, tv, dmu, dtv

# ---------- full-sample P2 block per line ----------
full = {}
for name, (cand, rand) in LINES.items():
    ev = events_in(cand, a, b + 1)
    nw, mu, tv, dmu, dtv = weekly_event_t(cand, a, b + 1)
    net = np.array([(tr["r"] - 0.005) for tr in ev])
    print(f"FULL2725 {name} events={len(ev)} indep_weeks={nw} net05_mean={net.mean():.4f} "
          f"net05_median={np.median(net):.4f} winrate={np.mean(net>0):.4f} "
          f"weekly_t={tv:.2f} vsEW_weekly_diff_mean={dmu:.4f} vsEW_t={dtv:.2f}")
    for cost in COSTS:
        s = summ(cand, a, b + 1, cost)
        lo23, hi26 = first_ge("2024-01-01"), b + 1
        s1 = summ(cand, a, lo23, cost); s2 = summ(cand, lo23, hi26, cost)
        yrs = {y: summ(cand, max(a, first_ge(f"{y}-01-01")),
                       min(b + 1, first_ge(f"{y+1}-01-01")), cost)["med"]
               for y in range(2021, 2027)}
        print(f"FULL2725 {name} cost={cost:.3%} term_med={s['med']:.4f} p10={s['p10']:.4f} "
              f"p90={s['p90']:.4f} mdd_med={s['mdd_med']:.4f} ntr_med={s['ntr_med']:.0f} "
              f"seg21-23={s1['med']:.4f} seg24-26={s2['med']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in yrs))
        if cost == 0.005: full[name] = s
    sr = summ(rand, a, b + 1, 0.005, seed0=1000)
    print(f"RAND2725 {name} cost=0.500% term_med={sr['med']:.4f} p10={sr['p10']:.4f} "
          f"p90={sr['p90']:.4f} ntr_med={sr['ntr_med']:.0f} (same entry days, 30 seeds)")
    # parity split descriptive (code last digit odd/even), event layer @0.5%
    for par in (1, 0):
        sub = [tr for tr in ev if int(syms[tr["i"]][-1]) % 2 == par]
        wk = {}
        for tr in sub: wk.setdefault(wk_key(tr["en"]), []).append(tr["r"] - 0.005)
        n_, mu_, tv_ = tstat([np.mean(v) for v in wk.values()])
        print(f"PARITY2725 {name} {'odd' if par else 'even'} events={len(sub)} weeks={n_} "
              f"net05_mean={np.mean([tr['r']-0.005 for tr in sub]):.4f} weekly_t={tv_:.2f}")

# ---------- rolling 2y train / 6m test ----------
def idx_of(y, m):
    for t in range(T):
        if days[t] >= f"{y:04d}-{m:02d}-01": return t
    return T
tests = []
y, m = 2023, 1
while (y, m) <= (2026, 7):
    lo = idx_of(y, m)
    y2, m2 = (y + (m + 5) // 12, (m + 5) % 12 + 1)
    hi = min(idx_of(y2, m2), b + 1)
    ty, tm = y - 2, m
    tests.append((f"{ty:04d}-{tm:02d}..{y:04d}-{m:02d}", idx_of(ty, tm), lo,
                  f"{y:04d}-{m:02d}..{days[hi-1]}", lo, hi))
    y, m = y2, m2
print(f"WINDOWS2725 n={len(tests)} test_starts=" + ",".join(t[3][:7] for t in tests))
win = {name: dict(gt1=0, gtEW=0, gtRand=0, n=0) for name in LINES}
for name, (cand, rand) in LINES.items():
    for tr_lab, tr_lo, tr_hi, te_lab, te_lo, te_hi in tests:
        s_tr = summ(cand, tr_lo, tr_hi, 0.005)
        s_te = {c: summ(cand, te_lo, te_hi, c) for c in COSTS}
        s_rd = summ(rand, te_lo, te_hi, 0.005, seed0=1000)
        ewf = ew_factor(te_lo, te_hi)
        ev_te = events_in(cand, te_lo, te_hi)
        nw, mu, tv, dmu, dtv = weekly_event_t(cand, te_lo, te_hi)
        w1 = s_te[0.005]["med"] > 1; wE = s_te[0.005]["med"] > ewf; wR = s_te[0.005]["med"] > s_rd["med"]
        win[name]["n"] += 1; win[name]["gt1"] += w1; win[name]["gtEW"] += wE; win[name]["gtRand"] += wR
        print(f"WIN2725 {name} train={tr_lab} train_factor05_med={s_tr['med']:.4f} "
              f"test={te_lab} events={len(ev_te)} weeks={nw} ntr_med={s_te[0.005]['ntr_med']:.0f} "
              f"test_factor_med 0.25%={s_te[0.0025]['med']:.4f} 0.5%={s_te[0.005]['med']:.4f} "
              f"(p10={s_te[0.005]['p10']:.4f} p90={s_te[0.005]['p90']:.4f}) 1%={s_te[0.01]['med']:.4f} "
              f"mdd05_med={s_te[0.005]['mdd_med']:.4f} EW={ewf:.4f} rand05_med={s_rd['med']:.4f} "
              f"weekly_t={tv:.2f} vsEW_t={dtv:.2f} win_gt1={int(w1)} win_gtEW={int(wE)} win_gtRand={int(wR)}")
for name in LINES:
    w = win[name]
    print(f"WINSUM2725 {name} windows={w['n']} win_gt1={w['gt1']}/{w['n']}={w['gt1']/w['n']:.4f} "
          f"win_gtEW={w['gtEW']}/{w['n']}={w['gtEW']/w['n']:.4f} "
          f"win_gtRand={w['gtRand']}/{w['n']}={w['gtRand']/w['n']:.4f} @0.5% pseudo-OOS")

checks = []
def chk(nm, ok): checks.append((nm, bool(ok))); print(f"CHECK2725 {nm}={'PASS' if ok else 'FAIL'}")
chk("r1_events_648_like_1996", sum(len(v) for v in r1.values()) == 648)
chk("r2_events_5136_like_1997", len(r2_rows) == 5136)
chk("r3_events_247_like_1998", sum(len(v) for v in r3.values()) == 247)
chk("windows_8", len(tests) == 8)
chk("train_before_test_all", all(t[1] < t[2] == t[4] < t[5] for t in tests))
chk("test_windows_nonoverlap_cover", all(tests[k][5] == tests[k+1][4] for k in range(len(tests)-1)))
chk("win_counts_bounded", all(0 <= win[n]["gt1"] <= win[n]["n"] for n in LINES))
chk("cost_monotonic_full", all(
    summ(LINES[n][0], a, b+1, 0.0025)["med"] >= summ(LINES[n][0], a, b+1, 0.005)["med"]
    >= summ(LINES[n][0], a, b+1, 0.01)["med"] for n in LINES))
print(f"CHECKS2725 {sum(ok for _, ok in checks)}/{len(checks)} PASS")
assert all(ok for _, ok in checks)
print("TRIALS2725 0 new parameters selected; 3 frozen rules x 8 windows x 3 costs; "
      "train windows reported only, never used for tuning; historical full-sample "
      "selection of all three rules applies, every window pseudo-OOS not true OOS")
print("NOTE2725 R1 buyable def C[t+10] finite frozen lookahead; R2 Dec-2026 ann "
      "unclassified unused unverified, earn title calibre unverified; 2026-12-09..11 "
      "isST placeholder unverified; delisted final-crash, dividend adjustment, "
      "auction/minute fill unverified. Paper only, no orders.")
print("DONE2725")
