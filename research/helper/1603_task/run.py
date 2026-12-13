#!/usr/bin/env python3
"""1603: delisting / long-halt handling in W4 (frozen) and 62 cold samples.

Rules核对 (P1_frozen_rules + 1596_task, both pulled via gh_pat get-file):
- Cold62: main, real isST excl, price>=3, hist>=120, no |r|>25% in 61d;
  mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 in eligible pool;
  gate main-EQW>MA20 on entry day (1596 engine, reproduces 2.535);
  signal t-1, buy t close (excl sealed LU/halt), 8 slots random seeds0-29,
  hold 10d close sell, defer limit-down/halt, forced exit at window end
  at forward-filled last price (P, |r|>25% zeroed).
- W4 frozen: prev day LU>=9.5%, day before that no LU (1596: frozen engine
  requires only 1 prior no-LU day; P1 text '前2日未涨停' is ambiguous,
  frozen reproduces 3.800), rp60<=0.5, main nonST price>=3; buy next open
  in [0.96,0.97]*prevclose, sell next close (defer LD/halt), single slot
  1w lot fraction, same-day multi random 1, seeds0-29.
  NOTE engine quirk: if exit_day never finds a finite non-LD close before
  panel end, the trade is silently DROPPED (capital intact, slot free).
  Those dropped picks are counted separately here.
Flags per executed trade (holding period entry..exit):
- disappear: stock has no finite close after some day <=exit and its last
  finite close is before panel end (疑退市, 未核实: could be long halt
  extending past panel end / data gap).
- long halt: max consecutive non-traded days (no finite close or V=0)
  strictly inside (entry, exit) >=10 / >=20 trading days.
Counterfactual 'exclude': remove that trade's return only (slot cash-flat
during its hold, no cost), all other trades/timing unchanged. This is
return attribution, not a re-run with slot refill (stated in report).
Data: cache_full5_v2.npz + bs_aligned_v2.npz (aligned panel derived from
daily_bs.parquet; no pyarrow in sandbox to read parquet directly, 未核实
逐格等价, but frozen terminals reproduce定稿 as validation).
"""
import os, collections
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
fin = np.isfinite(C); traded = fin & (np.nan_to_num(V) > 0)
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")

# disappearance base rates
last_fin = np.where(fin.any(0), T-1-np.argmax(fin[::-1], axis=0), -1)
first_fin = np.argmax(fin, axis=0)
gone_before_winend = main & (last_fin < e0)
print(f"BASE main_stocks={int(main.sum())} last_finite<window_end({days[e0]}): {int(gone_before_winend.sum())} "
      f"({gone_before_winend.sum()/main.sum():.2%}) last_finite<panel_end: {int((main&(last_fin<T-1)).sum())}")
print("BASE last_finite year dist (main, <window_end):",
      dict(sorted(collections.Counter(days[last_fin[i]][:4] for i in np.where(gone_before_winend)[0]).items())))

def maxrun_notraded(en, ex, i):
    """max consecutive non-traded days strictly inside (en, ex); also total."""
    if ex - en < 2: return 0, 0
    seg = ~traded[en+1:ex, i]; best = cur = 0
    for v in seg:
        cur = cur+1 if v else 0; best = max(best, cur)
    return best, int(seg.sum())

def flag_trade(en, ex, i, sched_ex):
    mr, tot = maxrun_notraded(en, ex, i)
    disappear = bool(last_fin[i] < ex and last_fin[i] < T-1) or \
                bool(ex >= e0 and last_fin[i] < e0 and last_fin[i] < T-1 and not fin[e0, i])
    # normal exit is a traded day => last_fin>=ex, so disappear only via forced end exit
    return dict(maxrun=mr, notrade_tot=tot, defer=int(ex-sched_ex),
                disappear=disappear, last=days[last_fin[i]],
                flag10=bool(disappear or mr >= 10), flag20=bool(disappear or mr >= 20))

