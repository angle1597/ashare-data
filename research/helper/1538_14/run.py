#!/usr/bin/env python3
"""HELPER_TODO 1538: ST摘帽/戴帽前后60日事件回测 (event study, descriptive).

Data: local 3y main-board daily panel with point-in-time isST
(~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz;
 isST missing 2026-12-09..11, prices unadjusted).

Event: first date a symbol's known isST differs from its previous known
isST (0->1 戴帽, 1->0 摘帽). Multiple transitions per symbol all counted.
Symbols already ST at panel start = left-censored (counted, not events).

Tradable post-event leg (T+1 executable): buy close on first trading day
after event day with a close and not sealed limit-up (defer until tradable,
days), sell close 60 trading days after entry (defer if sealed
limit-down / missing). Sealed = high==low (one-word) and close/prev_close
beyond limit (ST 5%, non-ST 10%, 0.1pp tolerance). prev_close in file is
prior close (unadjusted), ex-div difference unverified.
Pre leg (descriptive, not tradable): close[t-1]/close[t-61]-1.
Benchmark: main-board equal-weight daily return (symbols with close today
and previous trading day, |ret|<=25% kept), compounded over same window;
excess = (1+stock)/(1+bench)-1.
Controls: (A) same-stock random pseudo-event date (>=60 trading days from
any real transition of that stock), 200 replicates; (B) sequential
single-stock portfolio random-stock same-entry-date, 30 seeds.
Sequential portfolio: chronological events, one position at a time
(skip if entry <= last exit), same-day order shuffled by seed, 30 seeds.
No parameter search; 60d is given by the task.
"""
import sys, math
import numpy as np
import pandas as pd

PATH = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HOLD, DEFER = 60, 100000  # defer until tradable or panel end (task: 顺延, no cap stated)
COSTS = [0.0025, 0.005, 0.01]
rng_global = np.random.default_rng(1538)

df = pd.read_csv(PATH, usecols=["date","symbol","open","high","low","close","prev_close","isST"])
df["date"] = pd.to_datetime(df["date"])
dates = np.sort(df["date"].unique())
didx = {d: i for i, d in enumerate(dates)}
symbols = np.sort(df["symbol"].unique())
sidx = {s: i for i, s in enumerate(symbols)}
T, N = len(dates), len(symbols)
close = np.full((T, N), np.nan); high = np.full((T, N), np.nan)
low = np.full((T, N), np.nan); prevc = np.full((T, N), np.nan)
ist = np.full((T, N), np.nan)
ti = df["date"].map(didx).to_numpy(); si = df["symbol"].map(sidx).to_numpy()
close[ti, si] = df["close"]; high[ti, si] = df["high"]; low[ti, si] = df["low"]
prevc[ti, si] = df["prev_close"]; ist[ti, si] = df["isST"]
print(f"panel rows={len(df)} trading_days={T} {str(dates[0])[:10]}..{str(dates[-1])[:10]} symbols_with_rows={N}")
print(f"isST missing rows={int(np.isnan(ist[ti,si]).sum())} (2026-12-09..11 Sina segment)")

# benchmark EW daily return
with np.errstate(invalid="ignore", divide="ignore"):
    ret = close[1:] / close[:-1] - 1
ret[np.abs(ret) > 0.25] = np.nan
ew = np.nanmean(ret, axis=1)                     # ew[i] = return on day i+1
ew_full = np.concatenate([[0.0], ew])
bench_cum = np.cumprod(1 + ew_full)              # bench_cum[i]/bench_cum[j]-1 = j->i
print(f"benchmark EW: days={T} total={bench_cum[-1]:.4f}x mean_daily={np.nanmean(ew):.5f} "
      f"avg_names_per_day={np.mean(np.sum(~np.isnan(ret),axis=1)):.0f}")

def sealed(t, s, up=True):
    if np.isnan(close[t, s]) or np.isnan(high[t, s]) or np.isnan(prevc[t, s]) or prevc[t, s] <= 0:
        return False
    if abs(high[t, s] - low[t, s]) > 1e-9:
        return False
    lim = 0.05 if (not np.isnan(ist[t, s]) and ist[t, s] == 1) else 0.10
    r = close[t, s] / prevc[t, s] - 1
    return r >= lim - 0.001 if up else r <= -lim + 0.001

