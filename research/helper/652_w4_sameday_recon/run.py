"""652 W4 same-day equal-weight reconciliation: 647 +0.883% vs 642 ref +0.858% (diff +0.025pp).
642 source dir absent locally (find ~/workspace -name '*642*' only hits unrelated); only its two
rounded anchors (+0.858% day-EW, +0.672% keep-1) are known via 647 report. Reuse 635 build_w4
(220 events) exactly as 647. Variant sweep: grouping key (entry/signal/exit/nominal-exit/mixed-defer/
week), cost (additive/multiplicative/split/stamp/per-day-shared/implied), deferral handling
(exclude events/days, no-defer exit), aggregation (event mean, median, geom, sqrt-n, cap-n,
single/multi equal, day-median, trim/winsor, rounding, vol-weighted, log/clip returns),
single-event/day/sym drop search, boundary-event drops. Reconciliation only, no rule. Paper only."""
import os, gc, datetime as dt
import numpy as np, pandas as pd

src = open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
exec(src.split("# ---- 635 appended")[0])  # defines build_w4/build_cold only
df, O_, C_, days = build_w4(); gc.collect()
assert len(df) == 220
df["net"] = df.gross - 0.005
df["year"] = df.entry_date.str[:4].astype(int)
REF = 0.858  # 642 rounded anchor, % units
print(f"ANCHOR_W4 n={len(df)} net005_event_mean={df.net.mean()*100:+.6f}% (635/647 ref +0.850%)")
assert abs(df.net.mean() - 0.008498) < 5e-7
print("REF642 dayEW=+0.858% keep1=+0.672% (rounded anchors via 647; 642 source not local, 未核实)")

def dew(d, col="net", key="entry_date"):
    g = d.groupby(key)[col].mean(); return g.mean(), len(g)
NV = 0
def show(lab, v):
    global NV; NV += 1
    hit = "HIT_ROUNDS_0.858" if round(v[0]*100, 3) == REF else ""
    print(f"VAR {lab:52s} {v[0]*100:+.6f}% groups={v[1]} diff_vs_642={v[0]*100-REF:+.6f}pp {hit}")

# --- grouping key ---
for key in ["entry_date", "signal_date", "exit_date"]:
    show(f"group={key}", dew(df, key=key))
a = df.groupby("entry_date").size().values; b = df.groupby("signal_date").size().values
print(f"PARTITION entry_vs_signal group_size_seq_identical={bool(np.array_equal(a,b))} days={len(a)}/{len(b)}")
df["nomexit"] = [days[t+1] for t in df.t]; show("group=nominal_exit_t+1", dew(df, key="nomexit"))
df["mixkey"] = np.where(df.defer > 0, df.exit_date, df.entry_date)
show("group=mixed(defer->exit,else entry)", dew(df, key="mixkey"))
for lab, col in [("entry", "entry_date"), ("signal", "signal_date"), ("exit", "exit_date")]:
    df["wk"] = [dt.date.fromisoformat(x).isocalendar()[:2] for x in df[col]]
    show(f"group={lab}_ISOweek", dew(df, key="wk"))

# --- cost ---
for c in (0.0025, 0.005, 0.00525, 0.01):
    df["v"] = df.gross - c; show(f"cost_additive={c*100:.3f}%", dew(df, "v"))
df["v"] = (1+df.gross)*(1-0.005)-1; show("cost_multiplicative_0.5%", dew(df, "v"))
df["v"] = (1+df.gross)*(1-0.0025)/(1+0.0025)-1; show("cost_split_0.25/0.25", dew(df, "v"))
df["v"] = df.gross-0.005-0.0005*(1+df.gross); show("cost_0.5+stamp0.05_proceeds", dew(df, "v"))
day = df.groupby("entry_date").agg(n=("net","size"), m=("net","mean"), med=("net","median"), g=("gross","mean"))
show("cost_per_day_shared(g-0.005/n)", ((day.g-0.005/day.n).mean(), len(day)))
gross_dew = day.g.mean()
print(f"IMPLIED_COST gross_dayEW={gross_dew*100:.6f}% cost_for_0.858={(gross_dew-0.00858)*100:.6f}pp "
      f"rounding_interval=[{(gross_dew-0.008585)*100:.4f},{(gross_dew-0.008575)*100:.4f}]pp")

