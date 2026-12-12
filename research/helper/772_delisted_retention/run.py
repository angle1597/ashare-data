#!/usr/bin/env python3
"""772 delisted-sample retention audit. Paper only, no orders, no parameter search.

Question: are stocks that disappear mid-panel (delisted) retained in
cache_full5_v2+bs_aligned_v2, and is their final crash segment (last 60/20/5
trading days) correctly included in the equal-weight benchmark, W4 and the
frozen cold pool? What is the upper bound if a post-last-trade residual
(suspension -> delisting / OTC) is missing?

Definitions (stated, not tuned):
- traded[t,i] = finite close & volume>0. last[i] = last traded panel day.
- gone60: ever traded, terminal gap (panel_end-last) >= 60 trading days.
- D175 (delisted in panel): meta.csv status=0 & ever traded in panel.
  meta.csv is a snapshot (build date not in file, unverified); status/outDate
  used only to label, never as point-in-time signal.
- Pre-disappearance return rk = Cf[last]/Cf[last-k]-1 (panel calendar,
  Cf forward-filled; also traded-day version). Rc = daily return with
  |R|>0.25 zeroed (770 caliber).
- EW770: main & traded & ~bad, daily mean Rc (770 bench). EW761: main &
  valid[t] & ~isST[t-1] & Cf[t-1]>=3 (761 bench). Window 2021-01-04..
  2026-11-30 unless stated.
- W4: 761 exact (LU t-1, no LU t-2, non-ST t-1, close>=3, rp60<=0.5,
  entry open in [0.96,0.97]x prev close, sell next-day close deferred past
  suspension/limit-down, 10k 100-share lot, 30 seeds, cost 0.5%).
- Cold: frozen cold_A as in 770 drop-earnings cell (elig traded/nhist>=120/
  Cf>=3/~isST/bad60=0; pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2;
  EW>MA20 gate on signal day; buy t close, 8 slots, hold 10d, defer past
  limit-down/suspension, forced sell at window end; 30 seeds).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz, ~/workspace/18w-work/
bs_aligned_v2.npz, data/meta.csv, data/daily_bs.parquet (code-set probe).
"""
import os, sys, collections, datetime as dt
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL cache_full5_v2+bs_aligned_v2 T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"MAIN all_main={bool(main.all())} n_main={int(main.sum())}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)

first = np.full(N, -1); last = np.full(N, -1); ntraded = traded.sum(0)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): first[i], last[i] = idx[0], idx[-1]
ever = last >= 0; gap = np.where(ever, (T-1)-last, 9999)
alive = ever & (last == T-1); gone = ever & (last < T-1)
gone60 = gone & (gap >= 60); gone_lt60 = gone & (gap < 60); never = ~ever
print(f"FUNNEL universe={N} ever_traded={int(ever.sum())} alive_at_end={int(alive.sum())} "
      f"gone={int(gone.sum())} gone60={int(gone60.sum())} gone_lt60={int(gone_lt60.sum())} never_traded={int(never.sum())} "
      f"never_finite={int((~np.isfinite(C).any(0)).sum())} finite_but_never_traded={int((never & np.isfinite(C).any(0)).sum())}")
print("GAP_BUCKETS gone " + " ".join(
    f"{a}-{b}:{int((gone & (gap>=a) & (gap<=b)).sum())}" for a, b in [(1,4),(5,19),(20,59),(60,119),(120,249),(250,9998)]))
print("GONE_LAST_YEAR " + str(dict(sorted(collections.Counter(days[last[i]][:4] for i in np.where(gone)[0]).items()))))
print("GONE60_LAST_YEAR " + str(dict(sorted(collections.Counter(days[last[i]][:4] for i in np.where(gone60)[0]).items()))))
# internal resumed gaps: suspension precedent inside panel
ev20 = ev60 = st20 = st60 = 0; maxgap = np.zeros(N, int)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx) < 2: continue
    g = np.diff(idx) - 1; maxgap[i] = g.max()
    ev20 += int((g >= 20).sum()); ev60 += int((g >= 60).sum())
    st20 += bool((g >= 20).any()); st60 += bool((g >= 60).any())
print(f"INTERNAL_RESUMED_GAPS ge20_events={ev20} ge20_stocks={st20} ge60_events={ev60} ge60_stocks={st60} "
      f"max_internal_gap={int(maxgap.max())} stocks_maxgap_ge120={int((maxgap>=120).sum())}")

