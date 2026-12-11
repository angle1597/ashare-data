#!/usr/bin/env python3
"""423 W4 x 62 cold-pool candidate-layer overlap (413 follow-up).
Frozen definitions (no search):
 W4 (421/413): LU[t-1]&~LU[t-2], main PIT nonST[t-1], price>=3, rp60[t-1]<=0.5,
   buy t open in [0.96,0.97]*prevclose, sell en+1 close (defer), single 10k lot,
   sequential free=exit+1.
 Cold 62 clean (413 headline, 348): signal s=t-1 mask (r20pct>.6 & amt20pct<=.2 &
   off60pct<=.2 within elig[s]), gate above[s], buy t close (traded[t]&~luS[t]),
   8 slots hold10 sell close (defer limit-down/susp).
 Cold 401-exec candidate set (intersection diagnostic only): gate above[t],
   mask[t-1]&elig[t]&traded[t]&~luS[t], fillable t+1 open (finite, <+9.5% vs Cf[t]),
   indexed by entry day t+1.
Overlap: same entry-day same-stock intersection, Jaccard (stock-day & day level),
 structural decomposition, +-k day same-stock proximity, holding-period overlap
 (30 seed pairs, actual trades), merged 50/50 terminal (rebal/bh, 3 costs,
 replication of 413) + dedup variant (cold cands that are same-day W4 signals
 removed). Paper only."""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT {fp} sha256={hashlib.sha256(open(fp,'rb').read()).hexdigest()} bytes={os.path.getsize(fp)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr20, pamt, poff = pct(r20), pct(amt20), pct(off60)
mask = elig & (pr20 > 0.6) & (pamt <= 0.2) & (poff <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig, w4_pre = {}, {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_pre[t] = cand
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i]) and O[en, i] > 0]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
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
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq

S = days.index(next(x for x in days if x >= "2021-01-01")); E = days.index("2026-11-30")
dts = days[S:E+1]; nd = E-S+1
print(f"WINDOW base={days[S-1]} {dts[0]}..{dts[-1]} ndays={nd} main={int(main.sum())}/{N}")

# ---- candidate sets (entry-day indexed) ----
def cold_cands_clean():
    cands = [None]*T
    for t in range(S, E):
        if not above[t-1]: continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    return cands
cands = cold_cands_clean()
A = {(t, i) for t, v in w4_sig.items() if S <= t < E for i in v}          # W4 signals
Apre = {(t, int(i)) for t, v in w4_pre.items() if S <= t < E for i in v}  # W4 pre-open
B = {(t, int(i)) for t in range(S, E) if cands[t] is not None for i in cands[t]}  # cold clean
# 401-exec candidate set, entry day t+1
B401 = set()
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    for i in idx:
        if t+1 < T and np.isfinite(O[t+1, i]) and O[t+1, i] > 0 and O[t+1, i]/Cf[t, i]-1 < 0.095:
            B401.add((t+1, int(i)))
def jac(x, y): return len(x & y)/len(x | y) if x | y else float("nan")
Adays = {t for t, _ in A}; Bdays = {t for t, _ in B}; ApreD = {t for t, _ in Apre}
print(f"CAND W4_sig={len(A)} days={len(Adays)} W4_preopen={len(Apre)} days={len(ApreD)} "
      f"cold_clean={len(B)} days={len(Bdays)} cold401exec={len(B401)} days={len({t for t,_ in B401})}")
for nm, X, Y in [("W4sig_x_coldclean", A, B), ("W4pre_x_coldclean", Apre, B),
                 ("W4sig_x_cold401exec", A, B401)]:
    inter = X & Y
    exp_ind = len(X)*len(Y)/(nd*int(main.sum()))
    print(f"OVERLAP {nm} inter={len(inter)} jaccard={jac(X,Y):.6f} inter/|X|={len(inter)/len(X):.4f} "
          f"inter/|Y|={len(inter)/len(Y):.4f} expected_indep_stockdays={exp_ind:.2f} "
          f"examples={[(days[t], syms[i]) for t, i in sorted(inter)[:10]]}")
print(f"OVERLAP days W4sig={len(Adays)} cold={len(Bdays)} inter={len(Adays&Bdays)} "
      f"jaccard_days={jac(Adays,Bdays):.4f} inter/W4days={len(Adays&Bdays)/len(Adays):.4f} "
      f"of_window={nd} expected_indep_days={len(Adays)*len(Bdays)/nd:.1f}")
print(f"OVERLAP days W4pre={len(ApreD)} inter_cold={len(ApreD&Bdays)} jaccard={jac(ApreD,Bdays):.4f}")
# yearly
for y in range(2021, 2027):
    Ay = {x for x in A if days[x[0]][:4] == str(y)}; By = {x for x in B if days[x[0]][:4] == str(y)}
    print(f"OVERLAP_YEAR {y} W4={len(Ay)} cold={len(By)} inter={len(Ay&By)} "
          f"W4days={len({t for t,_ in Ay})} colddays={len({t for t,_ in By})} "
          f"day_inter={len({t for t,_ in Ay}&{t for t,_ in By})}")
