#!/usr/bin/env python3
"""4062 持仓天数扫描: 62基线(3071变体冻结引擎) 持5/10/20/40日, 扣0.5%, 全期+两段+逐年.
机制: 冷门票启动后漂移持续期决定持仓长度, 太短付多次成本/太长回吐; 四档全报不选优.
先复现持10日全期终值中位2.7307 assert; 对照4005持5/20终值1.9313/1.7978. formal_pass=0 诊断项不报过线. 试验=4持仓格.
对照组: elig宇宙日等权(日均Rc复利, 无成本)同窗终值/回撤, 口径写死.
逐年=每年独立窗重置净值(非全期净值切片). 周t=30种子交易净收益按入场ISO周均值t(描述性).
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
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

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat, Hd=10):
    terms, dds, ntr, all_tr = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat, Hd=Hd)
        terms.append(eq[-1]); ntr.append(len(tr)); all_tr += tr
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), trades=all_tr)

seeds = list(range(30))
WINDOWS = [('FULL', '2021-01-04', '2026-11-30'),
           ('2021-23', '2021-01-04', '2023-12-31'),
           ('2024-26', '2024-01-01', '2026-11-30')]
win_idx = {}
for lab, a, b in WINDOWS:
    ss = days.index(next(x for x in days if x >= a))
    ee = max(i for i, x in enumerate(days) if x <= b)
    win_idx[lab] = (ss, ee)
    print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1}")


seeds=list(range(30))
def win(a,b):
    return (days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b))
def weekly_t(trades):
    from collections import defaultdict
    import datetime
    g=defaultdict(list)
    for ent,_x,_i,_r,rn,_c in trades:
        dt=datetime.date.fromisoformat(days[ent]); g[dt.isocalendar()[:2]].append(rn)
    wm=np.array([np.mean(v) for v in g.values()])
    return len(wm), float(wm.mean()), float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm)>1 else float('nan')
def ew_control(ss,ee):
    # elig宇宙日等权: t日收益=elig[t-1]票Rc[t]均值
    eq=[1.0]
    for t in range(ss+1,ee+1):
        m=elig[t-1]&traded[t]
        eq.append(eq[-1]*(1+(float(Rc[t,m].mean()) if m.sum() else 0.0)))
    eq=np.array(eq); return float(eq[-1]), float(np.min(eq/np.maximum.accumulate(eq)-1))
WINDOWS=[('FULL','2021-01-04','2026-11-30'),('2021-23','2021-01-04','2023-12-31'),('2024-26','2024-01-01','2026-11-30')]
WINDOWS+=[(y,f'{y}-01-01',f'{y}-12-31') for y in ['2021','2022','2023','2024','2025','2026']]
REF4005={5:1.9313,10:2.7307,20:1.7978}
for lab,a,b in WINDOWS:
    ss,ee=win(a,b); cands=cand_lists(ss,ee); ew,ewdd=ew_control(ss,ee)
    print(f"WINDOW {lab} {days[ss]}..{days[ee]} days={ee-ss+1} ew_term={ew:.4f} ew_dd={ewdd:.4f}")
    for hd in (5,10,20,40):
        st=stats(seeds,0.005,ss,ee,cands,P_coarse,Hd=hd)
        nw,wm,wt=weekly_t(st['trades'])
        print(f"HOLD {lab} hd={hd} cost=0.0050 med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} ratio_vs_ew={st['med']/ew:.4f}")
        if lab=='FULL' and hd in REF4005:
            print(f"REF4005 hd={hd} ref={REF4005[hd]:.4f} got={st['med']:.4f} diff={st['med']-REF4005[hd]:+.4f}")
        if lab=='FULL' and hd==10:
            assert abs(st['med']-2.7307)<0.00005, "replica failed"
            print("REPLICA_OK med=2.7307")
print("TRIALS configs=4 hold cells, frozen rule, descriptive, no selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
