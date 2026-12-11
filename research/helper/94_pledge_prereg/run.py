#!/usr/bin/env python3
"""HELPER_TODO #94: 81 pledge exclusion prereg re-check, ONE cell only.

Pre-declared (frozen before running, from HELPER_TODO #94 text):
 62 baseline frozen (D+gate lag1: cold mask r20p>0.6/amtp<=0.2/offp<=0.2,
 K=8, hold10, T+1 close buy, MA20 gate, PIT isST, price>=3, nhist>=120),
 only change = exclude total pledge ratio >30% (company level, 81 caliber).
 Cost 0.5% primary (0.25/1% sensitivity columns, same sims).
 Pass rule: BOTH out-of-sample samples (2018-2020 AND paper period from
 2026-12-14) must show max-drawdown not worse than baseline AND terminal
 median diff >= 0; only then candidate for exclusion list, else permanently
 excluded from final rules. Paper period has not started at run time
 (2026-12-11): that half is 未核实/待判, cannot tick the item early.
 If the 2018-2020 half already fails either leg, verdict = veto (permanent),
 paper half moot.
 No threshold scan: exactly 1 cell (>30) vs baseline. Trial count printed.
Data: 9y panel cache_full5_9y + bs_aligned_9y (90 caliber, baostock-aligned
 cache; survivorship bias optimistic, magnitude 未核实). Pledge: Eastmoney
 RPT_CSDC_LIST monthly last snapshot 2017-12..2020-12, PIT usable snap+7d,
 ffill<=45d, absent=0 (81 caliber; publication lag & absent=0 未核实).
"""
import json, os, datetime as dt, urllib.parse, urllib.request, time
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(OUT, "pledge_cache_2018.csv")

d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA 9y: T={T} N={N} days {days[0]}..{days[-1]}")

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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
code6 = [x[-6:] for x in syms]; col_of = {c: i for i, c in enumerate(code6)}
ord_days = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
def widx(start, end):
    return days.index(next(x for x in days if x >= start)), max(i for i, x in enumerate(days) if x <= end)

# ---------- pledge 2017-12..2020-12 (81 caliber) ----------
def em_get(params):
    url = "https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if r.status in (403, 429): raise RuntimeError(f"HTTP {r.status} stop")
                return json.loads(r.read())
        except (TimeoutError, ConnectionError, OSError):
            if attempt == 2: raise
            time.sleep(3)

if os.path.exists(CACHE):
    pl = pd.read_csv(CACHE, dtype={"SECURITY_CODE": str})
    print(f"PLEDGE_CACHE rows={len(pl)}")
else:
    dates, page = [], 1
    while True:
        dd = em_get({"reportName": "RPT_CSDC_STATISTICS", "columns": "ALL",
                     "sortColumns": "TRADE_DATE", "sortTypes": "-1", "pageSize": "500",
                     "pageNumber": str(page), "source": "WEB", "client": "WEB"})
        dates += [x["TRADE_DATE"][:10] for x in dd["result"]["data"]]
        if page >= dd["result"]["pages"]: break
        page += 1; time.sleep(0.35)
    dates = sorted(set(dates))
    snap = {}
    for x in dates:
        if "2017-12" <= x[:7] <= "2020-12": snap[x[:7]] = x
    snap_dates = [snap[k] for k in sorted(snap)]
    print(f"CSDC_DATES n={len(dates)} {dates[0]}..{dates[-1]} SNAPSHOTS n={len(snap_dates)} {snap_dates[0]}..{snap_dates[-1]}")
    partial = os.path.join(OUT, "pledge_cache_partial.csv")
    rows, done = [], set()
    if os.path.exists(partial):
        pdf = pd.read_csv(partial, dtype={"SECURITY_CODE": str})
        rows = pdf.to_dict("records"); done = set(pdf.TRADE_DATE.astype(str).str[:10])
        print(f"RESUME partial snaps={len(done)} rows={len(rows)}")
    for sd in snap_dates:
        if sd in done: continue
        page = 1; snap_rows = []
        while True:
            dd = em_get({"reportName": "RPT_CSDC_LIST", "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,PLEDGE_RATIO,PLEDGE_DEAL_NUM",
                         "filter": f"(TRADE_DATE='{sd}')", "sortColumns": "PLEDGE_RATIO",
                         "sortTypes": "-1", "pageSize": "5000", "pageNumber": str(page),
                         "source": "WEB", "client": "WEB"})
            if not dd.get("result"): raise RuntimeError(f"no result {sd}: {dd.get('message')}")
            snap_rows += dd["result"]["data"]
            if page >= dd["result"]["pages"]: break
            page += 1; time.sleep(0.35)
        rows += snap_rows
        pd.DataFrame(rows)[["SECURITY_CODE","SECURITY_NAME_ABBR","TRADE_DATE","PLEDGE_RATIO","PLEDGE_DEAL_NUM"]].to_csv(partial, index=False)
        print(f"FETCH {sd} snap_rows={len(snap_rows)} cum_rows={len(rows)}", flush=True)
        time.sleep(0.35)
    pl = pd.DataFrame(rows)[["SECURITY_CODE", "SECURITY_NAME_ABBR", "TRADE_DATE", "PLEDGE_RATIO", "PLEDGE_DEAL_NUM"]]
    pl.to_csv(CACHE, index=False)
    print(f"PLEDGE_FETCHED rows={len(pl)}")
