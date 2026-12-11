#!/usr/bin/env python3
"""Item 277: W4 capacity & buy fillability - participation cap of the low-open auction buy.

W4 (verbatim from 116_deep / 243): t-1 limit-up (>=9.5%), t-2 not limit-up,
rp60<=0.5, main board, point-in-time non-ST, price>=3; buy t open if
open/prevclose in [0.96,0.97]; sell en+1 close (defer if missing/limit-down);
single stock, 100-share lots, two-pass selection, 30 seeds. Costs roundtrip.

Capacity question: the edge lives only at the auction low-open price (243:
VWAP fill terminal 0.5999 vs open 3.7996). Daily bars have NO auction volume,
so participation is bounded two ways, both printed:
  (a) order / entry-day total amount amt (yuan, bs field; verified in 243 via
      VWAP=amt/(V*100)) - a hard LOWER bound on auction participation;
  (b) order / (auction_frac * entry-day amt) for auction_frac in
      {1,2,5,10}% - ASSUMPTION scenarios, auction share itself UNVERIFIED
      (no auction-volume field in panel).
Inversion: max order keeping participation <= cap (10/20/50% of assumed
auction) on 50/80/90/95% of the 247 signals.
Partial-fill terminal curves: account compounds all-in single-stock; per trade
fill at open capped at cap_frac * entry-day amt (cap_frac grid
0.1/0.25/0.5/1/2/5% of day amount; e.g. 0.5% = 10% of a 5%-of-day auction),
remainder stays cash (main) or chases entry-day VWAP (sensitivity, cf 243).
Start capital grid 1/10/100/1000 wan yuan. Grids fixed ex ante, no search.
Exit-day amount participation reported as sell-side context.
"""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); amt = bs["amt"].astype(float); close_bs = bs["close_bs"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
for f in ["data/cache_full5_v2.npz", "bs_aligned_v2.npz"]:
    print(f"dep {f}: exists={os.path.exists(os.path.join(W, f))}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
with np.errstate(invalid="ignore", divide="ignore"):
    vwap = np.where(traded & (amt > 0) & (close_bs > 0), amt/(np.nan_to_num(V)*100.0)*(Cf/close_bs), np.nan)
vm = np.isfinite(vwap) & np.isfinite(H) & np.isfinite(L)
print(f"VWAP fields: amt+V present frac of traded={float(np.isfinite(vwap[traded]).mean()):.4f} "
      f"vwap inside [L,H]*(0.999,1.001) frac={float(((vwap>=L*0.999)&(vwap<=H*1.001))[vm].mean()):.4f} "
      f"median vwap/C={float(np.median((vwap/Cf)[vm])):.4f}  (amt unit=yuan, V unit=lots)")

P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")

# ---------- W4 signals (243 verbatim) ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
pre_cand = {}
for t in range(max(2, s0), e0):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand): pre_cand[t] = cand
sig = {}
for t, cand in pre_cand.items():
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[t] = [int(i) for i in keep]
pre_pairs = [(t, int(i)) for t, cand in pre_cand.items() for i in cand]
sig_pairs = [(t, i) for t, idxs in sig.items() for i in idxs]
print(f"FUNNEL pre-band candidates={len(pre_pairs)} final signals={len(sig_pairs)} signal_days={len(sig)}")

def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

# ---------- baseline engine (243 verbatim, open) + capacity extension ----------
def select_runs(sig_use, start, end, seeds=range(30)):
    """Two-pass selection; returns per-seed taken trades with prices/amounts."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = start
        for en in sorted(sig_use):
            if en < start or en >= end or en < free: continue
            idx = [i for i in sig_use[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=i)); free = x+1
        taken = []; free2 = start
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2: continue
            price = O[en, i]; sh = int(10000//(price*100))*100
            if sh <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, yr=int(days[en][:4]), price=float(price),
                              r=float(C[x, i]/price-1), f=float(sh*price/10000),
                              r_vwap=float(C[x, i]/vwap[en, i]-1) if np.isfinite(vwap[en, i]) else np.nan,
                              amt_en=float(amt[en, i]), amt_ex=float(amt[x, i])))
            free2 = x+1
        runs.append(taken)
    return runs

def summ_runs(runs, costs=(0.0025, 0.005, 0.01)):
    out = {}
    for c in costs:
        terms = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr])) if tr else 1.0 for tr in runs]
        seg1 = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] <= 2023])) for tr in runs]
        seg2 = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] >= 2024])) for tr in runs]
        med_i = int(np.argsort(terms)[len(terms)//2]); eq = peak = 1.0; mdd = 0.0
        for t in runs[med_i]:
            eq *= 1+t["f"]*(t["r"]-c); peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        per_year = {}
        for y in range(2021, 2027):
            vals = [float(np.prod([1+t["f"]*(t["r"]-c) for t in tr if t["yr"] == y])) for tr in runs]
            per_year[y] = round(float(np.median(vals)), 4)
        out[f"cost{c}"] = dict(med=round(float(np.median(terms)), 4),
                               p10=round(float(np.percentile(terms, 10)), 4),
                               p90=round(float(np.percentile(terms, 90)), 4),
                               mdd_medseed=round(float(mdd), 4),
                               seg21_23=round(float(np.median(seg1)), 4),
                               seg24_26=round(float(np.median(seg2)), 4),
                               per_year=per_year, ntr_med=int(np.median([len(tr) for tr in runs])))
    return out

base_runs = select_runs(sig, s0, e0)
print(f"W4_BASELINE open: {json.dumps(summ_runs(base_runs))}")
ev = np.array([float(C[exit_day(en, i), i]/O[en, i]-1) for en, i in sig_pairs if exit_day(en, i)])
print(f"W4_EVENT n={len(ev)} mean={ev.mean():.4f} median={np.median(ev):.4f} win={float((ev>0).mean()):.3f} "
      f"t={float(ev.mean()/(ev.std(ddof=1)/math.sqrt(len(ev)))):.2f}")

# random control + weekly t (243)
pool_sig = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]] for t in sig}
rand_runs = []
for sd in range(30):
    rng = np.random.default_rng(1000+sd); tl = []; free = s0
    for en in sorted(sig):
        if en < free: continue
        idx = [i for i in pool_sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i, 1)
        if x is None or x <= en: continue
        tl.append(dict(en=en, ex=x, i=i)); free = x+1
    taken = []; free2 = s0
    for tr in tl:
        en, x, i = tr["en"], tr["ex"], tr["i"]
        if en < free2: continue
        price = O[en, i]; sh = int(10000//(price*100))*100
        if sh <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, yr=int(days[en][:4]), r=float(C[x, i]/price-1),
                          f=float(sh*price/10000)))
        free2 = x+1
    rand_runs.append(taken)
print(f"W4_RANDOM 0.5%: {json.dumps(summ_runs(rand_runs, costs=(0.005,)))}")
bench = float(lvl[e0]/lvl[s0]); bpk = np.maximum.accumulate(lvl[s0:e0+1])
print(f"BENCH mainEQW lvl[e]/lvl[s]={bench:.4f} mdd={float((lvl[s0:e0+1]/bpk-1).min()):.4f}")

def _wk(trades):
    out = {}
    for t in trades:
        k = dt.date.fromisoformat(days[t["en"]]).isocalendar()[:2]
        out[k] = out.get(k, 0.0) + math.log(max(1e-12, 1+t["f"]*(t["r"]-0.005)))
    return out
def _med_run(runs):
    terms = [float(np.prod([1+t["f"]*(t["r"]-0.005) for t in tr])) for tr in runs]
    return runs[int(np.argsort(terms)[len(terms)//2])]
A = _wk(_med_run(base_runs)); B = _wk(_med_run(rand_runs)); E = {}
for t in range(s0, e0):
    k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    E[k] = E.get(k, 0.0) + math.log1p(mret[t])
for nm, other in [("EW", E), ("random", B)]:
    ks = sorted(set(A) & set(other)); diff = np.array([A[k]-other[k] for k in ks])
    print(f"W4_WEEKLY_T vs {nm}: weeks={len(ks)} mean_diff={diff.mean():.4f} "
          f"t={float(diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff)))):.2f}")
parts = {}; cum = 1.0
for y in range(2023, 2027):
    ys = days.index(next(x for x in days if x >= f"{y}-01-01"))
    ye = max(i for i, x in enumerate(days) if x <= (f"{y}-12-31" if y < 2026 else "2026-11-30"))
    r = summ_runs(select_runs(sig, ys, ye), costs=(0.005,))["cost0.005"]
    parts[y] = r; cum *= r["med"]
print(f"W4_ROLLING fixed-param yearly standalone 0.5%: {json.dumps(parts)} cum_product_of_medians={cum:.4f}")

# ---------- capacity: entry/exit amount distributions ----------
def qstr(x, unit=1e8):
    x = np.asarray(x, float); x = x[np.isfinite(x) & (x > 0)]
    qs = [0, 5, 10, 25, 50, 75, 90, 95, 100]
    return f"n={len(x)} " + " ".join(f"p{q}={np.percentile(x, q)/unit:.4f}" for q in qs) \
           + f" mean={x.mean()/unit:.4f} (unit={unit:g} yuan)"

amt_en = np.array([amt[t, i] for t, i in sig_pairs])
amt_sigday = np.array([amt[t-1, i] for t, i in sig_pairs])
amt_ex = np.array([amt[exit_day(t, i), i] if exit_day(t, i) else np.nan for t, i in sig_pairs])
amt_pre = np.array([amt[t, i] for t, i in pre_pairs])
print(f"AMT entry-day final signals: {qstr(amt_en)}")
print(f"AMT signal-day(t-1 limit-up) final signals: {qstr(amt_sigday)}")
print(f"AMT exit-day final signals: {qstr(amt_ex)}")
print(f"AMT entry-day pre-band candidates: {qstr(amt_pre)}")
ratio = amt_en/np.where(amt_sigday > 0, amt_sigday, np.nan)
print(f"AMT entry/signal-day ratio: median={np.nanmedian(ratio):.4f} p10={np.nanpercentile(ratio,10):.4f} "
      f"p90={np.nanpercentile(ratio,90):.4f}")
# context: all main-board traded stock-days in window
ctx = amt[s0:e0][main[None, :].repeat(e0-s0, 0) & traded[s0:e0] & (amt[s0:e0] > 0)]
print(f"AMT all main-board traded stock-days context: {qstr(ctx)}")
for y in range(2021, 2027):
    sel = [amt[t, i]/1e8 for t, i in sig_pairs if int(days[t][:4]) == y]
    if sel:
        print(f"AMT_BY_YEAR {y}: n={len(sel)} median_yi={np.median(sel):.4f} p10_yi={np.percentile(sel,10):.4f} "
              f"min_yi={np.min(sel):.4f}")
for lab, sel in [("2021-23", [amt[t, i]/1e8 for t, i in sig_pairs if int(days[t][:4]) <= 2023]),
                 ("2024-26", [amt[t, i]/1e8 for t, i in sig_pairs if int(days[t][:4]) >= 2024])]:
    print(f"AMT_BY_SEG {lab}: n={len(sel)} median_yi={np.median(sel):.4f} p10_yi={np.percentile(sel,10):.4f}")

# participation of fixed order sizes vs full-day amount (lower bound) and auction scenarios
ORDERS_WAN = [1, 5, 10, 20, 50, 100, 300, 1000]
for ow in ORDERS_WAN:
    part = ow*1e4/amt_en  # fraction of entry-day amount
    print(f"PART order={ow}wan vs entry-day amt: median={np.median(part):.4%} p90={np.percentile(part,90):.4%} "
          f"max={part.max():.4%} share_signals_gt1pct={float((part>0.01).mean()):.4f} "
          f"gt5pct={float((part>0.05).mean()):.4f} gt10pct={float((part>0.10).mean()):.4f}")
for af in [0.01, 0.02, 0.05, 0.10]:
    for ow in [1, 10, 50, 100, 1000]:
        part = ow*1e4/(af*amt_en)
        print(f"PART_AUCTION auction_frac={af:.0%} order={ow}wan: median_part_of_auction={np.median(part):.4%} "
              f"p90={np.percentile(part,90):.4%} share_gt10pct={float((part>0.10).mean()):.4f} "
              f"gt20pct={float((part>0.20).mean()):.4f} gt50pct={float((part>0.50).mean()):.4f} "
              f"gt100pct={float((part>1.0).mean()):.4f}")
# inversion: max order (wan) s.t. participation<=cap on X% of signals
for af in [0.01, 0.02, 0.05, 0.10]:
    for cap in [0.10, 0.20, 0.50]:
        row = []
        for cover in [50, 80, 90, 95]:
            # order <= cap*af*amt on cover% signals -> amt percentile (100-cover)
            row.append(f"cover{cover}%={cap*af*np.percentile(amt_en, 100-cover)/1e4:.1f}wan")
        print(f"CAP_INVERSION auction_frac={af:.0%} participation_cap={cap:.0%}: " + " ".join(row))
# same inversion directly vs full-day amount (no auction assumption)
for cap in [0.001, 0.0025, 0.005, 0.01, 0.02]:
    row = [f"cover{cover}%={cap*np.percentile(amt_en, 100-cover)/1e4:.1f}wan" for cover in [50, 80, 90, 95]]
    print(f"CAP_INVERSION_DAYAMT cap={cap:.2%} of entry-day amt: " + " ".join(row))
# exit-side participation context
for ow in [10, 100, 1000]:
    part = ow*1e4/amt_ex[np.isfinite(amt_ex)]
    print(f"PART_EXIT order={ow}wan vs exit-day amt: median={np.median(part):.4%} p90={np.percentile(part,90):.4%} "
          f"share_gt1pct={float((part>0.01).mean()):.4f} gt5pct={float((part>0.05).mean()):.4f}")

# ---------- partial-fill terminal curves ----------
def run_capacity(start_wan, cap_frac, remainder="cash", costs=(0.0025, 0.005, 0.01)):
    """All-in compounding; open fill capped at cap_frac*entry-day amt (lot-rounded);
    remainder cash or VWAP. Returns median terminal per cost + fill stats at 0.5%."""
    out = {}
    for c in costs:
        terms = []; fill_fracs = []; capped = 0; ntr = 0
        for tr in base_runs:
            eq = start_wan*1e4
            for t in tr:
                cap_amt = cap_frac*t["amt_en"] if np.isfinite(cap_frac) else np.inf
                want = eq
                fill = min(want, cap_amt)
                sh = int(fill//(t["price"]*100))*100
                deployed = sh*t["price"]
                frac = deployed/eq if eq > 0 else 0.0
                gain = frac*(t["r"]-c)
                if remainder == "vwap" and frac < 1 and np.isfinite(t["r_vwap"]):
                    gain += (1-frac)*(t["r_vwap"]-c)
                eq *= (1+gain)
                if c == 0.005:
                    fill_fracs.append(frac); ntr += 1; capped += int(cap_amt < want)
            terms.append(eq/(start_wan*1e4))
        out[f"cost{c}"] = dict(med=round(float(np.median(terms)), 4),
                               p10=round(float(np.percentile(terms, 10)), 4),
                               p90=round(float(np.percentile(terms, 90)), 4))
        if c == 0.005:
            out["fill_frac_median"] = round(float(np.median(fill_fracs)), 4)
            out["fill_frac_p10"] = round(float(np.percentile(fill_fracs, 10)), 4)
            out["capped_trade_share"] = round(capped/max(ntr, 1), 4)
    return out

for remainder in ["cash", "vwap"]:
    for start_wan in [1, 10, 100, 1000]:
        for cap_frac in [np.inf, 0.05, 0.02, 0.01, 0.005, 0.0025, 0.001]:
            r = run_capacity(start_wan, cap_frac, remainder)
            lab = "inf" if not np.isfinite(cap_frac) else f"{cap_frac:.2%}"
            print(f"CAPACITY remainder={remainder} start={start_wan}wan cap_dayamt={lab}: {json.dumps(r)}", flush=True)
# segments under one reference cap (0.5% day amt = 10% of 5% auction), cash remainder
for start_wan in [10, 100, 1000]:
    for lab, ycond in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        terms = []
        for tr in base_runs:
            eq = start_wan*1e4
            for t in tr:
                if not ycond(t["yr"]): continue
                fill = min(eq, 0.005*t["amt_en"])
                sh = int(fill//(t["price"]*100))*100; frac = sh*t["price"]/eq
                eq *= 1+frac*(t["r"]-0.005)
            terms.append(eq/(start_wan*1e4))
        print(f"CAPACITY_SEG start={start_wan}wan cap=0.50% cash seg={lab} cost0.5%: "
              f"med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f}")
# diagnostics: why capped-cash can exceed uncapped (variance drag / low-amt subset), f vs frac
allf = np.array([t["f"] for tr in base_runs for t in tr])
print(f"DIAG baseline lot fraction f (fixed 1wan): median={np.median(allf):.4f} p10={np.percentile(allf,10):.4f} "
      f"mean={allf.mean():.4f} n={len(allf)}")
ev_r = np.array([float(C[exit_day(t, i), i]/O[t, i]-1) for t, i in sig_pairs if exit_day(t, i)])
qs = np.percentile(amt_en, [0, 20, 40, 60, 80, 100])
for k in range(5):
    m = (amt_en >= qs[k]) & (amt_en <= qs[k+1] if k == 4 else amt_en < qs[k+1])
    print(f"DIAG event return by entry-amt quintile Q{k+1}: amt_yi=[{qs[k]/1e8:.4f},{qs[k+1]/1e8:.4f}] "
          f"n={int(m.sum())} mean_r={ev_r[m].mean():.4f} median_r={np.median(ev_r[m]):.4f} win={float((ev_r[m]>0).mean()):.3f}")
print(f"DIAG corr(log entry amt, event r)={float(np.corrcoef(np.log(amt_en), ev_r)[0,1]):.4f} "
      f"event r sd={ev_r.std(ddof=1):.4f}")
# ex-ante sizing proxy: cap order at 0.5% of SIGNAL-day amt (known pre-open) vs realized entry amt
proxy_order = 0.005*amt_sigday
print(f"DIAG proxy cap 0.5% of signal-day amt: order median_wan={np.median(proxy_order)/1e4:.1f} "
      f"realized participation vs entry-day amt median={np.median(proxy_order/amt_en):.4%} "
      f"p90={np.percentile(proxy_order/amt_en,90):.4%} share_exceeding_0.5pct_entry={float((proxy_order/amt_en>0.005).mean()):.4f} "
      f"share_exceeding_1pct_entry={float((proxy_order/amt_en>0.01).mean()):.4f}")
print("TRIALS: order sizes 8 x auction-frac scenarios 4 x participation caps 3 (inversion); "
      "partial-fill grid start 4 x cap 7 x remainder 2 x costs 3, 30 seeds; fixed ex ante, no optimum picked")
print("UNVERIFIED: auction volume share of day amount (no auction field in daily panel); "
      "price impact of own auction order on open price / band exit; queue priority at open price")
print("DONE 277")
