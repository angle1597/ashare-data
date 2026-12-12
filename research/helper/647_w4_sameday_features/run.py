"""647 W4 same-day multi-signal ex-ante features (descriptive only, no ranking rule).
W4 construction reused from ~/workspace/helper635_636/635_run.py build_w4 (635 caliber,
220 events). Features use signal day s=t-1 and earlier only:
 r20 = adj close Cf[s]/Cf[s-20]-1 (ffilled adj close, same panel caliber; includes limit-up day s)
 volpct60 = percentile of volume V[s] within own trailing 60 trading days incl. s (amount proxy,
   panel has no amount/turnover -> 未核实); volpct_x = V[s] percentile among main-board stocks that day (proxy, 未核实).
Groups: events on multi-signal entry days (count>=2) vs single-signal days. Keep-1-per-day
simulations: first/last by panel index, 10000 random seeds. Paper only."""
import os, gc, datetime as dt
import numpy as np, pandas as pd

src = open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
exec(src.split("# ---- 635 appended")[0])  # defines build_w4/build_cold only
df, O_, C_, days_w = build_w4(); gc.collect()
assert len(df) == 220
df["net005"] = df.gross - 0.005
print(f"ANCHOR_W4 n={len(df)} net005_mean={df.net005.mean()*100:+.3f}% (635 ref +0.850%)")
assert abs(df.net005.mean() - 0.008498) < 5e-7

# --- features from v2 panel (same panel build_w4 used; df t,i are its indices) ---
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
C = d["C"].astype(float); V = d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert days == list(days_w) and all(syms[i] == s for i, s in zip(df.i, df.sym))
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, len(days)): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
print(f"PANEL v2 T={len(days)} N={len(syms)} {days[0]}..{days[-1]} main={int(main.sum())} cols=OCHLV (no amount/turnover, proxy used, 未核实)")

r20, vp60, vpx = [], [], []
for t, i in zip(df.t, df.i):
    s = t - 1  # signal (limit-up) day
    r20.append(Cf[s, i] / Cf[s-20, i] - 1)
    win = V[s-59:s+1, i]; win = win[np.isfinite(win)]
    vp60.append((win < V[s, i]).mean() + 0.5 * (win == V[s, i]).mean())
    dayv = V[s, main]; dayv = dayv[np.isfinite(dayv) & (dayv > 0)]
    vpx.append(((dayv < V[s, i]).sum() + 0.5 * (dayv == V[s, i]).sum()) / len(dayv))
df["r20"], df["volpct60"], df["volpct_x"] = r20, vp60, vpx
df["year"] = df.entry_date.str[:4].astype(int)
del C, V, Cf, d, O_, C_; gc.collect()

cnt = df.groupby("entry_date").size()
df["day_n"] = df.entry_date.map(cnt)
df["multi"] = df.day_n >= 2
print(f"DAYS total_entry_days={len(cnt)} single_days={int((cnt==1).sum())} multi_days={int((cnt>=2).sum())} "
      f"multi_events={int(df.multi.sum())} single_events={int((~df.multi).sum())} max_per_day={int(cnt.max())}")
print("DAY_N_DIST " + " ".join(f"{k}:{v}days" for k, v in cnt.value_counts().sort_index().items()))

def desc(sub, lab):
    def q(col): return (f"med={sub[col].median()*100:+.2f}% p25={sub[col].quantile(.25)*100:+.2f}% p75={sub[col].quantile(.75)*100:+.2f}%"
                         if col == "r20" else f"med={sub[col].median():.3f} p25={sub[col].quantile(.25):.3f} p75={sub[col].quantile(.75):.3f}")
    print(f"GROUP {lab} n={len(sub)} days={sub.entry_date.nunique()} net005_mean={sub.net005.mean()*100:+.3f}% "
          f"net_med={sub.net005.median()*100:+.3f}% win={(sub.net005>0).mean()*100:.1f}%")
    print(f"  r20 {q('r20')} mean={sub.r20.mean()*100:+.2f}%")
    print(f"  volpct60(proxy,未核实) {q('volpct60')} mean={sub.volpct60.mean():.3f}")
    print(f"  volpct_x(proxy,未核实) {q('volpct_x')} mean={sub.volpct_x.mean():.3f}")
