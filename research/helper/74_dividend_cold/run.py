#!/usr/bin/env python3
"""HELPER_TODO #74 dividend cold stocks: cold pool (62-deep D+gate lag1) x dividend yield >=3%.

Pre-declared (before running):
 Mechanism: high cash yield in a neglected, deep-drawdown stock signals cash-generative
  business / valuation floor; neglect means the yield is not bid away. Money from
  impatient sellers / hot-money rotation abandoning cold names. Failure regime:
  value traps (yield high because price collapsed ahead of dividend cut), rate-up /
  small-cap liquidity crunch, ex-dividend season crowding.
 Primary yield (PIT, implemented TTM): sum of pre-tax cash per share (PRETAX_BONUS_RMB/10)
  for implemented distributions (ASSIGN_PROGRESS=实施分配) with ex-dividend date in
  (T-365d, T] and plan notice <= T, divided by signal-day T unadjusted close
  (daily_bs raw close; fallback panel close, counted). No implemented cash in window
  => yield 0 (known zero, not missing). Cache starts plan>=2020-01-01, so TTM for
  early-2021 may miss 2019-report interim dividends announced in 2019: flagged 未核实.
 Arms (all: 62-deep cold mask, K=8, hold10, lag1 T+1 close buy, gate MA20, 30 seeds):
  BASE   cold, random fill (must reproduce 2.535 @0.5%)
  PRI3   cold, yield>=3% candidates fill free slots first (random within tier), then rest
  ONLY3  cold AND yield>=3% only (independent basket)
 Sensitivities (counted as trials): PRI2 / PRI4 (threshold +-1档), PRI3_ANN where yield =
  latest announced plan within 365d (plan_notice<=T, not cancelled/rejected, snapshot
  terms; revision history 未核实) cash/price.
 Returns: panel coarse-adjusted prices as in 62 (small cash dividends NOT credited,
  ex-day price drop counted) -> bias is AGAINST high-yield arms; ex-crossing cash
  estimated separately from trades. Dividend tax not modelled (hold 10d).
Data: cache_full5_v2.npz + bs_aligned_v2.npz (~/workspace/18w-work), daily_bs.parquet
 raw close, dividend cache from helper-43 (eastmoney RPT_SHAREBONUS_DET); if cache
 absent, refetch from eastmoney datacenter (403/429 -> raise, stop, no retry).
"""
import json, os, datetime as dt, urllib.parse, urllib.request, time
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
DIV_CACHE = os.environ.get("DIV_CACHE", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-43/43_dividend/dividend_cache.csv"))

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
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)   # 62-deep D: 0.4/0.2/0.2
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")

# ---------- raw close (unadjusted) for yield denominator ----------
day_idx = {dstr: i for i, dstr in enumerate(days)}
code6_of_col = [x[-6:] for x in syms]; col_of_code6 = {c: i for i, c in enumerate(code6_of_col)}
RAW = np.full_like(C, np.nan)
try:
    db = pd.read_parquet(f"{W}/data/daily_bs.parquet", columns=["date","code","close"])
    db["d"] = db["date"].astype(str).str[:10]; db["c6"] = db["code"].astype(str).str[-6:]
    db = db[db["d"] >= days[0]]
    ti = db["d"].map(day_idx); ci = db["c6"].map(col_of_code6)
    ok = ti.notna() & ci.notna() & np.isfinite(db["close"].values) & (db["close"].values > 0)
    RAW[ti[ok].astype(int).values, ci[ok].astype(int).values] = db["close"].values[ok.values]
    print(f"RAW-CLOSE filled={int(np.isfinite(RAW).sum())}/{T*N} source=daily_bs.parquet")
except Exception as ex:
    print(f"RAW-CLOSE unavailable ({ex}); fallback panel close (未核实)")
px = np.where(np.isfinite(RAW), RAW, Cf)
print(f"YIELD-DENOM fallback_panel_close_cells_in_window={int((~np.isfinite(RAW[s:e+1]) & elig[s:e+1]).sum())} elig_cells={int(elig[s:e+1].sum())}")

