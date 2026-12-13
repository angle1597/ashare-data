#!/usr/bin/env python3
"""1651: 62 SINGLE-slot (1-slot) year-concentration stress.

Diagnostic only, no cell picking / no threshold search. Rule 1625 full
verbatim via 1635/1632 Leg A engine (gate lag + raw price/real amt +
next-day substitute, hold10) with ONLY K=1 (1641 single-slot: full
capital one stock, occupied=no new entry, idle cash 0), seeds 0-29,
costs 0.25/0.5/1%. LOYO calibre verbatim from 1643 (8-slot).
First reproduce 1641 single-slot anchor 2.3442 (rand 0.6852), else stop.
Then fresh-start each calendar year 2021..2026 (cash=1, empty slots,
year-end forced close; 2026 to 2026-11-30 panel end), and splice
per-seed products: ALL6 and leave-one-year-out EX2021..EX2026 (6 cells;
headline EX2025 = 2021-24+2026). Segments: product of included fresh
years in 2021-23 (segA) and 2024-26 (segB). Weekly t on concatenated
within-year weekly returns vs 0 / EQW / same-seed random. 2025 log
contribution shares computed per seed and from medians.
Panel: cache_full5_v2 (3446 main) + bs_aligned_v2 (isST, close_bs, amt).
"""
import os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
YEARS = {}
for y in range(2021, 2027):
    a = min(i for i, x in enumerate(days) if x >= f"{y}-01-01")
    e = max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    YEARS[y] = (a, min(e, e0))
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")
for y, (a, e) in YEARS.items():
    print(f"WINDOW {y} fresh {days[a]}..{days[e]} ndays={e-a+1} base_day={days[a-1]}")

# ---------- shared stats (1632 verbatim, window-generic) ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())

def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)

def eqw_curve(a, e):
    return np.cumprod(1+mret[a:e+1])

def report(tag, name, curves_by_cost, a, e, rand_curves_05=None, trades_med=None):
    """One line per cost + weekly t at 0.5%. Returns 0.5% curves."""
    dts = days[a:e+1]
    eqw = eqw_curve(a, e)
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    wr = None
    if rand_curves_05 is not None:
        wr, _ = weekly_from(rand_curves_05, dts)
    for ci, cost in enumerate(COSTS):
        cur = curves_by_cost[ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        extra = ""
        if ci == 1:
            w, _ = weekly_from(cur, dts)
            t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
            te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
            extra = (f" wk_t_vs0_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f}"
                     f" wk_t_vsEQW_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f}")
            if wr is not None:
                tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(30)]
                extra += (f" wk_t_vsRAND_med={np.median(tr):.3f} p10={np.percentile(tr,10):.3f} "
                          f"p90={np.percentile(tr,90):.3f}")
            extra += f" nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}"
        print(f"{tag} {name} cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
              f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}"
              + (f" trades_med={trades_med}" if trades_med is not None else "") + extra)
    return curves_by_cost[1]

def eqw_line(tag, a, e):
    eq = eqw_curve(a, e); dts = days[a:e+1]
    we, nwk = weekly_from(eq[None, :], dts)
    ext = np.concatenate([[1.0], eq]); mdd = (ext/np.maximum.accumulate(ext)-1).min()
    print(f"EQW {tag} {dts[0]}..{dts[-1]} terminal={eq[-1]:.4f} mdd={mdd:.4f} nweeks={nwk} "
          f"wk_mean={we[0].mean():.5f}")
    return eq

def year_slice_lines(name, full_cur_05):
    dts = days[s0:e0+1]; out = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = full_cur_05[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        out.append(f"{y}={np.median(full_cur_05[:, idx[-1]]/base):.4f}")
    print(f"YEAR_SLICE {name} " + " ".join(out))
    segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = full_cur_05[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        segs.append(f"{y0}-{str(y1)[2:]}={np.median(full_cur_05[:, idx[-1]]/base):.4f}")
    print(f"SEG_SLICE {name} " + " ".join(segs))

# ================= Leg A engine (1632/1625 verbatim) =================
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask_b = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) \
         & (pct_within(off60, elig_b) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def cold_cands(mask_, a, e):
    cands = [None]*T
    for t in range(a, e):
        if not above[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): cands[t] = idx
    return cands

def cold_run(cands_, a, e, K=1, Hd=10, nsim=30):
    """1625 cold_run NEXT mode verbatim; window [a,e] (1632 had e=e0)."""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        pend = [-1]*K; eq = np.zeros((e-a+1, nc))
        ntr = att = blk = sub = nosub = 0; entries = []
        for t in range(a, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    hold[j] = -1; ntr += 1
            if t < e:
                for j in range(K):
                    i = pend[j]
                    if i >= 0 and traded[t, i] and not luS[t, i]:
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; pend[j] = -1; entries.append(t)
            if t < e and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-a] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                            entries=len(entries)))
    return np.array(curves), stats_l  # (30, ndays, 3)

