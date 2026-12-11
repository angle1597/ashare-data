#!/usr/bin/env python3
"""70 macro & liquidity vs cold-pool monthly returns.

PRE-DECLARED (before running): hypothesis = cold/neglected main-board stocks
earn more when market liquidity expands (turnover rising, yields falling,
credit/money growth rising), because marginal buying repairs neglected names.
Family of correlation tests (counted for Holm correction):
  8 series x 2 outcomes (strat monthly, strat-bench monthly) x 2 alignments
  (contemporaneous descriptive; PIT-lagged) = 32 tests.
  PIT lag: turnover/vol/gate/rate = t-1 (known at start of month t);
           social-financing/M1/M2 = t-2 (month m published ~mid m+1, e.g.
           Oct-2026 released 2026-11-13, Sep-2026 released 2026-10-14;
           source snippets in report.md). Contemporaneous macro = lookahead,
           descriptive only, never a trading claim.
ONE pre-declared switch cell: hold cold pool in month t iff prior-month mean
  daily main-board turnover > expanding median of all prior months (min 6),
  else cash (0). No parameter search. Monthly approximation: strat monthly
  returns already net of 0.5% round-trip per trade (62-deep median curve);
  switching cost itself not modelled -> switch terminal is an upper bound.
Baseline: 62-deep D+gate lag1, 0.5% cost median terminal 2.535 (alignment
  check below compounds the embedded monthly median-curve returns).
Monthly strat/bench: copied from helper-62deep 62_deep/output.txt MONTHLY line.
Rate: OECD China long-term interest rate, monthly %, via YCharts page
  https://ycharts.com/indicators/china_long_term_interest_rates (accessed
  2026-12-11; page lists 2022-08..2026-09 only -> earlier months unverified).
Social financing / M1 / M2 yoy %: contiguous fragment 2024-11..2026-10 from
  https://justhodl.ai/china-money.html search-indexed table (PBOC figures,
  M1 new definition restated from 2024). Full 2021..2024-10 series NOT
  obtained from a public source in this run -> marked unverified, not filled.
  An older fragment 2023-06..2024-03 (old M1 caliber) is printed for
  cross-check only and NOT pooled (caliber break + gap).
Turnover/vol/gate: computed from local panel cache_full5_v2.npz +
  bs_aligned_v2.npz (same mret/gate formulas as 62-deep run.py).
Sample: strat months 2021-04..2026-11 (68m; 2021-01..03 forced cash in
  62-deep, excluded). Later zero months are real gate-closed outcomes, kept.
"""
import os, json
import numpy as np, pandas as pd
from scipy import stats