# --- deferral (顺延) ---
print(f"DEFER n_gt0={int((df.defer>0).sum())} max={int(df.defer.max())} days_affected={df[df.defer>0].entry_date.nunique()}")
show("defer_exclude_events", dew(df[df.defer == 0]))
bad = set(df[df.defer > 0].entry_date); show("defer_exclude_days", dew(df[~df.entry_date.isin(bad)]))
df["v"] = [C_[t+1, i]/O_[t, i]-1 for t, i in zip(df.t, df.i)]; df["v"] -= 0.005
show("defer_none_exit_t+1close", dew(df, "v")); show("defer_none_key=exit_date", dew(df, "v", key="exit_date"))

# --- aggregation / return definition ---
for lab, v in [("agg_event_mean(n-weighted)", df.net.mean()), ("agg_median_daymeans", day.m.median()),
               ("agg_mean_day_medians", day.med.mean()), ("agg_geom_daymeans", np.prod(1+day.m)**(1/len(day))-1),
               ("agg_sqrt_n_weighted", np.average(day.m, weights=np.sqrt(day.n))),
               ("agg_1over_n_weighted", np.average(day.m, weights=1/day.n)),
               ("agg_cap_n_at2", np.average(day.m, weights=np.minimum(day.n, 2))),
               ("agg_single_multi_group_equal", (day[day.n==1].m.mean()+day[day.n>=2].m.mean())/2),
               ("agg_trim_day_1pct", day.m[(day.m >= day.m.quantile(.01)) & (day.m <= day.m.quantile(.99))].mean()),
               ("agg_winsor_day_1_99", day.m.clip(day.m.quantile(.01), day.m.quantile(.99)).mean()),
               ("agg_winsor_event_1_99", df.assign(v=df.net.clip(df.net.quantile(.01), df.net.quantile(.99))).groupby("entry_date").v.mean().mean()),
               ("agg_daymean_rounded_2dec_pct", (day.m*100).round(2).mean()/100),
               ("agg_event_rounded_2dec_pct", df.assign(v=(df.net*100).round(2)/100).groupby("entry_date").v.mean().mean()),
               ("agg_drop_first_day", day.m.iloc[1:].mean()), ("agg_drop_last_day", day.m.iloc[:-1].mean()),
               ("agg_sum_div_170", day.m.sum()/170), ("agg_sum_div_174", day.m.sum()/174)]:
    show(lab, (v, len(day)))
print(f"IMPLIED_DENOM sum_daymeans={day.m.sum()*100:.6f}pp-days denom_for_0.858={day.m.sum()/0.00858:.4f} (actual 169)")
print(f"IMPLIED_DROPDAY mean_for_168d={(day.m.sum()-168*0.00858)*100:+.4f}% IMPLIED_ADDDAY mean_for_170d={(170*0.00858-day.m.sum())*100:+.4f}%")
df["v"] = np.log1p(df.gross)-0.005; show("ret_log_gross-cost", dew(df, "v"))
df["v"] = df.gross/(1+df.gross)-0.005; show("ret_(ex-en)/ex-cost", dew(df, "v"))
df["v"] = df.net.clip(-0.10, 0.10); show("ret_net_clip_pm10pct", dew(df, "v"))
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False); V = d["V"].astype(float)
for lab, off in [("vol_entry", 0), ("vol_signal", -1)]:
    df["vol"] = [V[t+off, i] for t, i in zip(df.t, df.i)]
    g = df.groupby("entry_date").apply(lambda s: np.average(s.net, weights=s.vol))
    show(f"agg_withinday_{lab}_weighted", (g.mean(), len(g)))
del V, d; gc.collect()

# --- single-drop search (event/day/sym) + boundary events ---
res, hits = [], []
for idx, row in df.iterrows():
    v = float(dew(df.drop(index=idx))[0])
    res.append((abs(v*100-REF), f"drop_event {row.entry_date} {row.sym} net={row.net*100:+.3f}% defer={row.defer} day_n={int((df.entry_date==row.entry_date).sum())}", v))
    if 0.8575 <= v*100 < 0.8585: hits.append((row.entry_date, row.sym, round(v*100, 6), int(row.defer)))
print(f"DROP_EVENT in_642_rounding_interval={len(hits)}/220 {hits}")
for dte in day.index:
    v = float(day.drop(index=dte)["m"].mean())
    res.append((abs(v*100-REF), f"drop_day {dte} n={int(day.loc[dte,'n'])} daymean={day.loc[dte,'m']*100:+.3f}%", v))
for sym, sub in df.groupby("sym"):
    if len(sub) > 1:
        v = float(dew(df[df.sym != sym])[0])
        res.append((abs(v*100-REF), f"drop_sym {sym} n={len(sub)}", v))
res.sort(key=lambda x: float(x[0]))
for _, lab, v in res[:8]:
    print(f"CLOSEST_DROP {lab} -> {v*100:+.6f}% diff={v*100-REF:+.6f}pp")
