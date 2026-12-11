#!/usr/bin/env python3
"""27-deep: sell-rule scan on cold pool D+gate lag1 (62 final version).
Baseline must reproduce 62/62-deep: 0.5% cost med 2.535 p10 2.185 mdd -0.216.
Entry identical to 62: T signal, T+1 close buy, 8 slots, gate entry-day EQW>20dMA,
eligibility recheck, random pick among candidates seeds 0..29, flat round-trip cost.
Sell rules (all T+1-executable, no same-day-close trigger fills):
  trigger observed at close of day t (t>entry), exit at close of t+1;
  limit-up rule: sealed limit-up day t -> exit at open of t+1 (explicit rule);
  max hold cap 10 trading days for early-exit rules (isolates sell timing vs 62);
  fixed-hold rules hold 3/5/10/15/20. Limit-down-sealed / not-traded exit day -> defer
  day by day (open-exit deferral converts to next close attempt). Entry day cannot sell.
Prices: P=cumprod(1+Rc) as in 10/62 engine; intraday high/open scaled by P/Cf.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz + meta.csv.
Window 2021-01-04..2026-11-30.
"""
import json, os, datetime as dt, itertools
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
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", ""): r.name for r in meta.itertuples()}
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
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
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
# stock MAs on P (adjusted level), incl. day t
def ma_arr(w):
    cs = np.vstack([np.zeros((1, N)), np.cumsum(P, 0)])
    out = np.full_like(P, np.nan); out[w-1:] = (cs[w:]-cs[:-w])/w; return out
MA5, MA10 = ma_arr(5), ma_arr(10)
HIGH_R = (Hf/Cf)  # intraday high / close same day
s_full = days.index(next(x for x in days if x >= "2021-01-04"))
e_full = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s_full]}..{days[e_full]} ({e_full-s_full+1} trading days)")

# rule spec: (name, kind, param) ; combos kind='combo' param=tuple of (kind,param)
RULES = ([(f"fixed{h}", "fixed", h) for h in (3, 5, 10, 15, 20)]
         + [(f"trail{int(x*100)}", "trail", x) for x in (0.05, 0.10, 0.15)]
         + [(f"stop{int(x*100)}", "stop", x) for x in (0.05, 0.08, 0.12)]
         + [("breakMA5", "ma", 5), ("breakMA10", "ma", 10)]
         + [("limitup_next_open", "lu", None)]
         + [(f"fade{int(x*100)}", "fade", x) for x in (0.03, 0.05, 0.07)]
         + [("combo_trail10_stop8", "combo", (("trail", 0.10), ("stop", 0.08))),
            ("combo_trail5_stop5", "combo", (("trail", 0.05), ("stop", 0.05)))])
MAXH = 10

def trigger(kind, param, t, i, ent, peak):
    """True if close-of-t info triggers exit t+1. peak = max P[ent:t+1,i]."""
    if kind == "trail": return P[t, i]/peak - 1 <= -param
    if kind == "stop": return P[t, i]/P[ent, i] - 1 <= -param
    if kind == "ma":
        ma = MA5[t, i] if param == 5 else MA10[t, i]
        return np.isfinite(ma) and P[t, i] < ma
    if kind == "lu": return bool(luS[t, i])
    if kind == "fade":
        hi_gain = HIGH_R[t, i]*P[t, i]/P[ent, i] - 1
        return hi_gain >= 0.05 and (1.0/HIGH_R[t, i] - 1) <= -param
    if kind == "combo": return any(trigger(k, p, t, i, ent, peak) for k, p in param)
    return False

COSTS_MAIN = (0.0025, 0.005, 0.01)
COST_GRID = tuple(sorted(set([round(0.001*k, 4) for k in range(31)] + [0.0025])))