OUT = os.path.dirname(os.path.abspath(__file__))
MONTHLY = {'2021-01': (0.0, -0.0592), '2021-02': (0.0, 0.0398), '2021-03': (0.0, 0.0321), '2021-04': (0.0257, 0.0057), '2021-05': (-0.0192, 0.0537), '2021-06': (-0.0321, 0.0116), '2021-07': (-0.0523, -0.0229), '2021-08': (-0.0144, 0.0777), '2021-09': (0.0074, -0.008), '2021-10': (0.0018, -0.0217), '2021-11': (0.0054, 0.0805), '2021-12': (0.0739, 0.049), '2022-01': (0.0339, -0.082), '2022-02': (-0.0142, 0.0512), '2022-03': (-0.0359, -0.0385), '2022-04': (-0.0411, -0.1345), '2022-05': (0.1152, 0.108), '2022-06': (0.11, 0.066), '2022-07': (-0.0466, 0.0233), '2022-08': (-0.0453, -0.0188), '2022-09': (-0.0071, -0.0792), '2022-10': (-0.017, 0.0141), '2022-11': (0.05, 0.0993), '2022-12': (0.0068, -0.0339), '2023-01': (0.1018, 0.0704), '2023-02': (0.0083, 0.0288), '2023-03': (-0.0194, -0.026), '2023-04': (-0.0288, -0.0298), '2023-05': (-0.0094, -0.0167), '2023-06': (0.0178, 0.0253), '2023-07': (0.0233, 0.0272), '2023-08': (-0.018, -0.0495), '2023-09': (-0.0081, 0.002), '2023-10': (0.0003, -0.012), '2023-11': (0.0566, 0.0328), '2023-12': (-0.0368, -0.0186), '2024-01': (-0.0029, -0.1534), '2024-02': (0.0, 0.0501), '2024-03': (0.0156, 0.0454), '2024-04': (-0.0977, -0.0129), '2024-05': (-0.0001, -0.0233), '2024-06': (-0.0084, -0.0969), '2024-07': (0.0, 0.0079), '2024-08': (-0.018, -0.0334), '2024-09': (0.1269, 0.2061), '2024-10': (0.1207, 0.0549), '2024-11': (0.1287, 0.0478), '2024-12': (-0.0323, -0.0325), '2025-01': (-0.0013, -0.0203), '2025-02': (0.0764, 0.055), '2025-03': (0.0637, 0.0058), '2025-04': (-0.0194, -0.0193), '2025-05': (0.0916, 0.0505), '2025-06': (0.0511, 0.0411), '2025-07': (0.039, 0.0409), '2025-08': (0.0837, 0.0716), '2025-09': (-0.036, 0.0086), '2025-10': (0.1172, 0.0241), '2025-11': (0.0238, 0.0015), '2025-12': (0.0089, 0.0149), '2026-01': (0.128, 0.0671), '2026-02': (0.0462, 0.0375), '2026-03': (-0.0677, -0.081), '2026-04': (-0.0016, 0.0417), '2026-05': (-0.0242, -0.0456), '2026-06': (0.0, -0.0788), '2026-07': (0.0, -0.03), '2026-08': (0.0553, 0.0785), '2026-09': (-0.0039, -0.022), '2026-10': (-0.0318, -0.1076), '2026-11': (0.0, -0.0082)}
RATE = {'2022-08':2.62,'2022-09':2.76,'2022-10':2.64,'2022-11':2.89,'2022-12':2.84,
'2023-01':2.90,'2023-02':2.90,'2023-03':2.85,'2023-04':2.78,'2023-05':2.69,'2023-06':2.64,
'2023-07':2.66,'2023-08':2.56,'2023-09':2.68,'2023-10':2.69,'2023-11':2.67,'2023-12':2.56,
'2024-01':2.43,'2024-02':2.34,'2024-03':2.29,'2024-04':2.30,'2024-05':2.29,'2024-06':2.21,
'2024-07':2.15,'2024-08':2.17,'2024-09':2.15,'2024-10':2.15,'2024-11':2.02,'2024-12':1.68,
'2025-01':1.63,'2025-02':1.72,'2025-03':1.81,'2025-04':1.62,'2025-05':1.67,'2025-06':1.65,
'2025-07':1.70,'2025-08':1.84,'2025-09':1.86,'2025-10':1.80,'2025-11':1.84,'2025-12':1.85,
'2026-01':1.81,'2026-02':1.78,'2026-03':1.82,'2026-04':1.75,'2026-05':1.71,'2026-06':1.73,
'2026-07':1.71,'2026-08':1.69,'2026-09':1.68}
# month: (socfin_yoy, M1_yoy, M2_yoy) %  2024-11..2026-10 contiguous fragment
MACRO = {'2024-11':(7.8,-0.70,7.13),'2024-12':(8.0,1.20,7.27),'2025-01':(8.0,0.39,7.02),
'2025-02':(8.2,0.11,7.00),'2025-03':(8.4,1.56,6.98),'2025-04':(8.7,1.52,7.96),
'2025-05':(8.7,2.33,7.93),'2025-06':(8.9,4.62,8.29),'2025-07':(9.0,5.59,8.78),
'2025-08':(8.8,5.96,8.83),'2025-09':(8.7,7.21,8.37),'2025-10':(8.5,6.17,8.21),
'2025-11':(8.5,4.88,8.02),'2025-12':(8.3,3.78,8.54),'2026-01':(8.2,4.91,9.00),
'2026-02':(8.2,5.93,8.95),'2026-03':(7.9,5.14,8.53),'2026-04':(7.8,4.99,8.57),
'2026-05':(7.7,5.49,8.56),'2026-06':(7.4,3.97,8.00),'2026-07':(7.4,3.97,7.75),
'2026-08':(7.2,4.09,7.48),'2026-09':(7.1,3.19,7.23),'2026-10':(7.2,4.37,7.14)}
MACRO_OLD_FRAGMENT = {'2023-06':(9.0,3.1),'2023-07':(8.9,2.3),'2023-08':(9.0,2.2),
'2023-09':(9.0,2.1),'2023-10':(9.3,1.9),'2023-11':(9.4,1.3),'2023-12':(9.5,1.3),
'2024-01':(9.5,5.9),'2024-02':(9.0,1.2),'2024-03':(8.7,1.1)}  # socfin,M1 old caliber, NOT pooled

