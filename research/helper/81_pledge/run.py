#!/usr/bin/env python3
"""HELPER_TODO #81 pledge-ratio tiers inside cold pool (62-deep D+gate lag1).

Pre-declared (before running):
 Choice: cold-pool internal tiers (not whole-market event study).
 Data: Eastmoney datacenter RPT_CSDC_LIST (CSDC weekly pledge list, akshare
  stock_gpzy_pledge_ratio_em equivalent; akshare not installed). PLEDGE_RATIO =
  pledged shares / total share capital % (company level). NOTE: title says
  major-shareholder pledge; holder-level ratio (pledged/held) needs per-holder
  detail and is NOT what this is -- proxy, flagged 未核实 for holder口径.
  Only companies with pledges are listed; absent => treated 0 (flagged: absence
  could also be missing data, 未核实).
 PIT: monthly snapshot = last CSDC TRADE_DATE of each month 2020-12..2026-11;
  usable only from TRADE_DATE+7 calendar days (publication lag unknown, 未核实,
  7d is a conservative assumption), forward-filled max 45 days, else NaN->0-tier
  only via absent rule after a snapshot exists. Signal day T uses ratio known
  at T (entry T+1 close, lag1 as in 62/74).
 Tiers fixed ex ante: 0 / (0,10] / (10,30] / >30 (total-capital %; >50 tier
  dropped ex ante as near-empty at company level, counted in funnel).
 Mechanism: high pledge => forced-liquidation / governance / refinancing risk,
  overhang in a cold illiquid name (money lost to margin-call sellers);
  counter-mechanism: high pledge => controlling holder motivated to support
  price / restructure. Failure regime: pledge risk already priced in cold
  pool; low-pledge = no sponsor support; crisis years where pledge unwinds
  cascade regardless of tier.
 Arms (62-deep cold mask, K=8, hold10, lag1, gate MA20, 30 seeds):
  BASE      cold random (must reproduce 2.5349 @0.5%)
  PRI0      ratio==0 fill first
  PRI_LE10  ratio<=10 fill first
  EXCL30    cold & ratio<=30
  EXCL10    cold & ratio<=10
  ONLY_GT10 cold & ratio>10 (independent high basket)
  ONLY_GT30 cold & ratio>30 (independent very-high basket)
  PRI_GT10  ratio>10 fill first (contrarian support hypothesis)
"""
import json, os, datetime as dt, urllib.parse, urllib.request, time
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(OUT, "pledge_cache.csv")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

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
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")
code6_of_col = [x[-6:] for x in syms]; col_of_code6 = {c: i for i, c in enumerate(code6_of_col)}
ord_days = np.array([dt.date.fromisoformat(x).toordinal() for x in days])

# ---------- pledge data (eastmoney RPT_CSDC_LIST monthly snapshots) ----------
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
    print(f"PLEDGE_CACHE rows={len(pl)} file={CACHE}")
else:
    # list of CSDC trade dates
    dates, page = [], 1
    while True:
        dd = em_get({"reportName": "RPT_CSDC_STATISTICS", "columns": "ALL",
                     "sortColumns": "TRADE_DATE", "sortTypes": "-1", "pageSize": "500",
                     "pageNumber": str(page), "source": "WEB", "client": "WEB"})
        dates += [x["TRADE_DATE"][:10] for x in dd["result"]["data"]]
        if page >= dd["result"]["pages"]: break
        page += 1; time.sleep(0.35)
    dates = sorted(set(dates))
    print(f"CSDC_DATES n={len(dates)} {dates[0]}..{dates[-1]}")
    # last snapshot of each month 2020-12..2026-11
    snap = {}
    for x in dates:
        if "2020-12" <= x[:7] <= "2026-11": snap[x[:7]] = x
    snap_dates = [snap[k] for k in sorted(snap)]
    print(f"SNAPSHOTS n={len(snap_dates)} {snap_dates[0]}..{snap_dates[-1]}")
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

# PIT matrix: snapshot usable from snap+7d, ffill <=45d; absent in a live snapshot => 0
RATIO = np.full((T, N), np.nan)
snap_list = sorted(pl.snap.unique())
for sd in snap_list:
    usable_ord = dt.date.fromisoformat(sd).toordinal() + 7
    t0 = int(np.searchsorted(ord_days, usable_ord))
    t1 = int(np.searchsorted(ord_days, usable_ord + 45, side="right")) - 1
    if t0 >= T: continue
    t1 = min(t1, T - 1)
    g = plm[plm.snap == sd]
    vals = np.zeros(N)
    for code, rv in zip(g.code6, g.ratio):
        j = col_of_code6.get(code)
        if j is not None and np.isfinite(rv): vals[j] = rv
    RATIO[t0:t1+1] = vals  # later snapshots overwrite (monthly, 45d window overlaps)