# ---------- dividend data (helper-43 cache / eastmoney RPT_SHAREBONUS_DET) ----------
if os.path.exists(DIV_CACHE):
    div = pd.read_csv(DIV_CACHE, dtype={"SECURITY_CODE": str})
    print(f"DIV_CACHE rows={len(div)} file={DIV_CACHE}")
else:
    cols = ("SECURITY_CODE,SECURITY_NAME_ABBR,BONUS_IT_RATIO,BONUS_RATIO,IT_RATIO,"
            "PRETAX_BONUS_RMB,PLAN_NOTICE_DATE,NOTICE_DATE,EQUITY_RECORD_DATE,"
            "EX_DIVIDEND_DATE,REPORT_DATE,ASSIGN_PROGRESS,IMPL_PLAN_PROFILE,DIVIDENT_RATIO")
    rows, page = [], 1
    while True:
        params = {"reportName": "RPT_SHAREBONUS_DET", "columns": cols,
                  "filter": "(PLAN_NOTICE_DATE>='2020-01-01')(PLAN_NOTICE_DATE<='2026-11-30')",
                  "pageNumber": str(page), "pageSize": "500",
                  "sortColumns": "PLAN_NOTICE_DATE,SECURITY_CODE", "sortTypes": "1,1",
                  "source": "WEB", "client": "WEB"}
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"})
        with urllib.request.urlopen(req, timeout=30) as r: dd = json.loads(r.read())
        rows += dd["result"]["data"]
        if page >= dd["result"]["pages"]: break
        page += 1; time.sleep(0.35)
    div = pd.DataFrame(rows); div.to_csv(f"{OUT}/dividend_cache.csv", index=False)
    print(f"DIV_FETCHED rows={len(div)}")
div["code6"] = div.SECURITY_CODE.astype(str).str.zfill(6)
for c in ["PLAN_NOTICE_DATE","NOTICE_DATE","EX_DIVIDEND_DATE","REPORT_DATE"]:
    div[c] = div[c].astype(str).str[:10].replace({"nan": None, "None": None, "NaT": None})
print(f"FUNNEL div_rows={len(div)} progress={div.ASSIGN_PROGRESS.value_counts().head(8).to_dict()}")
div = div[div.code6.str.startswith(("600","601","603","605","000","001","002","003"))].copy()
print(f"FUNNEL main_board_rows={len(div)}")
div["has_ex"] = div.EX_DIVIDEND_DATE.notna().astype(int)
div = div.sort_values(["code6","REPORT_DATE","has_ex","PLAN_NOTICE_DATE"],
                      ascending=[True, True, False, True]).drop_duplicates(["code6","REPORT_DATE"], keep="first")
div["cash_ps"] = pd.to_numeric(div.PRETAX_BONUS_RMB, errors="coerce")/10.0
print(f"FUNNEL dedup_code_report kept={len(div)} progress={div.ASSIGN_PROGRESS.value_counts().to_dict()} cash_nonnull={int(div.cash_ps.notna().sum())}")

ord_days = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
# TTM implemented cash per share
ttm_cash = np.zeros((T, N)); ann_cash = np.zeros((T, N))
impl = div[(div.ASSIGN_PROGRESS == "实施分配") & div.EX_DIVIDEND_DATE.notna() & (div.cash_ps.fillna(0) > 0)]
print(f"FUNNEL implemented_cash_events={len(impl)} codes={impl.code6.nunique()} ex_range={impl.EX_DIVIDEND_DATE.min()}..{impl.EX_DIVIDEND_DATE.max()}")
for code, g in impl.groupby("code6"):
    j = col_of_code6.get(code)
    if j is None: continue
    ex_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in g.EX_DIVIDEND_DATE])
    plan_ord = np.array([dt.date.fromisoformat(x).toordinal() if x else 0 for x in g.PLAN_NOTICE_DATE])
    o = np.argsort(ex_ord); ex_ord, plan_ord = ex_ord[o], plan_ord[o]
    cash = g.cash_ps.values[o]; csum = np.concatenate([[0], np.cumsum(cash)])
    hi_i = np.searchsorted(ex_ord, ord_days, side="right")          # ex <= T
    lo_i = np.searchsorted(ex_ord, ord_days-365, side="right")      # ex > T-365
    # PIT plan check: implemented ex<=T implies plan<ex<=T; verify count of violations
    ttm_cash[:, j] = csum[hi_i]-csum[lo_i]