def shift_month(m, k):
    y, mm = int(m[:4]), int(m[5:7]); idx = y*12 + (mm-1) + k
    return f"{idx//12:04d}-{idx%12+1:02d}"

# ---- local liquidity proxies from panel (62-deep formulas) ----
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
AMT_BS = bs["amt"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, len(days)):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(len(days))[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(len(days))])
lvl = np.cumprod(1+mret)
ma20 = pd.Series(lvl).rolling(20).mean().values
gate = lvl > ma20
turn_day = np.nansum(np.where(main & traded, np.nan_to_num(AMT_BS), 0.0), axis=1)  # CNY/day main board
proxy = {}
for mo in sorted(set(x[:7] for x in days)):
    idx = [i for i, x in enumerate(days) if x[:7] == mo]
    if len(idx) < 10: continue
    proxy[mo] = dict(turn=float(np.mean(turn_day[idx])),
                     vol=float(np.std(mret[idx], ddof=1)*np.sqrt(21)),
                     gate=float(np.mean(gate[idx])), ndays=len(idx))
print(f"PANEL days {days[0]}..{days[-1]} proxy_months {min(proxy)}..{max(proxy)} n={len(proxy)}")

months = [mo for mo in sorted(MONTHLY) if mo >= "2021-04"]
strat = np.array([MONTHLY[mo][0] for mo in months])
bench = np.array([MONTHLY[mo][1] for mo in months])
excess = strat - bench
term_all = float(np.prod(1+np.array([MONTHLY[mo][0] for mo in sorted(MONTHLY)])))
print(f"BASELINE-ALIGN months={len(months)} ({months[0]}..{months[-1]}) "
      f"compound_all71m={term_all:.4f} (62-deep median terminal 2.535) "
      f"strat_mean_mo={strat.mean():.4f} bench_mean_mo={bench.mean():.4f} excess_mean_mo={excess.mean():.4f} "
      f"pos_months={int((strat>0).sum())}/{len(months)}")
for seg, lo, hi in [("2021-23","2021-04","2023-12"), ("2024-26","2024-01","2026-11")]:
    s = [MONTHLY[mo][0] for mo in months if lo <= mo <= hi]
    b = [MONTHLY[mo][1] for mo in months if lo <= mo <= hi]
    print(f"SEGMENT {seg}: strat_term={np.prod(1+np.array(s)):.4f} bench_term={np.prod(1+np.array(b)):.4f} n={len(s)}")