# ---------- meta.csv reconciliation ----------
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str).fillna("")
meta["c"] = meta.code.str.replace(".", "", regex=False)
mm = meta.set_index("c")
print(f"META rows={len(meta)} status1={int((meta.status=='1').sum())} status0={int((meta.status=='0').sum())} "
      f"outDate_nonempty={int((meta.outDate!='').sum())} outDate_range={meta.loc[meta.outDate!='','outDate'].min()}..{meta.loc[meta.outDate!='','outDate'].max()} "
      f"meta_in_panel={int(meta.c.isin(syms).sum())} panel_not_in_meta={int(sum(s not in mm.index for s in syms))}")
def meta_of(i):
    return mm.loc[syms[i]] if syms[i] in mm.index else None
for nm, m in [("alive", alive), ("gone60", gone60), ("gone_lt60", gone_lt60), ("never", never)]:
    idx = np.where(m)[0]
    st = collections.Counter((meta_of(i).status if meta_of(i) is not None else "notinmeta") for i in idx)
    od = sum(1 for i in idx if meta_of(i) is not None and meta_of(i).outDate != "")
    print(f"META_CAT {nm} n={len(idx)} status={dict(st)} outDate={od}")
D = np.array([bool(ever[i] and meta_of(i) is not None and meta_of(i).status == "0") for i in range(N)])
print(f"DELISTED_IN_PANEL D175 n={int(D.sum())} (gone60&status0={int((gone60 & D).sum())} gone_lt60&status0={int((gone_lt60 & D).sum())}) "
      f"status1_gone_lt60={int((gone_lt60 & ~D).sum())}")
for i in np.where(gone_lt60)[0]:
    r = meta_of(i)
    print(f" GONE_LT60 {syms[i]} last={days[last[i]]} gap={int(gap[i])} status={r.status if r is not None else 'NA'} "
          f"outDate={r.outDate if r is not None else 'NA'} name={r['name'] if r is not None else 'NA'}")
diffs = [ (dt.date.fromisoformat(meta_of(i).outDate) - dt.date.fromisoformat(days[last[i]])).days
          for i in np.where(D)[0] if meta_of(i).outDate != "" ]
diffs = np.array(diffs, float)
print(f"OUTDATE_MINUS_LASTTRADE_CALDAYS D n={len(diffs)} median={np.median(diffs):.1f} p25={np.percentile(diffs,25):.1f} "
      f"p75={np.percentile(diffs,75):.1f} min={diffs.min():.0f} max={diffs.max():.0f} mean={diffs.mean():.2f}")
nev_meta = [i for i in np.where(never)[0] if meta_of(i) is not None]
print(f"NEVER_META n={len(nev_meta)} status0={sum(meta_of(i).status=='0' for i in nev_meta)} "
      f"outDate_range={min(meta_of(i).outDate for i in nev_meta)}..{max(meta_of(i).outDate for i in nev_meta)} "
      f"finite_cells_gt0={[(syms[i], int(np.isfinite(C[:,i]).sum())) for i in nev_meta if np.isfinite(C[:,i]).any()]}")

# ---------- daily_bs.parquet code-set probe ----------
pq = pd.read_parquet(f"{W}/data/daily_bs.parquet",
                     columns=["date", "code", "close", "volume", "tradestatus", "isST"])
pq["c"] = pq.code.str.replace(".", "", regex=False); pq["ds"] = pq.date.astype(str).str[:10]
print(f"PARQUET rows={len(pq)} codes={pq.c.nunique()} date={pq.ds.min()}..{pq.ds.max()} "
      f"tradestatus1={int((pq.tradestatus==1).sum())} tradestatus0={int((pq.tradestatus==0).sum())} "
      f"codes_not_in_panel={len(set(pq.c)-set(syms))} panel_not_in_parquet={len(set(syms)-set(pq.c))}")
act = pq[(pq.tradestatus == 1) & (pq.volume > 0)]
lastact = act.groupby("c").ds.max(); lastrow = pq.groupby("c").ds.max()
gone_idx = np.where(gone)[0]
eq = sum(1 for i in gone_idx if lastact.get(syms[i], "") == days[last[i]])
gt = [(syms[i], days[last[i]], lastact.get(syms[i], "")) for i in gone_idx if lastact.get(syms[i], "") > days[last[i]]]
print(f"PARQUET_GONE last_active_eq_panel_last={eq}/{len(gone_idx)} last_active_gt_panel_last={gt}")
panel_last_map = {syms[i]: days[last[i]] for i in gone_idx}
after = pq[pq.c.isin(panel_last_map) & (pq.ds > pq.c.map(panel_last_map))]
print(f"PARQUET_AFTER_PANEL_LAST rows={len(after)} codes={after.c.nunique()} tradestatus0={int((after.tradestatus==0).sum())} "
      f"tradestatus1_vol_gt0={int(((after.tradestatus==1)&(after.volume>0)).sum())} close_flat_share="
      f"{float((after.close==after.groupby('c').close.transform('first')).mean()):.4f}")