pl["code6"] = pl.SECURITY_CODE.astype(str).str.zfill(6)
pl["snap"] = pl.TRADE_DATE.astype(str).str[:10]
pl["ratio"] = pd.to_numeric(pl.PLEDGE_RATIO, errors="coerce")
print(f"FUNNEL pledge_rows={len(pl)} snaps={pl.snap.nunique()} {pl.snap.min()}..{pl.snap.max()} "
      f"rows_per_snap_med={int(pl.groupby('snap').size().median())} ratio_med={pl.ratio.median():.2f} "
      f"share_gt10={float((pl.ratio>10).mean()):.4f} share_gt30={float((pl.ratio>30).mean()):.4f} share_gt50={float((pl.ratio>50).mean()):.4f}")
plm = pl[pl.code6.str.startswith(("600","601","603","605","000","001","002","003"))]
print(f"FUNNEL main_board_rows={len(plm)} codes={plm.code6.nunique()}")

RATIO = np.full((T, N), np.nan)
for sd in sorted(pl.snap.unique()):
    usable = dt.date.fromisoformat(sd).toordinal() + 7
    t0 = int(np.searchsorted(ord_days, usable))
    t1 = int(np.searchsorted(ord_days, usable + 45, side="right")) - 1
    if t0 >= T: continue
    t1 = min(t1, T - 1)
    g = plm[plm.snap == sd]
    vals = np.zeros(N)
    for code, rv in zip(g.code6, g.ratio):
        j = col_of.get(code)
        if j is not None and np.isfinite(rv): vals[j] = rv
    RATIO[t0:t1+1] = vals
known = np.isfinite(RATIO)
s, e = widx("2018-01-02", "2020-12-31")
print(f"PIT known_cells_window={int(known[s:e+1].sum())}/{(e-s+1)*N} first_known_day={days[int(np.where(known.any(1))[0][0])]}")
R0 = np.where(known, RATIO, 0.0)
cw = mask[s:e+1]
print(f"TIER cold 2018-20: cand={int(cw.sum())} per_day={cw.sum()/(e-s+1):.2f} "
      f"gt30_share={float((R0[s:e+1][cw]>30).mean()):.4f} gt10_share={float((R0[s:e+1][cw]>10).mean()):.4f} eq0_share={float((R0[s:e+1][cw]==0).mean()):.4f}")
for y in (2018, 2019, 2020):
    tt = [t for t in range(s, e+1) if days[t][:4] == str(y)]; c_ = mask[tt]
    if c_.sum():
        print(f"TIER {y}: cold_cand={int(c_.sum())} per_day={c_.sum()/len(tt):.1f} gt30_share={float((R0[tt][c_]>30).mean()):.4f} eq0_share={float((R0[tt][c_]==0).mean()):.4f}")

