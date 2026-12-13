#!/usr/bin/env python3
"""1611: industry concentration of W4 / cold-62 signals + terminal after
excluding top-3 industries (post-hoc diagnostic, no upgrade).

Frozen legs copied from 1596 run.py (helper-1307/1596_task):
 cold62: main, real isST excl, price>=3, hist>=120, no |r|>25% in 61d;
  mask r20 pct>0.6 & amt20 pct<=0.2 & off60 pct<=0.2 within eligible;
  gate main-EQW>MA20 on entry day; signal t-1, buy t close (excl sealed LU),
  8 slots random, hold 10d close sell, defer limit-down/halt.
 W4 strict: prev day LU>=9.5%, prior 2 days no LU, rp60<=0.5, main nonST
  price>=3; buy next open in [0.96,0.97]*prevclose, sell next close
  (defer LD/halt), single stock 1w lot fraction, same-day multi random 1.
Industry: local Shenwan rows exist only for 630 cold candidates of the
2024 window (1560+1565 sw_rows, 600 codes) -> coverage on 2021-26 signals
computed below; primary mapping is therefore the local Sina 49-label
static snapshot (2026-12-11, helper-45 sina_industry_members.csv,
sha256[:16]=fb8187c7913d1d83), NOT Shenwan L1 and NOT point-in-time
(unverified / lookahead in classification). '次新股' and 5 duplicated
codes -> UNMAPPED. Top-3 = by signal stock-day share among mapped
industries, per leg; exclusion removes those industries from the
candidate pool only (eligibility/percentiles/gate unchanged), same seeds.
Contribution = additive sum of per-trade net return x slot weight
(cold 1/8, W4 lot fraction f) at 0.5% cost, 30-seed aggregate /30;
ignores compounding, labelled as such.
"""
import os, hashlib
from collections import Counter, defaultdict
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
codes = [s[-6:] for s in syms]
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
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")

valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf-L60b)/(H60b-L60b)
def w4_signals():
    sig = {}
    for t in range(3, T):
        c = LU[t-1] & ~LU[t-2] & ~LU[t-3] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
            & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
        cand = np.where(c)[0]
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i])]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else: eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else: eq[t-s] = cur
    return eq

s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; COSTS = (0.0025, 0.005, 0.01)
print(f"window {days[s0]}..{days[e0]} ndays={e0-s0+1}")

# ---- industry mapping (Sina static primary; Shenwan local coverage check) ----
sina_path = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
sha = hashlib.sha256(open(sina_path, "rb").read()).hexdigest()[:16]
sdf = pd.read_csv(sina_path, dtype=str)
dup = set(sdf[sdf.duplicated("code", keep=False)]["code"])
sina = {}
for _, row in sdf.iterrows():
    if row["code"] in dup or row["sector_name"] == "次新股": continue
    sina[row["code"]] = row["sector_name"]
ind = np.array([sina.get(c, "UNMAPPED") for c in codes])
print(f"SINA rows={len(sdf)} labels={sdf['sector_name'].nunique()} sha16={sha} dup_codes={sorted(dup)} "
      f"mapped_codes={len(sina)} panel_mapped={int((ind!='UNMAPPED').sum())}/{N}={np.mean(ind!='UNMAPPED'):.4f}")

sw_frames = []
for p in ["~/workspace/goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv",
          "~/workspace/goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv"]:
    sw_frames.append(pd.read_csv(os.path.expanduser(p), dtype=str))
swdf = pd.concat(sw_frames, ignore_index=True).drop_duplicates()
sw_by_code = defaultdict(list)
for _, row in swdf.iterrows():
    sw_by_code[row["code"]].append((row["VARYDATE"], row["F004V_menlei"]))
for c in sw_by_code: sw_by_code[c].sort()
print(f"SHENWAN_LOCAL rows={len(swdf)} codes={len(sw_by_code)} labels={swdf['F004V_menlei'].nunique()} "
      f"(1560+1565, only 630 cold candidates of 2024 window)")