desc(df[df.multi], "MULTI"); desc(df[~df.multi], "SINGLE"); desc(df, "ALL220")

# day-level means
day = df.groupby("entry_date").agg(n=("net005","size"), net=("net005","mean"),
        r20=("r20","mean"), vp60=("volpct60","mean"), year=("year","first")).reset_index()
print(f"DAY_EQUAL_WEIGHT mean_of_day_means={day.net.mean()*100:+.3f}% days={len(day)} (642 ref +0.858%)")
for lab, m in [("MULTI_DAYS", day.n>=2), ("SINGLE_DAYS", day.n==1)]:
    sub = day[m]
    print(f"DAYGROUP {lab} days={len(sub)} daymean_net={sub.net.mean()*100:+.3f}% daymean_med={sub.net.median()*100:+.3f}% "
          f"win_days={(sub.net>0).mean()*100:.1f}% r20_daymean_med={sub.r20.median()*100:+.2f}% vp60_daymean_med={sub.vp60.median():.3f}")

# keep-1-per-day: deterministic variants + random distribution
g = {dte: sub.sort_values("i") for dte, sub in df.groupby("entry_date")}
def keep1(pick):
    vals = [pick(sub) for sub in g.values()]
    return np.mean(vals)
first = keep1(lambda s: s.net005.iloc[0]); last = keep1(lambda s: s.net005.iloc[-1])
print(f"KEEP1 first_by_panel_index mean={first*100:+.3f}% last_by_panel_index mean={last*100:+.3f}% (642 ref +0.672%)")
rng = np.random.default_rng(0)
multi_groups = [s.net005.values for s in g.values() if len(s) >= 2]
single_vals = np.array([s.net005.iloc[0] for s in g.values() if len(s) == 1])
draws = []
for _ in range(10000):
    chosen = [v[rng.integers(len(v))] for v in multi_groups]
    draws.append(np.concatenate([single_vals, chosen]).mean())
draws = np.array(draws)
print(f"KEEP1_RANDOM seeds=10000 (rng seed0 stream) mean={draws.mean()*100:+.3f}% med={np.median(draws)*100:+.3f}% "
      f"p10={np.quantile(draws,.1)*100:+.3f}% p90={np.quantile(draws,.9)*100:+.3f}% min={draws.min()*100:+.3f}% max={draws.max()*100:+.3f}% "
      f"share_le_+0.672%={(draws<=0.00672).mean()*100:.1f}% share_neg={(draws<0).mean()*100:.1f}%")
for lab, key in [("first_by_sym", lambda s: s.sort_values("sym").net005.iloc[0]),
                 ("first_by_code6", lambda s: s.assign(c=s.sym.str[-6:]).sort_values("c").net005.iloc[0]),
                 ("last_by_code6", lambda s: s.assign(c=s.sym.str[-6:]).sort_values("c").net005.iloc[-1])]:
    print(f"KEEP1 {lab} mean={keep1(key)*100:+.3f}% (642 ref +0.672%)")
# single-seed scan: does any seed 0..9999 (one draw per multi day) round to +0.672%?
hits = []
for sd in range(10000):
    r = np.random.default_rng(sd)
    v = np.concatenate([single_vals, [x[r.integers(len(x))] for x in multi_groups]]).mean()
    if round(v*100, 3) == 0.672: hits.append(sd)
print(f"KEEP1_SEED_SCAN seeds=0..9999 exact_+0.672%_hits={len(hits)} first_hits={hits[:10]}")
for sd in (0, 1, 42, 2026):
    r = np.random.default_rng(sd)
    v = np.concatenate([single_vals, [x[r.integers(len(x))] for x in multi_groups]]).mean()
    print(f"KEEP1_RANDOM_SEED seed={sd} mean={v*100:+.3f}%")

# within-multi-day descriptive association (no rule): spearman feature vs net
for col in ("r20", "volpct60", "volpct_x"):
    for lab, sub in [("MULTI", df[df.multi]), ("ALL", df)]:
        rho = sub[col].corr(sub.net005, method="spearman")
        print(f"SPEARMAN {lab} {col}_vs_net005 rho={rho:+.3f} n={len(sub)}")