# structural decomposition: W4 signals vs cold conditions (signal day s=t-1)
conds = dict(elig_s=0, r20pct_gt06=0, amt20pct_le02=0, off60pct_le02=0, mask_s=0,
             gate_above_s=0, traded_t_notluS=0, all_cold=0)
for t, i in A:
    s = t-1
    conds["elig_s"] += bool(elig[s, i])
    conds["r20pct_gt06"] += bool(np.isfinite(pr20[s, i]) and pr20[s, i] > 0.6)
    conds["amt20pct_le02"] += bool(np.isfinite(pamt[s, i]) and pamt[s, i] <= 0.2)
    conds["off60pct_le02"] += bool(np.isfinite(poff[s, i]) and poff[s, i] <= 0.2)
    conds["mask_s"] += bool(mask[s, i]); conds["gate_above_s"] += bool(above[s])
    conds["traded_t_notluS"] += bool(traded[t, i] and not luS[t, i])
    conds["all_cold"] += bool(mask[s, i] and above[s] and traded[t, i] and not luS[t, i])
print(f"STRUCT W4sig_vs_coldcond n={len(A)} " + " ".join(f"{k}={v}({v/len(A):.3f})" for k, v in conds.items()))
conds2 = dict(LU_prev=0, noLU_prev2=0, rp60_le05=0, open_band=0, all_w4=0)
for t, i in B:
    conds2["LU_prev"] += bool(LU[t-1, i]); conds2["noLU_prev2"] += bool(not LU[t-2, i])
    conds2["rp60_le05"] += bool(np.isfinite(rp60[t-1, i]) and rp60[t-1, i] <= 0.5)
    op = O[t, i]/Cf[t-1, i] if Cf[t-1, i] > 0 else np.nan
    conds2["open_band"] += bool(np.isfinite(op) and 0.96 <= op <= 0.97)
    conds2["all_w4"] += bool(LU[t-1, i] and not LU[t-2, i] and np.isfinite(rp60[t-1, i])
                              and rp60[t-1, i] <= 0.5 and np.isfinite(op) and 0.96 <= op <= 0.97)
print(f"STRUCT coldcand_vs_W4cond n={len(B)} " + " ".join(f"{k}={v}({v/len(B):.4f})" for k, v in conds2.items()))
# same-stock proximity: cold cand day within +-k of W4 signal day (same stock)
cold_days_by_stock = {}
for t, i in B: cold_days_by_stock.setdefault(i, []).append(t)
for k in (0, 1, 5, 10, 20):
    hit = sum(1 for t, i in A if any(abs(tt-t) <= k for tt in cold_days_by_stock.get(i, [])))
    print(f"PROXIMITY W4sig_with_coldcand_same_stock_pm{k}d={hit}/{len(A)} ({hit/len(A):.4f})")
w4_days_by_stock = {}
for t, i in A: w4_days_by_stock.setdefault(i, []).append(t)
for k in (0, 5, 10):
    hit = sum(1 for t, i in B if any(abs(tt-t) <= k for tt in w4_days_by_stock.get(i, [])))
    print(f"PROXIMITY coldcand_with_W4sig_same_stock_pm{k}d={hit}/{len(B)} ({hit/len(B):.4f})")
# signal-day binary phi + candidate-count correlation
wa = np.array([1.0 if t in Adays else 0 for t in range(S, E)])
cb = np.array([1.0 if t in Bdays else 0 for t in range(S, E)])
wcnt = np.array([len(w4_sig.get(t, [])) for t in range(S, E)], float)
ccnt = np.array([len(cands[t]) if cands[t] is not None else 0 for t in range(S, E)], float)
print(f"SIGNALDAY phi_corr={np.corrcoef(wa,cb)[0,1]:.4f} count_corr={np.corrcoef(wcnt,ccnt)[0,1]:.4f} "
      f"count_spearman={stats.spearmanr(wcnt,ccnt).statistic:.4f} n={len(wa)}")

