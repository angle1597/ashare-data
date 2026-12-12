#!/usr/bin/env python3
"""952 947门双记不一致3日裁定材料: 12-03/04/08两口径门状态逐日证据
与对入场/纸面计数影响, 只整理待定版不改规则. 纸面研究不下单.
口径A(921/913/947引擎): 入场日D, mask[D-1], 门above[D](等权lvl>MA20同日收盘),
 pool=mask[D-1]&traded[D]&~luS[D]&elig[D], D收盘入场8槽持10日;
 纸面假设D+1开盘成交(921).
口径B(943引擎映射到入场日D=s+1): mask[D-1], 门above[D-1],
 pool=mask[D-1]&traded[D]&~luS[D](无elig[D]过滤), D收盘入场8槽持10日;
 B的纸面成交假设未定版未核实.
同面板(942延后至2026-12-11)双口径全程模拟仅作裁定对照, 冻结规则零调参 trials=1.
12-09..11 isST源缺失占位False未核实(942/947). 实际纸面空槽/在持未核实."""
import os, hashlib, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
COSTS = (0.0025, 0.005, 0.01)
for f in (CACHE, BS):
    print(f"MANIFEST952 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL952 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
Rc = np.where(bad, 0., R); P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
dec = [x for x in days if '2026-12-01' <= x <= '2026-12-11']
disagree = ['2026-12-03', '2026-12-04', '2026-12-08']
# ---- gate evidence: lvl/ma20/gap for D-1 and D on disagree days + Dec context ----
for ds in dec:
    t = di[ds]
    print(f"GATE952 {ds} prev_day={days[t-1]} lvl_prev={lvl[t-1]:.6f} ma20_prev={ma20[t-1]:.6f} "
          f"gap_prev_pct={(lvl[t-1]/ma20[t-1]-1)*100:+.4f} gate_prev={bool(above[t-1])} "
          f"lvl={lvl[t]:.6f} ma20={ma20[t]:.6f} gap_pct={(lvl[t]/ma20[t]-1)*100:+.4f} "
          f"gate_engine={bool(above[t])} mret_day={mret[t]:+.6f} disagree={bool(above[t-1]!=above[t])}")
# ---- pools both calibers, Dec ----
poolA, poolB = {}, {}
for ds in dec:
    t = di[ds]
    rawA = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    rawB = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
    poolA[ds] = sorted(syms[i] for i in rawA) if above[t] else []
    poolB[ds] = sorted(syms[i] for i in rawB) if above[t-1] else []
    print(f"POOL952 {ds} gateA_aboveD={bool(above[t])} poolA_n={len(poolA[ds])} poolA={poolA[ds]} "
          f"gateB_aboveDminus1={bool(above[t-1])} poolB_n={len(poolB[ds])} poolB={poolB[ds]} "
          f"mask_prev_n={int(mask[t-1].sum())} rawA_n={len(rawA)} rawB_n={len(rawB)} "
          f"eligD_filter_diff={sorted(set(syms[i] for i in rawB)-set(syms[i] for i in rawA))}")
setA = {(ds, s) for ds in dec for s in poolA[ds]}
setB = {(ds, s) for ds in dec for s in poolB[ds]}
print(f"PAPER952 dec_days={len(dec)} A_signal_days={[x for x in dec if poolA[x]]} A_signal_rows={len(setA)} "
      f"A_no_signal_days={sum(1 for x in dec if not poolA[x])} A_total_rows={len(setA)+sum(1 for x in dec if not poolA[x])} "
      f"B_signal_days={[x for x in dec if poolB[x]]} B_signal_rows={len(setB)} "
      f"B_no_signal_days={sum(1 for x in dec if not poolB[x])} B_total_rows={len(setB)+sum(1 for x in dec if not poolB[x])} "
      f"stockday_intersect={len(setA&setB)} A_only={sorted(setA-setB)} B_only={sorted(setB-setA)}")
for ds in disagree:
    print(f"DISAGREE952 {ds} A_pool={poolA[ds]} B_pool={poolB[ds]}")
# ---- full simulation both calibers (same panel, 30 seeds, 3 costs) ----
S = di['2021-01-04']; e = di['2026-12-11']
def simulate(caliber):
    cands = [None]*T
    for t in range(S, e):
        if caliber == 'A':
            if not above[t]: continue
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        else:
            if not above[t-1]: continue
            idx = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
        if len(idx): cands[t] = idx
    fin = np.zeros((30, 3)); mdds = np.zeros((30, 3)); ntr = np.zeros(30)
    curves = []; dec_entries = {x: [] for x in dec}; hits = {}
    for kk in range(30):
        rng = np.random.default_rng(kk); cap = np.full((8, 3), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8; eq = np.zeros((e-S+1, 3)); tl = 0
        ent_dec = {x: 0 for x in dec}
        for t in range(S, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; tl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}; cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10
                        if days[t] in ent_dec:
                            ent_dec[days[t]] += 1
                            hits[(days[t], syms[i])] = hits.get((days[t], syms[i]), 0)+1
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        fin[kk] = eq[-1]; mdds[kk] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        ntr[kk] = tl; curves.append(eq)
        for x in dec: dec_entries[x].append(ent_dec[x])
    return fin, mdds, ntr, np.array(curves), dec_entries, hits
def st(v): return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))
res = {}
for cal in 'AB':
    fin, mdds, ntr, curves, dec_entries, hits = simulate(cal)
    res[cal] = (fin, mdds, ntr, curves, dec_entries, hits)
    for ci, c in enumerate(COSTS):
        tm, t10, t90 = st(fin[:, ci]); dm, d10, d90 = st(mdds[:, ci])
        print(f"LEG952 cal={cal} cost={c:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} ntr_med={int(np.median(ntr))} seeds=30")
    for x in dec:
        v = dec_entries[x]
        print(f"DECENTRY952 cal={cal} {x} entries_30seeds med={np.median(v):.1f} min={min(v)} max={max(v)} "
              f"sym_seed_hits={ {s: n for (d0, s), n in sorted(hits.items()) if d0 == x} }")
    tot = sum(float(np.median(dec_entries[x])) for x in dec)
    print(f"DECENTRY952 cal={cal} dec_entry_med_total={tot:.1f}")