# ---- events ----
events = []          # dict: s, t, kind ('on'=戴帽 0->1, 'off'=摘帽 1->0), gap
left_censored = 0; first_st = 0; trans_per_stock = {}
for s in range(N):
    known = np.where(~np.isnan(ist[:, s]))[0]
    if len(known) == 0:
        continue
    if ist[known[0], s] == 1:
        left_censored += 1
    prev_t, prev_v = known[0], ist[known[0], s]
    cnt = 0
    for t in known[1:]:
        v = ist[t, s]
        if v != prev_v:
            events.append(dict(s=s, t=int(t), kind="on" if v == 1 else "off",
                               gap=int(t - prev_t)))
            cnt += 1
        prev_t, prev_v = t, v
    if cnt:
        trans_per_stock[symbols[s]] = cnt
from collections import Counter
print(f"\nleft_censored_ST_at_panel_start={left_censored} symbols")
print(f"transitions total={len(events)} on(戴帽)={sum(e['kind']=='on' for e in events)} "
      f"off(摘帽)={sum(e['kind']=='off' for e in events)} "
      f"stocks_with_transition={len(trans_per_stock)} "
      f"trans_per_stock_dist={dict(sorted(Counter(trans_per_stock.values()).items()))}")
print(f"events where prev known isST row not prior trading day (gap>1): "
      f"{sum(e['gap']>1 for e in events)} (max gap {max((e['gap'] for e in events), default=0)} trading days)")
for kind in ["on", "off"]:
    yrs = Counter(str(dates[e['t']])[:4] for e in events if e['kind'] == kind)
    print(f"  {kind} by event year: {dict(sorted(yrs.items()))}")

def tradable_leg(s, t_event):
    """Return (entry_t, exit_t, raw_ret, bench_ret, defer_in, defer_out, reason)."""
    entry = None
    for t in range(t_event + 1, min(t_event + 1 + DEFER + 1, T)):
        if not np.isnan(close[t, s]) and close[t, s] > 0 and not sealed(t, s, up=True):
            entry = t; break
    if entry is None:
        return None, None, None, None, None, None, "no_entry_ever_to_panel_end"
    target = entry + HOLD
    if target >= T:
        return entry, None, None, None, entry - t_event - 1, None, "exit_beyond_panel_end_censored"
    exit_t = None
    for t in range(target, min(target + DEFER + 1, T)):
        if not np.isnan(close[t, s]) and close[t, s] > 0 and not sealed(t, s, up=False):
            exit_t = t; break
    if exit_t is None:
        return entry, None, None, None, entry - t_event - 1, None, "no_exit_ever_to_panel_end"
    raw = close[exit_t, s] / close[entry, s] - 1
    bench = bench_cum[exit_t] / bench_cum[entry] - 1
    return entry, exit_t, raw, bench, entry - t_event - 1, exit_t - target, "ok"

for e in events:
    s, t = e["s"], e["t"]
    e["sym"] = symbols[s]; e["date"] = str(dates[t])[:10]; e["year"] = int(str(dates[t])[:4])
    # pre leg: symbol's own trading rows, last row before event vs 60 own-rows earlier
    own = np.where(~np.isnan(close[:, s]))[0]
    pos = np.searchsorted(own, t)  # own[pos] >= t; event row itself usually present
    pre_pos = pos - 1 if pos < len(own) and own[pos] == t else pos - 1
    if pre_pos >= 60:
        t1, t0 = own[pre_pos], own[pre_pos - 60]
        e["pre_raw"] = close[t1, s] / close[t0, s] - 1
        e["pre_bench"] = bench_cum[t1] / bench_cum[t0] - 1
        e["pre_excess"] = (1 + e["pre_raw"]) / (1 + e["pre_bench"]) - 1
        e["pre_anchor_gap"] = int(t - t1)
    else:
        e["pre_raw"] = e["pre_excess"] = np.nan; e["pre_anchor_gap"] = None
    # event return vs last prior close (includes suspension gap jump if any)
    if pre_pos >= 0 and not np.isnan(close[t, s]):
        e["event_day_ret"] = close[t, s] / close[own[pre_pos], s] - 1
    else:
        e["event_day_ret"] = np.nan
    e["event_close"] = close[t, s]
    en, ex, raw, bench, din, dout, reason = tradable_leg(s, t)
    e.update(entry=en, exit=ex, raw=raw, bench=bench, defer_in=din, defer_out=dout, reason=reason)
    e["excess"] = (1 + raw) / (1 + bench) - 1 if raw is not None else np.nan

