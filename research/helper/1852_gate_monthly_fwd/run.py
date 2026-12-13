"""1852 gate monthly ex-ante forward check (description only, no gate tuning, no verdict).

Gate frozen from 1765/1841/1844: main-board EW daily return mret (main & traded
& |r|<=0.25), level=cumprod(1+mret), above = level > MA20(level); decision state
for trading day t is above[t-1] (known at t-1 close).
Monthly: for predictor month m, gate_open_share = mean(above[t-1]) over trading
days t in m; open month = share>0.5, closed month = share<=0.5 (predeclared
majority split, not scanned). Forward return = EW return of month m+1
(compounded mret over m+1 trading days, gross, no cost). Robustness (also
predeclared, not a search): month-end state above[last day of m] grouping.
Contemporaneous month-m EW return printed only as mechanical contrast
(gate is built from the same EW level, same-month correlation is expected
by construction and is NOT evidence of timing skill).
Anchor: 62 frozen single-stock cold, current arm, flat 0.5%, 30 seeds,
median must = 2.3442 (1844 engine verbatim, trimmed to current/0.5% only);
mismatch stops. Window 2021-01-04..2026-11-30. 0 parameter search.
Pseudo-OOS: gate/params saw thru 2026-11; true OOS from 2026-12-14 unverified.
"""
import os, warnings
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF1852 gate: mret=main&traded&~bad daily EW mean Rc; lvl=cumprod(1+mret); above=lvl>MA20(lvl); "
      "day-t decision state=above[t-1]; month share=mean(above[t-1], t in m); open month share>0.5; "
      "fwd=EW compounded return of m+1 gross no cost; month-end state=above[last day m] robustness; "
      "same-month EW return = mechanical contrast only.")

m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# ---------- 62 anchor (1844 verbatim, current arm flat 0.5% only) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t] = idx
print(f"FUNNEL1852 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)}")

def run62(k, cost=0.005, Hd=10):
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1)
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1; cash *= (1+r-cost); hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+Hd; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+Hd
        eq[t-s0] = cash*P[t, hold]/P[ent, hold] if hold >= 0 else cash
    return eq

curves = np.array([run62(k) for k in range(30)])
fin = curves[:, -1]
ext = np.hstack([np.ones((30, 1)), curves])
mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
eqw_term = float(np.prod(1+mret[s0:e0+1]))
med62 = float(np.median(fin))
print(f"ANCHOR1852 62_current_flat0.005 med={med62:.4f} must=2.3442 p10={np.percentile(fin,10):.4f} "
      f"p90={np.percentile(fin,90):.4f} min={fin.min():.4f} max={fin.max():.4f} below1={(fin<1).mean():.4f} "
      f"ge2={(fin>=2).mean():.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} eqw_term={eqw_term:.4f} "
      f"match={abs(med62-2.3442)<0.00005}")
if abs(med62-2.3442) >= 0.00005:
    print("STOP anchor62 mismatch"); raise SystemExit(1)
for y0, y1, lab in [(2021, 2023, "seg21_23"), (2024, 2026, "seg24_26")]:
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
    print(f"ANCHORSEG1852 {lab}={np.median(curves[:, idx[-1]]/base):.4f}")
yrs62 = []
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
    yrs62.append(float(np.median(curves[:, idx[-1]]/base)))
print("ANCHORYRS1852 " + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs62)))

# ---------- monthly gate share vs next-month EW ----------
months = sorted(set(x[:7] for x in dts))
midx = {mo: [s0+i for i, x in enumerate(dts) if x[:7] == mo] for mo in months}
rows = []
for j, mo in enumerate(months):
    idx = midx[mo]
    share = float(np.mean([above[t-1] for t in idx]))
    ew_m = float(np.prod(1+mret[idx])-1)
    fwd = float(np.prod(1+mret[midx[months[j+1]]])-1) if j+1 < len(months) else np.nan
    rows.append(dict(mo=mo, nd=len(idx), share=share, open_share=share > 0.5,
                     end_state=bool(above[idx[-1]]), ew=ew_m, fwd=fwd))
for r in rows:
    print(f"MONTH1852 {r['mo']} ndays={r['nd']} gate_share={r['share']:.4f} open_month={int(r['open_share'])} "
          f"end_state={int(r['end_state'])} ew_month={r['ew']:.4f} ew_next={r['fwd']:.4f}" if np.isfinite(r['fwd'])
          else f"MONTH1852 {r['mo']} ndays={r['nd']} gate_share={r['share']:.4f} open_month={int(r['open_share'])} "
               f"end_state={int(r['end_state'])} ew_month={r['ew']:.4f} ew_next=NA_no_next_month_in_data")
obs = [r for r in rows if np.isfinite(r['fwd'])]
print(f"FUNNEL1852 months={len(months)} {months[0]}..{months[-1]} fwd_obs={len(obs)} "
      f"predictor_months={obs[0]['mo']}..{obs[-1]['mo']} fwd_months={months[1]}..{months[-1]} "
      f"open_months={sum(r['open_share'] for r in obs)} closed_months={sum(not r['open_share'] for r in obs)} "
      f"end_open={sum(r['end_state'] for r in obs)} end_closed={sum(not r['end_state'] for r in obs)} "
      f"share_mean={np.mean([r['share'] for r in obs]):.4f} share_med={np.median([r['share'] for r in obs]):.4f}")

