"""529 冷门池(clean T+1口径, 518基线1.9264) 卖出日封跌停占比与顺延损失.
两层: (A) 候选篮子全量干净候选(独立事件, 非种子抽选) 按计划卖出年;
(B) 8槽30种子组合 defer(真实顺延) vs dnforce(假设封板价强平, 不可执行诊断).
481 已报组合层 pooled 概率(anchor 0.19%/clean 0.09%); 本项补篮子层独立事件+逐年+顺延分布.
封跌停 dnS = 有成交 & R<=-9.5% & 收盘贴最低(<=L*1.001), 日线近似.
"""
import os, hashlib, datetime as dt, time
from collections import Counter, defaultdict
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = (elig & (pr > 0.6)) & (elig & (pa <= 0.2)) & (elig & (po <= 0.2))
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_open_signal_days={int(above[S-1:E-1].sum())}")
cand = [None]*T; cand_rand = [None]*T; gate = np.zeros(T, bool); skip = denom = 0
for t in range(S, E+1):
    gate[t] = above[t-1]
    if above[t-1]:
        b = mask[t-1] & traded[t]
        denom += int(b.sum()); skip += int(b.sum()-int((b & ~luS[t]).sum()))
        idx = np.where(b & ~luS[t])[0]
        if len(idx): cand[t] = idx
        ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
        if len(ridx): cand_rand[t] = ridx
tot = sum(len(cand[t]) for t in range(S, E+1) if cand[t] is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} mask={int(mask[S-1:E-1].sum())}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int((main & (last_tr < E-20)).sum())} of {int(main.sum())} (unverified)")

# ---------- (A) candidate basket: every clean candidate, planned exit = entry+10 ----------
rows = []; pending = 0
for t in range(S, E+1):
    if cand[t] is None: continue
    for i in cand[t]:
        i = int(i); pl = t+10
        if pl > E: pending += 1; continue
        ex = pl
        while ex < T-1 and not (traded[ex, i] and not dnS[ex, i]): ex += 1
        resolved = traded[ex, i] and not dnS[ex, i]
        rows.append(dict(entry=t, planned=pl, exit=ex, sym=i, extra=ex-pl,
                         dn=bool(dnS[pl, i]), susp=bool(not traded[pl, i]), resolved=resolved,
                         r_act=P[ex, i]/P[t, i]-1, r_pl=P[pl, i]/P[t, i]-1))
print(f"BASKET cand_matured={len(rows)} pending_planned_after_{days[E]}={pending} unresolved_at_panel_end={sum(not r['resolved'] for r in rows)}")
def basket_stats(rs, lab):
    n = len(rs); dn = [r for r in rs if r['dn']]; su = [r for r in rs if r['susp']]
    exd = Counter(r['extra'] for r in dn)
    if dn:
        diff = np.array([r['r_act']-r['r_pl'] for r in dn])
        print(f"{lab} n={n} dn={len(dn)} dn_rate={len(dn)/n:.4%} susp={len(su)} susp_rate={len(su)/n:.4%} "
              f"extra_dist={dict(sorted(exd.items()))} extra_mean={np.mean([r['extra'] for r in dn]):.4f} extra_max={max(r['extra'] for r in dn)} "
              f"r_act_mean={np.mean([r['r_act'] for r in dn]):.4f} r_planned_mean={np.mean([r['r_pl'] for r in dn]):.4f} "
              f"diff_mean={diff.mean():.4f} diff_med={np.median(diff):.4f} diff_p10={np.percentile(diff,10):.4f} diff_min={diff.min():.4f} "
              f"share_diff_neg={np.mean(diff<0):.4f} drag_per_cand_all={diff.sum()/n:.6f}")
    else:
        print(f"{lab} n={n} dn=0 dn_rate=0.0000% susp={len(su)} susp_rate={len(su)/n:.4%} extra_dist={{}} drag_per_cand_all=0.000000")
    return dn
dn_all = basket_stats(rows, "BASKET_ALL")
for y in range(2021, 2027):
    basket_stats([r for r in rows if int(days[r['planned']][:4]) == y], f"BASKET_BY_PLANNED_EXIT_YEAR {y}")
for lab, ys in (("2021-23", (2021,2022,2023)), ("2024-26", (2024,2025,2026))):
    basket_stats([r for r in rows if int(days[r['planned']][:4]) in ys], f"BASKET_SEG {lab}")
# suspension-only defer (planned day suspended, not dn) for separation
su = [r for r in rows if r['susp']]
if su:
    diff = np.array([r['r_act']-r['r_pl'] for r in su])
    print(f"BASKET_SUSP_ONLY n={len(su)} extra_dist={dict(sorted(Counter(r['extra'] for r in su).items()))} diff_mean={diff.mean():.4f} diff_med={np.median(diff):.4f}")
for r in sorted(dn_all, key=lambda r: (r['planned'], syms[r['sym']])):
    print(f"  DN_EV {syms[r['sym']]} entry={days[r['entry']]} planned={days[r['planned']]} exit={days[r['exit']]} extra={r['extra']} "
          f"r_act={r['r_act']:.4f} r_planned={r['r_pl']:.4f} diff={r['r_act']-r['r_pl']:.4f}")