# A anchor stats for P2 (947 verbatim method)
fin, mdds, ntr, curves, _, _ = res['A']
med_k = int(np.argsort(fin[:, 1])[15]); med = curves[med_k, :, 1]
dd = days[S:e+1]; yrs = np.array([int(x[:4]) for x in dd])
seg1 = float(np.median([curves[k, np.where(yrs <= 2023)[0][-1], 1] for k in range(30)]))
print(f"SEG952 cal=A cost=0.500% 2021-23_med={seg1:.4f} 2024-26_ratio={float(np.median(fin[:,1]))/seg1:.4f} (947比值口径,非独立起跑)")
yr = {}
for y in range(2021, 2027):
    idx = np.where(yrs == y)[0]
    yr[y] = round(float(med[idx[-1]]/(med[max(idx[0]-1, 0)] if y > 2021 else 1.0)), 4)
print(f"YEAR952 cal=A cost=0.500% medseed_yearly={yr}")
finB, _, _, curvesB, _, _ = res['B']
medB = curvesB[int(np.argsort(finB[:, 1])[15]), :, 1]
seg1B = float(np.median([curvesB[k, np.where(yrs <= 2023)[0][-1], 1] for k in range(30)]))
print(f"SEG952 cal=B cost=0.500% 2021-23_med={seg1B:.4f} 2024-26_ratio={float(np.median(finB[:,1]))/seg1B:.4f} (比值口径,非独立起跑)")
bl = np.concatenate([[1.0], np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH952 ew_term={bl[-1]:.4f} ew_mdd={(bl/np.maximum.accumulate(bl)-1).min():.4f}")
def wk(v):
    lr = np.diff(np.log(np.maximum(v, 1e-12))); out = {}
    for i, ds in enumerate(dd[1:]):
        key = dt.date.fromisoformat(ds).isocalendar()[:2]; out[key] = out.get(key, 0)+lr[i]
    return out
a_, b_, c_ = wk(med), wk(bl), wk(medB); keys = sorted(set(a_) & set(b_) & set(c_))
av = np.array([a_[k] for k in keys]); bv = np.array([b_[k] for k in keys]); cv = np.array([c_[k] for k in keys])
tt = lambda v: float(v.mean()/(v.std(ddof=1)/np.sqrt(len(v))))
print(f"WEEKLY952 n={len(keys)} t_A_self={tt(av):.3f} t_A_vs_bench={tt(av-bv):.3f} "
      f"t_B_self={tt(cv):.3f} t_B_vs_bench={tt(cv-bv):.3f} t_A_vs_B={tt(av-cv):.3f}")
r = med[1:]/med[:-1]-1; ry = yrs[1:]
print("ROLL952 cal=A pseudo_24m_median_curve " + " ".join(
    f"{y0}-{y0+1}:fac={np.prod(1+r[(ry>=y0)&(ry<=y0+1)]):.4f}" for y0 in range(2021, 2025))
    + " (规则全样本选定后冻结,伪样本外)")
rB = medB[1:]/medB[:-1]-1
print("ROLL952 cal=B pseudo_24m_median_curve " + " ".join(
    f"{y0}-{y0+1}:fac={np.prod(1+rB[(ry>=y0)&(ry<=y0+1)]):.4f}" for y0 in range(2021, 2025))
    + " (规则全样本选定后冻结,伪样本外)")
print("ANCHOR952 947 cal=A c0.5% med=2.5678 p10=2.2130 p90=2.9891 mdd_med=-0.2157 ntr_med=675 "
      "bench=1.3572 weekly=(304,2.072,1.345) gate_disagree=['2026-12-03','2026-12-04','2026-12-08'] "
      "poolA_total=13 poolB_total=13 (compare LEG952/DECENTRY952/PAPER952)")
print("TRIALS952 trials=1 frozen two existing calibers, no tuning, no scan, no rule change; adjudication material only")
print("NOTE952 B paper exec assumption unverified; actual paper free slots/holdings unverified; "
      "12-09..11 isST placeholder unverified; Dec entries are 30-seed engine simulation not real paper account; "
      "paper only, no orders")
print("DONE952")