def funnel(tag, name, st):
    print(f"FUNNEL {tag} {name} att_med={np.median([x['att'] for x in st]):.0f} "
          f"blk_med={np.median([x['blk'] for x in st]):.0f} sub_med={np.median([x['sub'] for x in st]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in st]):.0f} "
          f"entries_med={np.median([x['entries'] for x in st]):.0f} "
          f"ntr_med={np.median([x['ntr'] for x in st]):.0f}")

# ---------- full-period anchor first; stop if mismatch ----------
eqw_line("FULL", s0, e0)
full = {}
for name, mk in [("62full1slot", mask_b), ("62rand1slot", elig_b)]:
    cur, st = cold_run(cold_cands(mk, s0, e0), s0, e0)
    full[name] = [cur[:, :, ci] for ci in range(3)]
    funnel("FULL", name, st)
rand05_full = full["62rand1slot"][1]
for name in ("62full1slot", "62rand1slot"):
    report("FULL", name, full[name], s0, e0,
           rand_curves_05=rand05_full if name == "62full1slot" else None)
    year_slice_lines(name, full[name][1])
med_full = float(np.median(full["62full1slot"][1][:, -1]))
med_rand = float(np.median(full["62rand1slot"][1][:, -1]))
print(f"ANCHOR 62full1slot FULL cost0.005 med={med_full:.4f} must=2.3442 "
      f"rand1slot med={med_rand:.4f} must=0.6852 (1641)")
if f"{med_full:.4f}" != "2.3442" or f"{med_rand:.4f}" != "0.6852":
    print("ANCHOR_FAIL stop, rolling not run")
    sys.exit(1)
print("ANCHOR_OK")

# ---------- yearly fresh 2021-2026 ----------
fresh = {}
for y in range(2021, 2027):
    a, e = YEARS[y]
    eqw_line(f"YEAR{y}", a, e)
    for name, mk in [("62full1slot", mask_b), ("62rand1slot", elig_b)]:
        cur, st = cold_run(cold_cands(mk, a, e), a, e)
        fresh[(name, y)] = [cur[:, :, ci] for ci in range(3)]
        funnel(f"YEAR{y}_FRESH", name, st)
    for name in ("62full1slot", "62rand1slot"):
        report(f"YEAR{y}_FRESH", name, fresh[(name, y)], a, e,
               rand_curves_05=fresh[("62rand1slot", y)][1] if name == "62full1slot" else None)

# ---------- splices: ALL6 + leave-one-year-out (6 cells, diagnostic) ----------
def splice_fin(name, years, ci):
    return np.prod([fresh[(name, y)][ci][:, -1] for y in years], axis=0)
def splice_weekly(name, years):
    return np.hstack([weekly_from(fresh[(name, y)][1], days[YEARS[y][0]:YEARS[y][1]+1])[0]
                      for y in years])
def splice_curve(name, years, ci=1):
    parts=[]; base=np.ones(30)
    for y in years:
        c=fresh[(name,y)][ci]; parts.append(c*base[:,None]); base=base*c[:,-1]
    return np.hstack(parts)
def eqw_fin(years):
    return float(np.prod([eqw_curve(*YEARS[y])[-1] for y in years]))
def eqw_weekly(years):
    return np.hstack([weekly_from(eqw_curve(*YEARS[y])[None,:],
                      days[YEARS[y][0]:YEARS[y][1]+1])[0][0] for y in years])

CELLS=[("ALL6", list(range(2021,2027)))]+[(f"EX{y}", [z for z in range(2021,2027) if z!=y])
                                           for y in range(2021,2027)]