known = np.isfinite(RATIO)
print(f"PIT known_cells_window={int(known[s:e+1].sum())}/{ (e-s+1)*N } first_known_day={days[int(np.where(known.any(1))[0][0])]}")
R0 = np.where(known, RATIO, 0.0)  # pre-first-snapshot treated 0; window starts after first usable
cw = mask[s:e+1]
for name, cond in [("=0", R0[s:e+1] == 0), ("(0,10]", (R0[s:e+1] > 0) & (R0[s:e+1] <= 10)),
                   ("(10,30]", (R0[s:e+1] > 10) & (R0[s:e+1] <= 30)), (">30", R0[s:e+1] > 30), (">50", R0[s:e+1] > 50)]:
    print(f"TIER cold {name}: share={float(cond[cw].mean()):.4f} cand_per_day={float((cond & cw).sum()/(e-s+1)):.2f}")
ew = elig[s:e+1]
print(f"TIER elig share_gt10={float((R0[s:e+1][ew]>10).mean()):.4f} share_gt30={float((R0[s:e+1][ew]>30).mean()):.4f} share_eq0={float((R0[s:e+1][ew]==0).mean()):.4f}")
for y in range(2021, 2027):
    tt = [t for t in range(s, e+1) if days[t][:4] == str(y)]; c_ = mask[tt]
    if c_.sum():
        print(f"TIER {y}: cold_cand={int(c_.sum())} per_day={c_.sum()/len(tt):.1f} gt10_share={float((R0[tt][c_]>10).mean()):.4f} gt30_share={float((R0[tt][c_]>30).mean()):.4f} eq0_share={float((R0[tt][c_]==0).mean()):.4f}")

# ---------- slot engine (identical to 74) ----------
def run(mask_=None, prio=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, capacity_cny=None):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; cand_hi = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
            cand_hi[t] = prio[t-1, idx] if prio is not None else np.zeros(len(idx), bool)
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        frac = [1.0]*K; hi_flag = [False]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + frac[j]*(r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), hi=bool(hi_flag[j]),
                                   ratio=float(R0[ent[j]-1, i]), f=float(frac[j]),
                                   amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else np.nan))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    keep = [q for q, i in enumerate(cands[t]) if i not in held]
                    cl = [int(cands[t][q]) for q in keep]; hi = [bool(cand_hi[t][q]) for q in keep]
                    hi_list = [i for i, h in zip(cl, hi) if h]; lo_list = [i for i, h in zip(cl, hi) if not h]
                    if prio is not None: rng.shuffle(hi_list); rng.shuffle(lo_list)
                    pick = (hi_list + lo_list)[:len(free)] if prio is not None else list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; hi_flag[j] = bool(prio[t-1, i]) if prio is not None else bool(R0[t-1, i] > 10)
                        if capacity_cny is not None:
                            slot_cny = cap[j, 0]*capacity_cny; a = AMT_BS[t, i]
                            frac[j] = 1.0 if not np.isfinite(a) else min(1.0, 0.01*a/slot_cny)
                        else: frac[j] = 1.0
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + frac[j]*(P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med),4), p10=round(float(np.percentile(f,10)),4),
                p90=round(float(np.percentile(f,90)),4), cagr=round(float(med**(1/o["yrs"])-1),4),
                mdd_med=round(float(np.median(md)),4), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)),4), round(float(np.percentile(rr,10)),4))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1),4); prev = v
    return dict(fin=round(float(lv[-1]),4), mdd=round(float((lv/pk-1).min()),4), by_year=by)
def weekly_series(vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0); keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}
        dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key,0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)),5), t=round(float(t),3), p=round(float(p),4))