def sw_pit(code, date):
    rows = sw_by_code.get(code)
    if not rows: return None
    lab = None
    for vd, menlei in rows:
        if vd <= date: lab = menlei
        else: break
    return lab

# ---- cold candidates (deterministic signal layer) ----
def cold_cands(excl=frozenset(), excl_sw=frozenset()):
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if excl: idx = np.array([i for i in idx if ind[i] not in excl], dtype=int)
        if excl_sw: idx = np.array([i for i in idx if sw_pit(codes[i], days[t]) not in excl_sw], dtype=int)
        if len(idx): cands[t] = idx
    return cands
def cold_run(cands, K=8, Hd=10, costs=COSTS, nsim=30):
    nc = len(costs); curves = []; ntr = np.zeros(nsim); all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntl = 0; trades = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
                    trades.append((ent[j], t, int(i), float(r)))
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; all_trades.append(trades)
    return dict(curves=np.array(curves), ntr=ntr, trades=all_trades)

sig = w4_signals()
sig_win = {t: v for t, v in sig.items() if s0 <= t < e0}
cold_c = cold_cands()
cold_sig_pairs = [(t, int(i)) for t in range(s0, e0) if cold_c[t] is not None for i in cold_c[t]]
w4_sig_pairs = [(t, i) for t, v in sorted(sig_win.items()) for i in v]
print(f"SIGNALS cold62 candidate_stockdays={len(cold_sig_pairs)} days_with={sum(1 for t in range(s0,e0) if cold_c[t] is not None)} "
      f"distinct={len(set(i for _,i in cold_sig_pairs))} | W4 candidate_stockdays={len(w4_sig_pairs)} sig_days={len(sig_win)} "
      f"distinct={len(set(i for _,i in w4_sig_pairs))}")
for lab, pairs in [("cold62", cold_sig_pairs), ("W4", w4_sig_pairs)]:
    cov = np.mean([sw_pit(codes[i], days[t]) is not None for t, i in pairs])
    unm = np.mean([ind[i] == "UNMAPPED" for _, i in pairs])
    print(f"COVERAGE {lab} shenwan_pit={cov:.4f} sina_unmapped={unm:.4f}")

cold_base = cold_run(cold_c)
w4_base_tr = [w4_trades(s0, e0, k, sig) for k in range(30)]
print(f"TRADES cold_med={int(np.median(cold_base['ntr']))} W4_med={int(np.median([len(t) for t in w4_base_tr]))}")

def dist(lab, sig_pairs, exec_items):
    """exec_items: list of (i, net_contrib) aggregated over 30 seeds."""
    sc = Counter(ind[i] for _, i in sig_pairs)
    ec = Counter(); contrib = defaultdict(float)
    for i, c in exec_items:
        ec[ind[i]] += 1; contrib[ind[i]] += c
    tot_s, tot_e, tot_c = sum(sc.values()), sum(ec.values()), sum(contrib.values())
    hhi = sum((v/tot_s)**2 for v in sc.values())
    print(f"DIST {lab} industries_present={len(sc)} HHI_sig={hhi:.4f} effN={1/hhi:.2f} "
          f"exec_total_30seed={tot_e} contrib_total_per_seed={tot_c/30:.4f}")
    rows = []
    for name, n in sc.most_common():
        rows.append((name, n, n/tot_s, ec.get(name, 0)/30, ec.get(name, 0)/tot_e,
                     contrib.get(name, 0)/30, contrib.get(name, 0)/tot_c if tot_c else np.nan))
        print(f"  {lab} {name} sig={n} sig_share={n/tot_s:.4f} exec_per_seed={ec.get(name,0)/30:.2f} "
              f"exec_share={ec.get(name,0)/tot_e:.4f} contrib_per_seed={contrib.get(name,0)/30:.4f} "
              f"contrib_share={contrib.get(name,0)/tot_c:.4f}")
    top3_sig = [r[0] for r in rows if r[0] != "UNMAPPED"][:3]
    by_contrib = sorted([r for r in rows if r[0] != "UNMAPPED"], key=lambda r: -r[6])
    top3_con = [r[0] for r in by_contrib[:3]]
    print(f"TOP3 {lab} by_sig={top3_sig} sig_share_sum={sum(r[2] for r in rows if r[0] in top3_sig):.4f} "
          f"exec_share_sum={sum(r[4] for r in rows if r[0] in top3_sig):.4f} "
          f"contrib_share_sum={sum(r[6] for r in rows if r[0] in top3_sig):.4f}")
    print(f"TOP3 {lab} by_contrib={top3_con} contrib_share_sum={sum(r[6] for r in by_contrib[:3]):.4f} "
          f"sig_share_sum={sum(r[2] for r in rows if r[0] in top3_con):.4f}")
    return top3_sig, top3_con

