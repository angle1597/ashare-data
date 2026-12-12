#!/usr/bin/env python3
"""994 panic price-step event-day within-month percentile, yearly composition
2021-26, descriptive only, trials=1. Reuses helper989 (984/980/975 funnel)
exactly: dn=main&traded&~ISST&(R<=-0.095)&~bad count>=50, t in
[2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]&Cf>=3&nhist>=120&
traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry t+1 open exit t+5
close; nb=basket size. px=nonST_t-price_ge3 sequential (ST&<3 in ST step).
989 defined event percentile = share of that month's all trading days with
px strictly below the event day's px (x100), Dec-2026 verified segment
12-01..08 only (12-09..11 isST placeholder False unverified, excluded).
994 extends that same percentile to all 79 events 2021-26 and tabulates its
distribution/composition by year. Jan-2021 all-days start 2021-01-04 (window
start S). Cause unverified, not speculated. No rule/filter/search.
Paper only, offline."""
import os, datetime as dt
import numpy as np
from scipy import stats
H = os.path.expanduser("~/workspace/helper942")
d = np.load(f"{H}/cache_full5_v3_ext.npz"); O, C, V = (d[k].astype(float) for k in "OCV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
ISST = np.load(f"{H}/bs_aligned_v3_ext.npz")["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); nhist = np.cumsum(traded, 0)
S = days.index("2021-01-04"); e = days.index("2026-12-11"); COSTS = (0.0025, 0.005, 0.01)
dn = np.sum(main & traded & ~ISST & (R <= -0.095) & ~bad, axis=1)
FUNNEL = ["main","traded_t","nonST_t","price_ge3","nhist_ge120","traded_t1","open_finite_t1","open_lt_1095"]
def funnel(t):
    en = t + 1; m = main.copy(); out = [int(m.sum())]
    for cond in (traded[t], ~ISST[t], Cf[t] >= 3, nhist[t] >= 120,
                 traded[en], np.isfinite(O[en]), O[en] < Cf[t]*1.095):
        m = m & cond; out.append(int(m.sum()))
    return out

events = []
for t in range(S, e):
    if dn[t] < 50: continue
    en, x = t+1, t+5
    rec = dict(t=t, date=days[t], dn=int(dn[t]), nb=None, gross=None, fun=funnel(t))
    rec["px"] = rec["fun"][2] - rec["fun"][3]
    if x <= e:
        idx = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3) & (nhist[t] >= 120)
                       & traded[en] & np.isfinite(O[en]) & (O[en] < Cf[t]*1.095))[0]
        if len(idx) >= 50:
            rec["nb"] = int(len(idx)); rec["gross"] = float(np.nanmean(C[x, idx]/O[en, idx]-1))
            assert rec["fun"][-1] == rec["nb"]
    events.append(rec)
free, exec_dates = S, []
for rec in events:
    en, x = rec["t"]+1, rec["t"]+5
    if en < free or x > e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free = x+1
for rec in events: rec["exec"] = rec["date"] in exec_dates

# all trading days funnel-complete t in [S,e); px per day
alldays = [(days[t], t, funnel(t)) for t in range(S, e)]
px_by_day = {ds: f[2]-f[3] for ds, _, f in alldays}
def month_px(ym):
    """989 scope: full calendar month within [S,e), except 2026-12 verified
    segment 12-01..08 only (09..11 unverified excluded)."""
    if ym == "2026-12":
        return [px_by_day[ds] for ds, _, _ in alldays if "2026-12-01" <= ds <= "2026-12-08"]
    return [px_by_day[ds] for ds, _, _ in alldays if ds[:7] == ym]
def month_scope(ym):
    ds = [x for x, _, _ in alldays if x[:7] == ym and (ym != "2026-12" or x <= "2026-12-08")]
    return f"{ds[0]}..{ds[-1]} n={len(ds)}"

for r in events:
    mp = np.array(month_px(r["date"][:7]), float)
    r["month_n"] = len(mp)
    r["month_px_mean"] = float(mp.mean()); r["month_px_med"] = float(np.median(mp))
    r["pctile"] = 100.0*float((mp < r["px"]).mean())          # 989 definition, strict <
    r["pctile_le"] = 100.0*float((mp <= r["px"]).mean())      # tie-inclusive, for reference
    r["ties"] = int((mp == r["px"]).sum())
    r["diff_vs_month_mean"] = r["px"] - r["month_px_mean"]