# ---------- cold62 with trade recording ----------
def cold_run(nsim=30):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    all_trades, curves = [], []
    for k in range(nsim):
        rng = np.random.default_rng(k); K, Hd = 8, 10
        cap = np.full((K, len(COSTS)), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, len(COSTS))); trades = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    trades.append(dict(slot=j, en=ent[j], ex=t, i=int(i), r=float(r),
                                       forced=bool(t == e0 and not (traded[t, i] and not dnS[t, i])),
                                       **flag_trade(ent[j], t, i, ent[j]+Hd)))
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        # positions still open at e0 were force-closed above at t==e0
        all_trades.append(trades); curves.append(eq)
    return all_trades, np.array(curves), cands

cold_tr, cold_curves, cands = cold_run()

def cold_reconstruct(trades, cost, excl_key=None):
    """Daily curve from recorded trades; excl flagged -> slot flat, no cost."""
    K = 8; cap = np.full(K, 1.0/K); eq = np.zeros(e0-s0+1)
    by_slot = collections.defaultdict(list)
    for tr in trades: by_slot[tr["slot"]].append(tr)
    for j in range(K): by_slot[j].sort(key=lambda x: x["en"])
    ptr = [0]*K
    for t in range(s0, e0+1):
        tot = 0.0
        for j in range(K):
            lst = by_slot[j]
            while ptr[j] < len(lst) and lst[ptr[j]]["ex"] < t:
                tr = lst[ptr[j]]
                if not (excl_key and tr[excl_key]): cap[j] *= (1+tr["r"]-cost)
                ptr[j] += 1
            if ptr[j] < len(lst) and lst[ptr[j]]["en"] <= t <= lst[ptr[j]]["ex"]:
                tr = lst[ptr[j]]
                if excl_key and tr[excl_key]: tot += cap[j]
                elif t == tr["ex"]: tot += cap[j]*(1+tr["r"]-cost)
                else: tot += cap[j]*P[t, tr["i"]]/P[tr["en"], tr["i"]]
            else: tot += cap[j]
        eq[t-s0] = tot
    return eq

# ---------- W4 frozen with dropped-pick recording ----------
valid = fin & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals(prior2=False):
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        if prior2: c &= ~LU[t-3]
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not fin[x, i] or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and fin[x, i] else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_run(sig, seed):
    # exact 1596 two-pass: pass1 picks+occupies slot (free=x+1) even if
    # lot_fraction later drops it; dropped_no_exit does NOT occupy slot.
    rng = np.random.default_rng(seed); tl, dropped = [], []; free = s0
    for en in sorted(sig):
        if en < s0 or en >= e0 or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en:
            dropped.append(dict(en=en, i=i, last=days[last_fin[i]],
                                last_close=float(Cf[last_fin[i], i]), entry_open=float(O[en, i]),
                                r_last=float(Cf[last_fin[i], i]/O[en, i]-1)))
            continue  # engine: slot stays free, capital intact
        tl.append((en, x, i)); free = x+1
    trades, free2, lot_dropped = [], s0, 0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0:
            lot_dropped += 1; continue
        trades.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1),
                           **flag_trade(en, x, i, en+1)))
        free2 = x+1
    return trades, dropped, lot_dropped
def w4_curve(trades, cost, excl_key=None):
    eq = np.ones(e0-s0+1); cur = 1.0; ti = 0
    for t in range(s0, e0+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if excl_key and tr[excl_key]: eq[t-s0] = cur
            elif t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s0] = cur; ti += 1
            else: eq[t-s0] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s0] = cur
    return eq

sig = w4_signals(False); sig_strict = w4_signals(True)
w4_tr, w4_drop, w4_lotdrop = [], [], []
for k in range(30):
    tr, dr, ld = w4_run(sig, k); w4_tr.append(tr); w4_drop.append(dr); w4_lotdrop.append(ld)
print(f"W4 lot_fraction_dropped per-seed med={np.median(w4_lotdrop):.1f} total={sum(w4_lotdrop)}")

