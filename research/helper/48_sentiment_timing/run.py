#!/usr/bin/env python3
"""HELPER_TODO 48: sentiment timing vs buy-and-hold.
Hypothesis/mechanism: limit-up breadth/sealing/streaks/yesterday-limit-up
follow-through proxy risk appetite & short-term money effect; if persistent,
being in main-board equal-weight only in strong-sentiment states (or only in
weak states, contrarian washout) should beat always holding, after switch
costs. Prior LESSONS say timing rules repeatedly failed; this re-tests with
4 named indicators + 1 composite, PIT rolling thresholds, no threshold scan
on full sample for the primary rules.
Signal T close (all indicators known at T close) -> position from T+1 open
to T+2 open (open-to-open equal-weight basket formed at T, entry open
>=prev close*1.095 excluded as sealed limit-up). T+1-executable.
Indicators (main board, point-in-time non-ST, traded, close>=3, |ret|<=25%):
 nZT   = # close limit-up approx: ret>=9.5% and close>=high*0.999
 touch = # high>=prevclose*1.095 (daily-high touch proxy)
 ZB    = (touch-nZT)/touch  [炸板率 proxy: daily OHLC only, no intraday
         order/seal data; a stock touching then closing limit-up counts
         sealed even if it opened intraday; ST 5% limit excluded by
         non-ST universe; new-listing/resumption |ret|>25% excluded]
 LB    = max consecutive nZT streak ending T (suspension breaks streak)
 YZT   = mean ret on T of stocks nZT on T-1 (equal weight, |ret|<=25%)
Thresholds: percentile rank vs prior 120 trading days (excl. T, min 60).
Primary rules (10): each indicator high(>0.8)/low(<0.2) in-market else cash,
with ZB inverted in naming only via score; composite score=mean pct(nZT,
1-ZB pct, LB, YZT), high>0.8 / low<0.2. Sensitivity (counted): composite
0.7/0.3, 0.9/0.1, window250. Costs: switch charged cost/2 each way
(round trip=cost), 0.25/0.5/1%. Daily basket rebalancing turnover inside
the equal-weight proxy NOT charged (declared; favours buy-hold and timing
equally in-market, switch cost is the incremental timing cost).
Controls: buy-and-hold same series; circular-shift random timing (same
exposure & switches, 500 shifts >60d) at 0.5%.
Universe: main prefixes, incl delisted (panel), real daily isST excluded,
price>=3, listed>=65d for basket, earnings filter NOT applied (declared).
Data: ~/workspace/18w-work v2 panel (local; repo research/data/v2 chunks).
Paper only, no orders.
"""
import json, os, argparse
import numpy as np, pandas as pd
from scipy import stats

ap = argparse.ArgumentParser(); ap.add_argument("--data-dir", default=os.path.expanduser("~/workspace/18w-work"))
args = ap.parse_args(); W = args.data_dir
OUT = os.path.dirname(os.path.abspath(__file__))
COSTS = (0.0025, 0.005, 0.01)

d = np.load(f"{W}/data/cache_full5_v2.npz")
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz"); ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
nhist = np.cumsum(traded, 0)
uni = main & traded & (~ISST) & (Cf >= 3) & (~bad)
uni[0] = False
prevC = np.vstack([Cf[:1], Cf[:-1]])
zt = uni & (R >= 0.095) & (Cf >= Hf*0.999)
touch = uni & (Hf >= prevC*1.095)
nZT = zt.sum(1).astype(float); nTouch = touch.sum(1).astype(float)
ZB = np.where(nTouch > 0, (nTouch-nZT)/np.maximum(nTouch,1), np.nan)
streak = np.zeros((T,N), dtype=np.int16)
for t in range(1, T): streak[t] = np.where(zt[t], streak[t-1]+1, 0)
LB = streak.max(1).astype(float); nLB2 = (streak >= 2).sum(1); nLB3 = (streak >= 3).sum(1)
YZT = np.full(T, np.nan); YZTn = np.zeros(T, int)
for t in range(1, T):
    idx = np.where(zt[t-1] & traded[t] & (~bad[t]))[0]
    YZTn[t] = len(idx)
    if len(idx): YZT[t] = R[t, idx].mean()
