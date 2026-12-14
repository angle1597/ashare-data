#!/usr/bin/env python3
"""3073 冷门精确复权滑点档: 3061引擎/精确复权口径逐字复用, 只改往返成本.
paper only. 基线 cost=0.005; 滑点档 cost=0.005+2*0.001=0.007 与 0.005+2*0.002=0.009
(买+slip/卖-slip的往返加性近似, 在原引擎 cap*=(1+r-cost) 中实现, 非价格乘性调整).
试验计数=1冻结定义+2滑点档, 无阈值扫描. formal_pass: 两半各过五线才=1否则0(另真OOS未过不报过线)."""
import sys, os, math, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3037/3056 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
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
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
lastdigit = np.array([int(s[-1]) for s in syms])

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
cn = [int(mask[t].sum()) for t in range(s, e)]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={sum(c==0 for c in cn)}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in range(s,e)]):.0f}")

# ---------- 精确复权收益层 (3054/3056散射口径) ----------
import pandas as pd
df = pd.read_parquet(W/"18w-work/data/daily_bs.parquet",
                     columns=['date', 'code', 'close', 'preclose', 'tradestatus', 'pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms)) & (df.tradestatus == 1)]
didx = {x: i for i, x in enumerate(days)}; sidx = {x: i for i, x in enumerate(syms)}
ti = df['date'].map(didx).to_numpy(); si = df['code'].map(sidx).to_numpy()
def scatter(vals):
    M = np.full(C.shape, np.nan); M[ti, si] = vals; return M
Rr = scatter(df['close'].to_numpy(float)); Pp = scatter(df['preclose'].to_numpy(float))
r_true = Rr/Pp - 1
r_true[~(Pp > 0)] = np.nan
win = np.zeros(T, bool); win[s:e+1] = True
fin = np.isfinite(r_true)
fallback_mask = (~fin) & traded          # 缺preclose但cache有成交: 回退Rc
clip_mask = fin & (np.abs(r_true) > 0.25)  # 精确收益|R|>25%计0
r_ex = np.where(fin, r_true, Rc)
Rc_ex = np.where(np.abs(r_ex) > 0.25, 0.0, r_ex)
P_exact = np.cumprod(1+Rc_ex, axis=0)
print(f"EXACT_COVERAGE window_traded_cells={int((traded[win]).sum())} "
      f"missing_preclose_traded={int(fallback_mask[win].sum())} "
      f"({fallback_mask[win].sum()/max(traded[win].sum(),1)*100:.4f}% of traded, fallback=Rc coarse, magnitude unverified) "
      f"missing_preclose_nontraded={int(((~fin)&(~traded))[win].sum())} "
      f"exact_finite_cache_nontraded={int((fin&(~traded))[win].sum())} "
      f"clip_exact_|R|>25%={int(clip_mask[win].sum())} clip_cache_bad={int(bad[win].sum())} "
      f"clip_both={int((clip_mask&bad)[win].sum())}")

# ---------- 组合引擎 (Pmat参数化, 其余3037 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False):
    out = {}
    for t in range(s_, e_):
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, diag=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); trades = []; n_hold_days = n_fb = n_clip = 0
    for t in range(s_, e_+1):
        if diag:
            for j in range(K):
                if hold[j] >= 0 and t > ent[j]:
                    n_hold_days += 1
                    n_fb += int(fallback_mask[t, hold[j]]); n_clip += int(clip_mask[t, hold[j]])
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, True))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades, (n_hold_days, n_fb, n_clip)

def stats(seeds, cost, s_, e_, cands, Pmat, diag=False):
    terms, dds, ntr, curves = [], [], [], []; dg = np.zeros(3, int)
    for sd in seeds:
        eq, tr, ddg = run(sd, cost, s_, e_, cands, Pmat, diag=diag)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr)); dg += np.array(ddg)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms, diag=dg)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))

seeds = list(range(30))
cand = cand_lists(s, e); cand_r = cand_lists(s, e, random=True)

# ---------- 3073: 基线复现 + 滑点两档 ----------
def seg_cost(a,b,cost,univ=None):
    ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
    return stats(seeds,cost,ss,ee,cand_lists(ss,ee,univ=univ),P_exact),ss,ee
def five(med,a,b,p10,incr,bt): return [med>1.44,a>1 and b>1,p10>1,incr>0.2,bt>1]
for label,cost in [('BASE_0.5pct',0.005),('SLIP_0.1pct_side_cost0.7pct',0.007),('SLIP_0.2pct_side_cost0.9pct',0.009)]:
    full=stats(seeds,cost,s,e,cand,P_exact)
    rnd=stats(seeds,cost,s,e,cand_r,P_exact)
    g1,_,_=seg_cost('2021-01-04','2023-12-31',cost); g2,_,_=seg_cost('2024-01-01','2026-11-30',cost)
    _,tr0,_=run(0,cost,s,e,cand,P_exact); boot=bootstrap_p10(tr0,cost)
    fl=five(full['med'],g1['med'],g2['med'],full['p10'],full['med']-rnd['med'],boot)
    print(f"{label} FULL med={full['med']:.4f} p10={full['p10']:.4f} p90={full['p90']:.4f} dd_med={full['dd']:.4f} trades_med={full['ntr']:.0f} seg={g1['med']:.4f}/{g2['med']:.4f} random={rnd['med']:.4f} incr={full['med']-rnd['med']:.4f} boot_p10={boot:.4f} lines={fl} score={sum(fl)}/5")
    for y in range(2021,2027):
        r,ss,ee=seg_cost(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30',cost)
        print(f"{label} YEAR {y} {days[ss]}..{days[ee]} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
    half_lines={}; half_med={}
    for name,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
        ch=cand_lists(s,e,univ=univ); chr_=cand_lists(s,e,univ=univ,random=True)
        rh=stats(seeds,cost,s,e,ch,P_exact); rr=stats(seeds,cost,s,e,chr_,P_exact)
        h1,_,_=seg_cost('2021-01-04','2023-12-31',cost,univ=univ); h2,_,_=seg_cost('2024-01-01','2026-11-30',cost,univ=univ)
        _,trh,_=run(0,cost,s,e,ch,P_exact); bh=bootstrap_p10(trh,cost)
        lh=five(rh['med'],h1['med'],h2['med'],rh['p10'],rh['med']-rr['med'],bh)
        half_lines[name]=lh; half_med[name]=rh['med']
        print(f"{label} HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
    both5=all(all(v) for v in half_lines.values())
    print(f"{label} GATE full_five={all(fl)} both_halves_five={both5} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} formal_pass={1 if (all(fl) and both5) else 0} (note: true OOS prior failed/not rerun, not reported as passing candidate regardless)")
print("TRIALS configs=1 frozen definition + 2 slippage tiers; no threshold scan")
print("BASELINE_TARGET exact med=2.5232 odd=1.9919 even=2.2403")