df["oratio"] = [O_[t, i]/C_[t-1, i] for t, i in zip(df.t, df.i)]
df["dist_band"] = np.minimum(np.abs(df.oratio-0.96), np.abs(df.oratio-0.97))
for idx, row in df.nsmallest(8, "dist_band").iterrows():
    show(f"drop_boundary {row.entry_date} {row.sym} oratio={row.oratio:.5f}", dew(df.drop(index=idx)))

# --- scale of the difference ---
se = day.m.std()/np.sqrt(len(day))
print(f"SCALE daymean_sd={day.m.std()*100:.4f}pp SE_dayEW={se*100:.4f}pp diff_exact={day.m.mean()*100-REF:+.6f}pp diff_over_SE={abs(day.m.mean()-0.00858)/se:.3f}")
print(f"EXACT647 dayEW={day.m.mean()*100:.6f}% days={len(day)} (rounds +0.883%); 642 interval [0.8575,0.8585)")

# --- P2 fixed-table inputs (647 caliber) ---
for c in (0.0025, 0.005, 0.01):
    print(f"COST cost={c*100:.2f}% event_net_mean={(df.gross.mean()-c)*100:+.3f}% dayEW={(gross_dew-c)*100:+.3f}%")
print(f"EVENT_NET005 med={df.net.median()*100:+.3f}% p10={df.net.quantile(.1)*100:+.3f}% p90={df.net.quantile(.9)*100:+.3f}% win={(df.net>0).mean()*100:.1f}%")
for lab, m in [("2021-23", df.year <= 2023), ("2024-26", df.year >= 2024)] + [(str(y), df.year == y) for y in sorted(df.year.unique())]:
    sub = df[m]; print(f"SEG {lab} n={len(sub)} net005_mean={sub.net.mean()*100:+.3f}% win={(sub.net>0).mean()*100:.1f}%")
def wk_t(dates, vals):
    wk = {}
    for dte, v in zip(dates, vals):
        y, w, _ = dt.date.fromisoformat(dte).isocalendar(); wk.setdefault((y, w), []).append(v)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))), len(m)
t, nw = wk_t(df.entry_date, df.net.values); print(f"WEEKLY_T_NET t={t:+.3f} weeks={nw}")
d9 = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
C9 = d9["C"].astype(float); V9 = d9["V"].astype(float)
days9 = [str(x)[:10] for x in d9["days"]]; syms9 = [str(s) for s in d9["syms"]]
main9 = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
traded9 = np.isfinite(C9) & (np.nan_to_num(V9) > 0)
Cf9 = C9.copy()
for t in range(1, len(days9)): Cf9[t] = np.where(np.isfinite(Cf9[t]), Cf9[t], Cf9[t-1])
R9 = np.zeros_like(C9); R9[1:] = Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)] = 0; R9[0] = 0
bad9 = np.abs(R9) > 0.25; Rc9 = np.where(bad9, 0.0, R9)
m9 = main9 & traded9 & ~bad9 & (np.arange(len(days9))[:, None] > 0)
mret = np.array([Rc9[t, m9[t]].mean() if m9[t].any() else 0 for t in range(len(days9))])
lvl = np.cumprod(1+mret); di9 = {d: i for i, d in enumerate(days9)}
df["bench"] = [lvl[di9[e]]/lvl[di9[s]]-1 for s, e in zip(df.signal_date, df.exit_date)]
df["excess"] = df.net - df.bench
t, nw = wk_t(df.entry_date, df.excess.values)
print(f"BENCH_EXCESS mean={df.excess.mean()*100:+.3f}% weekly_t={t:+.3f} weeks={nw} bench_mean={df.bench.mean()*100:+.3f}%")
for y0 in range(2021, 2025):
    sub = df[(df.year >= y0) & (df.year <= y0+2)]
    if len(sub) >= 20: print(f"ROLL3Y {y0}-{y0+2} n={len(sub)} net005_mean={sub.net.mean()*100:+.3f}% excess_mean={sub.excess.mean()*100:+.3f}%")
print(f"ENTRY_RANGE {df.entry_date.min()}..{df.entry_date.max()} SIGNAL_RANGE {df.signal_date.min()}..{df.signal_date.max()} entry_days={df.entry_date.nunique()}")
print(f"TRIALS {NV} named variants + 220 single-event drops + 169 single-day drops + sym drops; 0 rules derived, 0 parameter scan for picking")
print("NOTE 642 source absent locally, its caliber 未核实; survivorship/delisted inherited from 635, 未核实. Paper only, reconciliation only.")
print("DONE")