def run(rule=("fixed10", "fixed", 10), mask_=None, K=8, costs=COSTS_MAIN,
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect_seed0=False):
    name, kind, param = rule
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []; reasons_all = {}; holds = []; defers = 0; expo = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
        sched = [10**9]*K; sched_open = [False]*K; reason = [""]*K; peak = [0.0]*K
        eq = np.zeros((e0-s0+1, nc)); ex_daily = np.zeros(e0-s0+1)
        for t in range(s0, e0+1):
            # exits scheduled for today (close, or open for lu rule)
            for j in range(K):
                i = hold[j]
                if i < 0 or t < sched[j]: continue
                if sched_open[j] and t < e0:
                    ok = traded[t, i] and np.isfinite(O[t, i]) and O[t, i] > 0 and (O[t, i]/Cf[t-1, i]-1 > -0.095)
                    if not ok:  # defer: convert to close attempt tomorrow
                        sched[j] = t+1; sched_open[j] = False; defers += 1; continue
                    r = P[t-1, i]/P[ent[j], i]*(O[t, i]/Cf[t-1, i]) - 1
                else:
                    if not (traded[t, i] and not dnS[t, i]) and t < e0:
                        sched[j] = t+1; defers += 1; continue
                    r = P[t, i]/P[ent[j], i] - 1
                cap[j] *= (1 + r - np.array(costs))
                reasons_all[reason[j]] = reasons_all.get(reason[j], 0) + 1
                holds.append(t-ent[j])
                if collect_seed0 and k == 0:
                    trades.append(dict(seed=k, sym=syms[i], name=name_of.get(syms[i], "未核实"),
                        ent=days[ent[j]], ex=days[t], hold=int(t-ent[j]), reason=reason[j],
                        r_gross=float(r), r_net_0p5=float(r-0.005),
                        bench_same=float(np.prod(1+mret[ent[j]+1:t+1])-1) if t > ent[j] else 0.0,
                        amt_en=float(AMT_BS[ent[j], i]) if np.isfinite(AMT_BS[ent[j], i]) else None,
                        dn_days=int(dnS[ent[j]+1:t+1, i].sum()),
                        min_r=float(np.min(P[ent[j]:t+1, i]/P[ent[j], i]-1)),
                        max_r=float(np.max(P[ent[j]:t+1, i]/P[ent[j], i]-1))))
                hold[j] = -1; sched[j] = 10**9; sched_open[j] = False
            # entries at close (after exits, as 62 engine)
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; peak[j] = P[t, i]
                        if kind == "fixed": sched[j] = t+param; reason[j] = name
                        else: sched[j] = t+MAXH; reason[j] = "maxhold10"
                        sched_open[j] = False
            # trigger scan at close t -> exit t+1 (only if earlier than current sched)
            if kind != "fixed":
                for j in range(K):
                    i = hold[j]
                    if i < 0 or t <= ent[j] or t+1 >= sched[j]: continue
                    peak[j] = max(peak[j], P[t, i])
                    if traded[t, i] and trigger(kind, param, t, i, ent[j], peak[j]):
                        sched[j] = t+1; sched_open[j] = (kind == "lu"); reason[j] = name
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(P[t, i]/P[ent[j], i])
            eq[t-s0] = v.sum(0); ex_daily[t-s0] = sum(1 for h in hold if h >= 0)/K
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0)
        ntr[k] = sum(1 for _ in holds) if k == 0 else ntr[k]
        if curve: curves.append(eq); expo.append(ex_daily)
    # ntr per seed: recount via reasons total / nsim approx -> store exact from holds split not kept; use median via rerun-free approx
    out = dict(fin=fin, mdd=mdd, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades,
               reasons=reasons_all, mean_hold=float(np.mean(holds)) if holds else None,
               med_hold=float(np.median(holds)) if holds else None,
               ntr_total=len(holds), defers=defers)
    if curve: out["curves"] = np.array(curves); out["expo"] = np.array(expo)
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = float(np.median(f))
    return dict(med=round(med, 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                cagr=round(float(med**(1/o["yrs"])-1), 3),
                mdd_med=round(float(np.median(md)), 3))

def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        i0 = max(idx[0]-1, 0); i1 = idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[str(y)] = [round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3)]
    return yr

def weekly(curve_vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(curve_vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])

