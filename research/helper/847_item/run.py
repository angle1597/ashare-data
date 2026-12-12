#!/usr/bin/env python3
"""847 冷门池 v2 随机对照:同规模随机主板池1000次,给出分位数(纸面,不下单,零新参).

真实策略=第10项冷门池v2版本D lag1(无大盘门):信号日t-1收盘候选
(pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2,elig内截面分位),
入场日t收盘买(跳过停牌/封涨停/入场日不elig/已持有),8槽等权持10日收盘卖
(跌停封死/停牌顺延,窗末强制),30 seeds(0..29). 锚点对第10项:
0.5%终值中位2.381(p10 1.804/p90 3.219),三档3.161/2.381/1.334,中位922笔.
注:779已做62版D+门同法对照(99.30分位);本项补v2无门原版,不重复779.

主对照=同规模成交日程回放(779同法):1000次随机,第j次用真实seed j%30的
成交日程(同入场日、同笔数、同槽位),每笔从同日可买池
elig[t-1]&traded[t]&~封涨停[t]&elig[t]均匀抽1只(同日不重复、不抽当时已持有),
入场/离场/成本口径与真实完全相同. seed=847000+j.
敏感性=模板式随机1000次:每个入场日空槽全填随机池票(笔数多于真实,
因真实候选枯竭时空槽而随机池永远有票,换手成本拖累随机、夸大分位,只作敏感性).
seed=8471000+j.
成本往返0.25/0.5/1%三档同批并行计,0.5%主列.
百分位=100*(#随机<真实中位+0.5*#相等)/1000; 单侧p=(1+#随机>=真实中位)/1001.
面板 cache_full5_v2+bs_aligned_v2(止2026-12-08); 入场窗2021-01-04..2026-11-30.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST847 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL847 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01]); NREP = 1000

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
    for ci, cost in enumerate(COSTS):
        rm = float(np.median(real_terms[:, ci]))
        pct, p, nge = pct_p(rand_terms[:, ci], rm)
        print(f'RES847 {name} cost={cost:.3%} real_med={rm:.4f} real_p10={np.percentile(real_terms[:,ci],10):.4f} '
              f'real_p90={np.percentile(real_terms[:,ci],90):.4f} rand_med={np.median(rand_terms[:,ci]):.4f} '
              f'rand_p10={np.percentile(rand_terms[:,ci],10):.4f} rand_p90={np.percentile(rand_terms[:,ci],90):.4f} '
              f'real_pctile={pct:.2f} p_onesided={p:.5f} n_rand_ge_realmed={nge}/{len(rand_terms)} '
              f'diff_med={rm-np.median(rand_terms[:,ci]):.4f}')
    print(f'DIST847 {name} cost=0.500% rand1000 {quant(rand_terms[:,1])}')
    seed_pct = [pct_p(rand_terms[:, 1], float(x))[0] for x in real_terms[:, 1]]
    print(f'SEEDPCT847 {name} cost=0.500% real30seed_pctile min={min(seed_pct):.2f} '
          f'median={np.median(seed_pct):.2f} max={max(seed_pct):.2f} '
          f'n_seed_above_rand_p95={int(np.sum(real_terms[:,1] > np.percentile(rand_terms[:,1],95)))}/30 '
          f'real_ntr_med={np.median(real_ntr):.0f} real_ntr_range={min(real_ntr)}-{max(real_ntr)} '
          f'rand_ntr_med={np.median(rand_ntr):.0f} rand_ntr_range={min(rand_ntr)}-{max(rand_ntr)}')

# ================= 冷门池 v2 版本D lag1 无门 (10项规则,779引擎去门) =================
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
lvl = np.cumprod(1+mret)  # 主板等权(周t对照)
nxt = np.full((T+1, N), T, dtype=np.int32); nxt[T] = T
ok = traded & ~dnS
for t in range(T-1, -1, -1):
    nxt[t] = np.where(ok[t], t, nxt[t+1])
def cold_exit(en, i, e=E):
    if en+10 > e: return e
    return min(int(nxt[en+10, i]), e)
cold_pool = {t: np.where(elig[t-1] & traded[t] & ~luS[t] & elig[t])[0] for t in range(S, E)}
cand_win = mask[S-1:E]  # 信号日 t-1,入场日 t in [S,E)
print(f'FUNNEL847 COLDv2 cand_stockdays_win={int(cand_win.sum())} cand_days_win={int((cand_win.sum(1)>0).sum())}/{E-S} '
      f'elig_med_win={int(np.median(elig[S-1:E].sum(1)))} pool_med={int(np.median([len(cold_pool[t]) for t in range(S,E)]))}')

def cold_run_real(start='2021-01-04', end='2026-11-30', nsim=30, record=False):
    """10项D lag1无门,779引擎逐字去above门;record时另返每seed成交[(slot,en,x,i)]."""
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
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

real, mdd, cur, trades, cs, ce = cold_run_real(record=True)
real_ntr = [len(tr) for tr in trades]
print(f'ANCHOR847 COLDv2 real30 med costs 0.25/0.5/1% = {np.median(real[:,0]):.4f}/{np.median(real[:,1]):.4f}/'
      f'{np.median(real[:,2]):.4f} (10项载3.161/2.381/1.334) p10_0.5={np.percentile(real[:,1],10):.4f} '
      f'p90_0.5={np.percentile(real[:,1],90):.4f} (10项载1.804/3.219) mdd_med0.5={np.median(mdd[:,1]):.4f} (10项载-0.375) '
      f'ntr_med={np.median(real_ntr):.0f} (10项载922)')
for seg, kw in [('2021-23', dict(end='2023-12-29')), ('2024-26', dict(start='2024-01-02'))]:
    f_, m_, _, _, _, _ = cold_run_real(**kw)
    print(f'SEG847 COLDv2 {seg} med0.5={np.median(f_[:,1]):.4f} p10={np.percentile(f_[:,1],10):.4f} p90={np.percentile(f_[:,1],90):.4f}')
dts = np.array(days[cs:ce+1]); med_curve = np.median(cur[:, :, 1], axis=0)
yr_ret = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0)
    yr_ret[y] = round(float(med_curve[idx[-1]]/(med_curve[i0] if y > 2021 else 1.0)-1), 4)
print(f'YEAR847 COLDv2 medcurve_ret0.5={yr_ret}')
# 按周t:ISO周末交易日,中位曲线周对数收益-主板等权周对数收益配对t(本项口径)
wk_last = {}
for k, ds in enumerate(dts):
    iso = pd.Timestamp(str(ds)).isocalendar(); wk_last[(iso[0], iso[1])] = k
wk = np.array(sorted(wk_last.values()))
strat_w = np.diff(np.log(med_curve[wk])); ew_w = np.diff(np.log(lvl[cs+wk]))
ex = strat_w - ew_w; tt = stats.ttest_1samp(ex, 0)
print(f'WEEKT847 COLDv2 n_weeks={len(ex)} mean_excess_log={ex.mean():.5f} t={tt.statistic:.4f} p={tt.pvalue:.4f} '
      f'(10项载t=0.98 p=0.326,周划分口径或异) ew_term_win={lvl[ce]/lvl[cs-1]:.4f}')

# 主对照:同规模成交日程回放1000次(同日同笔数同槽)
rand = np.zeros((NREP, 3)); rand_ntr = []; overlap = 0
sched_sorted = [sorted(tr, key=lambda z: (z[1], z[0])) for tr in trades]
for j in range(NREP):
    sched = sched_sorted[j % 30]; rng = np.random.default_rng(847000+j)
    slot_prod = np.ones((8, 3)); held = []; last_exit_slot = [-1]*8
    for slot, en, x0, i0 in sched:
        pool = cold_pool[en]
        held = [(x, i) for x, i in held if x > en]
        held_set = {i for x, i in held}
        while True:
            i = int(pool[rng.integers(len(pool))])
            if i not in held_set: break
        x = cold_exit(en, i)
        if en < last_exit_slot[slot]: overlap += 1
        last_exit_slot[slot] = x; held.append((x, i))
        slot_prod[slot] *= (P[x, i]/P[en, i] - COSTS)
    rand[j] = slot_prod.sum(0)/8; rand_ntr.append(len(sched))
print(f'CHECK847 matched-replay exit_overlap_next_entry_same_slot={overlap} (of {sum(rand_ntr)} trades)')
report('COLDv2_matched', real, rand, real_ntr, rand_ntr)

# 敏感性:模板式每日空槽填满随机1000次(笔数>真实,夸大分位,只作敏感性)
tmpl = np.zeros((NREP, 3)); tmpl_ntr = []
for j in range(NREP):
    rng = np.random.default_rng(8471000+j)
    cap = [[1/8]*3 for _ in range(8)]; hold = [-1]*8; ent = [0]*8; exit_at = [0]*8; ntr = 0
    for t in range(S, E):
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
    tmpl[j] = np.array(cap).sum(0); tmpl_ntr.append(ntr)
report('COLDv2_template', real, tmpl, real_ntr, tmpl_ntr)

print('TRIALS847 零新参零参数搜索;真实30seeds,随机1000次x2口径(同规模回放主+模板敏感性)x3成本档同批;规则冻结自10项D lag1无门,方法同779')
print('NOTE847 paper only; p为真实中位对随机分布的单侧经验p,未做多重检验校正,历史规则系全样本选定(前轮约15000组筛选,10项载),非样本外显著性')
print('DONE847')