# ---- actual trades: cold (record trades) + W4, 30 seed pairs ----
COSTS = (0.0025, 0.005, 0.01)
def cold_run(cands, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim); occ = np.zeros((nsim, E-S+1)); alltr = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((E-S+1, nc)); ntl = 0; trs = []
        for t in range(S, E+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    trs.append((ent[j], t, i)); hold[j] = -1; ntl += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[k, t-S] = sum(1 for h in hold if h >= 0); v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        curves.append(eq); ntr[k] = ntl; alltr.append(trs)
    return dict(curves=np.array(curves), ntr=ntr, occ=occ, trades=alltr)
cold = cold_run(cands)
# dedup variant: remove cold cands that are same-day W4 signals
cands_dd = [None]*T
for t in range(S, E):
    if cands[t] is None: continue
    keep = np.array([i for i in cands[t] if (t, int(i)) not in A])
    if len(keep): cands_dd[t] = keep
cold_dd = cold_run(cands_dd)
w4tr = [w4_trades(S, E, k, w4_sig) for k in range(30)]
print(f"TRADES cold_ntr_med={int(np.median(cold['ntr']))} occ_mean={cold['occ'].mean():.2f}/8 "
      f"W4_ntr_med={int(np.median([len(t) for t in w4tr]))} dedup_removed_cands={len(B)-sum(len(c) for c in cands_dd if c is not None)}")
# holding-period overlap per seed
stats_h = []
for k in range(30):
    w_hold = {(t, tr["i"]) for tr in w4tr[k] for t in range(tr["en"], tr["ex"]+1)}
    c_hold = {(t, i) for en, ex, i in cold["trades"][k] for t in range(en, ex+1)}
    w_days = {t for t, _ in w_hold}; c_days = {t for t, _ in c_hold}
    same_entry = sum(1 for tr in w4tr[k] if any(en == tr["en"] and i == tr["i"]
                                                 for en, ex, i in cold["trades"][k]))
    stats_h.append(dict(w_stockdays=len(w_hold), c_stockdays=len(c_hold),
                        same_stockday=len(w_hold & c_hold), w_days=len(w_days), c_days=len(c_days),
                        both_days=len(w_days & c_days), same_entry=same_entry))
for key in stats_h[0]:
    vals = np.array([s[key] for s in stats_h], float)
    print(f"HOLDOVERLAP {key} med={np.median(vals):.1f} p10={np.percentile(vals,10):.1f} p90={np.percentile(vals,90):.1f}")
print(f"HOLDOVERLAP same_stockday_share_of_W4stockdays_med="
      f"{np.median([s['same_stockday']/s['w_stockdays'] for s in stats_h]):.4f} "
      f"both_days_share_window_med={np.median([s['both_days'] for s in stats_h])/nd:.4f}")

def st(curves):
    fin = curves[:, -1]; ext = np.column_stack([np.ones(len(curves)), curves])
    pk = np.maximum.accumulate(ext, 1); mdd = (ext/pk-1).min(1)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)))
def fmt(x): return " ".join(f"{k}={v:.4f}" for k, v in x.items())
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
def combo(cc, wc, mode):
    if mode == "bh": return 0.5*cc+0.5*wc
    return np.cumprod(1+0.5*rets(cc)+0.5*rets(wc), axis=1)
ew = lvl[S:E+1]/lvl[S-1]; ewb = np.concatenate([[1.0], ew])
print(f"BENCH mainEW term={ew[-1]:.4f} mdd={(ewb/np.maximum.accumulate(ewb)-1).min():.4f} (no cost)")
for ci, cost in enumerate(COSTS):
    wc = np.array([w4_curve(w4tr[k], S, E, cost) for k in range(30)])
    cc = cold["curves"][:, :, ci]; cd = cold_dd["curves"][:, :, ci]
    print(f"LEG cost={cost} cold_clean {fmt(st(cc))}")
    print(f"LEG cost={cost} W4 {fmt(st(wc))}")
    for mode in ("rebal", "bh"):
        print(f"MERGED50 cost={cost} {mode} {fmt(st(combo(cc,wc,mode)))}")
    print(f"MERGED50 cost={cost} rebal_dedup {fmt(st(combo(cd,wc,'rebal')))}")
    if cost == 0.005:
        rc, rw = rets(cc), rets(wc)
        pear = np.array([np.corrcoef(rc[k], rw[k])[0, 1] for k in range(30)])
        both = np.array([np.corrcoef(rc[k][(rc[k] != 0) & (rw[k] != 0)],
                                      rw[k][(rc[k] != 0) & (rw[k] != 0)])[0, 1] for k in range(30)])
        print(f"CORR daily005 pearson_med={np.median(pear):.4f} p10={np.percentile(pear,10):.4f} "
              f"p90={np.percentile(pear,90):.4f} both_nonzero_med={np.median(both):.4f} n={rc.shape[1]}")
        # segments merged rebal
        cur = combo(cc, wc, "rebal")
        for lab, d0, d1 in [("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-30")]:
            idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
            print(f"SEG merged_rebal005 {lab} factor_med={np.median(cur[:,idx[-1]]/base):.4f}")
print("TRIALS 423: 0 parameter search; frozen W4 + frozen 62-clean (+401-exec candidate set diagnostic); "
      "1 weight 50/50 x 2 constructions x 3 costs + dedup variant; overlap cuts are diagnostics.")
print("NOTE merged 50/50 is two-sleeve research only, mutually exclusive with single-ticket rule; "
      "rebal friction unverified; W4 auction fill/slippage unverified; paper only.")
print("DONE 423")