viol = int((impl.PLAN_NOTICE_DATE.fillna("9999") > impl.EX_DIVIDEND_DATE).sum())
print(f"CHECK implemented plan_notice>ex_date violations={viol}")
ann = div[(~div.ASSIGN_PROGRESS.isin(["取消分配","股东大会否决"])) & div.PLAN_NOTICE_DATE.notna()]
print(f"FUNNEL announced_events={len(ann)} codes={ann.code6.nunique()} (cancelled/rejected excluded)")
for code, g in ann.groupby("code6"):
    j = col_of_code6.get(code)
    if j is None: continue
    g = g.sort_values("PLAN_NOTICE_DATE")
    plan_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in g.PLAN_NOTICE_DATE])
    cash = g.cash_ps.fillna(0).values
    idx = np.searchsorted(plan_ord, ord_days, side="right")-1
    valid = (idx >= 0) & (ord_days - np.where(idx >= 0, plan_ord[np.maximum(idx,0)], 0) <= 365)
    ann_cash[:, j] = np.where(valid, cash[np.maximum(idx,0)], 0.0)
YLD = np.where(px > 0, ttm_cash/np.where(px > 0, px, 1), 0.0)
YLD_ANN = np.where(px > 0, ann_cash/np.where(px > 0, px, 1), 0.0)

for tag, Y in (("TTM_IMPL", YLD), ("ANNOUNCED", YLD_ANN)):
    cw = mask[s:e+1]; ew = elig[s:e+1]
    print(f"YIELD {tag}: cold_cand_days={int(cw.sum())} share>=3%={float((Y[s:e+1][cw]>=0.03).mean()):.4f} "
          f"share>=2%={float((Y[s:e+1][cw]>=0.02).mean()):.4f} share>=4%={float((Y[s:e+1][cw]>=0.04).mean()):.4f} "
          f"cold_yield_mean={float(Y[s:e+1][cw].mean()):.4f} median={float(np.median(Y[s:e+1][cw])):.4f} "
          f"elig_share>=3%={float((Y[s:e+1][ew]>=0.03).mean()):.4f} elig_yield_mean={float(Y[s:e+1][ew].mean()):.4f}")
    for y in range(2021, 2027):
        tt = [t for t in range(s, e+1) if days[t][:4] == str(y)]
        c_ = mask[tt]
        if c_.sum(): print(f"YIELD {tag} {y}: cold_cand={int(c_.sum())} share>=3%={float((Y[tt][c_]>=0.03).mean()):.4f} cand_per_day={float(c_.sum()/len(tt)):.1f} hi_per_day={float(((Y[tt]>=0.03)&c_).sum()/len(tt)):.2f}")