cold_exec = [(i, (r-0.005)/8) for trades in cold_base["trades"] for _, _, i, r in trades]
w4_exec = [(t["i"], t["f"]*(t["r"]-0.005)) for trades in w4_base_tr for t in trades]
cold_top3, cold_top3c = dist("cold62", cold_sig_pairs, cold_exec)
w4_top3, w4_top3c = dist("W4", w4_sig_pairs, w4_exec)

# ---- stats helpers ----
def st(curves):
    fin = curves[:, -1]; pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
eqw_curve = np.cumprod(1+mret[s0:e0+1])[None, :]
we = weekly(eqw_curve)[0]
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(we)}")
def report(lab, curves_by_cost):
    for ci, cost in enumerate(COSTS):
        print(f"RESULT {lab} cost{cost} {st(curves_by_cost[ci])}")
    cur = curves_by_cost[1]
    print(f"SEG {lab} 2021-23 med={np.median(seg(cur,2021,2023)):.4f} 2024-26 med={np.median(seg(cur,2024,2026)):.4f}")
    print("YEAR " + lab + " " + " ".join(f"{y}={np.median(seg(cur,y,y)):.4f}" for y in range(2021, 2027)))
    w = weekly(cur); ts = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    print(f"WEEKT {lab} vsEQW t_med={np.median(ts):.3f} p10={np.percentile(ts,10):.3f} p90={np.percentile(ts,90):.3f}")
    prod = np.ones(len(cur))
    for y in range(2023, 2027): prod *= seg(cur, y, y)
    print(f"ROLL pseudoOOS {lab} 2023-26 yearly-fixed product med={np.median(prod):.4f} "
          f"p10={np.percentile(prod,10):.4f} p90={np.percentile(prod,90):.4f}")
    return float(np.median(cur[:, -1]))

def cold_curves(run): return [run["curves"][:, :, ci] for ci in range(3)]
def w4_curves(tr_list): return [np.array([w4_curve(tr_list[k], s0, e0, cost) for k in range(30)]) for cost in COSTS]

base_cold_med = report("cold62_base", cold_curves(cold_base))
base_w4_med = report("W4_base", w4_curves(w4_base_tr))

# ---- exclusion reruns (post-hoc) ----
for lab, top3 in [("cold62_excl_sigTop3", cold_top3), ("cold62_excl_conTop3", cold_top3c)]:
    if lab.endswith("conTop3") and set(top3) == set(cold_top3):
        print(f"SKIP {lab} same set as sigTop3"); continue
    run = cold_run(cold_cands(frozenset(top3)))
    print(f"EXCL {lab} industries={top3} trades_med={int(np.median(run['ntr']))}")
    med = report(lab, cold_curves(run))
    print(f"DELTA {lab} med05 {med:.4f} vs base {base_cold_med:.4f} delta={med-base_cold_med:+.4f} ratio={med/base_cold_med:.4f}")