# anchors from 989
ev26 = [r for r in events if r["date"][:4] == "2026"]
dec26 = [r for r in ev26 if r["date"][5:7] == "12"]
nov26 = [r for r in ev26 if r["date"][5:7] == "11"]
assert len(events) == 79 and len(ev26) == 27 and len(dec26) == 1 and len(nov26) == 5
ev = dec26[0]
assert ev["px"] == 237 and ev["date"] == "2026-12-04" and ev["dn"] == 79 and ev["nb"] == 2799, ev
assert f"{np.mean([r['px'] for r in nov26]):.1f}" == "215.0"
assert f"{ev['pctile']:.1f}" == "66.7", ev["pctile"]  # 989 Dec verified-segment percentile
jul26 = [r for r in ev26 if r["date"][5:7] == "07"]
assert len(jul26) == 7 and f"{np.mean([r['pctile'] for r in jul26]):.1f}" == "50.9"
ist = {ds: int((main & ISST[days.index(ds)]).sum()) for ds in
       ("2026-12-08","2026-12-09","2026-12-10","2026-12-11")}
assert ist["2026-12-09"] == ist["2026-12-10"] == ist["2026-12-11"] == 0 and ist["2026-12-08"] > 0
print(f"ASSERT994 ok events79 ev26=27 dec26_single={ev['date']} dn={ev['dn']} px={ev['px']} nb={ev['nb']} "
      f"dec26_pctile={ev['pctile']:.1f} jul26_pctile_mean={np.mean([r['pctile'] for r in jul26]):.1f} "
      f"nov26_px_mean={np.mean([r['px'] for r in nov26]):.1f} isST_true={ist}")
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_nb={sum(r['nb'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
print("DEF px=nonST_t-price_ge3 sequential_order_dependent ST_and_lt3_counted_in_ST_step cause_unverified")
print("DEF pctile=100*share_of_month_alldays_px_strictly_below_event_px (989); 2026-12 month=verified_12-01..08_only; Jan2021 from 2021-01-04")
print("FUNNEL_ORDER " + ">".join(FUNNEL))
print("MONTH_SCOPE_JAN2021 " + month_scope("2021-01") + " | MONTH_SCOPE_DEC2026 " + month_scope("2026-12"))

BUCKETS = [("<25", lambda p: p < 25), ("25-50", lambda p: 25 <= p < 50),
           ("50-75", lambda p: 50 <= p < 75), ("75-90", lambda p: 75 <= p < 90),
           (">=90", lambda p: p >= 90)]
def summ(label, recs):
    p = np.array([r["pctile"] for r in recs], float)
    q = np.percentile(p, [25, 50, 75]) if len(p) else [np.nan]*3
    bk = [sum(1 for v in p if f(v)) for _, f in BUCKETS]
    print(f"YEAR {label} n_ev={len(recs)} pctile mean={p.mean():.1f} med={np.median(p):.1f} "
          f"sd={p.std(ddof=1) if len(p)>1 else 0.0:.1f} min={p.min():.1f} p25={q[0]:.1f} p75={q[2]:.1f} max={p.max():.1f} "
          f"ge50={int((p>=50).sum())}/{len(p)}={100*(p>=50).mean():.1f}% ge75={int((p>=75).sum())}/{len(p)}={100*(p>=75).mean():.1f}% "
          f"lt50={int((p<50).sum())}/{len(p)}={100*(p<50).mean():.1f}% "
          f"buckets[<25,25-50,50-75,75-90,>=90]={bk} bucket_shares%={[round(100*b/len(p),1) for b in bk]} "
          f"px_mean={np.mean([r['px'] for r in recs]):.1f} diff_vs_month_mean_avg={np.mean([r['diff_vs_month_mean'] for r in recs]):+.1f} "
          f"months_with_ev={len({r['date'][:7] for r in recs})}")
    return p

print("YEARLY event pctile-in-month composition 2021-26 (2026 Dec pctile on verified 6-day segment)")
year_p = {}
for y in range(2021, 2027):
    year_p[y] = summ(str(y), [r for r in events if r["date"][:4] == str(y)])
summ("ALL_2021-26", events)
summ("2021-23", [r for r in events if r["date"][:4] in ("2021","2022","2023")])
summ("2024-26", [r for r in events if r["date"][:4] in ("2024","2025","2026")])
means = {y: float(year_p[y].mean()) for y in year_p}
print("YEAR_PCTILE_MEANS " + " ".join(f"{y}={means[y]:.1f}(n={len(year_p[y])})" for y in sorted(means)) +
      f" | max_year={max(means,key=means.get)}:{max(means.values()):.1f} min_year={min(means,key=means.get)}:{min(means.values()):.1f} "
      f"spread={max(means.values())-min(means.values()):.1f}pp")
# unweighted mean of yearly means vs event-weighted (2026 has 27/79 events)
print(f"YEAR_MEAN_UNWEIGHTED {np.mean(list(means.values())):.1f} event_weighted_ALL {np.mean([r['pctile'] for r in events]):.1f} "
      f"ev_share_2026={len(ev26)}/{len(events)}={100*len(ev26)/len(events):.1f}%")

print("EVENT_DETAIL date dn px month_n month_px_mean pctile pctile_le ties diff_vs_month_mean exec")
for r in events:
    print(f"EV {r['date']} dn={r['dn']} px={r['px']} month_n={r['month_n']} month_px_mean={r['month_px_mean']:.1f} "
          f"pctile={r['pctile']:.1f} pctile_le={r['pctile_le']:.1f} ties={r['ties']} "
          f"diff={r['diff_vs_month_mean']:+.1f} exec={int(r['exec'])} nb={r['nb']}")
# extremes / ties summary
srt = sorted(events, key=lambda r: r["pctile"])
print("PCTILE_LOWEST5 " + " ".join(f"{r['date']}:{r['pctile']:.1f}(px{r['px']})" for r in srt[:5]))
print("PCTILE_HIGHEST5 " + " ".join(f"{r['date']}:{r['pctile']:.1f}(px{r['px']})" for r in srt[-5:][::-1]))
print(f"TIES events_with_month_tie_at_px={sum(1 for r in events if r['ties']>1)}/{len(events)} "
      f"max_ties={max(r['ties'] for r in events)} pctile_le_minus_pctile_mean={np.mean([r['pctile_le']-r['pctile'] for r in events]):.1f}pp")
print("NOTE pctile is within-month rank only: a high pctile in a low-px month can still be low px in absolute terms; cross-year px levels not comparable via pctile")
print("NOTE yearly n small in 2023 (n=2) and 2025 (n=7): yearly mean/med are few-event bookkeeping, not stable estimates; cause unverified")

# P2 executed-layer reconciliation (989/984 verbatim)
ex = [r for r in events if r["exec"]]
for c in COSTS:
    eq, curve, ui = 1.0, np.ones(e-S+1), 0
    exits = [(r["t"]+5, r["gross"]) for r in ex]
    for t in range(S, e+1):
        while ui < len(exits) and exits[ui][0] == t: eq *= 1+exits[ui][1]-c; ui += 1
        curve[t-S] = eq
    mdd = float((curve/np.maximum.accumulate(curve)-1).min())
    print(f"EXEC cost={c} term={curve[-1]:.4f} mdd={mdd:.4f} n={len(ex)}")
    if c == 0.005: curve05 = curve
dd = np.array(days[S:e+1])
seg1 = curve05[[i for i,x in enumerate(dd) if x <= "2023-12-31"][-1]]
print(f"SEG05 2021-23={seg1:.4f} 2024-26_ratio={curve05[-1]/seg1:.4f}")
yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dd])[0]
    yr[y] = round(float(curve05[idx[-1]]/(curve05[max(idx[0]-1,0)] if y > 2021 else 1.0)), 4)
print(f"YEARLY05_exec_curve={yr}")
print("YEAR_EVENTS " + " ".join(f"{y}={sum(r['date'][:4]==str(y) for r in events)}" for y in range(2021,2027)))
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
bl = np.concatenate([[1.0], np.cumsum(np.log1p(mret[S+1:e+1]))]); bl = np.exp(bl)
# NOTE: 989 used cumprod form; recompute identically to avoid drift
bl = np.concatenate([[1.0], np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH term={bl[-1]:.4f} mdd={float((bl/np.maximum.accumulate(bl)-1).min()):.4f}")
def wk(v):
    lr = np.diff(np.log(np.maximum(v,1e-12))); out = {}
    for i, ds in enumerate(dd[1:]):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; out[k] = out.get(k,0)+lr[i]
    return out
a, b = wk(curve05), wk(bl); keys = sorted(set(a) & set(b))
av = np.array([a[k] for k in keys]); df_ = np.array([a[k]-b[k] for k in keys])
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av,0).statistic:.3f} t_vs_bench={stats.ttest_1samp(df_,0).statistic:.3f}")
print("TRIALS=1 descriptive yearly within-month pctile composition only, no rule/filter/search; cause unverified")
print("DONE")