# ---------- slot engine (62-deep + priority tier) ----------
def run(mask_=None, prio=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, capacity_cny=None):
    """prio: bool matrix; candidates with prio[signal_day] fill free slots first."""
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
                                   yld=float(YLD[ent[j]-1, i]), f=float(frac[j]),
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
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; hi_flag[j] = bool(prio[t-1, i]) if prio is not None else bool(YLD[t-1, i] >= 0.03)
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
 "BASE":   dict(),
 "PRI3":   dict(prio=(YLD >= 0.03)),
 "ONLY3":  dict(mask_=mask & (YLD >= 0.03)),
 "PRI2":   dict(prio=(YLD >= 0.02)),
 "PRI4":   dict(prio=(YLD >= 0.04)),
 "PRI3_ANN": dict(prio=(YLD_ANN >= 0.03)),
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
    if len(tr) and tr.hi.any() and (~tr.hi).any():
        rec["hi_mean_net05"] = round(float((tr[tr.hi].r-0.005).mean()),5)
        rec["lo_mean_net05"] = round(float((tr[~tr.hi].r-0.005).mean()),5)
        rec["hi_win"] = round(float(((tr[tr.hi].r-0.005) > 0).mean()),4)
        rec["lo_win"] = round(float(((tr[~tr.hi].r-0.005) > 0).mean()),4)
    rec["entry_amt_med_cny"] = int(tr.amt_en.median()) if len(tr) else None
    rec["entry_amt_share_lt1e8"] = round(float((tr.amt_en < 1e8).mean()),4) if len(tr) else None
    rec["avg_slot_fill"] = round(float(np.median(o["expo"], axis=0).mean()),4)
    RES[tag] = rec
    print(f"ARM {tag}: {rec}", flush=True)
    tr.assign(entry_day=[days[t] for t in tr.ent], code=[code6_of_col[i] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv", index=False)

print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
for a, b in (("PRI3","BASE"), ("ONLY3","BASE"), ("PRI3_ANN","BASE")):
    print(f"WEEKLY-T {a} vs {b}: {weekly_ttest(runs[a], 1, other=runs[b])}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)} weekly_t_pri3_vs_random={weekly_ttest(runs['PRI3'],1,other=rc)}")

# breakeven cost (PRI3 / ONLY3 / BASE), concentration (PRI3), rolling fixed-rule years, capacity PRI3
grid = tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(kw, target=1.0):
    o = run(costs=grid, **kw); vals = np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target) <= 0 and vals[i] != vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE","PRI3","ONLY3"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])} med=bench({bench_stats()['fin']}) at {breakeven(ARMS[tag], bench_stats()['fin'])}")
cur = np.median(runs["PRI3"]["curves"][:, :, 1], axis=0); dd = np.array(days[s:e+1])
months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.0
for mo in months:
    idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
print(f"CONCENTRATION PRI3: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} pos_months={sum(1 for v in lm.values() if v>0)}/{len(months)} worst_month={min(lm.items(), key=lambda kv: kv[1])}")
for tag in ("BASE","PRI3","ONLY3"):
    yrs = {}
    for y in (2024,2025,2026):
        yrs[y] = summ(run(start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30", **ARMS[tag]), 1)
    print(f"ROLLING-FIXED {tag} standalone years (empty start, no param selection): {yrs}")
for acct in (100_000, 500_000, 2_000_000):
    o = run(costs=(0.005,), capacity_cny=acct, collect=2, **ARMS["PRI3"]); tr = pd.DataFrame(o["trades"])
    print(f"CAPACITY PRI3 acct={acct}: {summ(o,0)} bind_share={float((tr.f<0.999).mean()):.4f} mean_f={float(tr.f.mean()):.4f}")

# ex-crossing cash not credited (bias check): implemented ex in (entry, exit]
ex_by_col = {}
for code, g in impl.groupby("code6"):
    j = col_of_code6.get(code)
    if j is not None: ex_by_col[j] = (np.array([dt.date.fromisoformat(x).toordinal() for x in g.EX_DIVIDEND_DATE]), g.cash_ps.values)
for tag in ("BASE","PRI3","ONLY3"):
    tr = pd.DataFrame(runs[tag]["trades"]); vals = []
    for r_ in tr.itertuples():
        ev = ex_by_col.get(r_.i)
        if ev is None: vals.append(0.0); continue
        sel = (ev[0] > ord_days[r_.ent]) & (ev[0] <= ord_days[r_.ex])
        vals.append(float(ev[1][sel].sum()/px[r_.ent, r_.i]) if sel.any() and px[r_.ent, r_.i] > 0 else 0.0)
    vals = np.array(vals)
    print(f"EX-CROSS {tag}: share_trades_crossing_ex={float((vals>0).mean()):.4f} mean_cash_over_entry_px={float(vals.mean()):.5f} (not credited in panel returns; tax ignored)")
print("TRIALS: 6 arms (BASE/PRI3/ONLY3/PRI2/PRI4/PRI3_ANN) x 3 costs same sims, 30 seeds; segments/years/breakeven/capacity are re-slices of same arms; cold-pool definition inherited from prior ~15000-set search (62), not re-searched here")
json.dump(RES, open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("DONE")