for lab, top3 in [("W4_excl_sigTop3", w4_top3), ("W4_excl_conTop3", w4_top3c)]:
    if lab.endswith("conTop3") and set(top3) == set(w4_top3):
        print(f"SKIP {lab} same set as sigTop3"); continue
    sig_ex = {t: [i for i in v if ind[i] not in set(top3)] for t, v in sig.items()}
    sig_ex = {t: v for t, v in sig_ex.items() if v}
    tr = [w4_trades(s0, e0, k, sig_ex) for k in range(30)]
    print(f"EXCL {lab} industries={top3} trades_med={int(np.median([len(t) for t in tr]))} sig_days={sum(1 for t in sig_ex if s0<=t<e0)}")
    med = report(lab, w4_curves(tr))
    print(f"DELTA {lab} med05 {med:.4f} vs base {base_w4_med:.4f} delta={med-base_w4_med:+.4f} ratio={med/base_w4_med:.4f}")

# ---- Shenwan-PIT layer (partial coverage, covered subset only) ----
def dist_sw(lab, sig_pairs, exec_triples):
    sc = Counter(); covered = 0
    for t, i in sig_pairs:
        lab_sw = sw_pit(codes[i], days[t])
        if lab_sw: sc[lab_sw] += 1; covered += 1
    ec = Counter(); contrib = defaultdict(float)
    for t, i, c in exec_triples:
        lab_sw = sw_pit(codes[i], days[t])
        if lab_sw: ec[lab_sw] += 1; contrib[lab_sw] += c
    tot_c = sum(contrib.values())
    print(f"DIST_SW {lab} covered_sig={covered}/{len(sig_pairs)}={covered/len(sig_pairs):.4f} "
          f"industries={len(sc)} contrib_covered_per_seed={tot_c/30:.4f}")
    for name, n in sc.most_common():
        print(f"  SW {lab} {name} sig={n} share_covered={n/covered:.4f} share_all={n/len(sig_pairs):.4f} "
              f"exec_per_seed={ec.get(name,0)/30:.2f} contrib_share_covered={contrib.get(name,0)/tot_c if tot_c else float('nan'):.4f}")
    top3 = [n for n, _ in sc.most_common(3)]
    print(f"TOP3_SW {lab} by_sig_covered={top3} share_covered={sum(sc[n] for n in top3)/covered:.4f} "
          f"share_all={sum(sc[n] for n in top3)/len(sig_pairs):.4f}")
    return top3
cold_exec_t = [(en, i, (r-0.005)/8) for trades in cold_base["trades"] for en, _, i, r in trades]
w4_exec_t = [(t["en"], t["i"], t["f"]*(t["r"]-0.005)) for trades in w4_base_tr for t in trades]
cold_sw_top3 = dist_sw("cold62", cold_sig_pairs, cold_exec_t)
w4_sw_top3 = dist_sw("W4", w4_sig_pairs, w4_exec_t)
run = cold_run(cold_cands(excl_sw=frozenset(cold_sw_top3)))
print(f"EXCL cold62_excl_swTop3 industries={cold_sw_top3} trades_med={int(np.median(run['ntr']))}")
med = report("cold62_excl_swTop3", cold_curves(run))
print(f"DELTA cold62_excl_swTop3 med05 {med:.4f} vs base {base_cold_med:.4f} delta={med-base_cold_med:+.4f} ratio={med/base_cold_med:.4f}")
sig_ex = {t: [i for i in v if sw_pit(codes[i], days[t]) not in set(w4_sw_top3)] for t, v in sig.items()}
sig_ex = {t: v for t, v in sig_ex.items() if v}
tr = [w4_trades(s0, e0, k, sig_ex) for k in range(30)]
print(f"EXCL W4_excl_swTop3 industries={w4_sw_top3} trades_med={int(np.median([len(t) for t in tr]))} sig_days={sum(1 for t in sig_ex if s0<=t<e0)}")
med = report("W4_excl_swTop3", w4_curves(tr))
print(f"DELTA W4_excl_swTop3 med05 {med:.4f} vs base {base_w4_med:.4f} delta={med-base_w4_med:+.4f} ratio={med/base_w4_med:.4f}")
print("DONE")
