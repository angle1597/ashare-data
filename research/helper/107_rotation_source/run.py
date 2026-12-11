#!/usr/bin/env python3
"""HELPER_TODO #107 rotation source after burst-week exit.

PRE-DECLARED (before running):
 Anchor: each ISO week, signal = last trading day. Burst stock = highest 5-day
  return r5=C[t]/C[t-5]-1 among eligible stocks WITH industry mapping; its
  sector = hot sector. (You exited it at signal close; where does next pick come from?)
 Arms (ranked list each week; buy first buyable at T+1 open: traded, open<prevclose*1.095;
  skipped sealed candidates counted; none buyable => cash that week, return 0):
  A SAME_SECTOR_CATCHUP: same sector as burst, excl burst, no limit-up in t-4..t,
    r5 in [0,0.15), rank by r5 desc (closest follower not yet burst).
  B NEW_SECTOR_FIRST_BOARD: sector != hot, first limit-up ON signal day t
    (limit-up t, none in t-20..t-1), rank by signal-day amount desc.
  C STEADY_NO_LIMIT: no limit-up in t-19..t, r20 in [0.05,0.25], r5 in [0,0.08],
    C>MA20, rank by r20 desc.
 Entry T+1 open (T+1 executable), exit entry+4 close (5 trading days incl entry);
  exit sealed limit-down/suspended extends <=10d else last price. Same for all arms.
 Costs round-trip 0.25/0.5/1% applied per traded week: net=(1+gross)*(1-cost)-1.
 Controls: RAND = random eligible pick each week (100 seeds, same buyable rule);
  RANDSEC = random same-sector eligible (100 seeds, A-matched); EW = eligible
  equal-weight entry-open->exit-close each week (gross, approx benchmark).
 Weekly non-overlapping chain = single-stock portfolio; weekly t on net weekly
  returns and on paired weekly excess vs EW / vs RAND median series.
 Variants (trials): A cap r5<0.10 / <0.20; B first-board within t-2..t (rank amount);
  C r20 cap 0.15 / 0.35; hold10 (exit entry+9) for A/B/C; entry delayed +1d for A/B/C;
  exclude best 5% weeks. Rolling OOS: for 2024/25/26 pick best arm by prior-3y
  final@0.5%, test that year; compare fixed arms.
 Mechanism: A bets sector money flow persists but follower not yet priced;
  B bets fresh sector ignition rotates in; C bets steady accumulation without
  limit-up crowding continues. Prior falsifications to confront: #45 sector
  momentum rotation failed, #46 first-board next-open buy failed all ranks.
 Industry: Sina 48-sector CURRENT snapshot proxy (sina_industry_members.csv,
  excl new_stock), NOT point-in-time, survivors only -> 行业PIT未核实.
 Universe: v2 main board, incl delisted in panel, PIT isST excl, price>=3,
  >=120 traded days, no |ret|>25% in prior 60d. Earnings-loss filter not applied (未核实).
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
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
lu = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dn = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); lu5 = rsum(lu, 5); lu20 = rsum(lu, 20)
# lu in t-20..t-1 = lu20[t]-lu[t]; first board at t: lu[t] & that==0
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
r5 = np.full_like(C, np.nan); r5[5:] = Cf[5:]/Cf[:-5]-1
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
ma20 = rsum(Cf, 20)/20
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20)

ind = pd.read_csv(f"{OUT}/sina_industry_members.csv", dtype={"code": str})
ind = ind[ind.sector_label != "new_stock"]
code6 = [s[-6:] for s in syms]
sec_of = dict(zip(ind.code.str.zfill(6), ind.sector_label))
sector = np.array([sec_of.get(c, "") for c in code6], dtype=object)
mapped = sector != ""
print(f"INDUSTRY proxy sectors={len(set(sector[mapped]))} mapped={mapped.sum()}/{N} (current snapshot, PIT未核实)")

# weekly signals: last trading day of each ISO week, signal in window, entry+4 within data
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
weeks = []
for t in range(s0, e0+1):
    iso = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    if t == e0 or dt.date.fromisoformat(days[t+1]).isocalendar()[:2] != iso:
        if t+5 <= e0+10 and t+1 < T: weeks.append(t)
print(f"WEEKS signals={len(weeks)} {days[weeks[0]]}..{days[weeks[-1]]}")
weeks_all = weeks
weeks = [t for t in weeks if (elig[t] & mapped).any()]
print(f"WEEKS with burst anchor={len(weeks)} dropped_no_elig={len(weeks_all)-len(weeks)} first={days[weeks[0]]} (panel starts 2020-09-28, >=120d rule)")

def buyable(t_sig, j, delay=0):
    e = t_sig+1+delay
    if e >= T or not traded[e, j] or not np.isfinite(O[e, j]) or O[e, j] <= 0: return False
    return O[e, j] < Cf[e-1, j]*1.095

def trade_ret(t_sig, j, hold=5, delay=0):
    e = t_sig+1+delay; x = min(e+hold-1, T-1)
    while x < min(e+hold-1+10, T-1) and (not traded[x, j] or dn[x, j]): x += 1
    return Cf[x, j]/O[e, j]-1, e, x

def ranked(t, arm, variant=""):
    el = elig[t] & mapped
    if arm == "BURST":
        idx = np.where(el)[0]; return idx[np.argsort(-r5[t, idx])]
    burst = ranked(t, "BURST")[0]; hot = sector[burst]
    if arm == "A":
        cap = {"cap10": 0.10, "cap20": 0.20}.get(variant, 0.15)
        m = el & (sector == hot) & (lu5[t] == 0) & (r5[t] >= 0) & (r5[t] < cap)
        idx = np.where(m)[0]; idx = idx[idx != burst]
        return idx[np.argsort(-r5[t, idx])]
    if arm == "B":
        if variant == "win3":  # first board in t-2..t, none in prior 20d before that board (approx: lu20-lu in window==window count & total<=1)
            fb = (lu5[t] >= 1) & (rsum(lu, 3)[t] == lu20[t]) & (lu20[t] == 1)
        else:
            fb = lu[t] & ((lu20[t]-lu[t]) == 0)
        m = el & (sector != hot) & fb
        idx = np.where(m)[0]; return idx[np.argsort(-AMT[t, idx])]
    if arm == "C":
        cap = {"cap15": 0.15, "cap35": 0.35}.get(variant, 0.25)
        m = elig[t] & (lu20[t] == 0) & (r20[t] >= 0.05) & (r20[t] <= cap) & (r5[t] >= 0) & (r5[t] <= 0.08) & (Cf[t] > ma20[t])
        idx = np.where(m)[0]; return idx[np.argsort(-r20[t, idx])]
    raise ValueError(arm)

def run_arm(arm, variant="", hold=5, delay=0, collect=False):
    gross = np.zeros(len(weeks)); rows = []; skips = 0; cand_n = []
    for wi, t in enumerate(weeks):
        idx = ranked(t, arm, variant); cand_n.append(len(idx)); pick = -1
        for j in idx:
            if buyable(t, j, delay): pick = j; break
            skips += 1
        if pick < 0:
            if collect: rows.append(dict(week=days[t], arm=arm, code="", gross=0.0, cash=1))
            continue
        g, e, x = trade_ret(t, pick, hold, delay); gross[wi] = g
        if collect:
            burst = ranked(t, "BURST")[0]
            rows.append(dict(week=days[t], arm=arm, code=syms[pick], sector=sector[pick],
                             burst=syms[burst], hot_sector=sector[burst], burst_r5=float(r5[t, burst]),
                             pick_r5=float(r5[t, pick]), pick_r20=float(r20[t, pick]),
                             entry=days[e], exit=days[x], gross=float(g), cash=0))
    return gross, skips, float(np.median(cand_n)), rows

def run_random(mode, nseed=100):
    finals = {c: [] for c in (0.0025, 0.005, 0.01)}; weekly_med = None; allw = []
    for seed in range(nseed):
        rng = np.random.default_rng(seed); gross = np.zeros(len(weeks))
        for wi, t in enumerate(weeks):
            if mode == "RANDSEC":
                burst = ranked(t, "BURST")[0]
                idx = np.where(elig[t] & (sector == sector[burst]))[0]
            else:
                idx = np.where(elig[t])[0]
            rng.shuffle(idx)
            for j in idx:
                if buyable(t, j):
                    gross[wi], _, _ = trade_ret(t, j); break
        allw.append(gross)
        for c in finals: finals[c].append(np.prod(1+np.where(gross != 0, (1+gross)*(1-c)-1, 0)))
    return finals, np.median(np.array(allw), axis=0)

# EW benchmark weekly gross
ew = np.zeros(len(weeks))
for wi, t in enumerate(weeks):
    idx = np.where(elig[t])[0]; e = t+1; x = min(e+4, T-1)
    ok = traded[e, idx] & np.isfinite(O[e, idx]) & (O[e, idx] > 0) & traded[x, idx]
    ew[wi] = np.mean(Cf[x, idx[ok]]/O[e, idx[ok]]-1)

def stats(name, gross, skips=0, cand_med=np.nan):
    traded_w = gross != 0
    out = {"arm": name, "weeks": len(weeks), "trades": int(traded_w.sum()), "cash_weeks": int((~traded_w).sum()),
           "skipped_sealed": int(skips), "cand_median": cand_med}
    for c in (0.0025, 0.005, 0.01):
        net = np.where(traded_w, (1+gross)*(1-c)-1, 0.0)
        out[f"final_{c}"] = float(np.prod(1+net))
    net = np.where(traded_w, (1+gross)*0.995-1, 0.0)
    eq = np.cumprod(1+net); peak = np.maximum.accumulate(eq)
    out.update(mean_net=float(net.mean()), median_net=float(np.median(net)),
               win=float((net[traded_w] > 0).mean()) if traded_w.any() else 0,
               gross_mean=float(gross[traded_w].mean()) if traded_w.any() else 0,
               mdd=float((eq/peak-1).min()),
               t_weekly=float(stats_t(net)), t_excess_ew=float(stats_t(net-ew)),
               final_gross=float(np.prod(1+gross)))
    # breakeven cost: prod((1+g)*(1-c))=1 over traded weeks
    if traded_w.any() and np.prod(1+gross[traded_w]) > 0:
        out["breakeven_cost"] = float(1-np.exp(-np.log(np.prod(1+gross[traded_w]))/traded_w.sum()))
    yrs = np.array([int(days[t][:4]) for t in weeks])
    out["seg_21_23"] = float(np.prod(1+net[yrs <= 2023])); out["seg_24_26"] = float(np.prod(1+net[yrs >= 2024]))
    out["yearly"] = {str(y): float(np.prod(1+net[yrs == y])) for y in range(2021, 2027)}
    # top3 months log contribution
    months = np.array([days[t][:7] for t in weeks]); ml = {}
    for mth in sorted(set(months)): ml[mth] = float(np.log1p(net[months == mth]).sum())
    top3 = sorted(ml.items(), key=lambda kv: -kv[1])[:3]
    tot = float(np.log1p(net).sum())
    out["top3_months"] = top3; out["top3_share_log"] = float(sum(v for _, v in top3)/tot) if tot > 0 else None
    out["final_ex_top3m"] = float(np.exp(tot-sum(v for _, v in top3)))
    # regimes by EW week
    out["regime"] = {}
    for lab, m in (("ew_up>2%", ew > 0.02), ("ew_down<-2%", ew < -0.02), ("ew_flat", np.abs(ew) <= 0.02)):
        out["regime"][lab] = [int(m.sum()), float(net[m].mean()), float((net-ew)[m].mean())]
    print(f"ARM {name}: trades={out['trades']}/{len(weeks)} cash={out['cash_weeks']} skip_sealed={skips} cand_med={cand_med} "
          f"final .25/.5/1%={out['final_0.0025']:.4f}/{out['final_0.005']:.4f}/{out['final_0.01']:.4f} gross={out['final_gross']:.4f} "
          f"mean_net={out['mean_net']:.4f} med={out['median_net']:.4f} win={out['win']:.3f} mdd={out['mdd']:.4f} "
          f"t={out['t_weekly']:.2f} t_exEW={out['t_excess_ew']:.2f} seg={out['seg_21_23']:.4f}/{out['seg_24_26']:.4f} "
          f"breakeven={out.get('breakeven_cost', float('nan')):.4f}")
    print(f"  yearly@0.5% " + " ".join(f"{y}={v:.4f}" for y, v in out["yearly"].items()))
    print(f"  top3m={[(m, round(v,4)) for m,v in top3]} share_log={out['top3_share_log']} final_ex_top3m={out['final_ex_top3m']:.4f}")
    print(f"  regime " + " ".join(f"{k}:n={v[0]},net={v[1]:.4f},ex={v[2]:.4f}" for k, v in out["regime"].items()))
    return out, net

def stats_t(x):
    x = np.asarray(x, float)
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x) > 1 and x.std(ddof=1) > 0 else 0.0

results = {}; nets = {}; all_rows = []
for arm in "ABC":
    g, sk, cm, rows = run_arm(arm, collect=True); all_rows += rows
    results[arm], nets[arm] = stats(arm, g, sk, cm)
    # paired vs other arms later
for a in "ABC":
    for b in "ABC":
        if a < b: print(f"PAIRED {a}-{b}: mean_diff={np.mean(nets[a]-nets[b]):.4f} t={stats_t(nets[a]-nets[b]):.2f} weeks={len(weeks)}")
print(f"EW gross final={np.prod(1+ew):.4f} mean_wk={ew.mean():.4f} t={stats_t(ew):.2f} mdd={float((np.cumprod(1+ew)/np.maximum.accumulate(np.cumprod(1+ew))-1).min()):.4f}")
yrs = np.array([int(days[t][:4]) for t in weeks])
print("EW yearly gross " + " ".join(f"{y}={np.prod(1+ew[yrs==y]):.4f}" for y in range(2021, 2027))
      + f" seg={np.prod(1+ew[yrs<=2023]):.4f}/{np.prod(1+ew[yrs>=2024]):.4f}")

for mode in ("RAND", "RANDSEC"):
    finals, med_w = run_random(mode)
    for c, v in finals.items():
        print(f"{mode} cost={c}: final p10={np.percentile(v,10):.4f} median={np.median(v):.4f} p90={np.percentile(v,90):.4f} (100 seeds)")
    results[mode] = {f"final_{c}_median": float(np.median(v)) for c, v in finals.items()}
    results[mode].update({f"final_{c}_p10": float(np.percentile(v, 10)) for c, v in finals.items()})
    results[mode].update({f"final_{c}_p90": float(np.percentile(v, 90)) for c, v in finals.items()})
    for a in "ABC":
        print(f"PAIRED {a}-{mode}median: mean_diff={np.mean(nets[a]-med_w):.4f} t={stats_t(nets[a]-med_w):.2f}")

print("VARIANTS (trials):")
var_specs = [("A","cap10",5,0),("A","cap20",5,0),("B","win3",5,0),("C","cap15",5,0),("C","cap35",5,0),
             ("A","",10,0),("B","",10,0),("C","",10,0),("A","",5,1),("B","",5,1),("C","",5,1)]
for arm, var, hold, delay in var_specs:
    g, sk, cm, _ = run_arm(arm, var, hold, delay)
    name = f"{arm}_{var or 'base'}_h{hold}_d{delay}"
    results[name], _ = stats(name, g, sk, cm)
for arm in "ABC":  # exclude best 5% weeks
    net = nets[arm].copy(); k = max(1, int(round(0.05*len(net))))
    net[np.argsort(-net)[:k]] = 0
    print(f"EXCL_BEST5% {arm}: removed={k} final@0.5%={np.prod(1+net):.4f}")

print("ROLLING OOS source-choice (prior3y best arm -> next year, @0.5%):")
oos_final = 1.0
for y in (2024, 2025, 2026):
    prior = {a: float(np.prod(1+nets[a][(yrs >= y-3) & (yrs < y)])) for a in "ABC"}
    pick = max(prior, key=prior.get); test = float(np.prod(1+nets[pick][yrs == y])); oos_final *= test
    print(f"  {y}: prior3y={ {a: round(v,4) for a,v in prior.items()} } pick={pick} test={test:.4f} "
          f"fixed=" + " ".join(f"{a}={np.prod(1+nets[a][yrs==y]):.4f}" for a in "ABC"))
print(f"  OOS chained={oos_final:.4f} vs fixed 2024-26 " + " ".join(f"{a}={results[a]['seg_24_26']:.4f}" for a in "ABC"))

tr = pd.DataFrame(all_rows); tr.to_csv(f"{OUT}/trades.csv", index=False)
for arm in "ABC":
    sub = tr[(tr.arm == arm) & (tr.cash == 0)].sort_values("gross")
    print(f"BEST {arm}: " + "; ".join(f"{r.week} {r.code} {r.gross:.4f}" for r in sub.tail(10).itertuples()))
    print(f"WORST {arm}: " + "; ".join(f"{r.week} {r.code} {r.gross:.4f}" for r in sub.head(10).itertuples()))
json.dump(results, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("TRIALS main=3 variants=11 excl_best=3 oos_choice=3 random_controls=2x100seeds")
print("DONE")