# basket gross mean with/without defer (diagnostic; overlapping, not compoundable)
ra = np.array([r['r_act'] for r in rows]); rp = np.array([r['r_pl'] for r in rows])
for c in (0.0025, 0.005, 0.01):
    print(f"BASKET_MEAN cost={c:.4f} net_act_mean={ra.mean()-c:.4f} net_planned_mean={rp.mean()-c:.4f} med_act={np.median(ra)-c:.4f} win_act={np.mean(ra-c>0):.4f}")

# ---------- (B) portfolio 8-slot, defer vs dnforce ----------
def run_port(cand_, seeds, start, end, mode="defer", K=8, Hd=10, costs=(0.0,0.0025,0.005,0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); alltrades = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; trades = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j]:
                    ok = traded[t, i] and (not dnS[t, i] if mode == "defer" else True)
                    if ok or t == end:
                        cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1
                        trades.append(dict(entry=ent[j], exit=t, planned=exd[j], sym=i)); hold[j] = -1
            if t < end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl; alltrades.append(trades)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=alltrades)
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a, b):
    return di[next(x for x in days if x >= a)], max(i for i, x in enumerate(days) if x <= b)
defer = run_port(cand, range(30), S, E, "defer")
force = run_port(cand, range(30), S, E, "dnforce")
rand = run_port(cand_rand, range(1000, 1030), S, E, "defer")
for lab, o in (("DEFER", defer), ("DNFORCE_diag", force), ("RANDOM_ELIG_defer", rand)):
    for ci, c in enumerate(COSTS):
        print(f"PORT {lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
for ci, c in enumerate(COSTS):
    dd = defer["fin"][:, ci]-force["fin"][:, ci]; ratio = defer["fin"][:, ci]/force["fin"][:, ci]
    print(f"PAIRED defer-dnforce cost={c} d_med={np.median(dd):.4f} d_p10={np.percentile(dd,10):.4f} d_p90={np.percentile(dd,90):.4f} "
          f"ratio_med={np.median(ratio):.4f} share_defer_better={np.mean(dd>0):.4f}")
# pooled portfolio dn stats (cross-seed overlap, for 481 reconciliation)
ptr = [tr for trs in defer["trades"] for tr in trs]
pdn = [tr for tr in ptr if tr["planned"] <= E and dnS[tr["planned"], tr["sym"]]]
print(f"PORT_POOLED n={len(ptr)} dn_at_planned={len(pdn)} prob={len(pdn)/len(ptr):.4%} per_seed_mean={len(pdn)/30:.2f} "
      f"distinct_events={len(set((tr['planned'],tr['sym']) for tr in pdn))} extra_dist={dict(sorted(Counter(tr['exit']-tr['planned'] for tr in pdn).items()))}")
for lab, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
    s0, e0 = seg_bounds(a, b)
    for mode in ("defer", "dnforce"):
        o = run_port(cand, range(30), s0, e0, mode)
        print(f"SEG {lab} {mode} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0, e0 = seg_bounds(f"{y}-01-01", f"{y}-12-31"); s0 = max(s0, S); e0 = min(e0, E)
    od = run_port(cand, range(30), s0, e0, "defer"); of = run_port(cand, range(30), s0, e0, "dnforce")
    print(f"YEAR {y} defer@0.5% {summ(od,2)} dnforce@0.5% {summ(of,2)} paired_d_med={np.median(od['fin'][:,2]-of['fin'][:,2]):.4f}", flush=True)
# controls: main-board equal weight (472 calibre, simplified gross) + weekly t
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
eq_b = np.cumprod(1+r_b[S:E+1]); pk = np.maximum.accumulate(eq_b)
print(f"BASE472_gross term={eq_b[-1]:.4f} mdd={(eq_b/pk-1).min():.4f}")
def weekly(lr, dd):
    out = {}
    for x, v in zip(dd, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return np.array(list(out.values()))
def wk_seedmean(curves_ci):
    lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
    return np.array([weekly(lr[i], days[S+1:E+1]) for i in range(lr.shape[0])]).mean(0)
def tline(label, ex):
    tt, pp = stats.ttest_1samp(ex, 0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
wk_d = wk_seedmean(defer["curves"][:, :, 2]); wk_f = wk_seedmean(force["curves"][:, :, 2]); wk_r = wk_seedmean(rand["curves"][:, :, 2])
wk_b = weekly(np.diff(np.log(eq_b)), days[S+1:E+1])
print(f"WEEKLY n={len(wk_d)} defer_wk_mean={wk_d.mean()*100:.4f}% base_wk_mean={wk_b.mean()*100:.4f}% rand_wk_mean={wk_r.mean()*100:.4f}%")
tline("WEEKLY defer@0.5% vs BASE_gross", wk_d-wk_b)
tline("WEEKLY defer@0.5% vs RANDOM@0.5%", wk_d-wk_r)
tline("WEEKLY defer vs dnforce@0.5%", wk_d-wk_f)
print("TRIALS 1 frozen clean calibre x2 exit modes x3 costs + basket descriptive by planned-exit year; no param search")
print("NOTE dnforce=hypothetical sell at sealed close, not executable; dnS daily approx, intraday reopen fills unverified; "
      "basket overlapping holds not independent/compoundable; pooled portfolio cross-seed overlap; slippage beyond cost unverified; paper only, no orders")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