# open-to-open basket return for signal day t: buy t+1 open, sell t+2 open
elig = main & traded & (~ISST) & (Cf >= 3) & (nhist >= 65) & (~bad)
oo = np.full(T, np.nan); oo_n = np.zeros(T, int)
for t in range(T-2):
    idx = np.where(elig[t] & traded[t+1] & traded[t+2] & np.isfinite(O[t+1]) & np.isfinite(O[t+2])
                   & (O[t+1] > 0) & (O[t+1] < Cf[t]*1.095))[0]
    if len(idx) < 300: continue
    r = O[t+2, idx]/O[t+1, idx]-1
    r = r[np.abs(r) <= 0.25]
    oo[t] = r.mean(); oo_n[t] = len(r)

s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30") - 2  # last signal day
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} signal_window {days[s]}..{days[e]} days={e-s+1}")
print(f"FUNNEL main_syms={int(main.sum())} uni_stockdays={int(uni[s:e+1].sum())} "
      f"zt_stockdays={int(zt[s:e+1].sum())} touch_stockdays={int(touch[s:e+1].sum())} "
      f"basket_n_median={int(np.nanmedian(oo_n[s:e+1]))} basket_n_min={int(oo_n[s:e+1][oo_n[s:e+1]>0].min())}")

def pct_prior(x, win=120, minn=60):
    out = np.full(T, np.nan)
    for t in range(T):
        lo = max(0, t-win); hist = x[lo:t]; hist = hist[np.isfinite(hist)]
        if len(hist) >= minn and np.isfinite(x[t]):
            out[t] = (np.sum(hist < x[t]) + 0.5*np.sum(hist == x[t]))/len(hist)
    return out

IND = {"nZT": nZT, "ZB": ZB, "LB": LB, "YZT": YZT}
P = {k: pct_prior(v) for k, v in IND.items()}
score = np.nanmean(np.vstack([P["nZT"], 1-P["ZB"], P["LB"], P["YZT"]]), 0)
P250 = {k: pct_prior(v, 250, 120) for k, v in IND.items()}
score250 = np.nanmean(np.vstack([P250["nZT"], 1-P250["ZB"], P250["LB"], P250["YZT"]]), 0)

for k, v in IND.items():
    x = v[s:e+1]
    print(f"IND {k}: mean={np.nanmean(x):.4f} median={np.nanmedian(x):.4f} p10={np.nanpercentile(x,10):.4f} "
          f"p90={np.nanpercentile(x,90):.4f} min={np.nanmin(x):.4f} max={np.nanmax(x):.4f} nan={int(np.isnan(x).sum())}")
print(f"IND nLB2_mean={nLB2[s:e+1].mean():.2f} nLB3_mean={nLB3[s:e+1].mean():.2f} YZTn_median={np.median(YZTn[s:e+1]):.0f}")
for y in range(2021, 2027):
    m = np.array([days[t][:4] == str(y) for t in range(s, e+1)])
    if m.sum():
        print(f"IND_YEAR {y} days={int(m.sum())} nZT={nZT[s:e+1][m].mean():.1f} ZB={np.nanmean(ZB[s:e+1][m]):.3f} "
              f"LB={LB[s:e+1][m].mean():.2f} YZT={np.nanmean(YZT[s:e+1][m])*100:.2f}% oo={np.nanmean(oo[s:e+1][m])*100:.3f}%")

# quintile forward returns (descriptive; pct rank bins)
fwd5 = np.full(T, np.nan)
for t in range(T-5): fwd5[t] = np.prod(1+oo[t:t+5])-1
print("QUINTILE forward oo 1d / 5d mean% (pct-rank bins, overlapping 5d):")
quint = {}
for k in ["nZT","ZB","LB","YZT"]:
    row = []
    for q in range(5):
        m = np.array([(q/5 <= P[k][t] < (q+1)/5) or (q == 4 and P[k][t] >= 0.8) for t in range(s, e+1)])
        idx = np.arange(s, e+1)[m]
        row.append([int(len(idx)), float(np.nanmean(oo[idx])*100), float(np.nanmean(fwd5[idx])*100)])
    quint[k] = row
    print(f" {k}: " + " | ".join(f"Q{q+1} n={r[0]} 1d={r[1]:+.3f}% 5d={r[2]:+.3f}%" for q, r in enumerate(row)))
