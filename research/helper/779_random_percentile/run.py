#!/usr/bin/env python3
"""779 随机选股对照:同数量同日随机票终值分布百分位(纸面,不下单,零新参).
W4冻结自761(44口径),冷门冻结自769(62入场门8槽). 真实策略各30 seeds(0..29).
主对照=成交日程回放:1000次随机,第j次用真实seed j%30的成交日程
(同入场日、同笔数、同槽位),每笔从同日可买池均匀抽1只(冷门同日不重复、
不抽当时已持有票),入场/离场/成本口径与真实策略完全相同.
敏感性对照=模板式随机(761/769原对照放大到1000次):W4同186信号日单票
顺序互斥抽池票;冷门同门日8槽填满抽elig票(笔数可多于真实,因真实候选枯竭时空槽).
随机池:W4=主板&valid[t-1]&~isST[t-1]&Cf[t-1]>=3&开盘有限(761 pool);
冷门=elig[t-1]&traded[t]&~封涨停[t]&elig[t](769随机对照池).
成本往返0.25/0.5/1%三档同批成交并行计,0.5%主列. seed固定:
W4回放779000+j, W4模板7791000+j, 冷门回放7792000+j, 冷门模板7793000+j.
百分位=100*(#随机<真实中位+0.5*#相等)/1000; 单侧p=(1+#随机>=真实中位)/1001.
面板 cache_full5_v2+bs_aligned_v2(止2026-12-08); 入场窗2021-01-04..2026-11-30.
"""
import os, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL779 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01]); CAP = 10_000.0; NREP = 1000

def quant(a):
    a = np.asarray(a, float)
    q = np.percentile(a, [1, 5, 10, 25, 50, 75, 90, 95, 99])
    return (f'p1={q[0]:.4f} p5={q[1]:.4f} p10={q[2]:.4f} p25={q[3]:.4f} p50={q[4]:.4f} '
            f'p75={q[5]:.4f} p90={q[6]:.4f} p95={q[7]:.4f} p99={q[8]:.4f} '
            f'mean={a.mean():.4f} sd={a.std(ddof=1):.4f} min={a.min():.4f} max={a.max():.4f}')

def pct_p(rand, real_med):
    rand = np.asarray(rand, float)
    pct = 100*(np.sum(rand < real_med) + 0.5*np.sum(rand == real_med))/len(rand)
    p = (1 + np.sum(rand >= real_med))/(len(rand) + 1)
    return pct, p, int(np.sum(rand >= real_med))

def report(name, real_terms, rand_terms, real_ntr, rand_ntr):
    """real_terms/rand_terms: (n,3)三档成本终值; 主列0.5%(idx1)."""
    for ci, cost in enumerate(COSTS):
        rm = float(np.median(real_terms[:, ci]))
        pct, p, nge = pct_p(rand_terms[:, ci], rm)
        print(f'RES779 {name} cost={cost:.3%} real_med={rm:.4f} real_p10={np.percentile(real_terms[:,ci],10):.4f} '
              f'real_p90={np.percentile(real_terms[:,ci],90):.4f} rand_med={np.median(rand_terms[:,ci]):.4f} '
              f'rand_p10={np.percentile(rand_terms[:,ci],10):.4f} rand_p90={np.percentile(rand_terms[:,ci],90):.4f} '
              f'real_pctile={pct:.2f} p_onesided={p:.5f} n_rand_ge_realmed={nge}/{len(rand_terms)} '
              f'diff_med={rm-np.median(rand_terms[:,ci]):.4f}')
    rm = float(np.median(real_terms[:, 1]))
    print(f'DIST779 {name} cost=0.500% rand1000 {quant(rand_terms[:,1])}')
    seed_pct = [pct_p(rand_terms[:, 1], float(x))[0] for x in real_terms[:, 1]]
    print(f'SEEDPCT779 {name} cost=0.500% real30seed_pctile min={min(seed_pct):.2f} '
          f'median={np.median(seed_pct):.2f} max={max(seed_pct):.2f} '
          f'n_seed_above_rand_p95={int(np.sum(real_terms[:,1] > np.percentile(rand_terms[:,1],95)))}/30 '
          f'real_ntr_med={np.median(real_ntr):.0f} real_ntr_range={min(real_ntr)}-{max(real_ntr)} '
          f'rand_ntr_med={np.median(rand_ntr):.0f} rand_ntr_range={min(rand_ntr)}-{max(rand_ntr)}')

# ================= W4 (761 exact) =================
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)

