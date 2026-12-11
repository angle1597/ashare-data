#!/usr/bin/env python3
"""HELPER_TODO #109 exit timing inside the breakout week vs Friday-close exit.

Pre-declared design (before running):
 Pool (ORACLE / conditional, NOT a tradable signal): each week, main-board stocks
  buyable at entry Friday close (price>=3, point-in-time non-ST, entry day not
  sealed limit-up, traded entry & exit Friday) ranked by entry-Fri -> exit-Fri
  return; top30 = breakout-week pool (18w definition, v2 panel). Entry at entry
  Friday close is god's-eye; this item only isolates EXIT timing conditional on
  already holding the breakout stock. No arm here is a strategy by itself.
 Mechanism: breakout weeks are attention/liquidity cascades; if the marginal
  buyer exhausts mid-week (board breaks / intraday fade), selling into remaining
  strength beats Friday; if momentum persists to Friday (highest point mostly
  day5 in prior 18w exit work), early exit only truncates the right tail.
  Money, if any, from late chasers overpaying mid-week. Failure regime: strong
  trend weeks where Friday close is the high.
 Arms (same pool, cash earns 0 after early exit until Friday, no reinvest):
  FRI            exit-Friday (last trading day) close [baseline]
  D3/D4/D5       close of 3rd/4th/5th trading day of exit week (cap at last day;
                 D5==FRI in normal 5-day weeks, differs only in holiday weeks)
  FADE5          first day intraday high >= entry*1.05 and close <= 0.95*high:
                 trigger at close, sell NEXT trading day close, cap Friday
  LU_OPEN_PROXY  daily proxy only: first day high touches limit-up
                 (H/prevC-1>=9.5%) but close not sealed (C<H*0.999, i.e. board
                 broke by close) -> sell that close. True intraday
                 "sell the minute the board opens" needs 1-min data for the
                 whole pool: coverage measured below, arm = 未核实, not run.
 Sensitivities (counted as trials): FADE3/FADE7 (threshold +-), FADE5_INTRADAY
  (sell at 0.95*high same day, optimistic upper bound, minute path 未核实),
  LU_SEALED_NEXTOPEN (first sealed limit-up day -> next day open, cap Friday,
  cf. item27 limitup_next_open), rank baskets top1/top3/top10 for FRI/D3/FADE5.
 Executability: scheduled exit day suspended or sealed limit-down -> defer to
  next traded non-limit-down day (may pass Friday), counted. Costs 0.25/0.5/1%
  roundtrip deducted per trade. Basket = weekly equal-weight top30, compounded.
 Controls: main-board buyable equal-weight Fri->Fri; same-week random 30 from
  buyable universe (200 draws). Weekly paired t for arm-FRI / arm-EW / arm-rand.
 Rolling OOS: prior 3y pick best primary arm by terminal, test next year.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1+Rc, axis=0)                      # coarse-adj price, engine convention
Hf = np.where(np.isfinite(H), H, Cf); Of = np.where(np.isfinite(O), O, Cf)
# scale intraday O/H to P units via same-day close ratio
scale = P/np.where(Cf > 0, Cf, np.nan)
HP, OP = Hf*scale, Of*scale
lu_sealed = traded & (R >= 0.095) & (Cf >= Hf*0.999)
ld_sealed = traded & (R <= -0.095) & (Cf <= np.where(np.isfinite(L), L, Cf)*1.001)
lu_touch = np.zeros_like(traded); lu_touch[1:] = traded[1:] & (Hf[1:]/Cf[:-1]-1 >= 0.095)

# ---------- weeks ----------
wk = {}
for t, ds in enumerate(days):
    y, w, _ = dt.date.fromisoformat(ds).isocalendar(); wk.setdefault((y, w), []).append(t)
weeks = [wk[k] for k in sorted(wk)]
pairs = []   # (entry_t, [exit week trading days])
for a, b in zip(weeks[:-1], weeks[1:]):
    en, ex = a[-1], b
    if days[en] >= "2021-01-01" and days[ex[-1]] <= "2026-11-30" and len(ex) >= 3:
        pairs.append((en, ex))
print(f"WEEKS pairs={len(pairs)} entry {days[pairs[0][0]]}..{days[pairs[-1][0]]} exit_last {days[pairs[-1][1][-1]]} "
      f"exit_week_len_counts={pd.Series([len(x[1]) for x in pairs]).value_counts().sort_index().to_dict()}")

ARMS = ["FRI","D3","D4","D5","FADE5","LU_OPEN_PROXY","FADE3","FADE7","FADE5_INTRADAY","LU_SEALED_NEXTOPEN"]
PRIMARY = ARMS[:6]
COSTS = [0.0025, 0.005, 0.01]

def defer(t, i):
    """first day >=t traded & not sealed limit-down (cap panel end)."""
    while t < T-1 and not (traded[t, i] and not ld_sealed[t, i]): t += 1
    return t

def exit_price(arm, en, ex, i):
    """returns (price_in_P_units, exit_t, triggered_bool, deferred_bool)"""
    last = ex[-1]; entry_p = P[en, i]
    if arm == "FRI": sched, px_t = last, None
    elif arm in ("D3","D4","D5"):
        k = int(arm[1]); sched = ex[min(k, len(ex))-1]; px_t = None
    elif arm.startswith("FADE") and arm != "FADE5_INTRADAY":
        th = int(arm[4:])/100; sched, trig = last, False
        for t in ex:
            if HP[t, i] >= entry_p*1.05 and P[t, i] <= (1-th)*HP[t, i]:
                sched = min(t+1, last); trig = True; break
        t2 = defer(sched, i); return P[t2, i], t2, trig, t2 > sched
    elif arm == "FADE5_INTRADAY":
        for t in ex:
            if HP[t, i] >= entry_p*1.05 and P[t, i] <= 0.95*HP[t, i]:
                return 0.95*HP[t, i], t, True, False
        t2 = defer(last, i); return P[t2, i], t2, False, t2 > last
    elif arm == "LU_OPEN_PROXY":
        for t in ex:
            if lu_touch[t, i] and not lu_sealed[t, i]:
                t2 = defer(t, i); return P[t2, i], t2, True, t2 > t
        t2 = defer(last, i); return P[t2, i], t2, False, t2 > last
    elif arm == "LU_SEALED_NEXTOPEN":
        for t in ex:
            if lu_sealed[t, i] and t < last:
                t2 = t+1
                if traded[t2, i] and not ld_sealed[t2, i]: return OP[t2, i], t2, True, False
                t3 = defer(t2, i); return P[t3, i], t3, True, True
        t2 = defer(last, i); return P[t2, i], t2, False, t2 > last
    else: raise ValueError(arm)
    t2 = defer(sched, i); return P[t2, i], t2, arm != "FRI", t2 > sched

rng = np.random.default_rng(20261211)
rows, wk_rows = [], []
pool_stockdays, pool_stocks = set(), set()
for wi, (en, ex) in enumerate(pairs):
    last = ex[-1]
    buyable = main & traded[en] & traded[last] & (Cf[en] >= 3) & (~ISST[en]) & (~lu_sealed[en])
    idx = np.where(buyable)[0]
    wret = P[last, idx]/P[en, idx]-1
    order = idx[np.argsort(-wret)]; top = order[:30]
    ew_ret = float(wret.mean())
    rand_wk = np.array([ (P[last, rng.choice(idx, 30, replace=False)]/P[en, rng.choice(idx,30,replace=False)]-1).mean()
                         if False else 0 for _ in range(1)])  # placeholder replaced below
    # proper random draws (same idx for entry/exit)
    draws = []
    for _ in range(200):
        sel = rng.choice(idx, 30, replace=False)
        draws.append(float((P[last, sel]/P[en, sel]-1).mean()))
    wk_rec = dict(week=wi, entry=days[en], exit_fri=days[last], n_buyable=len(idx),
                  cutoff=float(np.sort(wret)[-30]), ew=ew_ret, rand_mean=float(np.mean(draws)),
                  rand_draws=draws)
    arm_rets = {a: [] for a in ARMS}
    for rank, i in enumerate(top, 1):
        pool_stocks.add(syms[i])
        for t in ex: pool_stockdays.add((syms[i], days[t]))
        rec = dict(week=wi, entry=days[en], exit_fri=days[last], rank=rank, sym=syms[i],
                   wret_fri=float(P[last, i]/P[en, i]-1), bad_days=int(bad[ex, i].sum()))
        for a in ARMS:
            px, xt, trig, dfr = exit_price(a, en, ex, int(i))
            r = float(px/P[en, i]-1); arm_rets[a].append(r)
            rec[f"r_{a}"] = r; rec[f"trig_{a}"] = int(trig); rec[f"defer_{a}"] = int(dfr)
            rec[f"exit_{a}"] = days[xt]
        rows.append(rec)
    for a in ARMS: wk_rec[a] = float(np.mean(arm_rets[a]))
    for a in ("FRI","D3","FADE5"):
        for k in (1, 3, 10): wk_rec[f"{a}_top{k}"] = float(np.mean(arm_rets[a][:k]))
    wk_rows.append(wk_rec)
tr = pd.DataFrame(rows); wkdf = pd.DataFrame(wk_rows)
print(f"POOL trades={len(tr)} weeks={len(wkdf)} unique_stocks={len(pool_stocks)} pool_stockdays={len(pool_stockdays)} "
      f"buyable_per_week_med={wkdf.n_buyable.median():.0f} cutoff_med={wkdf.cutoff.median():.4f} bad_days_in_pool={int(tr.bad_days.sum())}")
print(f"POOL fri_wret mean={tr.wret_fri.mean():.4f} median={tr.wret_fri.median():.4f} share_neg={float((tr.wret_fri<0).mean()):.4f}")

# minute coverage from local extracts (35/36/65/119) if present
cov = set()
for p in ["helper-35/35_limit_fill/results/minute_limit_extract.csv",
          "helper-36/36_open_vwap/results/minute_extract.csv",
          "helper-65/65_cold_intraday_entry/results/minute_entry.csv",
          "helper-119/119_w4_slip/results/minute_extract.csv"]:
    fp = os.path.expanduser(f"~/workspace/goals/goal-4/hidden_files/{p}")
    if os.path.exists(fp):
        try:
            m = pd.read_csv(fp)
            if "sym" in m and "date" in m:
                s = set(zip(m.sym.astype(str), m.date.astype(str).str[:10])); cov |= s
                print(f"MINUTE_CACHE {p} rows={len(m)}")
        except Exception as e: print(f"MINUTE_CACHE {p} unreadable {e}")
inter = pool_stockdays & cov
print(f"MINUTE_COVERAGE pool_stockdays={len(pool_stockdays)} local_extract_covered={len(inter)} "
      f"share={len(inter)/max(len(pool_stockdays),1):.4f} -> intraday LU-open arm 未核实 (not run)")

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return float("nan"), float("nan"), len(x)
    t, p = stats.ttest_1samp(x, 0); return float(t), float(p), len(x)

def compound(rets, cost=0.0): return float(np.prod(1+np.asarray(rets)-cost))
def mdd(rets, cost=0.0):
    eq = np.cumprod(1+np.asarray(rets)-cost); return float((eq/np.maximum.accumulate(eq)-1).min())

res = {}
boot_rng = np.random.default_rng(7)
for a in ARMS:
    r = wkdf[a].values
    boots = [compound(r[boot_rng.integers(0, len(r), len(r))], 0.005) for _ in range(1000)]
    t_fri = tstat(r-wkdf.FRI.values); t_ew = tstat(r-wkdf.ew.values); t_rd = tstat(r-wkdf.rand_mean.values)
    # breakeven cost (weekly basket, bisection)
    lo, hi = -0.05, 0.30
    for _ in range(60):
        mid = (lo+hi)/2
        if compound(r, mid) > 1: lo = mid
        else: hi = mid
    res[a] = dict(term={str(c): round(compound(r, c), 4) for c in COSTS},
                  boot_med=round(float(np.median(boots)),4), boot_p10=round(float(np.percentile(boots,10)),4),
                  boot_p90=round(float(np.percentile(boots,90)),4), mdd_005=round(mdd(r,0.005),4),
                  wk_mean=round(float(r.mean()),4), wk_med=round(float(np.median(r)),4),
                  t_vs_fri=round(t_fri[0],3), p_vs_fri=round(t_fri[1],4),
                  t_vs_ew=round(t_ew[0],3), t_vs_rand=round(t_rd[0],3),
                  breakeven_cost=round((lo+hi)/2,4),
                  trig_share=round(float(tr[f"trig_{a}"].mean()),4),
                  defer_n=int(tr[f"defer_{a}"].sum()),
                  trade_mean=round(float(tr[f"r_{a}"].mean()),4),
                  trade_med=round(float(tr[f"r_{a}"].median()),4),
                  trade_win=round(float((tr[f"r_{a}"]>0.005).mean()),4))
    print(f"ARM {a} term025={res[a]['term']['0.0025']} term05={res[a]['term']['0.005']} term1={res[a]['term']['0.01']} "
          f"boot_med/p10/p90={res[a]['boot_med']}/{res[a]['boot_p10']}/{res[a]['boot_p90']} mdd={res[a]['mdd_005']} "
          f"wk_mean={res[a]['wk_mean']} t_vs_fri={res[a]['t_vs_fri']} p={res[a]['p_vs_fri']} t_vs_ew={res[a]['t_vs_ew']} "
          f"t_vs_rand={res[a]['t_vs_rand']} breakeven={res[a]['breakeven_cost']} trig={res[a]['trig_share']} "
          f"defers={res[a]['defer_n']} trade_mean/med/win={res[a]['trade_mean']}/{res[a]['trade_med']}/{res[a]['trade_win']}")

# controls
rand_terms = []
for j in range(200):
    rr = np.array([wkdf.rand_draws.iloc[w][j] for w in range(len(wkdf))])
    rand_terms.append(compound(rr, 0.005))
print(f"CONTROL ew_term_gross={compound(wkdf.ew.values):.4f} ew_mdd={mdd(wkdf.ew.values):.4f} "
      f"rand30_term05_med={np.median(rand_terms):.4f} p10={np.percentile(rand_terms,10):.4f} p90={np.percentile(rand_terms,90):.4f} "
      f"ew_wk_mean={wkdf.ew.mean():.4f} rand_wk_mean={wkdf.rand_mean.mean():.4f}")

# identical-to-FRI shares + exit-day distribution
for a in ARMS[1:]:
    same = float((np.abs(tr[f"r_{a}"]-tr.r_FRI) < 1e-12).mean())
    print(f"SAME_AS_FRI {a} share={same:.4f} mean_diff_trade={float((tr[f'r_{a}']-tr.r_FRI).mean()):.4f} "
          f"med_diff={float((tr[f'r_{a}']-tr.r_FRI).median()):.4f} share_better={float((tr[f'r_{a}']>tr.r_FRI+1e-12).mean()):.4f}")

# segments + yearly (0.5%)
wkdf["yr"] = wkdf.exit_fri.str[:4].astype(int)
for a in PRIMARY:
    seg1 = compound(wkdf[wkdf.yr<=2023][a].values, 0.005); seg2 = compound(wkdf[wkdf.yr>=2024][a].values, 0.005)
    yrs = {int(y): round(compound(g[a].values,0.005),4) for y,g in wkdf.groupby("yr")}
    res[a]["seg"] = [round(seg1,4), round(seg2,4)]; res[a]["yearly"] = yrs
    print(f"SEG {a} 2021-23={seg1:.4f} 2024-26={seg2:.4f} yearly={yrs}")
print(f"SEG ew gross 2021-23={compound(wkdf[wkdf.yr<=2023].ew.values):.4f} 2024-26={compound(wkdf[wkdf.yr>=2024].ew.values):.4f}")

# rolling OOS: prior 3y pick best primary, test next year
roll = []
for y in (2024, 2025, 2026):
    trn, tst = wkdf[(wkdf.yr>=y-3)&(wkdf.yr<y)], wkdf[wkdf.yr==y]
    scores = {a: compound(trn[a].values,0.005) for a in PRIMARY}
    pick = max(scores, key=scores.get)
    roll.append(dict(year=y, pick=pick, train_term=round(scores[pick],4),
                     test_pick=round(compound(tst[pick].values,0.005),4),
                     test_fri=round(compound(tst.FRI.values,0.005),4),
                     test_oracle_arm=max(PRIMARY, key=lambda a: compound(tst[a].values,0.005)),
                     test_oracle=round(max(compound(tst[a].values,0.005) for a in PRIMARY),4)))
    print(f"ROLL {roll[-1]} train_scores={ {a:round(s,3) for a,s in scores.items()} }")
print(f"ROLL_CUM pick={np.prod([r['test_pick'] for r in roll]):.4f} fri={np.prod([r['test_fri'] for r in roll]):.4f}")

# concentration / drop best 5% / regime
for a in PRIMARY:
    m = wkdf.assign(mo=wkdf.exit_fri.str[:7]).groupby("mo")[a].apply(lambda x: np.log1p(x-0.005).sum())
    top3 = m.nlargest(3); share = float(top3.sum()/m.sum()) if m.sum()>0 else float("nan")
    drop = tr[tr[f"r_{a}"] <= tr[f"r_{a}"].quantile(0.95)][f"r_{a}"].mean()
    print(f"CONC {a} top3mo={list(top3.index)} share_log={share:.4f} drop_best5_trade_mean={drop:.4f} "
          f"best5_share_of_sum={float(tr.nlargest(int(0.05*len(tr)), f'r_{a}')[f'r_{a}'].sum()/tr[f'r_{a}'].sum()):.4f}")
for name, g in [("ew_up", wkdf[wkdf.ew>0.01]), ("ew_flat", wkdf[wkdf.ew.abs()<=0.01]), ("ew_dn", wkdf[wkdf.ew<-0.01])]:
    print(f"REGIME {name} weeks={len(g)} " + " ".join(f"{a}_diff_vs_fri={g[a].mean()-g.FRI.mean():.4f}" for a in PRIMARY[1:]))
# rank baskets sensitivity
for a in ("FRI","D3","FADE5"):
    for k in (1,3,10):
        print(f"RANK {a}_top{k} term05={compound(wkdf[f'{a}_top{k}'].values,0.005):.4g} mdd={mdd(wkdf[f'{a}_top{k}'].values,0.005):.4f} wk_mean={wkdf[f'{a}_top{k}'].mean():.4f}")
# best/worst diff trades vs FRI (D3 & FADE5 & LU proxy)
for a in ("D3","FADE5","LU_OPEN_PROXY"):
    tr[f"diff_{a}"] = tr[f"r_{a}"]-tr.r_FRI
    b = tr.nlargest(5, f"diff_{a}")[["entry","sym","rank","r_FRI",f"r_{a}",f"diff_{a}"]].values.tolist()
    w_ = tr.nsmallest(5, f"diff_{a}")[["entry","sym","rank","r_FRI",f"r_{a}",f"diff_{a}"]].values.tolist()
    print(f"DIFF_BEST {a} {[[x[0],x[1],int(x[2]),round(x[3],4),round(x[4],4),round(x[5],4)] for x in b]}")
    print(f"DIFF_WORST {a} {[[x[0],x[1],int(x[2]),round(x[3],4),round(x[4],4),round(x[5],4)] for x in w_]}")
for a in ARMS[1:]:
    d_ = wkdf[a]-wkdf.FRI
    yd = {int(y): round(float((g[a]-g.FRI).mean()),4) for y,g in wkdf.groupby("yr")}
    print(f"REL {a} wk_diff_mean={d_.mean():.4f} wk_diff_med={d_.median():.4f} log_term_ratio_vs_fri={np.log(compound(wkdf[a].values,0.005)/compound(wkdf.FRI.values,0.005)):.4f} "
          f"seg_diff_21_23={wkdf[wkdf.yr<=2023][a].mean()-wkdf[wkdf.yr<=2023].FRI.mean():.4f} seg_diff_24_26={wkdf[wkdf.yr>=2024][a].mean()-wkdf[wkdf.yr>=2024].FRI.mean():.4f} yearly_diff={yd}")
print(f"WKMIN " + " ".join(f"{a}={wkdf[a].min():.4f}" for a in PRIMARY))
print(f"TRIALS primary_arms={len(PRIMARY)} sensitivity_arms={len(ARMS)-len(PRIMARY)} rank_baskets=9 costs=3 "
      f"configs_this_item={len(ARMS)+9} (x3 costs); highest cell NOT adopted without weekly-t/rolling support")
tr.to_csv(f"{OUT}/trades.csv", index=False)
wkdf.drop(columns=["rand_draws"]).to_csv(f"{OUT}/weekly.csv", index=False)
json.dump(dict(arms=res, rolling=roll, weeks=len(wkdf), trades=len(tr),
               minute_covered=len(inter), pool_stockdays=len(pool_stockdays)),
          open(f"{OUT}/results.json","w"), ensure_ascii=False, indent=1, default=str)
print("WROTE trades.csv weekly.csv results.json")
