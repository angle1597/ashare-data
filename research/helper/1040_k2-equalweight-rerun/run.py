#!/usr/bin/env python3
"""1040 K2 rerun: main-board equal-weight terminal 1.41-1.44 (2021-01..2026-11,
incl delisted claimed) multi-convention comparison. Descriptive only, paper, no orders.
Engine/panel imported from helper981 (Panel, mret convention), panel helper942 ext npz.
mret (981 verbatim): daily mean of Rc over main & traded & ~bad(|R|>0.25 zeroed in Rc
and excluded); Cf forward-filled close; R=Cf/Cf_prev-1. Gross, no cost deducted.
Variants (predeclared by task, no search):
 (a) base mret 2021-01-04..2026-12-11 and truncated 2026-11-30 (returns dated >start);
 (b) incl vs excl disappeared stocks: disappeared = main stock with NO traded day in
     final 60 trading days of panel (last traded < b-59); excl = remove its whole
     history (survivorship/lookahead, labelled). Sensitivity final-20/120d no-trade.
     Delisted final-crash completeness UNVERIFIED (panel may miss post-last-trade
     delisting-board crash; long suspensions may be misclassified as disappeared).
 (c) incl vs excl ST point-in-time: excl drops stock on return day t if ISST[t]
     (2026-12-09..11 ISST placeholder False, unverified, 942).
 (d) daily-rebalanced EW (a-c) vs buy-and-hold EW: equal weight at 2021-01-04 close
     among main traded that day, value=mean(Cf[t]/Cf[a]), Cf frozen in suspension/
     after disappearance, post-start IPOs never enter; BH sub-variants excl ST-at-start
     and/or excl disappeared (lookahead labelled).
Offline, local npz only. trials=1 descriptive rerun; 8 convention combos x 2 endpoints
+ 3 identification thresholds, 0 parameters searched."""
import os, hashlib, importlib.util, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
ext = os.path.expanduser('~/workspace/helper942')
p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; b30 = p.di["2026-11-30"]
print(f"WINDOW start={p.days[a]} end={p.days[b]} trunc={p.days[b30]} ndays={b-a+1} nret={b-a} nret_trunc={b30-a} panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print("CONV1040 mret=981 verbatim daily mean Rc over main&traded&~bad, gross no cost; returns dated (start,end]; disappeared=no trade in final 60 trading days, excl=whole-history removal (lookahead); ST excl=PIT ISST[t] on return day; BH=equal at start close among main traded at start, mean Cf ratio, frozen Cf, no later IPOs; Dec09-11 ISST placeholder False unverified")
# last traded / first traded
last = np.full(p.N, -1); first = np.full(p.N, -1)
for i in range(p.N):
    idx = np.where(p.traded[:, i])[0]
    if len(idx): first[i], last[i] = idx[0], idx[-1]
def disappeared(k):  # no trade in final k trading days
    return p.main & (last >= 0) & (last < b - k + 1)
dis60 = disappeared(60)
print(f"DIS1040 final60_notrade_n={int(dis60.sum())} final20_n={int(disappeared(20).sum())} final120_n={int(disappeared(120).sum())} never_traded_main={int((p.main&(last<0)).sum())} last_before_end_n={int((p.main&(last>=0)&(last<b)).sum())}")
from collections import Counter
print("DISYEAR1040 " + " ".join(f"{y}={n}" for y, n in sorted(Counter(p.days[last[i]][:4] for i in np.where(dis60)[0]).items())))
sel = np.where(dis60 & (last > a))[0]
pre20 = np.array([p.Cf[last[i], i]/p.Cf[last[i]-20, i]-1 for i in sel if last[i] >= 20 and np.isfinite(p.Cf[last[i]-20, i])])
print(f"DISPRE1040 disappeared_in_window={len(sel)} pre20d_ret_med={np.median(pre20):.4f} pre20d_ret_mean={np.mean(pre20):.4f} pre20d_n={len(pre20)} last_close_med={np.median(p.Cf[last[sel], sel]):.4f} note=final-crash-completeness-unverified")
print(f"ENTRANT1040 traded_at_start_main={int((p.main&p.traded[a]).sum())} st_at_start={int((p.main&p.traded[a]&p.ISST[a]).sum())} first_trade_after_start_main={int((p.main&(first>a)).sum())} daily_n_start_ret={int((p.main&p.traded[a+1]&~p.bad[a+1]).sum())} daily_n_end={int((p.main&p.traded[b]&~p.bad[b]).sum())}")
def daily_rets(extra_mask):
    mm = p.main & p.traded & ~p.bad & extra_mask
    mm[:a+1] = False
    r = np.zeros(p.T); n = mm.sum(1)
    for t in range(a+1, p.T):
        if n[t]: r[t] = p.Rc[t, mm[t]].mean()
    return r, n
def bh_curve(sel_mask):
    idx = np.where(sel_mask)[0]
    vals = np.nanmean(p.Cf[:, idx]/p.Cf[a, idx], axis=1)
    return vals, len(idx)
def curve_stats(name, eq, dates):
    # eq indexed a..b (eq[0]=1 at start close); returns dated dates[1:]
    rets = eq[1:]/eq[:-1]-1; yrs = np.array([int(x[:4]) for x in dates[1:]])
    seg1 = float(np.prod(1+rets[yrs <= 2023])); seg2 = float(np.prod(1+rets[yrs >= 2024]))
    yr = {y: float(np.prod(1+rets[yrs == y])) for y in range(2021, 2027)}
    wl = h.weekly_log(eq, dates)
    t = float(wl.values.mean()/(wl.values.std(ddof=1)/np.sqrt(len(wl))))
    roll = {f"{y}-{y+1}": float(np.prod(1+rets[(yrs >= y) & (yrs <= y+1)])) for y in range(2021, 2025)}
    print(f"CURVE1040 {name} term={eq[-1]:.4f} mdd={h.mdd(eq):.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} "
          + " ".join(f"yr{y}={yr[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t={t:.2f} nweeks={len(wl)} " + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return wl
dates = p.days[a:b+1]; dates30 = p.days[a:b30+1]
ones = np.ones_like(p.ISST)
daily_defs = [("daily_base_inclDel_inclST", ones),
              ("daily_exDel_inclST", np.broadcast_to(~dis60, p.ISST.shape).copy()),
              ("daily_inclDel_exST", ~p.ISST),
              ("daily_exDel_exST", (~p.ISST) & np.broadcast_to(~dis60, p.ISST.shape))]
curves = {}
for name, mask in daily_defs:
    r, n = daily_rets(mask)
    eq = np.concatenate([[1.0], np.cumprod(1+r[a+1:b+1])])
    eq30 = np.concatenate([[1.0], np.cumprod(1+r[a+1:b30+1])])
    curves[name] = eq
    print(f"TERM1040 {name} to2026-12-11={eq[-1]:.4f} to2026-11-30={eq30[-1]:.4f} dec2026_factor={eq[-1]/eq30[-1]:.4f} daily_n_mean={n[a+1:b+1].mean():.1f} daily_n_min={n[a+1:b+1].min()} daily_n_max={n[a+1:b+1].max()}")
    curve_stats(name, eq, dates)
# assert base == 981 mret
base_chk = float(np.prod(1+p.mret[a+1:b+1])); base30_chk = float(np.prod(1+p.mret[a+1:b30+1]))
assert abs(curves["daily_base_inclDel_inclST"][-1]-base_chk) < 1e-12
print(f"ASSERT1040 base_vs981mret term={base_chk:.4f} expected~1.3572 trunc={base30_chk:.4f} match=1")
for k in (20, 60, 120):
    r, _ = daily_rets(np.broadcast_to(~disappeared(k), p.ISST.shape).copy())
    print(f"SENS1040 exDel_final{k}d_notrade n={int(disappeared(k).sum())} to2026-12-11={np.prod(1+r[a+1:b+1]):.4f} to2026-11-30={np.prod(1+r[a+1:b30+1]):.4f}")
bh_defs = [("bh_all", p.main & p.traded[a]),
           ("bh_exSTatStart", p.main & p.traded[a] & ~p.ISST[a]),
           ("bh_exDel_lookahead", p.main & p.traded[a] & ~dis60),
           ("bh_exDel_exSTatStart", p.main & p.traded[a] & ~dis60 & ~p.ISST[a])]
for name, selm in bh_defs:
    vals, nn = bh_curve(selm)
    eq = vals[a:b+1]/vals[a]; curves[name] = eq
    print(f"TERM1040 {name} n_start={nn} to2026-12-11={eq[-1]:.4f} to2026-11-30={vals[b30]/vals[a]:.4f} dec2026_factor={eq[-1]/(vals[b30]/vals[a]):.4f}")
    curve_stats(name, eq, dates)
# weekly diff t vs base
bw = h.weekly_log(curves["daily_base_inclDel_inclST"], dates)
for name, eq in curves.items():
    if name == "daily_base_inclDel_inclST": continue
    wl = h.weekly_log(eq, dates)
    df = pd.concat([wl, bw], axis=1, join='inner').dropna(); d = (df.iloc[:, 0]-df.iloc[:, 1]).values
    print(f"DIFFT1040 {name}_vs_base weekly_diff_t={d.mean()/(d.std(ddof=1)/np.sqrt(len(d))):.2f} nweeks={len(d)}")
# gap decomposition in log points, trunc endpoint (K2 window 2021-01..2026-11)
def term30(name):
    eq = curves[name]; return float(eq[b30-a])
base30 = term30("daily_base_inclDel_inclST")
print(f"GAP1040 endpoint=2026-11-30 base={base30:.4f} K2_claim=1.41-1.44 log_gap_to_1.41={np.log(1.41/base30):.4f} log_gap_to_1.44={np.log(1.44/base30):.4f} "
      f"exDel_effect_log={np.log(term30('daily_exDel_inclST')/base30):.4f} exDel_term={term30('daily_exDel_inclST'):.4f} "
      f"exST_effect_log={np.log(term30('daily_inclDel_exST')/base30):.4f} exST_term={term30('daily_inclDel_exST'):.4f} "
      f"exBoth_effect_log={np.log(term30('daily_exDel_exST')/base30):.4f} exBoth_term={term30('daily_exDel_exST'):.4f} "
      f"bh_effect_log={np.log(term30('bh_all')/base30):.4f} bh_term={term30('bh_all'):.4f} "
      f"interval_dec_effect_log={np.log(curves['daily_base_inclDel_inclST'][-1]/base30):.4f}")
# start-date sensitivity: include 2021-01-04 return (base=2020-12-31 close)
print(f"START1040 base_incl_2021-01-04_return to2026-11-30={np.prod(1+p.mret[a:b30+1]):.4f} to2026-12-11={np.prod(1+p.mret[a:b+1]):.4f} ret_2021-01-04={p.mret[a]:.4f}")
print("TRIALS1040 trials=1 descriptive rerun; 8 predeclared convention combos (4 daily + 4 BH) x 2 endpoints + 3 disappeared-identification thresholds (20/60/120d) + 1 start-date check, 0 parameters searched, no selection; historical ~15000 param sets elsewhere not erased")
print("NOTE1040 gross benchmark no cost/turnover deducted (daily rebalance cost unverified/not in K2 claim); Cf dividend adjustment unverified; IPO first-day return=0 in mret (Cf prev NaN) dilutes daily mean, BH excludes post-start IPOs; disappeared identification is panel-based proxy not official delisting list (unverified), long suspension misclassification possible, delisting-board final crash after last panel trade unverified; exDel/BH_exDel use future information (survivorship) not tradable; Dec09-11 ISST placeholder False unverified affects exST Dec only. Paper only, no orders.")
print("DONE1040")