nev_pq = [syms[i] for i in np.where(never)[0] if syms[i] in set(pq.c)]
print(f"PARQUET_NEVER in_parquet={len(nev_pq)} last_active_max={max(lastact[s] for s in nev_pq)} "
      f"last_active_ge_panel_start={sum(lastact[s] >= days[0] for s in nev_pq)}")
del pq, act, after

# ---------- pre-disappearance returns ----------
def dist(nm, x):
    x = np.array([v for v in x if np.isfinite(v)], float)
    if len(x) == 0: print(f"DIST {nm} n=0"); return x
    print(f"DIST {nm} n={len(x)} mean={x.mean():+.4f} median={np.median(x):+.4f} p10={np.percentile(x,10):+.4f} "
          f"p25={np.percentile(x,25):+.4f} p75={np.percentile(x,75):+.4f} p90={np.percentile(x,90):+.4f} "
          f"min={x.min():+.4f} max={x.max():+.4f} share_neg={np.mean(x<0):.4f} share_lt_m30={np.mean(x<-0.30):.4f} "
          f"share_lt_m50={np.mean(x<-0.50):.4f} share_pos={np.mean(x>0):.4f}")
    return x
def rk(i, k, traded_days=False):
    if traded_days:
        idx = np.where(traded[:, i])[0]
        if len(idx) <= k: return np.nan
        return C[idx[-1], i]/C[idx[-1-k], i] - 1
    if last[i] - k < 0 or not np.isfinite(Cf[last[i]-k, i]): return np.nan
    return Cf[last[i], i]/Cf[last[i]-k, i] - 1
for nm, m in [("D175", D), ("gone60", gone60)]:
    idx = np.where(m)[0]
    for k in (60, 20, 5, 1):
        dist(f"{nm}_r{k}_cal", [rk(i, k) for i in idx])
    for k in (60, 20, 5):
        dist(f"{nm}_r{k}_tradeddays", [rk(i, k, True) for i in idx])
    lp = np.array([Cf[last[i], i] for i in idx])
    print(f"LASTPRICE {nm} median={np.median(lp):.4f} lt1={int((lp<1).sum())} 1to3={int(((lp>=1)&(lp<3)).sum())} "
          f"ge3={int((lp>=3).sum())} isST_at_last={int(sum(ISST[last[i], i] for i in idx))} "
          f"name_has_tui={int(sum('退' in meta_of(i)['name'] for i in idx))} "
          f"dn_sealed_at_last={int(sum(dnS[last[i], i] for i in idx))} lu_sealed_at_last={int(sum(luS[last[i], i] for i in idx))}")
    # down-limit streak ending at last (R<=-0.048 approx, covers ST 5% and main 10%)
    streaks = []
    for i in idx:
        s = 0; t = last[i]
        while t >= 0 and traded[t, i] and R[t, i] <= -0.048:
            s += 1; t -= 1
        streaks.append(s)
    streaks = np.array(streaks)
    print(f"DOWNSTREAK {nm} median={np.median(streaks):.1f} ge3={int((streaks>=3).sum())} ge5={int((streaks>=5).sum())} max={int(streaks.max())}")
# matched same-day cross-section median r60 (traded main) excess for D
r60mat = np.full_like(C, np.nan); r60mat[60:] = Cf[60:]/Cf[:-60] - 1
med60 = np.array([np.nanmedian(r60mat[t, traded[t] & main]) if (traded[t] & main).any() else np.nan for t in range(T)])
dist("D175_r60_excess_vs_sameday_median", [rk(i, 60) - med60[last[i]] for i in np.where(D)[0]])
print(f"R60_MISSING D175 n_missing={int(sum(not np.isfinite(rk(i,60)) for i in np.where(D)[0]))} "
      f"(Cf[last-60] NaN: listed/suspended history <60 panel days before last trade)")
dist("ALIVE_r60_to_panel_end", [Cf[T-1, i]/Cf[T-61, i]-1 for i in np.where(alive)[0]])
for y in range(2021, 2027):
    idx = [i for i in np.where(D)[0] if days[last[i]][:4] == str(y)]
    if idx: dist(f"D175_r60_lastyear{y}", [rk(i, 60) for i in idx])