def weekly_t(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    keys, a = weekly(cur, o["s"], o["e"])
    if other is None:
        dd = np.array(days[o["s"]:o["e"]+1]); wk = {}
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0)+np.log1p(mret[o["s"]+1+i])
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly(np.median(other["curves"][:, :, ci], axis=0), other["s"], other["e"])
    tt, pp = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4),
                t=round(float(tt), 2), p=round(float(pp), 4))

def breakeven(rule, target=1.0, **kw):
    o = run(rule, costs=COST_GRID, **kw)
    med = np.median(o["fin"], axis=0); p10 = np.percentile(o["fin"], 10, axis=0)
    def cross(y):
        for a in range(len(COST_GRID)-1):
            if (y[a]-target)*(y[a+1]-target) <= 0 and y[a] != y[a+1]:
                return round(float(COST_GRID[a]+(target-y[a])*(COST_GRID[a+1]-COST_GRID[a])/(y[a+1]-y[a])), 4)
        return None
    return dict(be_med=cross(med), be_p10=cross(p10),
                med_at={str(c): round(float(med[list(COST_GRID).index(c)]), 3) for c in (0.0, 0.005, 0.01, 0.015, 0.02)})

def monthly(curve_vals, s0, e0):
    dd = np.array(days[s0:e0+1]); out = {}
    for i, dstr in enumerate(dd):
        out[dstr[:7]] = curve_vals[i]  # last day of month wins (sorted)
    months = sorted(out); prev = 1.0; rets = {}
    for mo in months:
        rets[mo] = out[mo]/prev-1; prev = out[mo]
    return rets

RESULTS = {"rules": {}, "trials": {}}
print(f"TRIALS this scan: {len(RULES)} rule configs x 30 seeds x 3 costs; "
      f"+2 segments x{len(RULES)} + rolling-OOS train {len(RULES)}x3 + breakeven grid {len(COST_GRID)} costs x{len(RULES)}")
RESULTS["trials"] = dict(rule_configs=len(RULES), seeds=30, costs=3,
    note="plus prior ~15000 param sets (62/LESSONS); best-of-scan is selection-biased")

# ---- main scan ----
runs = {}
for rule in RULES:
    o = run(rule, curve=True, collect_seed0=(rule[0] in ("fixed10",)))
    runs[rule[0]] = o
    r = {f"cost{c}": summ(o, ci) for ci, c in enumerate(COSTS_MAIN)}
    r.update(ntr_per_seed=round(o["ntr_total"]/30, 1), mean_hold=round(o["mean_hold"], 2),
             med_hold=o["med_hold"], reasons=o["reasons"], defers_total=o["defers"],
             yearly_0p5=yearly(o), weekly_vs_bench=weekly_t(o))
    RESULTS["rules"][rule[0]] = r
    print(f"RULE {rule[0]:22s} 0.25% med={r['cost0.0025']['med']} 0.5% med={r['cost0.005']['med']} "
          f"p10={r['cost0.005']['p10']} p90={r['cost0.005']['p90']} mdd={r['cost0.005']['mdd_med']} "
          f"1% med={r['cost0.01']['med']} ntr/seed={r['ntr_per_seed']} mean_hold={r['mean_hold']} "
          f"reasons={o['reasons']} defers={o['defers']} wk_t_vs_bench={r['weekly_vs_bench']['t']}", flush=True)

base = runs["fixed10"]
print(f"BASELINE CHECK fixed10 0.5%: med={RESULTS['rules']['fixed10']['cost0.005']['med']} "
      f"(62: 2.535) p10={RESULTS['rules']['fixed10']['cost0.005']['p10']} (62: 2.185) "
      f"mdd={RESULTS['rules']['fixed10']['cost0.005']['mdd_med']} (62: -0.216)")

# best early-exit rule by 0.5% median (selection-biased, labelled as such)
early = [r[0] for r in RULES if r[1] != "fixed"]
best_name = max(early, key=lambda n: RESULTS["rules"][n]["cost0.005"]["med"])
best_rule = [r for r in RULES if r[0] == best_name][0]
print(f"BEST early-exit by 0.5% med (in-sample selection): {best_name} "
      f"{RESULTS['rules'][best_name]['cost0.005']}")