# ---------- engine (90 cold_run verbatim shape) ----------
def cold_run(mask_=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01),
             start="2018-01-02", end="2020-12-31", nsim=30, curve=False, collect=False):
    mask_ = mask if mask_ is None else mask_
    s0, e0 = widx(start, end)
    cands = {}
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r),
                                   ratio=float(R0[ent[j]-1, i])))
                    hold[j] = -1
            if t < e0 and t in cands:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + (P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect: trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, s=s0, e=e0, trades=trades,
               cand_days=len(cands), first_cand=days[min(cands)] if cands else None,
               gate_share=float(np.mean(above[s0:e0+1])))
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]
    return dict(med=round(float(np.median(f)),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4), mdd_med=round(float(np.median(md)),4),
                ntr=int(np.median(o["ntr"])))
def bench(start, end):
    s0, e0 = widx(start, end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), ndays=e0-s0+1)
def weekly_from_curve(vals, s0, e0):
    dd = days[s0:e0+1]; lr = np.diff(np.log(np.maximum(vals, 1e-12))); wk = {}
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
    return wk
def ew_weekly(s0, e0):
    wk = {}; dd = days[s0:e0+1]
    for i, dstr in enumerate(dd[1:]):
        k = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+mret[s0+1+i]
    return wk
def t_of(diff):
    if len(diff) < 3 or diff.std(ddof=1) == 0: return dict(n_weeks=len(diff), t=None)
    t, p = stats.ttest_1samp(diff, 0)
    return dict(n_weeks=len(diff), mean_wk_excess=round(float(diff.mean()),5),
                t=round(float(t),3), p=round(float(p),4))