def series(name):
    """return dict month->value for each named series (level/change as named)."""
    if name == "log_turn": return {mo: np.log(v["turn"]) for mo, v in proxy.items()}
    if name == "dlog_turn":
        ms = sorted(proxy); return {ms[i]: np.log(proxy[ms[i]]["turn"]/proxy[ms[i-1]]["turn"])
                                    for i in range(1, len(ms)) if shift_month(ms[i],-1)==ms[i-1]}
    if name == "bench_vol": return {mo: v["vol"] for mo, v in proxy.items()}
    if name == "gate_share": return {mo: v["gate"] for mo, v in proxy.items()}
    if name == "rate_level": return dict(RATE)
    if name == "rate_change":
        ms = sorted(RATE); return {ms[i]: RATE[ms[i]]-RATE[ms[i-1]] for i in range(1,len(ms))}
    if name == "socfin_yoy": return {mo: v[0] for mo, v in MACRO.items()}
    if name == "m1_yoy": return {mo: v[1] for mo, v in MACRO.items()}
    raise KeyError(name)

SERIES = ["log_turn","dlog_turn","bench_vol","gate_share","rate_level","rate_change","socfin_yoy","m1_yoy"]
PIT_LAG = {s: (2 if s in ("socfin_yoy","m1_yoy") else 1) for s in SERIES}
tests = []
for name in SERIES:
    sd = series(name)
    for align in ["contemp", "pit"]:
        lag = 0 if align == "contemp" else PIT_LAG[name]
        xs, ys, es, used = [], [], [], []
        for i, mo in enumerate(months):
            src = shift_month(mo, -lag)
            if src in sd:
                xs.append(sd[src]); ys.append(strat[i]); es.append(excess[i]); used.append(mo)
        xs, ys, es = map(np.array, (xs, ys, es))
        for outcome, y in [("strat", ys), ("excess", es)]:
            if len(xs) >= 8 and np.std(xs) > 0:
                r, p = stats.pearsonr(xs, y); rho, pr = stats.spearmanr(xs, y)
            else:
                r = p = rho = pr = float("nan")
            tests.append(dict(series=name, align=align, lag=lag, outcome=outcome,
                              n=len(xs), span=f"{used[0]}..{used[-1]}" if used else "-",
                              r=float(r), p=float(p), rho=float(rho), p_rho=float(pr)))
# Holm correction over the 32 Pearson tests (family pre-declared)
order = sorted(range(len(tests)), key=lambda i: tests[i]["p"])
m_ = len(tests); prev = 0.0
for rank, i in enumerate(order):
    adj = min(1.0, (m_-rank)*tests[i]["p"]); prev = max(prev, adj)
    tests[i]["p_holm"] = prev
print(f"TRIALS family={m_} Pearson tests (8 series x 2 outcomes x 2 alignments); Spearman shown as robustness, not separate discoveries")
for t in tests:
    print(f"CORR {t['series']:12s} {t['align']:7s} lag{t['lag']} {t['outcome']:6s} n={t['n']:2d} {t['span']} "
          f"r={t['r']:+.3f} p={t['p']:.4f} p_holm={t['p_holm']:.4f} rho={t['rho']:+.3f} p_rho={t['p_rho']:.4f}")

print("GROUP terciles on PIT-lagged series (descriptive only, no p-values):")
for name in SERIES:
    sd = series(name); lag = PIT_LAG[name]
    rows = [(sd[shift_month(mo,-lag)], strat[i], excess[i]) for i, mo in enumerate(months)
            if shift_month(mo,-lag) in sd]
    if len(rows) < 15:
        print(f"GROUP {name:12s} n={len(rows)} too few for terciles, skipped"); continue
    a = np.array(rows); q1, q2 = np.quantile(a[:,0], [1/3, 2/3])
    parts = []
    for lab, sel in [("low", a[:,0]<=q1), ("mid", (a[:,0]>q1)&(a[:,0]<=q2)), ("high", a[:,0]>q2)]:
        parts.append(f"{lab}(n={int(sel.sum())},strat={a[sel,1].mean():+.4f},excess={a[sel,2].mean():+.4f})")
    print(f"GROUP {name:12s} n={len(rows)} q1={q1:.4f} q2={q2:.4f} " + " ".join(parts))