RESULTS["best_early"] = best_name
# collect seed0 trades for best
ob = run(best_rule, curve=True, collect_seed0=True)
runs[best_name+"_seed0"] = ob

# ---- segments ----
for rule in RULES:
    seg = {}
    for nm, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        seg[nm] = summ(run(rule, **kw), 1)
    RESULTS["rules"][rule[0]]["segments_0p5"] = seg
    print(f"SEG {rule[0]:22s} 2021-23 med={seg['2021-23']['med']} p10={seg['2021-23']['p10']} | "
          f"2024-26 med={seg['2024-26']['med']} p10={seg['2024-26']['p10']}", flush=True)

# ---- breakeven (all rules) ----
for rule in RULES:
    be = breakeven(rule)
    RESULTS["rules"][rule[0]]["breakeven"] = be
    print(f"BE {rule[0]:22s} med={be['be_med']} p10={be['be_p10']} med_at={be['med_at']}", flush=True)
# segment breakeven base+best
for nm, rule in (("fixed10", RULES[2]), (best_name, best_rule)):
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        be = breakeven(rule, **kw)
        RESULTS["rules"][nm].setdefault("breakeven_seg", {})[seg] = be
        print(f"BE-SEG {nm} {seg} med={be['be_med']} p10={be['be_p10']}", flush=True)

# ---- controls ----
bench_fin = float(np.prod(1+mret[s_full+1:e_full+1]))
lv = np.cumprod(1+mret[s_full+1:e_full+1]); bench_mdd = float((lv/np.maximum.accumulate(lv)-1).min())
print(f"BENCH main-board EQW fin={bench_fin:.3f} mdd={bench_mdd:.3f}")
RESULTS["bench"] = dict(fin=round(bench_fin, 3), mdd=round(bench_mdd, 3))
orc = run(RULES[2], mask_=elig, curve=True)
print(f"RANDOM control fixed10 gated: {{ {', '.join(str(c)+': '+str(summ(orc,ci)) for ci,c in enumerate(COSTS_MAIN))} }}")
RESULTS["random_fixed10"] = {f"cost{c}": summ(orc, ci) for ci, c in enumerate(COSTS_MAIN)}
print(f"WEEKLY t base vs bench {weekly_t(base)} ; base vs random {weekly_t(base, other=orc)} ; "
      f"best({best_name}) vs bench {weekly_t(runs[best_name])} ; best vs base {weekly_t(runs[best_name], other=base)} ; "
      f"random vs bench {weekly_t(orc)}")
RESULTS["weekly"] = dict(base_vs_bench=weekly_t(base), base_vs_random=weekly_t(base, other=orc),
    best_vs_bench=weekly_t(runs[best_name]), best_vs_base=weekly_t(runs[best_name], other=base),
    random_vs_bench=weekly_t(orc))

# ---- concentration + drop-best5% (seed0 trades, approx slot-compounded via rerun cap) ----
for nm, o in (("fixed10", base), (best_name, ob)):
    cur = np.median(o["curves"][:, :, 1], axis=0)
    mr = monthly(cur, o["s"], o["e"])
    logr = {k: np.log1p(v) for k, v in mr.items()}; tot = sum(logr.values())
    top3 = sorted(logr.items(), key=lambda kv: -kv[1])[:3]
    share = sum(v for _, v in top3)/tot if tot else None
    print(f"CONC {nm}: months={len(mr)} pos={sum(1 for v in mr.values() if v>0)} top3={[(k, round(float(v),4)) for k,v in top3]} "
          f"share_log={share:.4f} fin_without_top3={float(np.exp(tot-sum(v for _,v in top3))):.3f}")
    RESULTS.setdefault("concentration", {})[nm] = dict(
        top3=[[k, round(float(v), 4)] for k, v in top3], share_log=round(float(share), 4),
        fin_without_top3=round(float(np.exp(tot-sum(v for _, v in top3))), 3),
        months=len(mr), pos_months=int(sum(1 for v in mr.values() if v > 0)))
    tr = sorted(o["trades"], key=lambda x: -x["r_net_0p5"])
    if tr:
        tot_net = sum(x["r_net_0p5"] for x in tr); k5 = max(1, int(round(0.05*len(tr))))
        print(f"CONC-TRADES {nm} seed0 n={len(tr)} best5%({k5}) share_of_net_sum={sum(x['r_net_0p5'] for x in tr[:k5])/tot_net:.4f} "
              f"win={np.mean([x['r_net_0p5']>0 for x in tr]):.3f} mean_net={np.mean([x['r_net_0p5'] for x in tr]):.4f} "
              f"med_net={np.median([x['r_net_0p5'] for x in tr]):.4f}")
        RESULTS["concentration"][nm].update(seed0_n=len(tr),
            best5_share=round(float(sum(x['r_net_0p5'] for x in tr[:k5])/tot_net), 4),
            win=round(float(np.mean([x['r_net_0p5'] > 0 for x in tr])), 3),
            mean_net=round(float(np.mean([x['r_net_0p5'] for x in tr])), 4))