def weekly_t(o, other=None, ci=1):
    A = weekly_from_curve(np.median(o["curves"][:, :, ci], axis=0), o["s"], o["e"])
    B = ew_weekly(o["s"], o["e"]) if other is None else weekly_from_curve(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    ks = sorted(set(A) & set(B))
    return t_of(np.array([A[k]-B[k] for k in ks]))

ARMS = {"BASE": dict(), "EXCL30": dict(mask_=mask & (R0 <= 30))}
WINDOWS = [("2018-2020", "2018-01-02", "2020-12-31"), ("2018", "2018-01-02", "2018-12-31"),
           ("2019", "2019-01-01", "2019-12-31"), ("2020", "2020-01-01", "2020-12-31")]
RES = {}; runs_main = {}
for name, st, en in WINDOWS:
    rec = dict(bench_ew=bench(st, en))
    for tag, kw in ARMS.items():
        o = cold_run(start=st, end=en, curve=True, collect=(name == "2018-2020"), **kw)
        if name == "2018-2020": runs_main[tag] = o
        rec[tag] = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
        rec[tag]["weekly_t_vs_ew"] = weekly_t(o, ci=1)
        rec[tag]["first_cand"] = o["first_cand"]; rec[tag]["gate_share"] = round(o["gate_share"], 4)
        rec[tag]["slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()), 4)
    RES[name] = rec
    print(f"WINDOW {name}: bench={rec['bench_ew']} BASE={rec['BASE']} EXCL30={rec['EXCL30']}", flush=True)

# paired-seed diff + weekly t EXCL vs BASE (primary window, 0.5%)
b, x = runs_main["BASE"], runs_main["EXCL30"]
diff_fin = x["fin"][:, 1] - b["fin"][:, 1]
diff_mdd = x["mdd"][:, 1] - b["mdd"][:, 1]
paired = dict(fin_diff_med=round(float(np.median(diff_fin)),4),
              fin_diff_p10=round(float(np.percentile(diff_fin,10)),4),
              fin_diff_p90=round(float(np.percentile(diff_fin,90)),4),
              fin_diff_share_nonneg=round(float((diff_fin >= 0).mean()),4),
              mdd_diff_med=round(float(np.median(diff_mdd)),4),
              mdd_diff_share_nonneg=round(float((diff_mdd >= 0).mean()),4),
              weekly_t_excl_vs_base=weekly_t(x, other=b))
print(f"PAIRED 2018-2020 0.5%: {paired}")

rc = cold_run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig 2018-2020: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_t(b, other=rc)} weekly_t_excl_vs_random={weekly_t(x, other=rc)}")

# event layer: BASE trades by >30 or not
trb = pd.DataFrame(b["trades"])
for nm, cond in [(">30", trb.ratio > 30), ("<=30", trb.ratio <= 30)]:
    g = trb[cond]
    if len(g): print(f"BASE-TIER {nm}: n={len(g)} share={len(g)/len(trb):.4f} mean_net05={float((g.r-0.005).mean()):.5f} med_net05={float((g.r-0.005).median()):.5f} win={float(((g.r-0.005)>0).mean()):.4f}")
trb.assign(entry_day=[days[t] for t in trb.ent], exit_day=[days[t] for t in trb.ex],
           code=[code6[i] for i in trb.i]).to_csv(f"{OUT}/trades_BASE_2018-2020.csv", index=False)
trx = pd.DataFrame(x["trades"])
trx.assign(entry_day=[days[t] for t in trx.ent], exit_day=[days[t] for t in trx.ex],
           code=[code6[i] for i in trx.i]).to_csv(f"{OUT}/trades_EXCL30_2018-2020.csv", index=False)
for tag, tr in (("BASE", trb), ("EXCL30", trx)):
    t0 = tr[tr.seed == 0].copy(); t0["code"] = [code6[i] for i in t0.i]
    t0["entry_day"] = [days[t] for t in t0.ent]
    print(f"BEST5 {tag} seed0: " + " | ".join(f"{r.entry_day} {r.code} ratio{r.ratio:.2f} r{r.r:.4f}" for r in t0.nlargest(5, 'r').itertuples()))
    print(f"WORST5 {tag} seed0: " + " | ".join(f"{r.entry_day} {r.code} ratio{r.ratio:.2f} r{r.r:.4f}" for r in t0.nsmallest(5, 'r').itertuples()))

# breakeven cost (same arms, grid sims)
grid = tuple(round(0.001*i, 4) for i in range(0, 31))
def breakeven(kw):
    o = cold_run(costs=grid, **kw)
    vals = np.array([np.median(o["fin"][:, ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(1-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
be = {tag: breakeven(kw) for tag, kw in ARMS.items()}
print(f"BREAKEVEN 2018-2020 med=1 at cost: {be}")

# pre-declared judgement, 2018-2020 half
bm, xm = RES["2018-2020"]["BASE"]["cost0.005"], RES["2018-2020"]["EXCL30"]["cost0.005"]
leg_fin = xm["med"] - bm["med"] >= 0
leg_mdd = xm["mdd_med"] >= bm["mdd_med"]
print(f"JUDGE 2018-2020 half: fin_med BASE={bm['med']} EXCL30={xm['med']} diff={round(xm['med']-bm['med'],4)} leg_fin_nonneg={leg_fin}; "
      f"mdd_med BASE={bm['mdd_med']} EXCL30={xm['mdd_med']} diff={round(xm['mdd_med']-bm['mdd_med'],4)} leg_mdd_notworse={leg_mdd}; half_pass={leg_fin and leg_mdd}")
print("JUDGE paper half: NOT STARTED (from 2026-12-14), 未核实/待判 -- cannot tick item on 2018-2020 alone")
print(f"CROSSCHECK_90 base_2018-2020_med005={bm['med']} (90: 1.0315) mdd={bm['mdd_med']} (90: -0.2142)")
print("TRIALS: 1 cell only (EXCL30 vs BASE), no threshold scan; 2 arms x 3 costs same sims + 1 random control + breakeven grid same arms; yearly windows re-slices; cold definition inherited ~15000-set prior (62), pledge tier from 81 (8 arms in-sample)")
json.dump(dict(RES=RES, paired=paired, breakeven=be,
               judge=dict(leg_fin=bool(leg_fin), leg_mdd=bool(leg_mdd))),
          open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
pd.DataFrame([{"window": w, "arm": a, "med_025": RES[w][a]["cost0.0025"]["med"],
               "med_05": RES[w][a]["cost0.005"]["med"], "p10_05": RES[w][a]["cost0.005"]["p10"],
               "p90_05": RES[w][a]["cost0.005"]["p90"], "med_10": RES[w][a]["cost0.01"]["med"],
               "mdd_05": RES[w][a]["cost0.005"]["mdd_med"], "ntr": RES[w][a]["cost0.005"]["ntr"]}
              for w in RES for a in ARMS]).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