ok = [e for e in events if e["reason"] == "ok"]
print("\nfunnel:")
for kind in ["on", "off", "all"]:
    ev = events if kind == "all" else [e for e in events if e["kind"] == kind]
    reasons = Counter(e["reason"] for e in ev)
    print(f"  {kind}: events={len(ev)} tradable_ok={reasons.get('ok',0)} "
          f"excluded={ {k:v for k,v in reasons.items() if k!='ok'} } "
          f"pre_window_ok={sum(not np.isnan(e['pre_excess']) for e in ev)}")
print(f"defer_in>0: {sum((e['defer_in'] or 0)>0 for e in ok)}  defer_out>0: {sum((e['defer_out'] or 0)>0 for e in ok)}"
      f"  max_defer_in={max((e['defer_in'] or 0) for e in ok)} max_defer_out={max((e['defer_out'] or 0) for e in ok)}")
for kind in ["off", "on"]:
    ev = [e for e in events if e["kind"] == kind]
    gaps = np.array([e["gap"] for e in ev])
    px = np.array([e["event_close"] for e in ev], dtype=float)
    print(f"gap_diag {kind}: gap==1:{np.sum(gaps==1)} gap2-5:{np.sum((gaps>=2)&(gaps<=5))} "
          f"gap6-20:{np.sum((gaps>=6)&(gaps<=20))} gap>20:{np.sum(gaps>20)} "
          f"event_close<1:{np.nanmean(px<1):.3f} <3:{np.nanmean(px<3):.3f} median_px={np.nanmedian(px):.2f}")
    for lo, hi, lab in [(1, 1, "gap=1"), (2, 5, "gap2-5"), (6, 10**9, "gap>5")]:
        sub = [e for e in ok if e["kind"] == kind and lo <= e["gap"] <= hi]
        sub_all = [e for e in ev if lo <= e["gap"] <= hi]
        if sub_all:
            print(f"  {kind} {lab}: events={len(sub_all)} ok={len(sub)} "
                  f"post_excess_mean={np.mean([e['excess'] for e in sub]) if sub else float('nan'):+.4f} "
                  f"median={np.median([e['excess'] for e in sub]) if sub else float('nan'):+.4f} "
                  f"event_ret_mean={np.nanmean([e['event_day_ret'] for e in sub_all]):+.4f} "
                  f"pre_excess_mean={np.nanmean([e['pre_excess'] for e in sub_all]):+.4f}")
# sensitivity: no-exit-ever events exited at last available close (delist/suspend tail)
sens = []
for e in events:
    if e["reason"] == "no_exit_ever_to_panel_end" and e["entry"] is not None:
        own = np.where(~np.isnan(close[:, e["s"]]))[0]
        last = own[own >= e["entry"]]
        if len(last):
            lt = int(last[-1])
            sens.append((e["kind"], e["sym"], e["date"], str(dates[lt])[:10],
                         close[lt, e["s"]] / close[e["entry"], e["s"]] - 1))
print(f"no_exit_ever sensitivity (exit at last close, n={len(sens)}): "
      + "; ".join(f"{k} {sym} {d}->{ld} raw={r:+.3f}" for k, sym, d, ld, r in sens))

