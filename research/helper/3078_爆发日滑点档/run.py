#!/usr/bin/env python3
"""3071 冷门爆发日不进槽反事实一格 (预注册): paper only.
引擎逐字复用3068/3061粗复权口径: 主板前缀, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买(复核资格/有成交/非封涨停),
8槽等权, 持10日收盘卖, 封跌停/停牌顺延, 成本固定往返比例, 30种子.
唯一改动一格: 信号日T候选数 mask[T].sum()>20 (3068冻结爆发日定义, 全候选计数,
分半/分段/逐年/随机对照均用同一全计数判定同一批爆发日) 则入场日T+1全部信号
不进槽 (空槽留现金, 已持仓照常持有/到期卖出, 不顺延补买); 其余与基线完全一致.
先复现基线2.3811, 复现不了停下 (assert). 全报不挑不扫阈值, 试验计数=1.
五线: 中位>1.44, 两段均>1, p10>1, 相对同形随机(同样跳过爆发日)增量>0.2,
bootstrap p10>1; formal_pass仅当全样本五线且代码末位奇偶两半各五线全过.
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3061 verbatim) ----------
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
# 信号日 = s..e-1 (入场 s+1..e), 与3061 cn口径一致
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())} cand_p90={np.percentile(cn,90):.1f} cand_p99={np.percentile(cn,99):.1f}")
print(f"REPLICA_CHECK cand_median_target=4.0 cand_mean_target=5.89 zero_target=203/1430")

# ---------- 组合引擎 (3061 verbatim + 归因记录) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue  # 3071唯一改动一格
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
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
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _ = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))


seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True); cand_vr = cand_lists(s, e, random=True, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")
def five(med,a,b,p10,incr,bt): return [med>1.44, a>1 and b>1, p10>1, incr>0.2, bt>1]
def seg_cost(a,b,cost,univ=None):
    ss=days.index(next(x for x in days if x>=a)); ee=max(i for i,x in enumerate(days) if x<=b)
    return stats(seeds,cost,ss,ee,cand_lists(ss,ee,univ=univ,skip_burst=True),P_coarse),ss,ee
targets={0.005:(2.7307,2.0166,2.3861)}
for label,cost in [('BASE_0.5pct_cost0.005',0.005),('SLIP_0.1pct_side_cost0.007',0.007),('SLIP_0.2pct_side_cost0.009',0.009)]:
    full=stats(seeds,cost,s,e,cand_v,P_coarse)
    rnd=stats(seeds,cost,s,e,cand_vr,P_coarse)
    g1,_,_=seg_cost('2021-01-04','2023-12-31',cost); g2,_,_=seg_cost('2024-01-01','2026-11-30',cost)
    _,tr0,_,_=run(0,cost,s,e,cand_v,P_coarse); boot=bootstrap_p10(tr0,cost)
    fl=five(full['med'],g1['med'],g2['med'],full['p10'],full['med']-rnd['med'],boot)
    print(f"TIER {label} med={full['med']:.4f} p10={full['p10']:.4f} p90={full['p90']:.4f} dd={full['dd']:.4f} trades_med={full['ntr']:.0f} seg={g1['med']:.4f}/{g2['med']:.4f} random_skip={rnd['med']:.4f} incr={full['med']-rnd['med']:.4f} boot_p10={boot:.4f} lines={fl} score={sum(fl)}/5")
    for y in range(2021,2027):
        r,ss,ee=seg_cost(f'{y}-01-01',f'{y}-12-31' if y<2026 else '2026-11-30',cost)
        print(f"YEAR {label} {y} {days[ss]}..{days[ee]} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f} trades_med={r['ntr']:.0f}")
    half_lines={}; half_med={}
    for name,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
        ch=cand_lists(s,e,univ=univ,skip_burst=True); chr_=cand_lists(s,e,univ=univ,random=True,skip_burst=True)
        rh=stats(seeds,cost,s,e,ch,P_coarse); rr=stats(seeds,cost,s,e,chr_,P_coarse)
        h1,_,_=seg_cost('2021-01-04','2023-12-31',cost,univ=univ); h2,_,_=seg_cost('2024-01-01','2026-11-30',cost,univ=univ)
        _,trh,_,_=run(0,cost,s,e,ch,P_coarse); bh=bootstrap_p10(trh,cost)
        lh=five(rh['med'],h1['med'],h2['med'],rh['p10'],rh['med']-rr['med'],bh)
        half_lines[name]=lh; half_med[name]=rh['med']
        print(f"HALF {label} {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random_skip={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
    formal=int(all(fl) and all(all(v) for v in half_lines.values()))
    print(f"GATE {label} full_five={all(fl)} both_halves_five={all(all(v) for v in half_lines.values())} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} formal_pass={formal} (样本内启发,非真OOS)")
    if cost in targets:
        t=targets[cost]
        print(f"REPLICA {label} target med={t[0]} odd={t[1]} even={t[2]}")
        assert abs(full['med']-t[0])<0.00005 and abs(half_med['odd']-t[1])<0.00005 and abs(half_med['even']-t[2])<0.00005, "3071 replica failed, stop"
        print("REPLICA_OK")
print("TRIALS configs=1 frozen burst-skip + 2 slippage tiers; no threshold scan, all reported")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