# ---------- stats helpers ----------
def st(curves):
    finv = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(finv):.4f} p10={np.percentile(finv,10):.4f} p90={np.percentile(finv,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
eqw_curve = np.cumprod(1+mret[s0:e0+1])[None, :]
we = weekly(eqw_curve)[0]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(we)}")
def full_stats(lab, curves_by_cost):
    for ci, cost in enumerate(COSTS):
        print(f"{lab} cost{cost}: {st(curves_by_cost[ci])}")
    cur = curves_by_cost[1]
    print(f"{lab} SEG 2021-23 med={np.median(seg(cur,2021,2023)):.4f} 2024-26 med={np.median(seg(cur,2024,2026)):.4f}")
    print(f"{lab} YEAR " + " ".join(f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
    w = weekly(cur); ts = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    print(f"{lab} WEEKT vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
    prod = np.ones(len(cur))
    for y in range(2023, 2027): prod *= seg(cur, y, y)
    print(f"{lab} ROLL pseudoOOS 2023-26 yearly-fixed med={np.median(prod):.4f} "
          f"p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")

def flag_summary(lab, all_tr):
    for key in ["disappear", "flag10", "flag20"]:
        cnts = [sum(tr[key] for tr in trs) for trs in all_tr]
        print(f"{lab} {key}: per-seed med={np.median(cnts):.1f} min={min(cnts)} max={max(cnts)} "
              f"total_across_seeds={sum(cnts)}")
    cnts = [len(trs) for trs in all_tr]
    print(f"{lab} trades per-seed med={np.median(cnts):.1f} min={min(cnts)} max={max(cnts)}")
    for key in ["flag10"]:
        uniq = {}
        for trs in all_tr:
            for tr in trs:
                if tr[key]: uniq[(tr["en"], tr["i"])] = tr
        print(f"{lab} unique {key} trades across seeds: {len(uniq)}")
        for (en, i), tr in sorted(uniq.items()):
            print(f"  FLAG {lab} {syms[i]} en={days[en]} ex={days[tr['ex']]} defer={tr['defer']} "
                  f"maxrun_notrade={tr['maxrun']} notrade_tot={tr['notrade_tot']} disappear={tr['disappear']} "
                  f"last_finite={tr['last']} r_gross={tr['r']:.4f}")
    defers = [tr["defer"] for trs in all_tr for tr in trs]
    mr = [tr["maxrun"] for trs in all_tr for tr in trs]
    print(f"{lab} defer_days: >0 share={np.mean([x>0 for x in defers]):.4f} max={max(defers)} "
          f"maxrun>=3 total={sum(x>=3 for x in mr)} >=5 total={sum(x>=5 for x in mr)} "
          f">=10 total={sum(x>=10 for x in mr)} >=20 total={sum(x>=20 for x in mr)}")
    uniq_syms = set(tr["i"] for trs in all_tr for tr in trs)
    gone_syms = [i for i in uniq_syms if last_fin[i] < e0]
    gone_trades = sum(1 for trs in all_tr for tr in trs if last_fin[tr["i"]] < e0)
    print(f"{lab} unique_traded_syms_across_seeds={len(uniq_syms)} of_which_last_finite<window_end={len(gone_syms)} "
          f"trades_in_such_syms_across_seeds={gone_trades} (disappearance AFTER exit, not in hold)")
    print(f"{lab} trades_exit_after_window_end total={sum(1 for trs in all_tr for tr in trs if tr['ex']>e0)}")

print("\n== COLD62 ==")
flag_summary("COLD", cold_tr)
forced = [sum(tr["forced"] for tr in trs) for trs in cold_tr]
print(f"COLD forced_exit_at_window_end per-seed med={np.median(forced):.1f} min={min(forced)} max={max(forced)}")
# reconstruction check vs engine
rec = np.array([cold_reconstruct(cold_tr[k], 0.005) for k in range(30)])
print(f"COLD reconstruct-vs-engine max|diff| cost0.005: {np.abs(rec-cold_curves[:,:,1]).max():.2e}")
cold_keep = [cold_curves[:, :, ci] for ci in range(3)]
full_stats("COLD_keep", cold_keep)
for key in ["flag10", "flag20", "disappear"]:
    cur = [np.array([cold_reconstruct(cold_tr[k], cost, key) for k in range(30)]) for cost in COSTS]
    full_stats(f"COLD_excl_{key}", cur)
    dmed = np.median(cur[1][:, -1]) - np.median(cold_keep[1][:, -1])
    print(f"COLD excl_{key} terminal_med_diff_vs_keep cost0.005: {dmed:+.4f} "
          f"({dmed/np.median(cold_keep[1][:,-1]):+.2%})")

print("\n== W4 frozen ==")
flag_summary("W4", w4_tr)
dcnts = [len(dr) for dr in w4_drop]
print(f"W4 dropped_no_exit (engine silently excludes) per-seed med={np.median(dcnts):.1f} "
      f"min={min(dcnts)} max={max(dcnts)} total={sum(dcnts)}")
uniq_drop = {}
for drs in w4_drop:
    for dr in drs: uniq_drop[(dr["en"], dr["i"])] = dr
print(f"W4 unique dropped across seeds: {len(uniq_drop)}")
for (en, i), dr in sorted(uniq_drop.items()):
    print(f"  DROP W4 {syms[i]} en={days[en]} last_finite={dr['last']} entry_open={dr['entry_open']:.3f} "
          f"last_close={dr['last_close']:.3f} r_to_last={dr['r_last']:.4f}")
w4_keep = [np.array([w4_curve(w4_tr[k], cost) for k in range(30)]) for cost in COSTS]
full_stats("W4_keep", w4_keep)
for key in ["flag10", "flag20", "disappear"]:
    cur = [np.array([w4_curve(w4_tr[k], cost, key) for k in range(30)]) for cost in COSTS]
    full_stats(f"W4_excl_{key}", cur)
    dmed = np.median(cur[1][:, -1]) - np.median(w4_keep[1][:, -1])
    print(f"W4 excl_{key} terminal_med_diff_vs_keep cost0.005: {dmed:+.4f} "
          f"({dmed/np.median(w4_keep[1][:,-1]):+.2%})")
# W4 sensitivity: include dropped at last price, slot blocked till window end
# (no later trades after a dropped pick in that seed; terminal only, approx)
for cost in COSTS:
    terms = []
    for k in range(30):
        if not w4_drop[k]:
            terms.append(w4_curve(w4_tr[k], cost)[-1]); continue
        first_drop_en = min(dr["en"] for dr in w4_drop[k])
        dr = [x for x in w4_drop[k] if x["en"] == first_drop_en][0]
        kept = [tr for tr in w4_tr[k] if tr["ex"] < first_drop_en]
        base = w4_curve(kept, cost)[-1]
        f = lot_fraction(dr["entry_open"])
        terms.append(base*(1+f*(dr["r_last"]-cost)))
    print(f"W4 SENS include_dropped_at_lastprice_blocked cost{cost}: med={np.median(terms):.4f} "
          f"p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}")

# signal->entry disappearance funnel
cold_lost = cold_lost_gone = 0; cold_lost_syms = set()
for t in range(s0, e0):
    if not above[t]: continue
    idx = np.where(mask[t-1] & ~traded[t])[0]
    cold_lost += len(idx)
    for i in idx:
        if last_fin[i] == t-1:
            cold_lost_gone += 1; cold_lost_syms.add(syms[i])
print(f"\nFUNNEL COLD signal candidates next-day non-traded instances={cold_lost} "
      f"of which never trades again after signal day={cold_lost_gone} syms={sorted(cold_lost_syms)}")
w4_pre = w4_pre_gone = 0; w4_pre_syms = set()
for t in range(s0, e0):
    c = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
        & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    idx = np.where(c & ~fin[t])[0]
    w4_pre += len(idx)
    for i in idx:
        if last_fin[i] == t-1:
            w4_pre_gone += 1; w4_pre_syms.add(syms[i])
print(f"FUNNEL W4 LU-signal candidates next-day no-price instances={w4_pre} "
      f"of which never trades again={w4_pre_gone} syms={sorted(w4_pre_syms)}")
print(f"W4 sig_days frozen={sum(1 for t in sig if s0<=t<e0)} strict(prior2)={sum(1 for t in sig_strict if s0<=t<e0)}")
print("DONE")
