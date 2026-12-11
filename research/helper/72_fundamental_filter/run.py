#!/usr/bin/env python3
"""72 fundamental filter x cold pool (62-deep D+gate lag1 baseline, med 2.535 @0.5%).

PRE-DECLARED before running (2026-12-11, written before any 72 result):
Hypothesis/mechanism: cold pool buys neglected deep-drawdown names; the worst
fundamental tail is value-trap/blow-up risk (impairment, debt, cash burn) whose
discount is compensation for real loss, not neglect. Removing that tail should
cut drawdown/tail trades without killing the neglect premium.
Indicators (PIT: usable first trading day strictly AFTER publish/notice date):
  roe   = roeAvg (fin_bs.parquet, pubDate PIT, YTD as reported)
  gpm   = gpMargin (fin_bs.parquet, pubDate PIT, YTD as reported)
  ocf   = TTM operating cash flow / total assets (Eastmoney datacenter
          RPT_F10_FINANCE_GCASHFLOW NETCASH_OPERATE, TTM=YTD+prevFY-YTD_prevY;
          assets RPT_F10_FINANCE_GBALANCE; PIT=max(cf,bal NOTICE_DATE))
  lev   = TOTAL_LIABILITIES/TOTAL_ASSETS (GBALANCE, NOTICE_DATE PIT)
  gw    = GOODWILL/TOTAL_ASSETS (GBALANCE; null GOODWILL with a balance row
          treated as 0; no balance row = missing)
ONE pre-declared filter cell per indicator: drop candidate if its same-day
cross-sectional percentile among eligible main-board stocks is in the worst
quintile (roe/gpm/ocf rank<=0.20; lev/gw rank>0.80). Missing value = keep
(coverage printed; banks/financials often have no G-table row).
Plus ONE combined cell (all five). Total 6 filter cells; Holm correction over
the 6 weekly paired-t p-values vs baseline. Quintile bins are descriptive.
No threshold search. Baseline engine/formulas identical to 62-deep run.py
(8 slots, hold 10d, T signal T+1 close buy, 20d gate, seeds 0..29, flat
round-trip cost per slot). Data: cache_full5_v2.npz + bs_aligned_v2.npz +
fin_bs.parquet (local ~/workspace/18w-work) + em_fundamentals.csv.gz (this dir,
Eastmoney pull 2026-12-11, main-board rows, report quarters 2019Q4-2026Q3).
Run: ~/workspace/goals/goal-4/hidden_files/helper-55/venv/bin/python run.py > output.txt 2>&1
(fastparquet needed for fin_bs.parquet; venv as in helper-55)
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True); ISST = bs["isST"].astype(bool)
code6 = [s[-6:] for s in syms]; cidx = {c: i for i, c in enumerate(code6)}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[:3] in ("600","601","603","605","000","001","002","003") for s in code6])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el, finite_only=False):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0] if finite_only else np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04")); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} cand_cells={int(mask[s:e+1].sum())} cand_stocks={int(mask[s:e+1].any(0).sum())}")

# ---------- fundamentals PIT matrices ----------
def pit_matrix(records):
    """records: iterable (code6, notice_date_str, value). Usable first day > notice."""
    M = np.full((T, N), np.nan)
    rec = sorted(records, key=lambda x: x[1])
    for code, nd, v in rec:
        if code not in cidx or v is None or not np.isfinite(v): continue
        p = np.searchsorted(days, nd, side="right")
        if p < T: M[p, cidx[code]] = v
    for t in range(1, T): M[t] = np.where(np.isfinite(M[t]), M[t], M[t-1])
    return M
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet"); fin["c6"] = fin.code.astype(str).str[-6:]
FUND = {}
for key, col in (("roe", "roeAvg"), ("gpm", "gpMargin")):
    v = pd.to_numeric(fin[col], errors="coerce")
    FUND[key] = pit_matrix(zip(fin.c6, fin.pubDate.astype(str).str[:10], v))
    print(f"FUND {key} fin_bs rows={len(fin)} finite={int(v.notna().sum())} stocks_covered={int(np.isfinite(FUND[key][s:e+1]).any(0).sum())}")
em = pd.read_csv(os.path.join(OUT, "em_fundamentals.csv.gz"), dtype={"code": str})
print(f"EM rows={len(em)} codes={em.code.nunique()} report {em.report_date.min()}..{em.report_date.max()} notice {em.notice_bal.dropna().min()}..{em.notice_bal.dropna().max()}")
em["lev"] = em.total_liab/em.total_assets
em["gw"] = em.goodwill.fillna(0.0)/em.total_assets
FUND["lev"] = pit_matrix(zip(em.code, em.notice_bal.astype(str).str[:10], em.lev))
FUND["gw"] = pit_matrix(zip(em.code, em.notice_bal.astype(str).str[:10], em.gw))
# TTM OCF
em["rd"] = pd.to_datetime(em.report_date)
ocf_rec = []
by = {(r.code, str(r.report_date)[:10]): r for r in em.itertuples()}
for r in em.itertuples():
    if pd.isna(r.netcash_operate) or pd.isna(r.total_assets) or r.total_assets <= 0: continue
    rd = str(r.report_date)[:10]; y, mo = int(rd[:4]), rd[5:7]
    if mo == "12":
        ttm = r.netcash_operate
    else:
        prev_fy = by.get((r.code, f"{y-1}-12-31")); prev_ytd = by.get((r.code, f"{y-1}-{mo}-{rd[8:10]}"))
        if prev_fy is None or prev_ytd is None or pd.isna(prev_fy.netcash_operate) or pd.isna(prev_ytd.netcash_operate): continue
        ttm = r.netcash_operate + prev_fy.netcash_operate - prev_ytd.netcash_operate
    cands=[str(x)[:10] for x in (r.notice_cf, r.notice_bal) if pd.notna(x)]; notice=max(cands) if cands else "9999-12-31"
    ocf_rec.append((r.code, notice, ttm/r.total_assets))
FUND["ocf"] = pit_matrix(ocf_rec)
print(f"FUND ocf ttm_records={len(ocf_rec)}")
ORDER = ["roe", "gpm", "ocf", "lev", "gw"]
BAD_HIGH = {"lev", "gw"}
RANKS = {k: pct(FUND[k], elig, finite_only=True) for k in ORDER}
KEEP = {}
for k in ORDER:
    rk = RANKS[k]
    KEEP[k] = np.isnan(rk) | (rk <= 0.8 if k in BAD_HIGH else rk > 0.2)
    cov = np.isfinite(FUND[k][s:e+1][mask[s:e+1]]).mean()
    drop = 1 - KEEP[k][s:e+1][mask[s:e+1]].mean()
    print(f"COVERAGE {k}: cand_cells_finite_share={cov:.4f} cand_cells_dropped_share={drop:.4f}")
KEEP["all5"] = np.logical_and.reduce([KEEP[k] for k in ORDER])
print(f"COVERAGE all5: cand_cells_dropped_share={1-KEEP['all5'][s:e+1][mask[s:e+1]].mean():.4f}")

# ---------- quintile bins (descriptive, candidate cells, fwd entry t+1 close -> t+11 close) ----------
fwd = np.full_like(C, np.nan); fwd[:-11] = P[11:]/P[1:-10]-1-0.005
bin_rows = []
for k in ORDER:
    rk = RANKS[k]
    for b in range(6):
        sel = mask.copy(); sel[:s] = False; sel[e+1:] = False
        if b < 5: sel &= (rk > b*0.2) & (rk <= (b+1)*0.2)
        else: sel &= np.isnan(rk)
        vals = fwd[sel]; vals = vals[np.isfinite(vals)]
        if len(vals) == 0: continue
        bin_rows.append(dict(indicator=k, bin=("missing" if b == 5 else f"Q{b+1}"), n=len(vals),
            mean_net05=round(float(vals.mean()), 4), med_net05=round(float(np.median(vals)), 4),
            win=round(float((vals > 0).mean()), 4), tail_m20=round(float((vals < -0.20).mean()), 4),
            tail_m10=round(float((vals < -0.10).mean()), 4),
            worst_decile_mean=round(float(np.sort(vals)[:max(1, len(vals)//10)].mean()), 4)))
        print(f"BIN {bin_rows[-1]}", flush=True)
pd.DataFrame(bin_rows).to_csv(os.path.join(OUT, "bins.csv"), index=False)

# ---------- slot engine (62-deep identical) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = above if gate else np.ones(T, bool)
    cands = [None]*T
    for t in range(s0, e0):
        if not okday[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + P[t, i]/P[ent[j], i]-1)
            eq[t-s0] = v.sum(0)
        fin_[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    out = dict(fin=fin_, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves)
    return out
def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med**(1/o["yrs"])-1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv/pk-1).min()), 3))
def weekly_series(curve_vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(curve_vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly_series(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}; dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly_series(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4),
                t=round(float(t), 2), p=round(float(p), 4))
def trade_tail(o):
    tr = pd.DataFrame(o["trades"]); tr["r_net05"] = tr.r-0.005
    became = [bool(ISST[a:b+1, i].any()) for a, b, i in zip(tr.ent, tr.ex, tr.i)]
    ld = [int(dnS[a:b+1, i].sum()) for a, b, i in zip(tr.ent, tr.ex, tr.i)]
    return dict(n_trades_all_seeds=len(tr), mean_net05=round(float(tr.r_net05.mean()), 4),
        win=round(float((tr.r_net05 > 0).mean()), 4), tail_m20=round(float((tr.r_net05 < -0.20).mean()), 4),
        tail_m10=round(float((tr.r_net05 < -0.10).mean()), 4),
        worst_decile_mean=round(float(np.sort(tr.r_net05.values)[:len(tr)//10].mean()), 4),
        became_ST_share=round(float(np.mean(became)), 4), any_limitdown_share=round(float(np.mean(np.array(ld) > 0)), 4))
def breakeven(mask_):
    grid = tuple(round(0.002*i, 4) for i in range(16))
    o = run(mask_=mask_, costs=grid)
    vals = np.array([np.median(o["fin"][:, i]) for i in range(len(grid))]); cs = np.array(grid)
    for i in range(len(cs)-1):
        if (vals[i]-1)*(vals[i+1]-1) <= 0 and vals[i] != vals[i+1]:
            return round(float(cs[i]+(1-vals[i])*(cs[i+1]-cs[i])/(vals[i+1]-vals[i])), 4)
    return None
def concentration(o):
    cur = np.median(o["curves"][:, :, 1], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
    months = sorted(set(x[:7] for x in dd)); prev = 1.0; lm = {}
    for mo in months:
        i1 = np.where([x[:7] == mo for x in dd])[0][-1]
        lm[mo] = float(np.log(cur[i1]/prev)); prev = float(cur[i1])
    tot = sum(lm.values()); top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]
    return dict(top3=[(k, round(v, 4)) for k, v in top3],
                top3_share_log=round(float(sum(v for _, v in top3)/tot), 4) if tot > 0 else None,
                worst_month=(min(lm, key=lm.get), round(float(min(lm.values())), 4)))

RES = {"bins": bin_rows}
base = run(curve=True, collect=2)
cells = {"base": (mask, base)}
for k in ORDER+["all5"]:
    cells[k] = (mask & KEEP[k], run(mask_=mask & KEEP[k], curve=True, collect=2))
print(f"BENCH {bench_stats()} seg21-23 {bench_stats(end='2023-12-29')} seg24-26 {bench_stats(start='2024-01-02')}", flush=True)
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL 0.5% {summ(rc,1)} weekly_vs_bench {weekly_ttest(rc,1)}", flush=True)
RES["bench"] = bench_stats(); RES["random_control_05"] = summ(rc, 1)
pvals = {}
for name, (mk, o) in cells.items():
    entry = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    entry["yearly_05"] = yearly(o, 1)
    entry["seg_2021_23"] = summ(run(mask_=mk, end="2023-12-29"), 1)
    entry["seg_2024_26"] = summ(run(mask_=mk, start="2024-01-02"), 1)
    entry["weekly_vs_bench"] = weekly_ttest(o, 1)
    entry["trade_tail"] = trade_tail(o)
    entry["breakeven_cost_med1"] = breakeven(mk)
    entry["concentration"] = concentration(o)
    if name != "base":
        entry["weekly_vs_base"] = weekly_ttest(o, 1, other=base)
        diff = o["fin"][:, 1]-base["fin"][:, 1]
        entry["seed_paired_terminal_diff"] = dict(med=round(float(np.median(diff)), 3),
            share_seeds_above_base=round(float((diff > 0).mean()), 3))
        pvals[name] = entry["weekly_vs_base"]["p"]
    RES[name] = entry
    print(f"CELL {name}: {json.dumps(entry, ensure_ascii=False)}", flush=True)
# Holm over 6 cells
items = sorted(pvals.items(), key=lambda kv: kv[1]); holm = {}; run_max = 0.0
for i, (k, p) in enumerate(items):
    run_max = max(run_max, min(1.0, (len(items)-i)*p)); holm[k] = round(run_max, 4)
RES["holm_weekly_vs_base"] = holm
print(f"HOLM weekly-vs-base (6 cells): {holm}", flush=True)
print("TRIALS predeclared_filter_cells=6 (5 single + all5); quintile bins descriptive only; no threshold search")
print("UNVERIFIED fin_bs pubDate PIT assumed (helper-55 convention); EM NOTICE_DATE PIT assumed, restatements not PIT-versioned; banks/financials missing G-table rows kept; roe/gpm YTD not TTM")
with open(os.path.join(OUT, "results.json"), "w") as f: json.dump(RES, f, ensure_ascii=False, indent=1)
rows = []
for name in cells:
    en = RES[name]
    rows.append(dict(cell=name, med025=en["cost0.0025"]["med"], med05=en["cost0.005"]["med"],
        p10=en["cost0.005"]["p10"], p90=en["cost0.005"]["p90"], med1=en["cost0.01"]["med"],
        mdd=en["cost0.005"]["mdd_med"], ntr=en["cost0.005"]["ntr"],
        seg2123=en["seg_2021_23"]["med"], seg2426=en["seg_2024_26"]["med"],
        weekly_t_vs_bench=en["weekly_vs_bench"]["t"],
        weekly_t_vs_base=en.get("weekly_vs_base", {}).get("t"),
        holm_p=holm.get(name), breakeven=en["breakeven_cost_med1"],
        tail_m20=en["trade_tail"]["tail_m20"], became_ST=en["trade_tail"]["became_ST_share"]))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "cells.csv"), index=False)
print("DONE")
