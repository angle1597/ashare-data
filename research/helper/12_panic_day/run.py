#!/usr/bin/env python3
"""HELPER_TODO item 12: panic-day (main-board limit-down >=50) next-day buying.
Baskets bought T+1 open, held 3/5/10 trading days (incl. entry day, sell close):
 A all eligible main-board equal weight
 B cold pool (62 D definition, no market gate): r20 pct>0.6, amt20 pct<=0.2, off60 pct<=0.2
 C oversold top50: lowest past-5d return among eligible
 D LHB institution net-buy on T (机构专用 seats, exact-duplicate rows removed, sum NET>0)
Panic count: main-board, traded, point-in-time non-ST, daily return <=-9.5%, |R|<=25%
 (same approx. as prior panic work; sealed-close variant in variants).
Eligible: main prefix, traded T, non-ST T, price>=3, listed>=120d in panel,
 no |R|>25% in prior 60d. Earnings filter NOT applied (same as 62; noted).
Entry excludes open >= prev close*1.095 (sealed/near limit-up, unbuyable) and
 non-traded. Exit defers past sealed limit-down / non-traded days (max +10).
Cost: round-trip fixed % deducted from basket return.
Portfolio terminal: sequential non-overlapping events (full capital per event,
 skip panic days whose entry <= current exit). Event stats use ALL panic days;
 inference (t) uses independent episodes = first panic day of each cluster
 separated by >10 trading days. NOT per-stock t.
Data: ~/workspace/18w-work v2 panel + ~/workspace/helper05_work/data lhbseat
 (local mirror of repo research/helper/05_crawlers_backfill). Paper only.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
LHB = os.path.expanduser("~/workspace/helper05_work/data")
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01); HOLDS = (3, 5, 10)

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
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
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
elig65 = main & traded & (nhist >= 65) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r5) & (amt20 > 0)  # A/C/D: no 120d rule (62 cold keeps 120d)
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
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
eqw5 = np.full(T, np.nan); eqw5[5:] = lvl[5:]/lvl[:-5]-1

nDN = (main & traded & ~ISST & (R <= -0.095) & ~bad).sum(1)
nDN_sealed = (main & dnS & ~ISST).sum(1)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}")

# LHB institution net buy by date -> set of sym indices
inst_net = {}
for y in range(2021, 2027):
    df = pd.read_parquet(f"{LHB}/lhbseat_{y}.parquet", engine="fastparquet")
    df = df[df.OPERATEDEPT_NAME == "机构专用"].copy()
    df["d"] = pd.to_datetime(df.TRADE_DATE).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates(subset=["d","SECURITY_CODE","BUY","SELL","NET"])
    g = df.groupby(["d","SECURITY_CODE"]).NET.sum()
    for (dd, code), v in g.items():
        if v > 0: inst_net.setdefault(dd, {})[str(code).zfill(6)] = float(v)
sym_by_code = {s_[2:]: i for i, s_ in enumerate(syms)}
print(f"LHB inst-net-buy dates {len(inst_net)} stock-days {sum(len(v) for v in inst_net.values())}")

def basket_idx(t, kind):
    if kind == "A_all": idx = np.where(elig65[t])[0]
    elif kind == "B_cold": idx = np.where(cold[t])[0]
    elif kind == "B_cold_gate": idx = np.where(cold[t])[0] if above[t+1] else np.array([], dtype=int)
    elif kind == "C_oversold5_50":
        idx = np.where(elig65[t] & np.isfinite(r5[t]))[0]
        idx = idx[np.argsort(r5[t, idx])[:50]]
    elif kind == "C_oversold20_50":
        idx = np.where(elig65[t])[0]; idx = idx[np.argsort(r20[t, idx])[:50]]
    elif kind == "D_lhb_inst":
        codes = inst_net.get(days[t], {})
        idx = np.array([sym_by_code[c] for c in codes if c in sym_by_code], dtype=int)
        idx = np.array([i for i in idx if elig65[t, i]], dtype=int)
    else: raise ValueError(kind)
    return idx

def event_return(t, idx, hold, entry_lag=1, entry_close=False):
    """Equal-weight gross return, buy t+entry_lag open (or close), sell close entry+hold-1 deferred."""
    en = t + entry_lag
    if en + hold - 1 >= T or len(idx) == 0: return None
    keep, rets, exits = [], [], []
    for i in idx:
        if not traded[en, i] or not np.isfinite(O[en, i]): continue
        if not entry_close and O[en, i] >= Cf[en-1, i]*1.095: continue  # sealed limit-up open
        if entry_close and luS[en, i]: continue
        ep = Cf[en, i] if entry_close else O[en, i]
        if ep <= 0: continue
        x = en + hold - 1
        while x < min(en+hold+10, T-1) and (not traded[x, i] or dnS[x, i]): x += 1
        if not np.isfinite(Cf[x, i]): continue
        keep.append(int(i)); rets.append(float(Cf[x, i]/ep - 1)); exits.append(int(x))
    if not keep: return None
    return dict(n=len(keep), gross=float(np.mean(rets)), median_stock=float(np.median(rets)),
                win_stock=float(np.mean(np.array(rets) > 0)), entry=days[en],
                exit=days[int(np.median(exits))], exit_idx=int(np.max(exits)),
                idx=keep, rets=rets, exits=exits)

KINDS = ["A_all", "B_cold", "C_oversold5_50", "D_lhb_inst"]
def run_events(panic_ts, kinds=KINDS, holds=HOLDS, entry_lag=1, entry_close=False):
    rows = []
    for t in panic_ts:
        for kind in kinds:
            idx = basket_idx(t, kind)
            for hold in holds:
                r = event_return(t, idx, hold, entry_lag, entry_close)
                if r is None:
                    rows.append(dict(signal=days[t], t=int(t), kind=kind, hold=hold, n=0, gross=np.nan))
                else:
                    rows.append(dict(signal=days[t], t=int(t), kind=kind, hold=hold,
                                     n=r["n"], gross=r["gross"], median_stock=r["median_stock"],
                                     win_stock=r["win_stock"], entry=r["entry"], exit=r["exit"],
                                     exit_idx=r["exit_idx"], nDN=int(nDN[t])))
    return pd.DataFrame(rows)

panic = [t for t in range(s, e) if nDN[t] >= 50]
# independent episodes: cluster gap <=10 trading days, first of cluster
episodes, last = [], -10**9
for t in panic:
    if t - last > 10: episodes.append(t)
    last = t
print(f"PANIC days>={50}: {len(panic)} episodes(gap>10): {len(episodes)}")
print("panic funnel by year:", pd.Series([days[t][:4] for t in panic]).value_counts().sort_index().to_dict())
print("panic nDN bins:", {"50-74": int(sum(50 <= nDN[t] < 75 for t in panic)),
      "75-99": int(sum(75 <= nDN[t] < 100 for t in panic)), "100+": int(sum(nDN[t] >= 100 for t in panic))})
print("episodes:", [days[t] for t in episodes])

ev = run_events(panic)
ev["episode"] = ev.t.isin(episodes)
ev.to_csv(f"{OUT}/events.csv", index=False)

def tstat(x):
    x = np.array([v for v in x if np.isfinite(v)], dtype=float)
    if len(x) < 3: return dict(n=len(x), mean=None, t=None, p=None)
    tt, pp = stats.ttest_1samp(x, 0)
    return dict(n=len(x), mean=round(float(x.mean()), 4), median=round(float(np.median(x)), 4),
                p10=round(float(np.percentile(x,10)),4), p90=round(float(np.percentile(x,90)),4),
                win=round(float((x > 0).mean()), 3), t=round(float(tt), 2), p=round(float(pp), 4))

def sequential(df_kind_hold, cost, t_lo=None, t_hi=None):
    """Non-overlapping full-capital compounding; returns terminal, n, curve rows."""
    sub = df_kind_hold.dropna(subset=["gross"]).sort_values("t")
    if t_lo is not None: sub = sub[sub.t >= t_lo]
    if t_hi is not None: sub = sub[sub.t <= t_hi]
    cap, free, taken = 1.0, -1, []
    for _, r in sub.iterrows():
        en = int(r.t) + 1
        if en <= free: continue
        net = r.gross - cost; cap *= (1 + net); free = int(r.exit_idx)
        taken.append((r.signal, r.entry, r.exit, int(r.n), float(r.gross), float(net), cap))
    return cap, taken

def maxdd_from_taken(taken):
    if not taken: return None
    caps = np.array([1.0] + [x[6] for x in taken]); pk = np.maximum.accumulate(caps)
    return round(float((caps/pk - 1).min()), 4)

res = {"panic_days": len(panic), "episodes": len(episodes),
       "panic_dates": [days[t] for t in panic], "episode_dates": [days[t] for t in episodes],
       "primary": {}, "config_count": {}}
n_cfg = 0
for kind in KINDS:
    for hold in HOLDS:
        sub = ev[(ev.kind == kind) & (ev.hold == hold)]
        ep = sub[sub.episode]
        entry = {"basket_n_median": (float(sub.n.median()) if len(sub) else None),
                 "empty_events": int((sub.n == 0).sum()),
                 "episode_gross": tstat(ep.gross),
                 "all_gross": tstat(sub.gross), "costs": {}}
        for cost in COSTS:
            n_cfg += 1
            cap, taken = sequential(sub, cost)
            cap1, _ = sequential(sub, cost, t_hi=days.index("2023-12-29"))
            cap2, _ = sequential(sub, cost, t_lo=days.index("2024-01-02"))
            entry["costs"][str(cost)] = dict(
                terminal_seq=round(float(cap), 4), n_seq=len(taken),
                mdd_seq_events=maxdd_from_taken(taken),
                seg_2021_23=round(float(cap1), 4), seg_2024_26=round(float(cap2), 4),
                episode_net=tstat(ep.gross - cost))
        # yearly sequential (restart) + event mean at 0.5%
        yr = {}
        for y in range(2021, 2027):
            lo = days.index(next(x for x in days if x >= f"{y}-01-01"))
            hi = max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
            cap_y, taken_y = sequential(sub, 0.005, lo, hi)
            sub_y = sub[sub.signal.str[:4] == str(y)]
            yr[str(y)] = dict(n_panic=int(len(sub_y)), n_seq=len(taken_y),
                              terminal_seq=round(float(cap_y), 4),
                              event_mean_net05=(round(float((sub_y.gross-0.005).mean()), 4)
                                                if sub_y.gross.notna().any() else None))
        entry["yearly_05"] = yr
        # breakeven: episode mean gross; sequential terminal=1 by scan
        entry["breakeven_episode_mean"] = entry["episode_gross"]["mean"]
        bes = None
        for c_ in np.arange(0, 0.0501, 0.0005):
            cap_c, _ = sequential(sub, float(c_))
            if cap_c <= 1.0: bes = round(float(c_), 4); break
        entry["breakeven_seq_scan"] = bes
        # concentration at 0.5% sequential
        _, taken = sequential(sub, 0.005)
        if taken:
            logs = np.array([np.log1p(x[5]) for x in taken])
            order = np.argsort(logs)[::-1]
            tot = logs.sum()
            entry["concentration"] = dict(
                top3_events=[taken[i][0] for i in order[:3]],
                top3_share_log=(round(float(logs[order[:3]].sum()/tot), 4) if tot > 0 else None),
                terminal_drop_top3=round(float(np.exp(tot - logs[order[:3]].sum())), 4),
                worst_event=dict(signal=taken[int(np.argmin(logs))][0],
                                 net=round(float(taken[int(np.argmin(logs))][5]), 4)),
                best_event=dict(signal=taken[int(np.argmax(logs))][0],
                                net=round(float(taken[int(np.argmax(logs))][5]), 4)))
        res["primary"][f"{kind}_h{hold}"] = entry
        print(f"{kind} h{hold}: basket_med={entry['basket_n_median']} empty={entry['empty_events']} "
              f"ep_gross={entry['episode_gross']} seq05={entry['costs']['0.005']['terminal_seq']} "
              f"n_seq={entry['costs']['0.005']['n_seq']} seg={entry['costs']['0.005']['seg_2021_23']}/{entry['costs']['0.005']['seg_2024_26']} "
              f"be_ep={entry['breakeven_episode_mean']} be_seq={bes}")

# paired diff vs A at episode level, 0.5% (cost cancels)
res["paired_vs_A_episode"] = {}
for kind in KINDS[1:]:
    for hold in HOLDS:
        a = ev[(ev.kind == "A_all") & (ev.hold == hold) & ev.episode].set_index("t").gross
        b = ev[(ev.kind == kind) & (ev.hold == hold) & ev.episode].set_index("t").gross
        j = pd.concat([a, b], axis=1, join="inner").dropna()
        res["paired_vs_A_episode"][f"{kind}_h{hold}"] = tstat((j.iloc[:, 1] - j.iloc[:, 0]).values)
        print(f"PAIRED {kind} h{hold} vs A (episode diff): {res['paired_vs_A_episode'][f'{kind}_h{hold}']}")

# control 1: same baskets on ALL non-panic days (timing), episode-spaced subsample for t honesty:
# use every 11th trading day as pseudo-events + random-day distribution (1000 draws, seed 0)
nonpanic = [t for t in range(s, e-11) if nDN[t] < 50]
ctrl = run_events(nonpanic[::1], kinds=KINDS, holds=[5])
ctrl.to_csv(f"{OUT}/control_nonpanic_h5.csv", index=False)
res["control_nonpanic_h5"] = {}
rng = np.random.default_rng(0)
for kind in KINDS:
    sub = ctrl[ctrl.kind == kind].dropna(subset=["gross"])
    ep_mean = ev[(ev.kind == kind) & (ev.hold == 5) & ev.episode].gross.mean()
    draws = []
    vals = sub.gross.values
    for _ in range(1000):
        draws.append(rng.choice(vals, size=len(episodes), replace=False).mean())
    draws = np.array(draws)
    res["control_nonpanic_h5"][kind] = dict(
        n_days=len(sub), mean_gross=round(float(vals.mean()), 4),
        panic_episode_mean_gross=round(float(ep_mean), 4),
        random_day_mean_p5=round(float(np.percentile(draws, 5)), 4),
        random_day_mean_p95=round(float(np.percentile(draws, 95)), 4),
        frac_random_ge_panic=round(float((draws >= ep_mean).mean()), 4))
    print(f"CONTROL nonpanic h5 {kind}: {res['control_nonpanic_h5'][kind]}")

# weekly t: sequential equity (daily MTM approx via event steps) vs EQW weekly, best primary A h5 & each kind h5
def weekly_t(kind, hold=5, cost=0.005):
    sub = ev[(ev.kind == kind) & (ev.hold == hold)]
    cap, taken = sequential(sub, cost)
    # daily curve: flat except exit day jump (conservative timing), from s..e
    curve = np.ones(e - s + 1); cur = 1.0; jumps = {}
    for sig, en, ex, n_, g, net, cap_after in taken:
        xi = days.index(ex); jumps[xi] = jumps.get(xi, 1.0) * (1 + net)
    for t in range(s, e+1):
        if t in jumps: cur *= jumps[t]
        curve[t-s] = cur
    lr = np.diff(np.log(curve)); br = mret[s+1:e+1]
    wk = {}
    for i, dd in enumerate(days[s+1:e+1]):
        key = dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 5),
                t=round(float(tt), 2), p=round(float(pp), 4), terminal=round(float(cap), 4))
res["weekly_t_vs_eqw_h5"] = {k: weekly_t(k) for k in KINDS}
print("WEEKLY t vs EQW h5:", res["weekly_t_vs_eqw_h5"])
def daily_mtm(kind, hold, cost=0.005):
    sub = ev[(ev.kind == kind) & (ev.hold == hold)]
    taken_t, free = [], -1
    for _, r in sub.dropna(subset=["gross"]).sort_values("t").iterrows():
        if int(r.t) + 1 <= free: continue
        free = int(r.exit_idx); taken_t.append(int(r.t))
    curve = np.ones(e - s + 1); cap_before = 1.0
    spans = []
    for t in taken_t:
        r = event_return(t, basket_idx(t, kind), hold)
        if not r: continue
        en = t + 1; idx = np.array(r["idx"]); exits = np.array(r["exits"])
        for tt in range(en, min(r["exit_idx"], e) + 1):
            vals = Cf[np.minimum(tt, exits), idx] / O[en, idx]
            curve[tt-s] = cap_before * float(np.mean(vals))
        cap_before *= (1 + r["gross"] - cost)
        spans.append((en, r["exit_idx"]))
    # fill flat between spans
    last = 1.0; inspan = np.zeros(e-s+1, bool)
    for en, ex in spans: inspan[max(en,s)-s:min(ex,e)-s+1] = True
    cap_run = 1.0; si = 0
    # simpler: forward fill from span ends using taken gross sequence
    caps = [1.0]
    for t in taken_t:
        r_ = sub[sub.t == t].iloc[0]; caps.append(caps[-1]*(1+float(r_.gross)-cost))
    for i in range(len(curve)):
        if not inspan[i]:
            # capital after last completed span
            done = sum(1 for en, ex in spans if ex < s+i)
            curve[i] = caps[done]
    pk = np.maximum.accumulate(curve); dd = curve/pk - 1
    uw = dd < -1e-12; longest = cur_run = 0
    for u in uw:
        cur_run = cur_run+1 if u else 0; longest = max(longest, cur_run)
    return dict(mdd_daily=round(float(dd.min()),4), longest_underwater_days=int(longest),
                terminal=round(float(caps[-1]),4))
res["daily_mtm_05"] = {f"{k}_h{h}": daily_mtm(k, h) for k in KINDS for h in HOLDS}
print("DAILY MTM 0.5%:", res["daily_mtm_05"])
res["weekly_t_vs_eqw_h10"] = {k: weekly_t(k, hold=10) for k in KINDS}
print("WEEKLY t vs EQW h10:", res["weekly_t_vs_eqw_h10"])
eqw_term = float(np.prod(1 + mret[s+1:e+1]))
res["eqw_terminal_window"] = round(eqw_term, 4)
print(f"EQW terminal {days[s]}..{days[e]}: {eqw_term:.4f}")

# rolling OOS: choose basket x hold by prior-3y episode mean net 0.5%, test next year (2024/25/26)
res["rolling_oos"] = {}
cum_fixed, cum_roll = 1.0, 1.0
for y in (2024, 2025, 2026):
    lo = days.index(next(x for x in days if x >= f"{y}-01-01"))
    hi = max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    plo = days.index(next(x for x in days if x >= f"{y-3}-01-01"))
    best, bestv = None, -9
    for kind in KINDS:
        for hold in HOLDS:
            sub = ev[(ev.kind == kind) & (ev.hold == hold) & ev.episode &
                     (ev.t >= plo) & (ev.t < lo)].dropna(subset=["gross"])
            if len(sub) >= 3 and (sub.gross-0.005).mean() > bestv:
                bestv = float((sub.gross-0.005).mean()); best = (kind, hold, len(sub))
    cap_roll, tk_roll = (sequential(ev[(ev.kind == best[0]) & (ev.hold == best[1])], 0.005, lo, hi)
                         if best else (1.0, []))
    cap_fix, tk_fix = sequential(ev[(ev.kind == "A_all") & (ev.hold == 5)], 0.005, lo, hi)
    cum_roll *= cap_roll; cum_fixed *= cap_fix
    res["rolling_oos"][str(y)] = dict(chosen=best, prior_ep_mean_net=round(bestv, 4),
                                      terminal_roll=round(float(cap_roll), 4), n_roll=len(tk_roll),
                                      terminal_fixed_A_h5=round(float(cap_fix), 4), n_fixed=len(tk_fix))
    print(f"OOS {y}: {res['rolling_oos'][str(y)]}")
res["rolling_oos"]["cum_roll"] = round(float(cum_roll), 4)
res["rolling_oos"]["cum_fixed_A_h5"] = round(float(cum_fixed), 4)

# failure regimes (episode level, h5, net 0.5%)
res["regimes_h5_episode_net05"] = {}
ep_t = episodes
for kind in KINDS:
    sub = ev[(ev.kind == kind) & (ev.hold == 5) & ev.episode].dropna(subset=["gross"]).copy()
    sub["net"] = sub.gross - 0.005
    def grp(mask, name):
        v = sub[mask].net; return {name: dict(n=len(v), mean=(round(float(v.mean()),4) if len(v) else None))}
    out = {}
    out.update(grp(sub.nDN < 75, "nDN50-74")); out.update(grp((sub.nDN >= 75) & (sub.nDN < 100), "nDN75-99"))
    out.update(grp(sub.nDN >= 100, "nDN100+"))
    out.update(grp(sub.t.map(lambda t: bool(above[t])), "above20MA"))
    out.update(grp(sub.t.map(lambda t: not bool(above[t])), "below20MA"))
    out.update(grp(sub.t.map(lambda t: eqw5[t] < -0.05), "eqw5_lt_-5pct"))
    out.update(grp(sub.t.map(lambda t: eqw5[t] >= -0.05), "eqw5_ge_-5pct"))
    res["regimes_h5_episode_net05"][kind] = out
    print(f"REGIME {kind} h5 ep net05: {out}")

# variants (>=5): each 4 kinds x h5 x 0.5% unless noted; count them
variants = {}
def variant(name, panic_ts, kinds=KINDS, holds=[5], **kw):
    global n_cfg
    dfv = run_events(panic_ts, kinds=kinds, holds=holds, **kw)
    # episodes within this panic set
    eps, last_ = [], -10**9
    for t in panic_ts:
        if t - last_ > 10: eps.append(t)
        last_ = t
    dfv["episode"] = dfv.t.isin(eps)
    out = {}
    for kind in kinds:
        for hold in holds:
            n_cfg += 1
            sub = dfv[(dfv.kind == kind) & (dfv.hold == hold)]
            cap, taken = sequential(sub, 0.005)
            out[f"{kind}_h{hold}"] = dict(n_panic=len(panic_ts), n_episodes=len(eps),
                episode_net05=tstat(sub[sub.episode].gross - 0.005),
                terminal_seq05=round(float(cap), 4), n_seq=len(taken))
    variants[name] = out
    print(f"VARIANT {name}: " + "; ".join(f"{k} ep_mean={v['episode_net05']['mean']} seq={v['terminal_seq05']}" for k, v in out.items()))

variant("thresh40", [t for t in range(s, e) if nDN[t] >= 40])
variant("thresh60", [t for t in range(s, e) if nDN[t] >= 60])
variant("sealed50", [t for t in range(s, e) if nDN_sealed[t] >= 50])
variant("entry_T1_close", panic, entry_close=True)
variant("entry_T2_open", panic, entry_lag=2)
variant("oversold20_50", panic, kinds=["C_oversold20_50"])
variant("cold_gate", panic, kinds=["B_cold_gate"])
# drop best 5% events (sequential taken, h5 each kind)
drop = {}
for kind in KINDS:
    n_cfg += 1
    sub = ev[(ev.kind == kind) & (ev.hold == 5)]
    _, taken = sequential(sub, 0.005)
    nets = np.array([x[5] for x in taken]); k = max(1, int(np.ceil(0.05*len(nets))))
    keep = np.sort(nets)[:-k] if len(nets) > k else nets
    drop[kind] = dict(n_seq=len(nets), dropped=k, terminal_drop_best5pct=round(float(np.prod(1+keep)), 4))
variants["drop_best5pct_events_h5"] = drop
print("VARIANT drop_best5pct:", drop)
res["variants"] = variants
res["config_count"] = dict(primary=36, variants=n_cfg-36, total_counted=n_cfg,
                           note="primary 4x3x3=36; variants counted per kind/hold at 0.5%; "
                                "plus 1000 random-day draws x4 kinds (control, not selection)")
print("CONFIG COUNT:", res["config_count"])

# stock-level trades for B/C/D h5 (best/worst) + event best/worst10 A h5
rows = []
for t in panic:
    for kind in ["B_cold", "C_oversold5_50", "D_lhb_inst"]:
        r = event_return(t, basket_idx(t, kind), 5)
        if r:
            for i, rr, x in zip(r["idx"], r["rets"], r["exits"]):
                rows.append(dict(signal=days[t], kind=kind, sym=syms[i], entry=r["entry"],
                                 exit=days[x], gross=round(rr, 4), net05=round(rr-0.005, 4)))
st = pd.DataFrame(rows); st.to_csv(f"{OUT}/stock_trades_BCD_h5.csv", index=False)
res["stock_trades_BCD_h5"] = dict(n=len(st),
    best10=st.nlargest(10, "net05").to_dict("records") if len(st) else [],
    worst10=st.nsmallest(10, "net05").to_dict("records") if len(st) else [])
print(f"STOCK trades B/C/D h5: {len(st)}")
if len(st):
    print("WORST10:\n", st.nsmallest(10, "net05").to_string(index=False))
    print("BEST10:\n", st.nlargest(10, "net05").to_string(index=False))
ev_a5 = ev[(ev.kind == "A_all") & (ev.hold == 5)].dropna(subset=["gross"])
print("EVENT A h5 worst5:\n", ev_a5.nsmallest(5, "gross")[["signal","nDN","n","gross"]].to_string(index=False))
print("EVENT A h5 best5:\n", ev_a5.nlargest(5, "gross")[["signal","nDN","n","gross"]].to_string(index=False))
# entry gap diagnostic: basket A open gap T+1
gaps = []
for t in panic:
    idx = basket_idx(t, "A_all"); en = t+1
    ok = [i for i in idx if traded[en, i] and np.isfinite(O[en, i])]
    gaps.append(float(np.mean(O[en, ok]/Cf[t, ok] - 1)) if ok else np.nan)
res["entry_gap_A"] = dict(mean=round(float(np.nanmean(gaps)), 4), median=round(float(np.nanmedian(gaps)), 4))
print("ENTRY gap A T+1 open vs T close:", res["entry_gap_A"])
# capacity: entry-day amount median per basket h5 events
cap_rows = {}
for kind in KINDS:
    amts = []
    for t in panic:
        idx = basket_idx(t, kind); en = t+1
        v = AMT_BS[en, idx]; v = v[np.isfinite(v)]
        if len(v): amts.append(float(np.median(v)))
    cap_rows[kind] = dict(median_stock_entry_amt_yuan=round(float(np.median(amts)), 0) if amts else None)
res["capacity"] = cap_rows; print("CAPACITY median stock entry amt:", cap_rows)

json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json events.csv control_nonpanic_h5.csv stock_trades_BCD_h5.csv")