def grp(label, sel, key='fwd'):
    a = np.array([r[key] for r in obs if sel(r)], float)
    comp = float(np.prod(1+a)); seq = np.concatenate([[1.0], np.cumprod(1+a)])
    gmdd = float((seq/np.maximum.accumulate(seq)-1).min())
    t0 = float(stats.ttest_1samp(a, 0).statistic) if len(a) > 1 else np.nan
    print(f"GROUP1852 {label} n={len(a)} mean={a.mean():.4f} med={np.median(a):.4f} sd={a.std(ddof=1):.4f} "
          f"win={(a>0).mean():.4f} min={a.min():.4f} max={a.max():.4f} t_vs0={t0:.3f} "
          f"group_compounded={comp:.4f} group_seq_mdd={gmdd:.4f} share_mean={np.mean([r['share'] for r in obs if sel(r)]):.4f}")
    return a

def diff(label, a, b):
    w = stats.ttest_ind(a, b, equal_var=False)
    print(f"DIFF1852 {label} mean_diff={a.mean()-b.mean():.4f} med_diff={np.median(a)-np.median(b):.4f} "
          f"welch_t={w.statistic:.3f} welch_p={w.pvalue:.4f} win_diff={(a>0).mean()-(b>0).mean():.4f}")

allfwd = grp("ALL_fwd", lambda r: True)
op = grp("OPEN_share_fwd", lambda r: r['open_share'])
cl = grp("CLOSED_share_fwd", lambda r: not r['open_share'])
diff("OPEN_minus_CLOSED_share_fwd", op, cl)
eo = grp("ENDOPEN_fwd", lambda r: r['end_state'])
ec = grp("ENDCLOSED_fwd", lambda r: not r['end_state'])
diff("ENDOPEN_minus_ENDCLOSED_fwd", eo, ec)
# mechanical contemporaneous contrast
opc = grp("OPEN_share_same_month", lambda r: r['open_share'], key='ew')
clc = grp("CLOSED_share_same_month", lambda r: not r['open_share'], key='ew')
diff("OPEN_minus_CLOSED_same_month_MECHANICAL", opc, clc)

share = np.array([r['share'] for r in obs]); fwd = np.array([r['fwd'] for r in obs]); ew = np.array([r['ew'] for r in obs])
for lab, x, y in [("share_vs_fwd", share, fwd), ("share_vs_same_month", share, ew)]:
    pr = stats.pearsonr(x, y); sr = stats.spearmanr(x, y)
    sl, ic, rv, pv, se = stats.linregress(x, y)
    print(f"CORR1852 {lab} pearson={pr.statistic:.4f} pearson_p={pr.pvalue:.4f} spearman={sr.statistic:.4f} "
          f"spearman_p={sr.pvalue:.4f} ols_slope_per_1.0_share={sl:.4f} slope_per_10pp={sl*0.1:.4f} intercept={ic:.4f} slope_p={pv:.4f}")
for lab, x in [("share", share), ("fwd", fwd)]:
    print(f"AUTOCORR1852 {lab} lag1={np.corrcoef(x[:-1], x[1:])[0,1]:.4f} n={len(x)}")

# segments + yearly (by predictor month year)
for lab, y0, y1 in [("seg21_23", 2021, 2023), ("seg24_26", 2024, 2026)]:
    sub = [r for r in obs if y0 <= int(r['mo'][:4]) <= y1]
    a = np.array([r['fwd'] for r in sub if r['open_share']]); b = np.array([r['fwd'] for r in sub if not r['open_share']])
    w = stats.ttest_ind(a, b, equal_var=False) if len(a) > 1 and len(b) > 1 else None
    print(f"SEG1852 {lab} n={len(sub)} open_n={len(a)} closed_n={len(b)} open_mean={a.mean():.4f} closed_mean={b.mean():.4f} "
          f"diff={a.mean()-b.mean():.4f} welch_t={w.statistic:.3f} welch_p={w.pvalue:.4f} "
          f"all_mean={np.mean([r['fwd'] for r in sub]):.4f} share_mean={np.mean([r['share'] for r in sub]):.4f}")
for y in range(2021, 2027):
    sub = [r for r in obs if int(r['mo'][:4]) == y]
    if not sub: continue
    a = [r['fwd'] for r in sub if r['open_share']]; b = [r['fwd'] for r in sub if not r['open_share']]
    print(f"YEAR1852 {y} n={len(sub)} open_n={len(a)} closed_n={len(b)} "
          f"open_mean={np.mean(a) if a else float('nan'):.4f} closed_mean={np.mean(b) if b else float('nan'):.4f} "
          f"diff={(np.mean(a)-np.mean(b)) if a and b else float('nan'):.4f} "
          f"all_fwd_mean={np.mean([r['fwd'] for r in sub]):.4f} share_mean={np.mean([r['share'] for r in sub]):.4f} "
          f"endopen_n={sum(r['end_state'] for r in sub)}")
# extremes: best/worst fwd months by group
srt = sorted(obs, key=lambda r: r['fwd'])
print("EXTREME1852 worst5=" + ",".join(f"{r['mo']}:share{r['share']:.2f}:fwd{r['fwd']:.4f}" for r in srt[:5]) +
      " best5=" + ",".join(f"{r['mo']}:share{r['share']:.2f}:fwd{r['fwd']:.4f}" for r in srt[-5:]))
print("TRIALS1852 groupings=2 predeclared (share-majority, month-end state) x fwd + 1 mechanical same-month contrast; "
      "threshold 0.5 frozen majority, no scan, no gate tuning, no split-half, no passing verdict (292); "
      "monthly fwd non-overlapping but share autocorrelated -> t/p optimistic; EW gross no cost, incl ST/low-price (1765 caliber)")
print("NOTE1852 description only; compare 1796 (gate picks beta timing not stock excess), 1801 (positive contribution "
      "concentrated 2024/2026), 1811 (absence pricing divergence = blocked excess); this item adds only the "
      "ex-ante monthly-share -> next-month EW cut, does not re-claim those conclusions.")