for nm, sel in [("ST_at_last", lambda i: ISST[last[i], i]), ("nonST_at_last", lambda i: not ISST[last[i], i]),
                ("lastprice_lt3", lambda i: Cf[last[i], i] < 3), ("lastprice_ge3", lambda i: Cf[last[i], i] >= 3)]:
    idx = [i for i in np.where(D)[0] if sel(i)]
    dist(f"D175_r60_{nm}", [rk(i, 60) for i in idx])

# ---------- EW benchmarks: holding, contribution, residual bound ----------
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
yrs = np.array([int(x[:4]) for x in days])
valid = np.isfinite(C) & ~bad
def ew_series(kind, excl=None):
    out = np.zeros(T); nn = np.zeros(T, int); contribD = np.zeros(T)
    for t in range(T):
        if kind == "ew770": m = main & traded[t] & ~bad[t]
        else: m = main & valid[t] & (~ISST[t-1] if t > 0 else True) & (Cf[t-1] >= 3 if t > 0 else True)
        if excl is not None: m = m & ~excl
        nn[t] = int(m.sum())
        if nn[t]: out[t] = Rc[t, m].mean()
        md = m & D
        if nn[t] and md.any(): contribD[t] = Rc[t, md].sum()/nn[t]
    return out, nn, contribD
for kind in ("ew770", "ew761"):
    ew, nn, contribD = ew_series(kind)
    ew_x, _, _ = ew_series(kind, excl=D)
    term = float(np.prod(1+ew[s0:e0+1])); term_x = float(np.prod(1+ew_x[s0:e0+1]))
    lvl = np.cumprod(1+ew[s0:e0+1]); mdd = float(np.min(lvl/np.maximum.accumulate(lvl)-1))
    seg1 = float(np.prod(1+ew[s0:e0+1][yrs[s0:e0+1] <= 2023])); seg2 = float(np.prod(1+ew[s0:e0+1][yrs[s0:e0+1] >= 2024]))
    yr = {int(y): round(float(np.prod(1+ew[s0:e0+1][yrs[s0:e0+1] == y])), 4) for y in range(2021, 2027)}
    # D inclusion: ever in set during window, last inclusion vs last trade
    incl_last_gap = []
    for i in np.where(D)[0]:
        if kind == "ew770": m = main[i] & traded[:, i] & ~bad[:, i]
        else:
            m = np.zeros(T, bool); m[1:] = main[i] & valid[1:, i] & ~ISST[:-1, i] & (Cf[:-1, i] >= 3)
        ii = np.where(m & (np.arange(T) >= s0) & (np.arange(T) <= e0))[0]
        if len(ii): incl_last_gap.append(int(last[i] - ii[-1]))
    wsum = float(sum(1.0/nn[last[i]] for i in np.where(D)[0] if s0 <= last[i] <= e0 and nn[last[i]] > 0))
    # residual only owed if still in EW set on last traded day
    def in_set_at_last(i):
        t = last[i]
        if kind == "ew770": return bool(main[i] and traded[t, i] and not bad[t, i])
        return bool(t > 0 and main[i] and valid[t, i] and not ISST[t-1, i] and Cf[t-1, i] >= 3)
    d_in = [i for i in np.where(D)[0] if s0 <= last[i] <= e0 and in_set_at_last(i)]
    wsum_in = float(sum(1.0/nn[last[i]] for i in d_in))
    wsum60 = float(sum(1.0/nn[last[i]] for i in np.where(gone60)[0] if s0 <= last[i] <= e0 and nn[last[i]] > 0))
    cD = float(contribD[s0:e0+1].sum())
    cD60 = 0.0
    for i in np.where(D)[0]:
        for t in range(max(s0, last[i]-59), min(e0, last[i])+1):
            if kind == "ew770": m = main[i] and traded[t, i] and not bad[t, i]
            else: m = t > 0 and main[i] and valid[t, i] and not ISST[t-1, i] and Cf[t-1, i] >= 3
            if m and nn[t]: cD60 += Rc[t, i]/nn[t]
    print(f"EW {kind} window={days[s0]}..{days[e0]} term={term:.4f} mdd={mdd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} yr={yr} "
          f"n_median={int(np.median(nn[s0:e0+1]))}")
    print(f"EW_D {kind} exclD_lookahead_term={term_x:.4f} ratio_incl_over_excl={term/term_x:.4f} "
          f"D_ever_included={len(incl_last_gap)}/{int(D.sum())} lastincl_gap_tradedays_median={np.median(incl_last_gap) if incl_last_gap else float('nan'):.1f} "
          f"p90={np.percentile(incl_last_gap,90) if incl_last_gap else float('nan'):.1f} max={max(incl_last_gap) if incl_last_gap else -1} "
          f"contribD_arith_sum={cD:+.4f} contribD_last60d_sum={cD60:+.4f}")
    print(f"EW_RESIDUAL_BOUND {kind} sum_1_over_n_at_last_D_all={wsum:.4f} gone60={wsum60:.4f} "
          f"D_in_set_at_last={len(d_in)} sum_1_over_n_included={wsum_in:.4f} "
          f"term_multiplier_if_residual_m30={np.exp(-0.30*wsum_in):.4f} m50={np.exp(-0.50*wsum_in):.4f} m100={np.exp(-1.00*wsum_in):.4f} "
          f"(approx exp(-X*sum 1/n) over D still in set at last trade, last in window)")