# correlation indicator pct vs next oo
for k in ["nZT","ZB","LB","YZT"]:
    x, y = P[k][s:e+1], oo[s:e+1]; m = np.isfinite(x) & np.isfinite(y)
    print(f"CORR {k}_pct vs fwd1d r={np.corrcoef(x[m],y[m])[0,1]:+.4f} n={int(m.sum())}")

idx_all = np.arange(s, e+1)
valid = np.isfinite(oo[idx_all]) & np.isfinite(score[idx_all])
idx = idx_all[valid]; ret = oo[idx]; dts = [days[t] for t in idx]
weeks = pd.PeriodIndex(pd.to_datetime(dts), freq="W")
print(f"TIMING_DAYS {len(idx)} weeks={weeks.nunique()} {dts[0]}..{dts[-1]}")

def run_rule(pos, cost, ret=ret):
    pos = np.asarray(pos, float); prev = np.concatenate([[0.0], pos[:-1]])
    daily = pos*ret - np.abs(pos-prev)*(cost/2)
    daily[-1] -= pos[-1]*(cost/2)  # final exit
    nav = np.cumprod(1+daily); peak = np.maximum.accumulate(nav)
    return daily, nav, float(nav[-1]), float((nav/peak-1).min())

def seg_term(daily, mask): return float(np.prod(1+daily[mask])) if mask.sum() else float("nan")
yrs = np.array([int(x[:4]) for x in dts])
def weekly(daily):
    return pd.Series(daily).groupby(weeks).apply(lambda x: np.prod(1+x)-1).values
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")

RULES = {}
for k in ["nZT","ZB","LB","YZT"]:
    RULES[f"{k}_high"] = (P[k][idx] > 0.8).astype(float)
    RULES[f"{k}_low"] = (P[k][idx] < 0.2).astype(float)
RULES["COMP_high"] = (score[idx] > 0.8).astype(float)
RULES["COMP_low"] = (score[idx] < 0.2).astype(float)
SENS = {"COMP_high_p70": (score[idx] > 0.7).astype(float), "COMP_low_p30": (score[idx] < 0.3).astype(float),
        "COMP_high_p90": (score[idx] > 0.9).astype(float), "COMP_low_p10": (score[idx] < 0.1).astype(float)}

# low-turnover variants (counted trials): weekly decision, hysteresis, 5d hold
def weekly_pos(sig):
    pos=np.zeros(len(idx)); wk=pd.PeriodIndex(pd.to_datetime(dts),freq="W")
    last={}
    for i in range(len(idx)):
        if i==0 or wk[i]!=wk[i-1]: cur=last.get(wk[i-1],0.0) if i else 0.0
        pos[i]=cur; last[wk[i]]=sig[i]
    return pos
def hyst(sc, enter, exit_, high=True):
    pos=np.zeros(len(sc)); on=0.0
    for i,x in enumerate(sc):
        if high:
            if on==0 and x>enter: on=1.0
            elif on==1 and x<exit_: on=0.0
        else:
            if on==0 and x<enter: on=1.0
            elif on==1 and x>exit_: on=0.0
        pos[i]=on
    return pos
def hold5(sig):
    pos=np.zeros(len(sig))
    for i in range(len(sig)): pos[i]=sig[max(0,i-4):i+1].max()
    return pos
SENS["COMP_high_weekly"]=weekly_pos(RULES["COMP_high"])
SENS["COMP_low_weekly"]=weekly_pos(RULES["COMP_low"])
SENS["COMP_high_hyst"]=hyst(score[idx],0.8,0.5,True)
SENS["COMP_low_hyst"]=hyst(score[idx],0.2,0.5,False)
SENS["COMP_high_hold5"]=hold5(RULES["COMP_high"])
SENS["COMP_low_hold5"]=hold5(RULES["COMP_low"])
bh_daily, bh_nav, bh_term, bh_dd = run_rule(np.ones(len(idx)), 0.005)
bh_w = weekly(bh_daily)
print(f"BUYHOLD cost0.5% terminal={bh_term:.4f} maxdd={bh_dd:.4f} "
      f"seg2123={seg_term(bh_daily, yrs<=2023):.4f} seg2426={seg_term(bh_daily, yrs>=2024):.4f} "
      f"yearly=" + ",".join(f"{y}:{seg_term(bh_daily, yrs==y):.4f}" for y in range(2021,2027) if (yrs==y).any()) +
      f" weekly_t={tstat(bh_w):.3f} mean_daily={ret.mean()*100:.4f}%")