cell_fin={}
for tag, years in CELLS:
    we=eqw_weekly(years)
    wr=splice_weekly("62rand1slot", years)
    for name in ("62full1slot","62rand1slot"):
        for ci,cost in enumerate(COSTS):
            fin=splice_fin(name,years,ci); cell_fin[(tag,name,ci)]=fin
            print(f"SPLICE {tag} years={'+'.join(map(str,years))} {name} cost={cost} "
                  f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
                  f"p90={np.percentile(fin,90):.4f} geo_per_year_med={np.median(fin)**(1/len(years)):.4f}")
    # segments + mdd + weekly t at 0.5%
    for name in ("62full1slot","62rand1slot"):
        segA=splice_fin(name,[y for y in years if y<=2023],1)
        segB=splice_fin(name,[y for y in years if y>=2024],1)
        cur=splice_curve(name,years); ext=np.hstack([np.ones((30,1)),cur])
        mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
        w=splice_weekly(name,years)
        t0=[stats.ttest_1samp(w[k],0).statistic for k in range(30)]
        te=[stats.ttest_rel(w[k],we).statistic for k in range(30)]
        extra=""
        if name=="62full1slot":
            tr=[stats.ttest_rel(w[k],wr[k]).statistic for k in range(30)]
            extra=(f" wk_t_vsRAND_med={np.median(tr):.3f} p10={np.percentile(tr,10):.3f} "
                   f"p90={np.percentile(tr,90):.3f} rand_incr_med={np.median(cell_fin[(tag,name,1)])-np.median(cell_fin[(tag,'62rand1slot',1)]):.4f}")
        print(f"SPLICE_SEG {tag} {name} cost=0.005 segA2021-23_med={np.median(segA):.4f} "
              f"p10={np.percentile(segA,10):.4f} p90={np.percentile(segA,90):.4f} "
              f"segB2024-26_med={np.median(segB):.4f} p10={np.percentile(segB,10):.4f} "
              f"p90={np.percentile(segB,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
              f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
              f"p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f}{extra} nweeks={w.shape[1]}")
    print(f"SPLICE {tag} EQW product={eqw_fin(years):.4f} "
          f"segA={eqw_fin([y for y in years if y<=2023]):.4f} segB={eqw_fin([y for y in years if y>=2024]):.4f}")

# ---------- 2025 contribution quantification (0.5% main, also 3 costs) ----------
for ci,cost in enumerate(COSTS):
    allf=cell_fin[("ALL6","62full1slot",ci)]; exf=cell_fin[("EX2025","62full1slot",ci)]
    y25=fresh[("62full1slot",2025)][ci][:,-1]
    share_seed=np.log(y25)/np.log(allf)
    print(f"CONTRIB2025 cost={cost} fresh2025_med={np.median(y25):.4f} ALL6_med={np.median(allf):.4f} "
          f"EX2025_med={np.median(exf):.4f} ln2025_med={np.median(np.log(y25)):.4f} "
          f"lnALL6_med={np.median(np.log(allf)):.4f} lnEX2025_med={np.median(np.log(exf)):.4f} "
          f"log_share_from_medians={np.median(np.log(y25))/np.median(np.log(allf)):.4f} "
          f"log_share_per_seed_med={np.median(share_seed):.4f} p10={np.percentile(share_seed,10):.4f} "
          f"p90={np.percentile(share_seed,90):.4f} terminal_ratio_EX_over_ALL_med={np.median(exf/allf):.4f}")
# excess log contribution vs EQW / random at 0.5%
for ctrl, allc, exc in [("EQW", eqw_fin(list(range(2021,2027))), eqw_fin([2021,2022,2023,2024,2026])),
                        ("RAND", float(np.median(cell_fin[("ALL6","62rand1slot",1)])),
                                 float(np.median(cell_fin[("EX2025","62rand1slot",1)])))]:
    la=np.log(np.median(cell_fin[("ALL6","62full1slot",1)]))-np.log(allc)
    le=np.log(np.median(cell_fin[("EX2025","62full1slot",1)]))-np.log(exc)
    print(f"CONTRIB2025_EXCESS vs{ctrl} ln_excess_ALL6={la:.4f} ln_excess_EX2025={le:.4f} "
          f"share_removed={(la-le)/la:.4f} ctrl_ALL6={allc:.4f} ctrl_EX2025={exc:.4f}")
# each year's log share (context, diagnostic only)
for y in range(2021,2027):
    yf=fresh[("62full1slot",y)][1][:,-1]; allf=cell_fin[("ALL6","62full1slot",1)]
    print(f"CONTRIB_YEAR {y} fresh_med={np.median(yf):.4f} ln_med={np.median(np.log(yf)):.4f} "
          f"log_share_from_medians={np.median(np.log(yf))/np.median(np.log(allf)):.4f} "
          f"EX_med={np.median(cell_fin[(f'EX{y}','62full1slot',1)]):.4f}")
for tag in ("ALL6","EX2025"):
    fin=cell_fin[(tag,"62full1slot",1)]
    print(f"DISPERSION {tag} 62full1slot cost=0.005 min={fin.min():.4f} max={fin.max():.4f} "
          f"frac_below1={float((fin<1).mean()):.4f} frac_ge2={float((fin>=2).mean()):.4f}")
print("NOTE only change vs 1643 LOYO calibre: K 8->1 (1641); mask/gate/elig/hold10/substitute verbatim; no parameter scan, no passing claim")
print("NOTE LOYO cells are diagnostics only: no cell picking, no threshold/rule change; "
      "fresh splice resets cash/slots yearly + year-end forced close, differs from continuous full anchor path")
print("NOTE 2026 fresh to 2026-11-30 only (not full year); segB for EX2025 = 2024+2026")
print("DONE")