def stats(vals):
    v = np.array([x for x in vals if x is not None and not np.isnan(x)], dtype=float)
    if len(v) == 0:
        return "n=0"
    return (f"n={len(v)} mean={v.mean():+.4f} median={np.median(v):+.4f} "
            f"p10={np.percentile(v,10):+.4f} p90={np.percentile(v,90):+.4f} win={np.mean(v>0):.3f}")

def cluster_t(ev, key="excess"):
    """t clustered by event ISO week: mean of weekly means / SE."""
    wk = {}
    for e in ev:
        if e[key] is None or np.isnan(e[key]):
            continue
        d = pd.Timestamp(dates[e["t"]]); k = (d.isocalendar()[0], d.isocalendar()[1])
        wk.setdefault(k, []).append(e[key])
    m = np.array([np.mean(v) for v in wk.values()])
    if len(m) < 3 or m.std(ddof=1) == 0:
        return len(m), np.nan
    return len(m), m.mean() / (m.std(ddof=1) / math.sqrt(len(m)))

print("excluded events: " + "; ".join(
    f"{e['kind']} {e['sym']} {e['date']} gap={e['gap']} {e['reason']}"
    for e in events if e["reason"] != "ok"))
for kind in ["off", "on"]:
    ev = [e for e in ok if e["kind"] == kind]
    px = np.array([close[e["entry"], e["s"]] for e in ev])
    print(f"entry_px {kind}: <1:{np.mean(px<1):.3f} <3:{np.mean(px<3):.3f} median={np.median(px):.2f}")

print("\nevent-level (overlapping allowed, descriptive):")
for kind, label in [("off", "摘帽 1->0"), ("on", "戴帽 0->1"), ("all", "all")]:
    ev = ok if kind == "all" else [e for e in ok if e["kind"] == kind]
    ev_all = events if kind == "all" else [e for e in events if e["kind"] == kind]
    nw, tcl = cluster_t(ev)
    print(f"[{label}] pre60_excess {stats([e['pre_excess'] for e in ev_all])}")
    print(f"[{label}] event_day_ret {stats([e['event_day_ret'] for e in ev_all])}")
    print(f"[{label}] post60_raw {stats([e['raw'] for e in ev])}")
    print(f"[{label}] post60_bench {stats([e['bench'] for e in ev])}")
    print(f"[{label}] post60_excess {stats([e['excess'] for e in ev])} week_cluster_t={tcl:.2f} (weeks={nw})")
    for c in COSTS:
        net = [(1 + e["raw"]) * (1 - c) - 1 for e in ev]
        netx = [(1 + e["raw"]) * (1 - c) / (1 + e["bench"]) - 1 for e in ev]
        print(f"[{label}] cost={c:.4f} net_raw mean={np.mean(net):+.4f} median={np.median(net):+.4f} "
              f"net_excess mean={np.mean(netx):+.4f} median={np.median(netx):+.4f}")

print("\nyearly event-level post60 (by event year):")
for kind, label in [("off", "摘帽"), ("on", "戴帽")]:
    for y in sorted(set(e["year"] for e in events)):
        ev = [e for e in ok if e["kind"] == kind and e["year"] == y]
        ev_all = [e for e in events if e["kind"] == kind and e["year"] == y]
        if ev_all:
            print(f"  {label} {y}: events={len(ev_all)} ok={len(ev)} raw_mean={np.mean([e['raw'] for e in ev]) if ev else float('nan'):+.4f} "
                  f"excess_mean={np.mean([e['excess'] for e in ev]) if ev else float('nan'):+.4f} "
                  f"excess_median={np.median([e['excess'] for e in ev]) if ev else float('nan'):+.4f} "
                  f"pre_excess_mean={np.nanmean([e['pre_excess'] for e in ev_all]):+.4f}")

# ---- control A: same-stock random pseudo-event date ----
real_t = {}
for e in events:
    real_t.setdefault(e["s"], []).append(e["t"])
def random_leg(s, rng):
    for _ in range(50):
        t = int(rng.integers(61, T - HOLD - 25))
        if any(abs(t - rt) <= 60 for rt in real_t.get(s, [])):
            continue
        en, ex, raw, bench, *_ , reason = tradable_leg(s, t)
        if reason == "ok":
            return (1 + raw) / (1 + bench) - 1
    return np.nan