def w4_exit(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

sig, pool_w4, n_cand = {}, {}, 0
for t in range(S+1, E):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    n_cand += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
    pool_w4[t] = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
print(f'FUNNEL779 W4 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())} '
      f'pool_med={int(np.median([len(pool_w4[t]) for t in sig]))}')

def w4_run(source, seed, entry_days):
    """761两段式:source[t]=候选列表/数组;返回trades[(en,x,i,r,f)]."""
    rng = np.random.default_rng(seed); tl = []; free = S
    for en in entry_days:
        if en < free: continue
        src = source[en]
        if isinstance(src, np.ndarray):  # 随机池已预筛开盘有限,均匀抽下标
            if len(src) == 0: continue
            i = int(src[rng.integers(len(src))])
        else:  # 真实信号走761原路径保复现锚
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx))
        x = w4_exit(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    trades, free2 = [], S
    for en, x, i in tl:
        if en < free2: continue
        f = lot_frac(O[en, i])
        if f <= 0: continue
        trades.append((en, x, i, float(C[x, i]/O[en, i]-1), float(f))); free2 = x+1
    return trades

def w4_terms(trades):
    out = np.ones(3)
    for en, x, i, r, f in trades:
        out *= 1 + f*(r - COSTS)
    return out

w4_real_trades = [w4_run(sig, sd, sorted(sig)) for sd in range(30)]
w4_real = np.array([w4_terms(tr) for tr in w4_real_trades])
w4_real_ntr = [len(tr) for tr in w4_real_trades]
# 中位seed回撤/两段/逐年(0.5%,761口径)
med_i = int(np.argsort(w4_real[:, 1])[15])
curve = [1.0]
for en, x, i, r, f in w4_real_trades[med_i]:
    curve.append(curve[-1]*(1+f*(r-0.005)))
curve = np.array(curve); w4_dd = float(np.min(curve/np.maximum.accumulate(curve)-1))
def w4_seg(trades, cond):
    return float(np.prod([1+f*(r-0.005) for en, x, i, r, f in trades if cond(yrs[en])] or [np.nan]))
print(f"ANCHOR779 W4 real30 med0.5={np.median(w4_real[:,1]):.4f} (761载3.7996) mdd_medseed={w4_dd:.4f} "
      f"seg21-23={np.nanmedian([w4_seg(tr,lambda y:y<=2023) for tr in w4_real_trades]):.4f} "
      f"seg24-26={np.nanmedian([w4_seg(tr,lambda y:y>=2024) for tr in w4_real_trades]):.4f} "
      f"yr_med={ {y: round(float(np.nanmedian([w4_seg(tr,lambda yy,y=y:yy==y) for tr in w4_real_trades])),4) for y in range(2021,2027)} }")

# W4主对照:成交日程回放1000次
w4_rand = np.zeros((NREP, 3)); w4_rand_ntr = []; w4_f0 = 0; w4_overlap = 0
for j in range(NREP):
    sched = w4_real_trades[j % 30]; rng = np.random.default_rng(779000+j)
    out = np.ones(3); prev_x = -1
    for en, x0, i0, r0, f0 in sched:
        pool = pool_w4[en]; i = int(pool[rng.integers(len(pool))])
        x = w4_exit(en, i)
        if x is None:  # 池票退市至面板末无收盘:该笔因子记1(不发生则计数为0)
            w4_f0 += 1; continue
        if en <= prev_x: w4_overlap += 1
        prev_x = x
        f = lot_frac(O[en, i]); r = float(C[x, i]/O[en, i]-1)
        if f <= 0: w4_f0 += 1
        out *= 1 + f*(r - COSTS)
    w4_rand[j] = out; w4_rand_ntr.append(len(sched))
print(f'CHECK779 W4 matched-replay f0_or_noexit={w4_f0} exit_overlap_next_entry={w4_overlap} (of {sum(w4_rand_ntr)} trades)')
report('W4_matched', w4_real, w4_rand, w4_real_ntr, w4_rand_ntr)

# W4敏感性:761模板式同信号日随机1000次
w4_tmpl = np.zeros((NREP, 3)); w4_tmpl_ntr = []
for j in range(NREP):
    tr = w4_run(pool_w4, 7791000+j, sorted(sig))
    w4_tmpl[j] = w4_terms(tr); w4_tmpl_ntr.append(len(tr))
report('W4_template761', w4_real, w4_tmpl, w4_real_ntr, w4_tmpl_ntr)

# ================= 冷门 (769 exact) =================
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
# nxt[t,i]=首个>=t可卖日(traded&非跌停封死),无则T
nxt = np.full((T+1, N), T, dtype=np.int32); nxt[T] = T
ok = traded & ~dnS
for t in range(T-1, -1, -1):
    nxt[t] = np.where(ok[t], t, nxt[t+1])
def cold_exit(en, i, e=E):
    if en+10 > e: return e
    return min(int(nxt[en+10, i]), e)
cold_pool = {t: np.where(elig[t-1] & traded[t] & ~luS[t] & elig[t])[0] for t in range(S, E)}
gate_days = [t for t in range(S, E) if above[t]]
print(f'FUNNEL779 COLD cand_stockdays={int(mask.sum())} cand_days={int((mask.sum(1)>0).sum())} '
      f'gate_days_in_window={len(gate_days)}/{E-S} pool_med_gate={int(np.median([len(cold_pool[t]) for t in gate_days]))}')

def cold_run_real(start='2021-01-04', end='2026-11-30', nsim=30, record=False):
    """769引擎逐字口径(入场门,8槽,持10日);record时另返每seed成交[(slot,en,x,i)]."""
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); curves = []; all_trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((e-s+1, 3)); trades = []
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); trades.append((j, ent[j], t, i)); hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        curves.append(eq); all_trades.append(trades)
    return fin, mdd, np.array(curves), all_trades, s, e