# P2 fixed-table inputs: costs, quantiles, segments, yearly, weekly t, bench excess (635 caliber)
for c in (0.0025, 0.005, 0.01):
    print(f"COST cost={c*100:.2f}% net_mean={(df.gross.mean()-c)*100:+.3f}%")
print(f"EVENT_NET005 med={df.net005.median()*100:+.3f}% p10={df.net005.quantile(.1)*100:+.3f}% p90={df.net005.quantile(.9)*100:+.3f}% win={(df.net005>0).mean()*100:.1f}%")
for lab, m in [("2021-23", df.year<=2023), ("2024-26", df.year>=2024)] + [(str(y), df.year==y) for y in sorted(df.year.unique())]:
    sub = df[m]
    print(f"SEG {lab} n={len(sub)} multi_n={int(sub.multi.sum())} net005_mean={sub.net005.mean()*100:+.3f}% win={(sub.net005>0).mean()*100:.1f}%")
def wk_t(dates, vals):
    wk = {}
    for dte, v in zip(dates, vals):
        y, w, _ = dt.date.fromisoformat(dte).isocalendar(); wk.setdefault((y,w), []).append(v)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))), len(m)
t, nw = wk_t(df.entry_date, df.net005.values); print(f"WEEKLY_T_NET t={t:+.3f} weeks={nw}")
# bench: 9y main EW lvl (635 caliber), excess = net005 - (lvl[exit]/lvl[signal]-1), approx
d9 = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
C9 = d9["C"].astype(float); V9 = d9["V"].astype(float)
days9 = [str(x)[:10] for x in d9["days"]]; syms9 = [str(s) for s in d9["syms"]]
main9 = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
traded9 = np.isfinite(C9) & (np.nan_to_num(V9) > 0)
Cf9 = C9.copy()
for t in range(1, len(days9)): Cf9[t] = np.where(np.isfinite(Cf9[t]), Cf9[t], Cf9[t-1])
R9 = np.zeros_like(C9); R9[1:] = Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)] = 0; R9[0] = 0
bad9 = np.abs(R9) > 0.25; Rc9 = np.where(bad9, 0.0, R9)
m9 = main9 & traded9 & ~bad9 & (np.arange(len(days9))[:,None] > 0)
mret = np.array([Rc9[t, m9[t]].mean() if m9[t].any() else 0 for t in range(len(days9))])
lvl = np.cumprod(1+mret); di9 = {d: i for i, d in enumerate(days9)}
df["bench"] = [lvl[di9[e]]/lvl[di9[s]]-1 for s, e in zip(df.signal_date, df.exit_date)]
df["excess"] = df.net005 - df.bench
t, nw = wk_t(df.entry_date, df.excess.values)
print(f"BENCH_EXCESS mean={df.excess.mean()*100:+.3f}% med={df.excess.median()*100:+.3f}% weekly_t={t:+.3f} weeks={nw} bench_mean={df.bench.mean()*100:+.3f}%")
for lab, m in [("MULTI", df.multi), ("SINGLE", ~df.multi)]:
    sub = df[m]; t, nw = wk_t(sub.entry_date, sub.excess.values)
    print(f"GROUP_EXCESS {lab} excess_mean={sub.excess.mean()*100:+.3f}% weekly_t={t:+.3f} weeks={nw}")
for y0 in range(2021, 2025):
    sub = df[(df.year>=y0) & (df.year<=y0+2)]
    if len(sub) >= 20: print(f"ROLL3Y {y0}-{y0+2} n={len(sub)} net005_mean={sub.net005.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}%")
print(f"ENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()} SIGNAL_RANGE {df.signal_date.min()}..{df.signal_date.max()}")
print("TRIALS 1 descriptive comparison (multi vs single day, 2 ex-ante fields + 1 proxy variant), keep1 variants first/last/10000 random draws, 0 ranking rule derived, 0 parameter scan")
print("NOTE r20 includes limit-up signal day by definition; volume percentiles are amount proxies (panel no amount/turnover) 未核实; overlapping/event layer; bench excess approx as 635; survivorship/delisted inherited, 未核实. Paper only, no candidate claimed, no ranking rule.")
print("DONE")