print("\ncontrol A same-stock random date (200 replicates, mean post60 excess per replicate):")
for kind, label in [("off", "摘帽"), ("on", "戴帽")]:
    ev = [e for e in ok if e["kind"] == kind]
    if not ev:
        continue
    reps = []
    for r in range(200):
        rng = np.random.default_rng(10000 + r)
        vals = [random_leg(e["s"], rng) for e in ev]
        reps.append(np.nanmean(vals))
    reps = np.array(reps); obs = np.mean([e["excess"] for e in ev])
    print(f"  {label}: observed_mean_excess={obs:+.4f} random_mean={reps.mean():+.4f} "
          f"random_p5={np.percentile(reps,5):+.4f} p95={np.percentile(reps,95):+.4f} "
          f"frac_random>=obs={np.mean(reps>=obs):.3f}")

# ---- sequential single-stock portfolio ----
def sequential(ev_list, cost, seed, random_stock=False):
    rng = np.random.default_rng(seed)
    ev = sorted(ev_list, key=lambda e: (e["entry"], rng.random()))
    # stable: group same entry day shuffled
    trades, last_exit = [], -1
    i = 0
    ev_sorted = sorted(ev_list, key=lambda e: e["entry"])
    while i < len(ev_sorted):
        j = i
        while j < len(ev_sorted) and ev_sorted[j]["entry"] == ev_sorted[i]["entry"]:
            j += 1
        group = ev_sorted[i:j][:]
        rng.shuffle(group)
        for e in group:
            if e["entry"] > last_exit:
                if random_stock:
                    raw = None
                    for _ in range(50):
                        s2 = int(rng.integers(0, N))
                        en, ex, raw2, bench2, *_, reason = tradable_leg(s2, e["t"])
                        if reason == "ok":
                            raw, ex_used = raw2, ex; break
                    if raw is None:
                        continue
                    trades.append((e["entry"], ex_used, raw, e))
                    last_exit = ex_used
                else:
                    trades.append((e["entry"], e["exit"], e["raw"], e))
                    last_exit = e["exit"]
                break
        i = j
    term = float(np.prod([(1 + r) * (1 - cost) for _, _, r, _ in trades])) if trades else 1.0
    return term, trades

def seg_term(trades, cost, lo, hi):
    sel = [r for en, _, r, _ in trades if lo <= en <= hi]
    return float(np.prod([(1 + r) * (1 - cost) for r in sel])) if sel else 1.0, len(sel)

split_t = didx[dates[dates <= np.datetime64("2025-06-30")][-1]]
print(f"\nsequential single-stock (30 seeds; segments entry<={str(dates[split_t])[:10]} vs after):")
results = {}
for kind, label in [("off", "摘帽"), ("on", "戴帽"), ("all", "all")]:
    ev = ok if kind == "all" else [e for e in ok if e["kind"] == kind]
    for cost in COSTS:
        terms, seg1, seg2, ntr = [], [], [], []
        for seed in range(30):
            term, trades = sequential(ev, cost, seed)
            terms.append(term); ntr.append(len(trades))
            seg1.append(seg_term(trades, cost, 0, split_t)[0])
            seg2.append(seg_term(trades, cost, split_t + 1, T)[0])
        terms = np.array(terms)
        print(f"  {label} cost={cost:.4f}: terminal median={np.median(terms):.4f}x p10={np.percentile(terms,10):.4f} "
              f"p90={np.percentile(terms,90):.4f} trades_median={np.median(ntr):.0f} "
              f"seg1_median={np.median(seg1):.4f} seg2_median={np.median(seg2):.4f}")
        if cost == 0.005:
            results[kind] = (terms, seg1, seg2)
    # yearly (0.5%, median over seeds of within-year-entry compounding)
    for y in [2024, 2025, 2026]:
        lo = didx[dates[dates >= np.datetime64(f"{y}-01-01")][0]]
        hi = didx[dates[dates <= np.datetime64(f"{y}-12-31")][-1]]
        vals, ns = [], []
        for seed in range(30):
            _, trades = sequential(ev, 0.005, seed)
            v, n = seg_term(trades, 0.005, lo, hi); vals.append(v); ns.append(n)
        print(f"  {label} yearly entry {y} cost=0.005: median={np.median(vals):.4f}x trades_median={np.median(ns):.0f}")
    # random-stock control terminal
    rterms = [sequential(ev, 0.005, 500 + seed, random_stock=True)[0] for seed in range(30)]
    print(f"  {label} control B random-stock same timing cost=0.005: terminal median={np.median(rterms):.4f}x "
          f"p10={np.percentile(rterms,10):.4f} p90={np.percentile(rterms,90):.4f}")