cold_real, cold_mdd, cold_cur, cold_trades, cs, ce = cold_run_real(record=True)
cold_real_ntr = [len(tr) for tr in cold_trades]
print(f'ANCHOR779 COLD real30 med costs 0.25/0.5/1% = {np.median(cold_real[:,0]):.4f}/{np.median(cold_real[:,1]):.4f}/'
      f'{np.median(cold_real[:,2]):.4f} (769载3.1188/2.5349/1.6756) mdd_med0.5={np.median(cold_mdd[:,1]):.4f}')
for seg, kw in [('2021-23', dict(end='2023-12-29')), ('2024-26', dict(start='2024-01-02'))]:
    f_, m_, _, _, _, _ = cold_run_real(**kw)
    print(f'SEG779 COLD {seg} med0.5={np.median(f_[:,1]):.4f} p10={np.percentile(f_[:,1],10):.4f} p90={np.percentile(f_[:,1],90):.4f}')
dts = np.array(days[cs:ce+1]); med_curve = np.median(cold_cur[:, :, 1], axis=0)
yr_ret = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0)
    yr_ret[y] = round(float(med_curve[idx[-1]]/(med_curve[i0] if y > 2021 else 1.0)-1), 4)
print(f'YEAR779 COLD medcurve_ret0.5={yr_ret}')

# 冷门主对照:成交日程回放1000次(同日同笔数同槽)
cold_rand = np.zeros((NREP, 3)); cold_rand_ntr = []; cold_overlap = 0
sched_sorted = [sorted(tr, key=lambda z: (z[1], z[0])) for tr in cold_trades]
for j in range(NREP):
    sched = sched_sorted[j % 30]; rng = np.random.default_rng(7792000+j)
    slot_prod = np.ones((8, 3)); held = []  # (exit_day, stock)
    last_exit_slot = [-1]*8
    for slot, en, x0, i0 in sched:
        pool = cold_pool[en]
        held = [(x, i) for x, i in held if x > en]
        held_set = {i for x, i in held}
        while True:
            i = int(pool[rng.integers(len(pool))])
            if i not in held_set: break
        x = cold_exit(en, i)
        if en < last_exit_slot[slot]: cold_overlap += 1  # en==上笔离场日=同日收盘卖后买,引擎允许
        last_exit_slot[slot] = x; held.append((x, i))
        slot_prod[slot] *= (P[x, i]/P[en, i] - COSTS)
    cold_rand[j] = slot_prod.sum(0)/8; cold_rand_ntr.append(len(sched))
print(f'CHECK779 COLD matched-replay exit_overlap_next_entry_same_slot={cold_overlap} (of {sum(cold_rand_ntr)} trades)')
report('COLD_matched', cold_real, cold_rand, cold_real_ntr, cold_rand_ntr)

# 冷门敏感性:769模板式同门8槽填满随机1000次(事件式等价实现)
cold_tmpl = np.zeros((NREP, 3)); cold_tmpl_ntr = []
for j in range(NREP):
    rng = np.random.default_rng(7793000+j)
    cap = [[1/8]*3 for _ in range(8)]; hold = [-1]*8; ent = [0]*8; exit_at = [0]*8; ntr = 0
    for t in gate_days:
        for jj in range(8):
            if hold[jj] >= 0 and exit_at[jj] <= t:
                ratio = P[exit_at[jj], hold[jj]]/P[ent[jj], hold[jj]]
                cap[jj] = [cap[jj][c]*(ratio-COSTS[c]) for c in range(3)]; hold[jj] = -1
        free = [jj for jj in range(8) if hold[jj] < 0]
        pool = cold_pool[t]
        if not free or len(pool) == 0: continue
        held_set = {h for h in hold if h >= 0}; picked = set()
        for jj in free:
            while True:
                i = int(pool[rng.integers(len(pool))])
                if i not in held_set and i not in picked: break
            picked.add(i); hold[jj] = i; ent[jj] = t; exit_at[jj] = cold_exit(t, i); ntr += 1
    for jj in range(8):
        if hold[jj] >= 0:
            ratio = P[exit_at[jj], hold[jj]]/P[ent[jj], hold[jj]]
            cap[jj] = [cap[jj][c]*(ratio-COSTS[c]) for c in range(3)]
    cold_tmpl[j] = np.array(cap).sum(0); cold_tmpl_ntr.append(ntr)
report('COLD_template769', cold_real, cold_tmpl, cold_real_ntr, cold_tmpl_ntr)

print('TRIALS779 零新参零参数搜索;真实各30seeds,随机各1000次x2口径(回放主+模板敏感性)x3成本档同批;规则冻结自761/769')
print('NOTE779 paper only; p为真实中位对随机分布的单侧经验p,未做多重检验校正,历史规则系全样本选定,非样本外显著性')
print('DONE779')