# ---- failure regimes (monthly, median curve) base + best ----
def regimes(o):
    cur = np.median(o["curves"][:, :, 1], axis=0)
    mr = monthly(cur, o["s"], o["e"])
    dd = np.array(days[o["s"]:o["e"]+1]); br = {}
    for i in range(1, len(dd)):
        mo = dd[i][:7]; br[mo] = br.get(mo, 1.0)*(1+mret[o["s"]+i])
    br = {k: v-1 for k, v in br.items()}
    amt_m = {}
    daily_amt = np.nansum(np.where(traded, AMT_BS, 0), axis=1)
    for i, dstr in enumerate(dd): amt_m.setdefault(dstr[:7], []).append(daily_amt[o["s"]+i])
    amt_m = {k: float(np.median(v)) for k, v in amt_m.items()}
    med_amt = np.median(list(amt_m.values()))
    vol_m = {}
    for i in range(1, len(dd)): vol_m.setdefault(dd[i][:7], []).append(mret[o["s"]+i])
    vol_m = {k: float(np.std(v)) for k, v in vol_m.items()}; med_vol = np.median(list(vol_m.values()))
    groups = {"bench_up>2%": [], "bench_flat": [], "bench_down<-2%": [],
              "amt_high": [], "amt_low": [], "vol_high": [], "vol_low": []}
    for mo in sorted(mr):
        if mo not in br: continue
        groups["bench_up>2%" if br[mo] > 0.02 else "bench_down<-2%" if br[mo] < -0.02 else "bench_flat"].append(mo)
        groups["amt_high" if amt_m.get(mo, 0) >= med_amt else "amt_low"].append(mo)
        groups["vol_high" if vol_m.get(mo, 0) >= med_vol else "vol_low"].append(mo)
    out = {}
    for g, mos in groups.items():
        if not mos: continue
        out[g] = dict(months=len(mos), strat_mean=round(float(np.mean([mr[x] for x in mos])), 4),
                      bench_mean=round(float(np.mean([br[x] for x in mos])), 4),
                      excess_mean=round(float(np.mean([mr[x]-br[x] for x in mos])), 4),
                      pos_share=round(float(np.mean([mr[x] > 0 for x in mos])), 3))
        print(f"REGIME {g:14s} n={len(mos)} strat={out[g]['strat_mean']} bench={out[g]['bench_mean']} excess={out[g]['excess_mean']} pos={out[g]['pos_share']}")
    return out
print("REGIMES fixed10:"); RESULTS["regimes_fixed10"] = regimes(base)
print(f"REGIMES {best_name}:"); RESULTS["regimes_best"] = regimes(runs[best_name])

# risk stats base+best
for nm, o in (("fixed10", base), (best_name, runs[best_name])):
    cur = np.median(o["curves"][:, :, 1], axis=0)
    pk = np.maximum.accumulate(cur); underwater = cur < pk
    longest = cur_run = 0
    for u in underwater:
        cur_run = cur_run+1 if u else 0; longest = max(longest, cur_run)
    mr = monthly(cur, o["s"], o["e"]); worst_mo = min(mr.items(), key=lambda kv: kv[1])
    print(f"RISK {nm}: mdd_medcurve={float((cur/pk-1).min()):.4f} longest_underwater_days={longest} "
          f"worst_month={worst_mo[0]} {worst_mo[1]:.4f} mean_expo={float(np.mean(o['expo'])):.3f}")
    RESULTS.setdefault("risk", {})[nm] = dict(mdd_medcurve=round(float((cur/pk-1).min()), 4),
        longest_underwater=int(longest), worst_month=[worst_mo[0], round(float(worst_mo[1]), 4)],
        mean_expo=round(float(np.mean(o["expo"])), 3))