# ---- ONE pre-declared switch ----
turn_ms = sorted(proxy)
on = {}
for mo in months:
    prior = [proxy[x]["turn"] for x in turn_ms if x < mo]
    if len(prior) >= 6:
        on[mo] = bool(proxy[shift_month(mo,-1)]["turn"] > np.median(prior)) \
            if shift_month(mo,-1) in proxy else False
sw = np.array([strat[i] if on.get(mo, False) else 0.0 for i, mo in enumerate(months)])
def term_mdd(r):
    c = np.cumprod(1+r); peak = np.maximum.accumulate(c)
    return float(c[-1]), float(np.min(c/peak-1))
st, sm = term_mdd(strat); wt, wm = term_mdd(sw)
print(f"SWITCH predeclared turn>expanding-median: on_months={int(sum(on.values()))}/{len(months)} "
      f"terminal={wt:.4f} mdd_monthly={wm:.4f} mean_mo={sw.mean():.4f} | always-on terminal={st:.4f} "
      f"mdd_monthly={sm:.4f} mean_mo={strat.mean():.4f} (switch cost unmodelled, upper bound)")
for seg, lo, hi in [("2021-23","2021-04","2023-12"), ("2024-26","2024-01","2026-11")]:
    idx = [i for i, mo in enumerate(months) if lo <= mo <= hi]
    print(f"SWITCH-SEG {seg}: on={int(sum(on.get(months[i],False) for i in idx))}/{len(idx)} "
          f"switch_term={np.prod(1+sw[idx]):.4f} always_term={np.prod(1+strat[idx]):.4f}")
for y in range(2021, 2027):
    idx = [i for i, mo in enumerate(months) if mo.startswith(str(y))]
    if idx:
        print(f"YEAR {y}: strat_term={np.prod(1+strat[idx]):.4f} bench_term={np.prod(1+bench[idx]):.4f} "
              f"switch_term={np.prod(1+sw[idx]):.4f} on={int(sum(on.get(months[i],False) for i in idx))}/{len(idx)}")
# monthly t (strat vs bench paired, monthly analogue of weekly t; 62-deep weekly t=1.11)
tt = stats.ttest_rel(strat, bench)
print(f"MONTHLY-T strat vs bench paired: n={len(months)} mean_excess={excess.mean():.4f} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
print(f"MACRO-FRAGMENT socfin/M1 2024-11..2026-10 n={len(MACRO)} (new M1 caliber); "
      f"old-caliber fragment 2023-06..2024-03 n={len(MACRO_OLD_FRAGMENT)} not pooled; "
      f"2021-01..2023-05 and 2024-04..2024-10 socfin/M1: UNVERIFIED (no public full series obtained)")
print(f"RATE span {min(RATE)}..{max(RATE)} n={len(RATE)}; 2021-01..2022-07 rate: UNVERIFIED from accessed page")

rows = []
for i, mo in enumerate(months):
    rows.append(dict(month=mo, strat=strat[i], bench=bench[i], excess=excess[i],
                     turn_cny_day=proxy.get(mo, {}).get("turn"), bench_vol=proxy.get(mo, {}).get("vol"),
                     gate_share=proxy.get(mo, {}).get("gate"), rate_pct=RATE.get(mo),
                     socfin_yoy=MACRO.get(mo, (None,)*3)[0], m1_yoy=MACRO.get(mo, (None,)*3)[1],
                     m2_yoy=MACRO.get(mo, (None,)*3)[2], switch_on=on.get(mo)))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "monthly.csv"), index=False)
json.dump(dict(tests=tests, switch=dict(on_months=int(sum(on.values())), terminal=wt, mdd=wm),
               baseline_compound=term_all), open(os.path.join(OUT, "results.json"), "w"), indent=1)
print("WROTE monthly.csv results.json")
