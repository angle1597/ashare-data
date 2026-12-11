#!/usr/bin/env python3
"""HELPER_TODO 47: panic-day refinement.
Signals (T close, buy T+1 open, T+1-executable):
 thr30/50/80/120: main-board near-limit-down count nDN>=thr
 consec2: nDN>=50 on T and T-1 (signal=2nd-or-later consecutive panic day)
 first_yang: per panic episode (nDN>=50, cluster gap>10 first day), first day
   u in (t, t+10] with main-board equal-weight return>0; signal=u close,
   basket formed at u, buy u+1 open. Dedup signal days.
Baskets: A main-board equal weight; B cold pool (62 D: r20pct>0.6, amt20pct<=0.2,
 off60pct<=0.2); C oversold top50 (lowest past-5d return).
Holds 3/5/10 trading days incl entry, sell close, defer sealed limit-down/
 suspended max+10. Entry excludes open>=prevclose*1.095 and non-traded.
nDN: main prefix, traded, point-in-time non-ST, ret<=-9.5%, |ret|<=25%
 (same approx as item 12; sealed-close not retested here).
Universe: main prefixes, incl delisted, real daily isST excluded, price>=3,
 no |ret|>25% prior 60d; A/C listed>=65d in panel, B>=120d. Earnings filter
 NOT applied (same as 62/12, declared). Cost round-trip fixed %.
Terminal: sequential non-overlapping full-capital compounding, skip signals
 whose entry<=current exit, cash otherwise. Inference: independent episodes
 (cluster gap>10, first day) per signal; weekly t vs main eq-weight.
Data: ~/workspace/18w-work v2 panel (local). Paper only, no orders.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01); HOLDS = (3, 5, 10)
KINDS = ["A_all", "B_cold", "C_oversold5_50"]

d = np.load(f"{W}/data/cache_full5_v2.npz")
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz"); ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
r5 = np.full_like(C, np.nan); r5[5:] = Cf[5:]/Cf[:-5]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig65 = main & traded & (nhist >= 65) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r5) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
cold = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
nDN = (main & traded & ~ISST & (R <= -0.095) & ~bad).sum(1)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}")
print(f"EQW terminal window: {float(np.prod(1+mret[s+1:e+1])):.4f}")

def episodes_of(ts):
    eps, last = [], -10**9
    for t in ts:
        if t - last > 10: eps.append(t)
        last = t
    return eps

panic50 = [t for t in range(s, e) if nDN[t] >= 50]
ep50 = episodes_of(panic50)
yang, yang_lag, yang_src = [], [], []
for t in ep50:
    for u in range(t+1, min(t+11, e)):
        if mret[u] > 0:
            yang.append(u); yang_lag.append(u-t); yang_src.append(t); break
yang_dedup = sorted(set(yang))
SIGNALS = {
 "thr30": [t for t in range(s, e) if nDN[t] >= 30],
 "thr50": panic50,
 "thr80": [t for t in range(s, e) if nDN[t] >= 80],
 "thr120": [t for t in range(s, e) if nDN[t] >= 120],
 "consec2": [t for t in range(s, e) if nDN[t] >= 50 and nDN[t-1] >= 50],
 "first_yang": yang_dedup,
}
print("FUNNEL signals:")
for k, ts in SIGNALS.items():
    print(f" {k}: days={len(ts)} episodes={len(episodes_of(ts))} by_year="
          f"{pd.Series([days[t][:4] for t in ts]).value_counts().sort_index().to_dict()}")
print(f" yang: episodes50={len(ep50)} found={len(yang)} dedup={len(yang_dedup)} "
      f"lag_counts={pd.Series(yang_lag).value_counts().sort_index().to_dict()}")
print(f" nDN bins disjoint: 30-49={int(sum(30<=nDN[t]<50 for t in range(s,e)))} "
      f"50-79={int(sum(50<=nDN[t]<80 for t in range(s,e)))} "
      f"80-119={int(sum(80<=nDN[t]<120 for t in range(s,e)))} "
      f"120+={int(sum(nDN[t]>=120 for t in range(s,e)))}")
consec = SIGNALS["consec2"]
print(f" consec2 split: exactly2nd={sum(1 for t in consec if nDN[t-2]<50)} "
      f"3rd+={sum(1 for t in consec if nDN[t-2]>=50)}")

_basket_cache = {}
def basket_idx(t, kind):
    key = (t, kind)
    if key in _basket_cache: return _basket_cache[key]
    if kind == "A_all": idx = np.where(elig65[t])[0]
    elif kind == "B_cold": idx = np.where(cold[t])[0]
    elif kind == "C_oversold5_50":
        idx = np.where(elig65[t] & np.isfinite(r5[t]))[0]
        idx = idx[np.argsort(r5[t, idx])[:50]]
    else: raise ValueError(kind)
    _basket_cache[key] = idx; return idx

_ev_cache = {}
def event_return(t, kind, hold):
    key = (t, kind, hold)
    if key in _ev_cache: return _ev_cache[key]
    idx = basket_idx(t, kind); en = t + 1; res = None
    if en + hold - 1 < T and len(idx):
        keep, rets, exits = [], [], []
        for i in idx:
            if not traded[en, i] or not np.isfinite(O[en, i]): continue
            if O[en, i] >= Cf[en-1, i]*1.095: continue
            ep = O[en, i]
            if ep <= 0: continue
            x = en + hold - 1
            while x < min(en+hold+10, T-1) and (not traded[x, i] or dnS[x, i]): x += 1
            if not np.isfinite(Cf[x, i]): continue
            keep.append(int(i)); rets.append(float(Cf[x, i]/ep - 1)); exits.append(int(x))
        if keep:
            res = dict(n=len(keep), gross=float(np.mean(rets)),
                       median_stock=float(np.median(rets)),
                       entry=days[en], exit=days[int(np.median(exits))],
                       exit_idx=int(np.max(exits)), idx=keep, rets=rets, exits=exits)
    _ev_cache[key] = res; return res

def run_events(sig_name, ts, kinds=KINDS, holds=HOLDS):
    eps = set(episodes_of(ts)); rows = []
    for t in ts:
        for kind in kinds:
            for hold in holds:
                r = event_return(t, kind, hold)
                base = dict(signal_name=sig_name, signal=days[t], t=int(t), kind=kind,
                            hold=hold, nDN=int(nDN[t]), episode=t in eps)
                if r is None: rows.append({**base, "n": 0, "gross": np.nan})
                else: rows.append({**base, "n": r["n"], "gross": r["gross"],
                                   "median_stock": r["median_stock"], "entry": r["entry"],
                                   "exit": r["exit"], "exit_idx": r["exit_idx"]})
    return pd.DataFrame(rows)

ev = pd.concat([run_events(k, v) for k, v in SIGNALS.items()], ignore_index=True)
ev.to_csv(f"{OUT}/events.csv", index=False)

def tstat(x):
    x = np.array([v for v in x if np.isfinite(v)], dtype=float)
    if len(x) < 3: return dict(n=len(x), mean=(round(float(x.mean()),4) if len(x) else None),
                                median=(round(float(np.median(x)),4) if len(x) else None),
                                t=None, p=None)
    tt, pp = stats.ttest_1samp(x, 0)
    return dict(n=len(x), mean=round(float(x.mean()),4), median=round(float(np.median(x)),4),
                p10=round(float(np.percentile(x,10)),4), p90=round(float(np.percentile(x,90)),4),
                win=round(float((x>0).mean()),3), t=round(float(tt),2), p=round(float(pp),4))

def sequential(sub, cost, t_lo=None, t_hi=None):
    sub = sub.dropna(subset=["gross"]).sort_values("t")
    if t_lo is not None: sub = sub[sub.t >= t_lo]
    if t_hi is not None: sub = sub[sub.t <= t_hi]
    cap, free, taken = 1.0, -1, []
    for _, r in sub.iterrows():
        if int(r.t) + 1 <= free: continue
        net = float(r.gross) - cost; cap *= (1+net); free = int(r.exit_idx)
        taken.append((r.signal, r.entry, r.exit, int(r.n), float(r.gross), net, cap, int(r.t)))
    return cap, taken

def daily_mdd(sub, kind, hold, cost=0.005):
    _, taken = sequential(sub, cost)
    if not taken: return dict(mdd_daily=None, longest_underwater_days=None, terminal=None)
    curve = np.ones(e-s+1); spans = []; caps = [1.0]
    for sig, en_s, ex_s, n_, g, net, cap_after, t in taken:
        caps.append(cap_after); r = event_return(t, kind, hold)
        if not r: continue
        en = t+1; idx = np.array(r["idx"]); exits = np.array(r["exits"])
        cap_before = caps[-2]
        for tt in range(en, min(r["exit_idx"], e)+1):
            curve[tt-s] = cap_before * float(np.mean(Cf[np.minimum(tt, exits), idx]/O[en, idx]))
        spans.append((en, r["exit_idx"]))
    inspan = np.zeros(e-s+1, bool)
    for en, ex in spans: inspan[max(en,s)-s:min(ex,e)-s+1] = True
    for i in range(len(curve)):
        if not inspan[i]:
            done = sum(1 for en, ex in spans if ex < s+i); curve[i] = caps[done]
    pk = np.maximum.accumulate(curve); dd = curve/pk-1
    longest = cur = 0
    for u in dd < -1e-12:
        cur = cur+1 if u else 0; longest = max(longest, cur)
    return dict(mdd_daily=round(float(dd.min()),4), longest_underwater_days=int(longest),
                terminal=round(float(caps[-1]),4))

def weekly_t(sub, cost=0.005):
    cap, taken = sequential(sub, cost)
    curve = np.ones(e-s+1); cur = 1.0; jumps = {}
    for sig, en_s, ex_s, n_, g, net, cap_after, t in taken:
        xi = days.index(ex_s); jumps[xi] = jumps.get(xi, 1.0)*(1+net)
    for t in range(s, e+1):
        if t in jumps: cur *= jumps[t]
        curve[t-s] = cur
    lr = np.diff(np.log(np.maximum(curve, 1e-12))); br = mret[s+1:e+1]
    wk = {}
    for i, dd in enumerate(days[s+1:e+1]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),5),
                t=round(float(tt),2), p=round(float(pp),4))

res = {"signals": {k: dict(days=len(v), episodes=len(episodes_of(v)),
                           dates=[days[t] for t in v]) for k, v in SIGNALS.items()},
       "yang_lag_counts": {str(k): int(v) for k, v in pd.Series(yang_lag).value_counts().sort_index().items()},
       "eqw_terminal": round(float(np.prod(1+mret[s+1:e+1])),4), "grid": {}}
n_cfg = 0
for sig in SIGNALS:
    for kind in KINDS:
        for hold in HOLDS:
            sub = ev[(ev.signal_name==sig)&(ev.kind==kind)&(ev.hold==hold)]
            ep = sub[sub.episode]
            entry = dict(basket_n_median=(float(sub.n.median()) if len(sub) else None),
                         empty_events=int((sub.n==0).sum()),
                         episode_gross=tstat(ep.gross), all_gross=tstat(sub.gross), costs={})
            for cost in COSTS:
                n_cfg += 1
                cap, taken = sequential(sub, cost)
                cap1,_ = sequential(sub, cost, t_hi=days.index("2023-12-29"))
                cap2,_ = sequential(sub, cost, t_lo=days.index("2024-01-02"))
                entry["costs"][str(cost)] = dict(terminal_seq=round(float(cap),4), n_seq=len(taken),
                    seg_2021_23=round(float(cap1),4), seg_2024_26=round(float(cap2),4),
                    episode_net=tstat(ep.gross-cost))
            yr = {}
            for y in range(2021, 2027):
                lo = days.index(next(x for x in days if x >= f"{y}-01-01"))
                hi = max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
                cap_y, tk_y = sequential(sub, 0.005, lo, hi)
                yr[str(y)] = dict(n_seq=len(tk_y), terminal_seq=round(float(cap_y),4))
            entry["yearly_05"] = yr
            entry["daily_mtm_05"] = daily_mdd(sub, kind, hold)
            if hold in (5, 10): entry["weekly_t_vs_eqw_05"] = weekly_t(sub)
            bes = None
            for c_ in np.arange(0, 0.0501, 0.0005):
                if sequential(sub, float(c_))[0] <= 1.0: bes = round(float(c_),4); break
            entry["breakeven_episode_mean"] = entry["episode_gross"]["mean"]
            entry["breakeven_seq_scan"] = bes
            _, taken = sequential(sub, 0.005)
            if taken:
                logs = np.array([np.log1p(x[5]) for x in taken]); order = np.argsort(logs)[::-1]
                tot = logs.sum()
                entry["concentration"] = dict(
                    top3_events=[taken[i][0] for i in order[:3]],
                    top3_share_log=(round(float(logs[order[:3]].sum()/tot),4) if tot>0 else None),
                    terminal_drop_top3=round(float(np.exp(tot-logs[order[:3]].sum())),4),
                    worst_event=dict(signal=taken[int(np.argmin(logs))][0],
                                     net=round(float(taken[int(np.argmin(logs))][5]),4)),
                    best_event=dict(signal=taken[int(np.argmax(logs))][0],
                                    net=round(float(taken[int(np.argmax(logs))][5]),4)))
            res["grid"][f"{sig}|{kind}|h{hold}"] = entry
            c05 = entry["costs"]["0.005"]
            print(f"GRID {sig} {kind} h{hold}: basket_med={entry['basket_n_median']} empty={entry['empty_events']} "
                  f"ep_gross={entry['episode_gross']} term025={entry['costs']['0.0025']['terminal_seq']} "
                  f"term05={c05['terminal_seq']} term1={entry['costs']['0.01']['terminal_seq']} n_seq={c05['n_seq']} "
                  f"seg={c05['seg_2021_23']}/{c05['seg_2024_26']} mdd={entry['daily_mtm_05']['mdd_daily']} "
                  f"uw={entry['daily_mtm_05']['longest_underwater_days']} be_ep={entry['breakeven_episode_mean']} be_seq={bes} "
                  f"yr={ {y:v['terminal_seq'] for y,v in yr.items()} }"
                  + (f" wk_t={entry['weekly_t_vs_eqw_05']}" if 'weekly_t_vs_eqw_05' in entry else ""))

# disjoint depth bins (h5, episode=cluster first within bin set), 12 extra configs
res["depth_bins_h5"] = {}
for name, lo, hi in [("30-49",30,50),("50-79",50,80),("80-119",80,120),("120+",120,10**9)]:
    ts = [t for t in range(s, e) if lo <= nDN[t] < hi]
    dfb = run_events(f"bin{name}", ts, holds=[5])
    for kind in KINDS:
        n_cfg += 1
        sub = dfb[dfb.kind==kind]; cap, taken = sequential(sub, 0.005)
        res["depth_bins_h5"][f"{name}|{kind}"] = dict(
            days=len(ts), episodes=len(episodes_of(ts)),
            episode_net05=tstat(sub[sub.episode].gross-0.005),
            terminal_seq05=round(float(cap),4), n_seq=len(taken))
        print(f"BIN {name} {kind} h5: days={len(ts)} ep={len(episodes_of(ts))} "
              f"ep_net05={res['depth_bins_h5'][f'{name}|{kind}']['episode_net05']} term05={round(float(cap),4)} n_seq={len(taken)}")

# control: all non-thr50 days h5 basket returns; random-day draws per signal/basket
nonpanic = [t for t in range(s, e-11) if nDN[t] < 50]
ctrl = run_events("nonpanic", nonpanic, holds=[5])
ctrl.to_csv(f"{OUT}/control_nonpanic_h5.csv", index=False)
rng = np.random.default_rng(0); res["control_h5"] = {}
for kind in KINDS:
    vals = ctrl[ctrl.kind==kind].dropna(subset=["gross"]).gross.values
    for sig in SIGNALS:
        ep = ev[(ev.signal_name==sig)&(ev.kind==kind)&(ev.hold==5)&ev.episode].dropna(subset=["gross"])
        if not len(ep): continue
        draws = np.array([rng.choice(vals, size=len(ep), replace=False).mean() for _ in range(1000)])
        res["control_h5"][f"{sig}|{kind}"] = dict(
            n_nonpanic_days=len(vals), nonpanic_mean_gross=round(float(vals.mean()),4),
            episode_mean_gross=round(float(ep.gross.mean()),4), n_episodes=len(ep),
            frac_random_ge=round(float((draws>=ep.gross.mean()).mean()),4))
        print(f"CONTROL {sig} {kind} h5: {res['control_h5'][f'{sig}|{kind}']}")

# paired basket diffs vs A within signal (episode, h5)
res["paired_vs_A_h5"] = {}
for sig in SIGNALS:
    a = ev[(ev.signal_name==sig)&(ev.kind=="A_all")&(ev.hold==5)&ev.episode].set_index("t").gross
    for kind in KINDS[1:]:
        b = ev[(ev.signal_name==sig)&(ev.kind==kind)&(ev.hold==5)&ev.episode].set_index("t").gross
        j = pd.concat([a,b], axis=1, join="inner").dropna()
        res["paired_vs_A_h5"][f"{sig}|{kind}"] = tstat((j.iloc[:,1]-j.iloc[:,0]).values)
        print(f"PAIRED {sig} {kind}-A h5 ep: {res['paired_vs_A_h5'][f'{sig}|{kind}']}")

# rolling OOS: choose among 54 signal|basket|hold cells by prior-3y episode net mean
res["rolling_oos"] = {}; cum_roll = cum_fix = 1.0
for y in (2024, 2025, 2026):
    lo = days.index(next(x for x in days if x >= f"{y}-01-01"))
    hi = max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    plo = days.index(next(x for x in days if x >= f"{y-3}-01-01"))
    best, bestv = None, -9
    for sig in SIGNALS:
        for kind in KINDS:
            for hold in HOLDS:
                sub = ev[(ev.signal_name==sig)&(ev.kind==kind)&(ev.hold==hold)&ev.episode&
                         (ev.t>=plo)&(ev.t<lo)].dropna(subset=["gross"])
                if len(sub) >= 3 and (sub.gross-0.005).mean() > bestv:
                    bestv = float((sub.gross-0.005).mean()); best = (sig, kind, hold, len(sub))
    cap_roll, tk_roll = sequential(
        ev[(ev.signal_name==best[0])&(ev.kind==best[1])&(ev.hold==best[2])], 0.005, lo, hi)
    cap_fix, tk_fix = sequential(
        ev[(ev.signal_name=="thr50")&(ev.kind=="A_all")&(ev.hold==5)], 0.005, lo, hi)
    cum_roll *= cap_roll; cum_fix *= cap_fix
    res["rolling_oos"][str(y)] = dict(chosen=best, prior_ep_mean_net=round(bestv,4),
        terminal_roll=round(float(cap_roll),4), n_roll=len(tk_roll),
        terminal_fixed_thr50_A_h5=round(float(cap_fix),4), n_fixed=len(tk_fix))
    print(f"OOS {y}: {res['rolling_oos'][str(y)]}")
res["rolling_oos"]["cum_roll"] = round(float(cum_roll),4)
res["rolling_oos"]["cum_fixed"] = round(float(cum_fix),4)
print(f"OOS cum roll={res['rolling_oos']['cum_roll']} fixed={res['rolling_oos']['cum_fixed']}")

# pass-line scan (0.5%): terminal>=2, both segments>1, daily mdd>=-0.25
cands = []
for key, en_ in res["grid"].items():
    c = en_["costs"]["0.005"]
    if c["terminal_seq"] >= 2 and c["seg_2021_23"] > 1 and c["seg_2024_26"] > 1 \
       and (en_["daily_mtm_05"]["mdd_daily"] or -9) >= -0.25:
        cands.append((key, c["terminal_seq"], c["seg_2021_23"], c["seg_2024_26"],
                      en_["daily_mtm_05"]["mdd_daily"]))
res["pass_scan_05"] = cands
print(f"PASS_SCAN term>=2 seg>1 mdd>=-0.25: {cands}")
best_cells = sorted(res["grid"].items(), key=lambda kv: -kv[1]["costs"]["0.005"]["terminal_seq"])[:8]
print("TOP8 cells term05:", [(k, v["costs"]["0.005"]["terminal_seq"],
      v["costs"]["0.005"]["seg_2021_23"], v["costs"]["0.005"]["seg_2024_26"],
      v["daily_mtm_05"]["mdd_daily"], v["episode_gross"]) for k, v in best_cells])

# capacity: entry-day median stock amount per basket (thr50 signals)
res["capacity"] = {}
for kind in KINDS:
    amts = []
    for t in panic50:
        idx = basket_idx(t, kind); v = AMT_BS[t+1, idx]; v = v[np.isfinite(v)]
        if len(v): amts.append(float(np.median(v)))
    res["capacity"][kind] = dict(median_stock_entry_amt_yuan=round(float(np.median(amts)),0) if amts else None)
print("CAPACITY:", res["capacity"])
res["config_count"] = dict(grid=6*3*3*3, depth_bins=12, total_counted=n_cfg,
    note="6 signals x3 baskets x3 holds x3 costs=162 + 4 bins x3 baskets h5 0.5%=12; "
         "1000 random-day draws per signal|basket = control, not selection")
print("CONFIG COUNT:", res["config_count"])
json.dump(res, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json events.csv control_nonpanic_h5.csv")