# ---- rolling OOS: prior 3y pick best rule (10 seeds train), test next year (30 seeds) ----
print("ROLLING OOS (train 3y pick among 19 rules by 0.5% med, 10 seeds; test 30 seeds):")
roll = []; cum_pick = cum_base = cum_bestfull = 1.0
for ty, tr_kw, te_kw in ((2024, dict(start="2021-01-04", end="2023-12-29"), dict(start="2024-01-02", end="2024-12-31")),
                         (2025, dict(start="2022-01-04", end="2024-12-31"), dict(start="2025-01-02", end="2025-12-31")),
                         (2026, dict(start="2023-01-03", end="2025-12-31"), dict(start="2026-01-05", end="2026-11-30"))):
    scored = []
    for rule in RULES:
        o = run(rule, nsim=10, **tr_kw); scored.append((float(np.median(o["fin"][:, 1])), rule))
    scored.sort(key=lambda x: -x[0]); pick = scored[0][1]
    tp = summ(run(pick, **te_kw), 1); tb = summ(run(RULES[2], **te_kw), 1); tf = summ(run(best_rule, **te_kw), 1)
    cum_pick *= tp["med"]; cum_base *= tb["med"]; cum_bestfull *= tf["med"]
    print(f"ROLL {ty}: train_best={pick[0]} train_med={scored[0][0]:.3f} (2nd {scored[1][1][0]} {scored[1][0]:.3f}) "
          f"test_pick med={tp['med']} p10={tp['p10']} | test_fixed10 med={tb['med']} p10={tb['p10']} | "
          f"test_bestfull({best_name}) med={tf['med']} p10={tf['p10']}", flush=True)
    roll.append(dict(year=ty, pick=pick[0], train_med=round(scored[0][0], 3),
                     second=scored[1][1][0], second_med=round(scored[1][0], 3),
                     test_pick=tp, test_fixed10=tb, test_bestfull=tf))
print(f"ROLL CUM 2024-26 pick={cum_pick:.3f} fixed10={cum_base:.3f} bestfull={cum_bestfull:.3f}")
RESULTS["rolling"] = dict(years=roll, cum_pick=round(cum_pick, 3), cum_fixed10=round(cum_base, 3),
                          cum_bestfull=round(cum_bestfull, 3))

# ---- best/worst 10 seed0 base + best ----
for nm, o in (("fixed10", base), (best_name, ob)):
    tr = sorted(o["trades"], key=lambda x: -x["r_net_0p5"])
    print(f"TRADES {nm} seed0 n={len(tr)} BEST10:")
    for x in tr[:10]: print(f"  {x['sym']} {x['name']} {x['ent']}->{x['ex']} hold={x['hold']} {x['reason']} net={x['r_net_0p5']:.4f} bench={x['bench_same']:.4f}")
    print(f"TRADES {nm} seed0 WORST10:")
    for x in tr[-10:][::-1]: print(f"  {x['sym']} {x['name']} {x['ent']}->{x['ex']} hold={x['hold']} {x['reason']} net={x['r_net_0p5']:.4f} bench={x['bench_same']:.4f} min_r={x['min_r']:.4f} dn_days={x['dn_days']}")
    RESULTS.setdefault("trades_seed0", {})[nm] = dict(n=len(tr), best10=tr[:10], worst10=tr[-10:][::-1])
    pd.DataFrame(o["trades"]).to_csv(f"{OUT}/trades_{nm}_seed0.csv", index=False)

json.dump(RESULTS, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json + trades_fixed10_seed0.csv + trades_%s_seed0.csv" % best_name)