RES = {}
ARMS = {
 "BASE": dict(),
 "PRI0": dict(prio=(R0 == 0)),
 "PRI_LE10": dict(prio=(R0 <= 10)),
 "EXCL30": dict(mask_=mask & (R0 <= 30)),
 "EXCL10": dict(mask_=mask & (R0 <= 10)),
 "ONLY_GT10": dict(mask_=mask & (R0 > 10)),
 "ONLY_GT30": dict(mask_=mask & (R0 > 30)),
 "PRI_GT10": dict(prio=(R0 > 10)),
}
runs = {}
for tag, kw in ARMS.items():
    o = run(curve=True, collect=2, **kw); runs[tag] = o
    tr = pd.DataFrame(o["trades"])
    rec = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"] = yearly(o, 1)
    rec["seg_2021-23"] = summ(run(end="2023-12-29", **kw), 1)
    rec["seg_2024-26"] = summ(run(start="2024-01-02", **kw), 1)
    rec["weekly_t_vs_bench"] = weekly_ttest(o, 1)
    rec["hi_trade_share"] = round(float(tr.hi.mean()),4) if len(tr) else None
    rec["trade_mean_net05"] = round(float((tr.r-0.005).mean()),5) if len(tr) else None
    rec["trade_win_net05"] = round(float(((tr.r-0.005) > 0).mean()),4) if len(tr) else None
    rec["ratio_med_trades"] = round(float(tr.ratio.median()),2) if len(tr) else None
    rec["entry_amt_med_cny"] = int(tr.amt_en.median()) if len(tr) else None
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    RES[tag] = rec
    print(f"ARM {tag}: {rec}", flush=True)
    tr.assign(entry_day=[days[t] for t in tr.ent], exit_day=[days[t] for t in tr.ex],
              code=[code6_of_col[i] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)

print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
for a in ARMS:
    if a != "BASE": print(f"WEEKLY-T {a} vs BASE: {weekly_ttest(runs[a], 1, other=runs['BASE'])}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)}")

# BASE trades by tier (event layer, 30 seeds pooled)
trb = pd.DataFrame(runs["BASE"]["trades"])
for name, cond in [("=0", trb.ratio == 0), ("(0,10]", (trb.ratio > 0) & (trb.ratio <= 10)),
                   ("(10,30]", (trb.ratio > 10) & (trb.ratio <= 30)), (">30", trb.ratio > 30)]:
    g = trb[cond]
    if len(g): print(f"BASE-TIER {name}: n={len(g)} share={len(g)/len(trb):.4f} mean_net05={float((g.r-0.005).mean()):.5f} med_net05={float((g.r-0.005).median()):.5f} win={float(((g.r-0.005)>0).mean()):.4f}")

grid = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(kw, target=1.0):
    o = run(costs=grid, **kw); vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE","EXCL30","PRI0","ONLY_GT10"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])} med=bench({bench_stats()['fin']}) at {breakeven(ARMS[tag], bench_stats()['fin'])}")
for tag in ("EXCL30","PRI0"):
    cur = np.median(runs[tag]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
    months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONCENTRATION {tag}: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} pos_months={sum(1 for v in lm.values() if v>0)}/{len(months)} worst_month={min(lm.items(), key=lambda kv: kv[1])}")
for tag in ("BASE","EXCL30","PRI0","ONLY_GT10"):
    yrs = {y: summ(run(start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30", **ARMS[tag]), 1) for y in (2024,2025,2026)}
    print(f"ROLLING-FIXED {tag} standalone years (empty start, no param selection): {yrs}")
# best/worst 10 trades of main candidate EXCL30 seed0
tr = pd.DataFrame(runs["EXCL30"]["trades"]); tr0 = tr[tr.seed == 0].copy()
tr0["code"] = [code6_of_col[i] for i in tr0.i]; tr0["entry_day"] = [days[t] for t in tr0.ent]; tr0["exit_day"] = [days[t] for t in tr0.ex]
cols = ["entry_day","exit_day","code","ratio","r"]
print("BEST10 EXCL30 seed0:\n" + tr0.nlargest(10, "r")[cols].to_string(index=False))
print("WORST10 EXCL30 seed0:\n" + tr0.nsmallest(10, "r")[cols].to_string(index=False))
print("TRIALS: 8 arms x 3 costs same sims, 30 seeds; segments/years/breakeven/concentration re-slices; cold-pool definition inherited from prior ~15000-set search (62), not re-searched here; tiers 0/10/30 pre-declared")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
pd.DataFrame([{"arm": k, "med_025": v["cost0.0025"]["med"], "med_05": v["cost0.005"]["med"],
               "p10_05": v["cost0.005"]["p10"], "med_10": v["cost0.01"]["med"],
               "mdd_05": v["cost0.005"]["mdd_med"], "seg21_23": v["seg_2021-23"]["med"],
               "seg24_26": v["seg_2024-26"]["med"], "ntr": v["cost0.005"]["ntr"]} for k, v in RES.items()]).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