for c in COSTS:
    print(f"BUYHOLD cost={c:.4f} terminal={run_rule(np.ones(len(idx)), c)[2]:.4f}")

rng = np.random.default_rng(48)
results = {}
for name, pos in {**RULES, **SENS}.items():
    switches = int(np.sum(np.abs(np.diff(np.concatenate([[0], pos])))))
    row = {"term_gross": run_rule(pos,0.0)[2], "exposure": float(pos.mean()), "switches": switches, "in_days": int(pos.sum())}
    for c in COSTS:
        daily, nav, term, dd = run_rule(pos, c)
        row[f"term_{c}"] = term; row[f"dd_{c}"] = dd
        if c == 0.005:
            row["seg2123"] = seg_term(daily, yrs <= 2023); row["seg2426"] = seg_term(daily, yrs >= 2024)
            row["yearly"] = {str(y): seg_term(daily, yrs == y) for y in range(2021,2027) if (yrs == y).any()}
            w = weekly(daily); row["weekly_t"] = tstat(w); row["weekly_diff_t_vs_bh"] = tstat(w-bh_w)
            row["weekly_mean"] = float(w.mean()); row["bh_weekly_mean"] = float(bh_w.mean())
            # top-3 months contribution (log return share)
            mon = pd.Series(daily).groupby(pd.PeriodIndex(pd.to_datetime(dts), freq="M")).apply(lambda x: np.log1p(x).sum())
            top3 = mon.nlargest(3); row["top3_months"] = {str(k): float(v) for k, v in top3.items()}
            row["top3_log_share"] = float(top3.sum()/mon.sum()) if mon.sum() != 0 else float("nan")
            row["term_ex_top3months"] = float(np.exp(mon.sum()-top3.sum()))
            row["worst_month"] = {str(mon.idxmin()): float(np.exp(mon.min())-1)}
    # breakeven round-trip cost vs 1.0 and vs buy-hold (scan)
    for label, target in [("be_vs_1", 1.0), ("be_vs_bh", bh_term)]:
        cs = np.linspace(0, 0.10, 2001); terms = [run_rule(pos, c)[2] for c in cs]
        below = [c for c, tt in zip(cs, terms) if tt < target]
        row[label] = float(below[0]) if below else None  # None = still above at 10%
        if terms[0] < target: row[label] = 0.0
    # circular-shift random timing at 0.5%
    shifts = rng.integers(61, len(idx)-61, 500)
    rand_terms = np.array([run_rule(np.roll(pos, int(sh)), 0.005)[2] for sh in shifts])
    row["rand_median"] = float(np.median(rand_terms)); row["rand_p10"] = float(np.percentile(rand_terms,10))
    row["rand_p90"] = float(np.percentile(rand_terms,90))
    row["rand_pctile_of_actual"] = float((rand_terms < row["term_0.005"]).mean())
    results[name] = row
    print(f"RULE {name}: in={row['in_days']} expo={row['exposure']:.3f} switches={switches} "
          f"gross={row['term_gross']:.4f} term025={row['term_0.0025']:.4f} term05={row['term_0.005']:.4f} term1={row['term_0.01']:.4f} "
          f"dd05={row['dd_0.005']:.4f} seg2123={row['seg2123']:.4f} seg2426={row['seg2426']:.4f} "
          f"weekly_t={row['weekly_t']:.3f} diff_t_vs_bh={row['weekly_diff_t_vs_bh']:.3f} "
          f"rand_med={row['rand_median']:.4f} rand_p10={row['rand_p10']:.4f} rand_p90={row['rand_p90']:.4f} "
          f"actual_pctile={row['rand_pctile_of_actual']:.3f} be_vs_bh={row['be_vs_bh']} be_vs_1={row['be_vs_1']}")
    print(f"  yearly05=" + ",".join(f"{y}:{v:.4f}" for y, v in row["yearly"].items()) +
          f" top3logshare={row['top3_log_share']:.3f} ex_top3={row['term_ex_top3months']:.4f} worst_month={row['worst_month']}")