# median-seed MTM equity: max DD + weekly t vs benchmark (0.5%)
print("\nmedian-seed daily MTM (cost 0.5% deducted at exit), weekly log excess t vs EW bench:")
for kind, label in [("off", "摘帽"), ("on", "戴帽"), ("all", "all")]:
    ev = ok if kind == "all" else [e for e in ok if e["kind"] == kind]
    terms = [sequential(ev, 0.005, seed)[0] for seed in range(30)]
    med_seed = int(np.argsort(terms)[15])
    _, trades = sequential(ev, 0.005, med_seed)
    equity = np.ones(T); cash, cur = 1.0, None
    trade_by_entry = {en: (ex, r, e) for en, ex, r, e in trades}
    shares = 0.0; held_s = None; held_exit = None; last_px = np.nan
    for t in range(T):
        if held_s is not None and t == held_exit:
            cash = shares * close[t, held_s] * (1 - 0.005); shares = 0.0; held_s = None
        if t in trade_by_entry and held_s is None:
            ex, r, e = trade_by_entry[t]
            shares = cash / close[t, e["s"]]; held_s = e["s"]; held_exit = ex; cash = 0.0
        if held_s is not None:
            px = close[t, held_s]
            if not np.isnan(px):
                last_px = px
            equity[t] = shares * last_px
        else:
            equity[t] = cash
    peak = np.maximum.accumulate(equity)
    mdd = np.min(equity / peak - 1)
    # weekly: last trading day of each ISO week
    wk_last = {}
    for t in range(T):
        d = pd.Timestamp(dates[t]); wk_last[(d.isocalendar()[0], d.isocalendar()[1])] = t
    wts = sorted(wk_last.values())
    diffs = []
    for a, b in zip(wts[:-1], wts[1:]):
        if equity[a] > 0 and equity[b] > 0:
            diffs.append(math.log(equity[b] / equity[a]) - math.log(bench_cum[b] / bench_cum[a]))
    diffs = np.array(diffs)
    tw = diffs.mean() / (diffs.std(ddof=1) / math.sqrt(len(diffs))) if len(diffs) > 2 else np.nan
    print(f"  {label}: median_seed={med_seed} terminal={terms[med_seed]:.4f}x trades={len(trades)} "
          f"maxDD={mdd:.4f} weekly_excess_log_mean={diffs.mean():+.5f} weekly_t={tw:.2f} weeks={len(diffs)}")
    print(f"    trades: " + "; ".join(
        f"{e['sym']} {e['kind']} event={e['date']} entry={str(dates[en])[:10]} exit={str(dates[ex])[:10]} raw={r:+.3f}"
        for en, ex, r, e in trades))

print("\ngate check (candidate iff terminal median>=2 at 0.5% AND both segments>1 AND weekly t>2):")
for kind, label in [("off", "摘帽"), ("on", "戴帽"), ("all", "all")]:
    terms, seg1, seg2 = results[kind]
    print(f"  {label}: median={np.median(terms):.4f} seg1_med={np.median(seg1):.4f} seg2_med={np.median(seg2):.4f} "
          f"-> see weekly t above; verdict in report")
print("\nnotes: unadjusted prices; ex-div/prev_close difference unverified; ST names not in cold universe;")
print("event description only unless gate passes. isST missing 2026-12-09..11: no events detected there.")