# ---------- W4 (761 exact) ----------
from numpy.lib.stride_tricks import sliding_window_view as sw
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
rp60 = (Cf-L60)/(H60-L60)
LU = valid & (R >= 0.095)
sig = {}; candD = cand_all = 0; candD_stocks = set()
for t in range(s0+1, e0):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    cand_all += len(cand); candD += int(D[cand].sum()); candD_stocks |= set(cand[D[cand]].tolist())
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
def w4_exit(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
ev = []
for en, idxs in sig.items():
    for i in idxs:
        x = w4_exit(en, i)
        ev.append((en, i, x, float(C[x, i]/O[en, i]-1) if x else np.nan))
evD = [e for e in ev if D[e[1]]]
print(f"W4 cand_stockdays={cand_all} cand_D={candD} cand_D_stocks={len(candD_stocks)} signal_days={len(sig)} "
      f"signals={len(ev)} signals_D={len(evD)} signals_D_stocks={len(set(e[1] for e in evD))} "
      f"exit_none_all={sum(e[2] is None for e in ev)} exit_none_D={sum(e[2] is None for e in evD)}")
if evD:
    print("W4_D_EVENTS " + "; ".join(f"{syms[i]} entry={days[en]} exit={days[x] if x else 'NONE'} last={days[last[i]]} "
          f"entry_to_last={int(last[i]-en)} r={r:+.4f}" for en, i, x, r in evD))
evr = np.array([e[3] for e in ev if e[2] is not None])
wk = {}
for en, i, x, r in ev:
    if x is None: continue
    k = dt.date.fromisoformat(days[en]).isocalendar()[:2]; wk.setdefault(k, []).append(r-0.005)
wm = np.array([np.mean(v) for v in wk.values()])
print(f"W4_EVENT n={len(evr)} mean_gross={evr.mean():+.4f} median={np.median(evr):+.4f} weekly_n={len(wm)} "
      f"weekly_t_net0.5={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):+.3f}")
def lot_frac(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100; return sh*p/10000 if sh > 0 else 0.0
terms = []; seed_trades_D = []; seed_ntr = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl = []; free = s0
    for en in sorted(sig):
        if en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = w4_exit(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    eq = 1.0; nD = 0; ntr = 0; free2 = s0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_frac(O[en, i])
        if f <= 0: continue
        r = C[x, i]/O[en, i]-1; eq *= 1+f*(r-0.005); ntr += 1; nD += bool(D[i]); free2 = x+1
    terms.append(eq); seed_trades_D.append(nD); seed_ntr.append(ntr)
terms = np.array(terms)
print(f"W4_SEEDS cost0.5 term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
      f"trades_med={np.median(seed_ntr):.0f} D_trades_per_seed={seed_trades_D} D_trades_total={sum(seed_trades_D)}")

# ---------- Cold frozen cold_A (770 drop-earnings cell) ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & (Cf >= 3)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
mret = np.zeros(T)
for t in range(T):
    m = main & traded[t] & ~bad[t]
    if m.any(): mret[t] = Rc[t, m].mean()
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
cand_sd = int(mask[s0-1:e0].sum()); cand_sd_D = int((mask[s0-1:e0] & D[None, :]).sum())
elig_sd_D = int((elig[s0-1:e0] & D[None, :]).sum())
print(f"COLD_FUNNEL signal_window={days[s0-1]}..{days[e0-1]} elig_stockdays={int(elig[s0-1:e0].sum())} elig_D={elig_sd_D} "
      f"cand_stockdays={cand_sd} cand_D={cand_sd_D} cand_D_stocks={int((mask[s0-1:e0] & D[None,:]).any(0).sum())}")
# last elig/cand day vs last trade for D stocks ever elig in window
gaps_elig = []
for i in np.where(D)[0]:
    ii = np.where(elig[:, i] & (np.arange(T) >= s0-1) & (np.arange(T) < e0))[0]
    if len(ii): gaps_elig.append(int(last[i]-ii[-1]))
print(f"COLD_D_ELIG stocks_ever_elig={len(gaps_elig)}/{int(D.sum())} lastelig_to_lasttrade_median={np.median(gaps_elig) if gaps_elig else float('nan'):.1f} "
      f"p10={np.percentile(gaps_elig,10) if gaps_elig else float('nan'):.1f} min={min(gaps_elig) if gaps_elig else -1}")
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
exec_cand = sum(len(c) for c in cands if c is not None)
exec_cand_D = sum(int(D[c].sum()) for c in cands if c is not None)
print(f"COLD_EXEC_CAND stockdays={exec_cand} D={exec_cand_D}")
costs = np.array([0.0025, 0.005, 0.01])
fin_ = np.zeros((30, 3)); mdd_ = np.zeros((30, 3)); curves = []
seed_D = []; seed_forced = []; seed_exit_after_last = []; seed_ntr = []; cold_D_dist = []
for k in range(30):
    rng = np.random.default_rng(k)
    cap = np.full((8, 3), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
    eq = np.zeros((e0-s0+1, 3)); ntl = nD = nforced = nafter = 0
    for t in range(s0, e0+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                r = P[t, i]/P[ent[j], i]-1
                cap[j] *= (1+r-costs); hold[j] = -1; ntl += 1; nD += bool(D[i])
                if D[i]: cold_D_dist.append(int(last[i]-ent[j]))
                if t == e0 and not traded[t, i]: nforced += 1
                if t > last[i]: nafter += 1
        if t < e0 and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10
        v = cap.copy()
        for j in range(8):
            i = hold[j]
            if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
        eq[t-s0] = v.sum(0)
    fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd_[k] = (eq/pk-1).min(0)
    curves.append(eq[:, 1]); seed_D.append(nD); seed_forced.append(nforced)
    seed_exit_after_last.append(nafter); seed_ntr.append(ntl)
for ci, c in enumerate(costs):
    print(f"COLD_COST {c:.4f} term_med={np.median(fin_[:,ci]):.4f} p10={np.percentile(fin_[:,ci],10):.4f} "
          f"p90={np.percentile(fin_[:,ci],90):.4f} mdd_med={np.median(mdd_[:,ci]):.4f}")
cold_D_dist = np.array(cold_D_dist)
print(f"COLD_D_TRADE_DIST n_seed_trades={len(cold_D_dist)} entry_to_lasttrade_min={int(cold_D_dist.min())} "
      f"p10={np.percentile(cold_D_dist,10):.1f} median={np.median(cold_D_dist):.1f} share_lt60={float(np.mean(cold_D_dist<60)):.4f} share_lt20={float(np.mean(cold_D_dist<20)):.4f}")
print(f"COLD_SEEDS trades_med={np.median(seed_ntr):.0f} D_trades_per_seed={seed_D} D_total={sum(seed_D)} "
      f"forced_exit_untraded_per_seed={seed_forced} exit_after_lasttrade_per_seed={seed_exit_after_last}")
cur = np.array(curves); med = np.median(cur, axis=0); lr = np.diff(np.log(med)); br = mret[s0+1:e0+1]
wk = {}
for i, dd in enumerate(days[s0+1:e0+1]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]
    a, b = wk.get(key, (0.0, 0.0)); wk[key] = (a+lr[i], b+br[i])
keys = sorted(wk); wa = np.array([wk[k][0] for k in keys]); wb = np.array([wk[k][1] for k in keys])
print(f"COLD_WEEKLY n={len(keys)} t_vs_EW770={float(stats.ttest_rel(wa, wb).statistic):+.3f} "
      f"EW770_term_window={float(np.prod(1+mret[s0:e0+1])):.4f}")
print("TRIALS 1 audit, no parameter search; thresholds gap>=60 and residual -30/-50/-100% are stated scenarios, not selected")
print("UNVERIFIED meta snapshot date; delisting cause per stock; post-last-trade OTC residual value; "
      "整理期 identification per stock (parquet tradestatus only); 49 legacy all-NaN codes identity")