# window250 sensitivity on its valid subperiod (compare BH same days)
m250 = np.isfinite(score250[idx])
for name, pos_full in [("COMP250_high", (score250[idx] > 0.8)), ("COMP250_low", (score250[idx] < 0.2))]:
    pos = pos_full[m250].astype(float); r2 = ret[m250]
    print(f"SENS {name}: days={int(m250.sum())} {dts[int(np.argmax(m250))]}.. expo={pos.mean():.3f} "
          f"term05={run_rule(pos,0.005,r2)[2]:.4f} bh_same={run_rule(np.ones(len(r2)),0.005,r2)[2]:.4f}")

# rolling OOS: train choose best primary rule (net 0.5%), test next year
print("ROLLING_OOS train_best_of_10 -> test_year (net0.5%):")
oos = []
for test_y in (2024, 2025, 2026):
    tr, te = yrs < test_y, yrs == test_y
    if te.sum() < 20: continue
    scored = {k: run_rule(v[tr], 0.005, ret[tr])[2] for k, v in RULES.items()}
    best = max(scored, key=scored.get)
    bt = run_rule(RULES[best][te], 0.005, ret[te])[2]
    bht = run_rule(np.ones(te.sum()), 0.005, ret[te])[2]
    cht = run_rule(RULES["COMP_high"][te], 0.005, ret[te])[2]
    oos.append({"test_year": test_y, "chosen": best, "train_term": scored[best], "test_term": bt, "bh": bht, "comp_high": cht})
    print(f" test{test_y}: chosen={best} train={scored[best]:.4f} test={bt:.4f} bh={bht:.4f} comp_high={cht:.4f} test_days={int(te.sum())}")

best_name = max(RULES, key=lambda k: results[k]["term_0.005"])
terms10 = np.array([results[k]["term_0.005"] for k in RULES])
print(f"BEST_OF_10_EXPOST {best_name} term05={results[best_name]['term_0.005']:.4f} vs bh={bh_term:.4f}")
print(f"RULES10 term05 median={np.median(terms10):.4f} p10={np.percentile(terms10,10):.4f} p90={np.percentile(terms10,90):.4f} "
      f"n_beat_bh={int((terms10>bh_term).sum())}/10 n_above1={int((terms10>1).sum())}/10")
print("TRIALS primary_rules=10 sensitivity=10(+2 window250) quintile_cells=20 corr=4 rolling_selections=3 total_named=49; "
      "prior LESSONS timing families (7 rules) not re-counted here")
print(f"BH seg/yearly/weekly above; BH top-check mean_in_comp_high_days={ret[RULES['COMP_high']>0].mean()*100:.4f}% "
      f"out_days={ret[RULES['COMP_high']==0].mean()*100:.4f}% comp_low_in={ret[RULES['COMP_low']>0].mean()*100:.4f}%")

pd.DataFrame({"date": dts, "nZT": nZT[idx], "nTouch": nTouch[idx], "ZB": ZB[idx], "LB": LB[idx],
              "nLB2": nLB2[idx], "YZT": YZT[idx], "score": score[idx], "oo_next": ret,
              "comp_high": RULES["COMP_high"], "comp_low": RULES["COMP_low"]}).to_csv(f"{OUT}/daily_indicators.csv", index=False)
pd.DataFrame(results).T.to_csv(f"{OUT}/rules.csv")
json.dump({"bh_term05": bh_term, "bh_dd": bh_dd, "best": best_name, "results": results, "oos": oos,
           "quint": quint, "days": [dts[0], dts[-1]], "n_days": len(idx), "n_weeks": int(weeks.nunique())},
          open(f"{OUT}/results.json", "w"), indent=1, default=str)
print("WROTE daily_indicators.csv rules.csv results.json")
