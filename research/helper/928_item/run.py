#!/usr/bin/env python3
"""928 冷门池涨停买不进约束(纸面,trials=1个预定约束变体,零参数搜索).

基线=913/902冷门引擎原样(mask[t-1]候选、门above[t]同日收盘、8槽持10日、
t收盘入场、往返成本三列、30 seeds;锚0.5%终值2.5349/675笔).
基线候选已含~luS[t]:luS=traded&(收盘涨幅R>=9.5%)&(收盘>=当日高*0.999),
即收盘封涨停者本已剔除.
本项新增入场日判定(主板非ST涨停10%,沿用引擎9.5%容差吸收涨停价取整):
 开盘涨停 open_lu = traded & (O[t]/Cf[t-1]-1 >= 0.095),Cf为前收填充序列;
 一字板 one_word = traded & (R[t]>=0.095) & (max(O,H,L,C)<=min(O,H,L,C)*1.001).
严格版候选 = 基线候选 & ~open_lu & ~one_word,其余引擎逐字不变,同30 seeds重跑.
注:开盘涨停但盘中打开、收盘未封者基线可t收盘买入;严格版将其一并剔除,
是比"收盘买不进"更保守的约束,测其对终值/笔数/命中率(ret05>0)的影响.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST928 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL928 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW928 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
# ---- 928 新增判定 ----
open_ret = np.full_like(C, np.nan); open_ret[1:] = O[1:]/Cf[:-1]-1
open_lu = traded & np.isfinite(O) & (open_ret >= 0.095)
ohlc = np.stack([O, H, L, C])
one_word = traded & (R >= 0.095) & np.all(np.isfinite(ohlc), 0) & \
    (np.nanmax(ohlc, 0) <= np.nanmin(ohlc, 0)*1.001)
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
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# ---- 候选漏斗(门开日,stock-days) ----
pre = {}; base_pool = {}; strict_pool = {}
for t in range(S, E):
    if above[t]:
        pre[t] = np.where(mask[t-1] & traded[t] & elig[t])[0]
        base_pool[t] = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        strict_pool[t] = np.where(mask[t-1] & traded[t] & ~luS[t] & ~open_lu[t] & ~one_word[t] & elig[t])[0]
def cnt(pool, cond=None):
    return sum(int(cond[t, idx].sum()) if cond is not None else len(idx) for t, idx in pool.items())
n_pre, n_base, n_strict = cnt(pre), cnt(base_pool), cnt(strict_pool)
print(f'FUNNEL928 gate_open_days={len(pre)} pre_stockdays={n_pre} '
      f'luS_in_pre={cnt(pre, luS)} one_word_in_pre={cnt(pre, one_word)} open_lu_in_pre={cnt(pre, open_lu)} '
      f'open_lu_and_luS={cnt(pre, open_lu & luS)} open_lu_not_luS={cnt(pre, open_lu & ~luS)} '
      f'one_word_not_luS={cnt(pre, one_word & ~luS)} one_word_and_open_lu={cnt(pre, one_word & open_lu)} '
      f'base_stockdays={n_base} strict_stockdays={n_strict} removed_incremental={n_base-n_strict} '
      f'removed_share_of_base={(n_base-n_strict)/n_base:.6f}')
print(f'FUNNEL928 base_pool_pos_days={sum(len(v)>0 for v in base_pool.values())} '
      f'strict_pool_pos_days={sum(len(v)>0 for v in strict_pool.values())} '
      f'days_pool_shrunk={sum(len(strict_pool[t])<len(base_pool[t]) for t in base_pool)} '
      f'days_pool_emptied={sum(len(base_pool[t])>0 and len(strict_pool[t])==0 for t in base_pool)} '
      f'base_pool_mean_pos={np.mean([len(v) for v in base_pool.values() if len(v)>0]):.4f} '
      f'strict_pool_mean_pos={np.mean([len(v) for v in strict_pool.values() if len(v)>0]):.4f}')
for y in range(2021, 2027):
    ts = [t for t in pre if days[t][:4] == str(y)]
    pb = sum(len(base_pool[t]) for t in ts); ps = sum(len(strict_pool[t]) for t in ts)
    print(f'FUNNEL928 year={y} gate_open_days={len(ts)} pre={sum(len(pre[t]) for t in ts)} '
          f'luS={sum(int(luS[t, pre[t]].sum()) for t in ts)} one_word={sum(int(one_word[t, pre[t]].sum()) for t in ts)} '
          f'open_lu={sum(int(open_lu[t, pre[t]].sum()) for t in ts)} '
          f'open_lu_not_luS={sum(int((open_lu & ~luS)[t, pre[t]].sum()) for t in ts)} '
          f'base={pb} strict={ps} removed={pb-ps}')

# ---- 引擎(913逐字,仅cands可换) ----
def cold_track(pool, nsim=30):
    cands = {t: idx for t, idx in pool.items() if len(idx)}
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1
                    trades.append(dict(seed=k, sym=syms[i], idx=int(i), entry=ent[j], exit=t,
                                       pool_n=len(pool[ent[j]])))
            if t < E and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    for x in trades:
        x['ret05'] = float(P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1-COSTS[1])
        x['open_lu'] = bool(open_lu[x['entry'], x['idx']]); x['one_word'] = bool(one_word[x['entry'], x['idx']])
    return fin, np.array(curves), ntrs, trades

def summ(tag, fin, cur, ntr, trades):
    med = np.median(cur[:, :, 1], axis=0); dts = days[S:E+1]
    i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29')
    i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
    yr = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
        yr[y] = round(float(med[idx[-1]]/(med[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
    r = np.array([x['ret05'] for x in trades])
    win_per_seed = [float(np.mean([x['ret05'] > 0 for x in trades if x['seed'] == k])) for k in range(30)]
    print(f'RESULT928 {tag} term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} '
          f'term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} '
          f'ntr_med={np.median(ntr):.0f} ntr_min={min(ntr)} ntr_max={max(ntr)} trades_seedpool={len(trades)} '
          f'hit_ret05pos={float((r>0).mean()):.6f} hit_per_seed_med={np.median(win_per_seed):.6f} '
          f'ret05_mean={r.mean():.6f} ret05_med={np.median(r):.6f} '
          f'mdd_medcurve={float((med/np.maximum.accumulate(med)-1).min()):.4f} '
          f'seg21-23={med[i23]/med[0]:.4f} seg24-26={med[-1]/med[i24-1]:.4f} yr_ret={yr}')
    return med

fin_b, cur_b, ntr_b, tr_b = cold_track(base_pool)
summ('base', fin_b, cur_b, ntr_b, tr_b)
assert f'{np.median(fin_b[:,1]):.4f}' == '2.5349' and np.median(ntr_b) == 675
print('ANCHOR928 base复现913锚2.5349/675笔 OK')
fin_s, cur_s, ntr_s, tr_s = cold_track(strict_pool)
summ('strict', fin_s, cur_s, ntr_s, tr_s)
assert not any(x['open_lu'] or x['one_word'] for x in tr_s)

# 基线实际入场中本会被剔除者 + 配对差
rem = [x for x in tr_b if x['open_lu'] or x['one_word']]
r_rem = np.array([x['ret05'] for x in rem]); r_b = np.array([x['ret05'] for x in tr_b]); r_s = np.array([x['ret05'] for x in tr_s])
print(f'REMOVED928 base_entries_open_lu_or_oneword={len(rem)} share={len(rem)/len(tr_b):.6f} '
      f'distinct_entry_sym={len(set((x["entry"],x["sym"]) for x in rem))} '
      f'ret05_mean={r_rem.mean() if len(rem) else float("nan"):.6f} ret05_med={np.median(r_rem) if len(rem) else float("nan"):.6f} '
      f'hit={float((r_rem>0).mean()) if len(rem) else float("nan"):.6f} '
      f'base_rest_ret05_mean={np.mean([x["ret05"] for x in tr_b if not (x["open_lu"] or x["one_word"])]):.6f}')
d_fin = fin_s[:, 1]-fin_b[:, 1]; d_ntr = np.array(ntr_s)-np.array(ntr_b)
print(f'DELTA928 term05_med_diff={np.median(fin_s[:,1])-np.median(fin_b[:,1]):.4f} '
      f'term05_ratio_med={np.median(fin_s[:,1])/np.median(fin_b[:,1]):.6f} '
      f'paired_diff_med={np.median(d_fin):.4f} paired_diff_mean={d_fin.mean():.4f} '
      f'paired_strict_higher_seeds={int((d_fin>0).sum())}/30 '
      f'ntr_med_diff={np.median(ntr_s)-np.median(ntr_b):.0f} paired_ntr_diff_med={np.median(d_ntr):.0f} '
      f'hit_diff={float((r_s>0).mean()-(r_b>0).mean()):.6f} ret05_mean_diff={r_s.mean()-r_b.mean():.6f}')
for y in range(2021, 2027):
    rb = [x['ret05'] for x in tr_b if days[x['entry']][:4] == str(y)]
    rs = [x['ret05'] for x in tr_s if days[x['entry']][:4] == str(y)]
    rm = [x for x in rem if days[x['entry']][:4] == str(y)]
    print(f'YEAR928 year={y} base_trades={len(rb)} strict_trades={len(rs)} removed_entries={len(rm)} '
          f'base_hit={float(np.mean(np.array(rb)>0)):.6f} strict_hit={float(np.mean(np.array(rs)>0)):.6f} '
          f'base_ret05_mean={np.mean(rb):.6f} strict_ret05_mean={np.mean(rs):.6f}')
print('TRIALS928 trials=1(预定约束变体:开盘涨停/一字板剔除,9.5%容差沿用引擎luS口径);零参数搜索,未扫阈值')
print('NOTE928 paper only;基线已剔收盘封涨停luS,一字板为其子集(见one_word_not_luS),增量剔除=开盘涨停但收盘未封者;'
      '该类票t收盘本可买入,严格版为保守约束非成交必需;门above[t]同日收盘口径(348错位已知);'
      '命中率=seed池化ret05>0占比(非独立),另报per-seed中位;同seeds但池变小后rng抽样路径改变,配对差含抽样噪声;'
      '开盘价/前收为面板原值,Cf含停牌填充,涨停价取整以9.5%容差吸收,精确涨停价判定未核实;滑点未核实;2026为部分年')
print('DONE928')
