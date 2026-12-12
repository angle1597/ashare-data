#!/usr/bin/env python3
"""913 913窄池逐年构成(纸面,只描述不立规则,trials=0).

复用913口径原样:902冷门引擎(mask[t-1]候选、门above[t]同日收盘口径、
8槽持10日、入场t收盘、离场扣往返成本、30 seeds;锚终值2.5349/675笔/
门关613/窄池302日占pool>0日738的0.409/窄池入场ret05均值0.0164逐年三正三负).
新增逐年(2021-2026,2026截至2026-11-30):pool<=4日数/占比、门状态构成
(门关/门开pool=0/门开窄池1-4/门开宽池>4,和=分析日数)、入场笔数(seed池化),
收益贡献份额=窄池入场ret05之和/全部入场ret05之和(分母可正负,见NOTE913).
零新参零搜索,不立规则.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST913 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL913 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW913 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

# ---- 公共特征(902/897逐字) ----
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
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# 候选池(902引擎cands同式;pool含已持有票,902 ENTRYPOOL口径)
cands = {}; pool = {}
for t in range(S, E):
    if above[t]:
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        pool[t] = idx
        if len(idx): cands[t] = idx

# ---- 冷门62引擎(902逐字)+逐笔交易记录(不耗RNG) ----
def cold_track(nsim=30):
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    occ = np.zeros((nsim, E-S)); share = np.zeros((nsim, E-S))
    trades = []   # dict seed/sym/entry/exd_planned/exit_actual/pool_n
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1
                    trades.append(dict(seed=k, sym=syms[i], idx=int(i), entry=ent[j],
                                       exd=exd[j], exit=t, pool_n=len(pool[ent[j]])))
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
            if t < E:
                held = [j for j in range(8) if hold[j] >= 0]
                occ[k, t-S] = len(held)
                share[k, t-S] = float(v[held, 1].sum()/eq[t-S, 1]) if held else 0.0
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, occ, share, trades

fin, cur, ntr, occ, share, trades = cold_track()
med_curve = np.median(cur[:, :, 1], axis=0)
gate = above[S:E]
print(f'ANCHOR913 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (902载3.1188/2.5349/1.6756 p10=2.1854 p90=2.9467,675笔)')
assert f'{np.median(fin[:,1]):.4f}' == '2.5349' and np.median(ntr) == 675
print(f'GATE913 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} share_open_mean={share[:,gate].mean():.4f} (902载613/1430,0.2628,2.1204)')
assert int((~gate).sum()) == 613
# 902 ENTRYPOOL锚:2025-03-26 pool=4四票;2024-04-01/02/03/09 pool=65/85/91/70
for dt, exp in (('2024-04-01', 65), ('2024-04-02', 85), ('2024-04-03', 91),
                ('2024-04-09', 70), ('2025-03-26', 4)):
    t = didx[dt]; got = len(pool[t]) if t in pool else -1
    print(f'ANCHORPOOL913 entry={dt} pool_n={got} pool902={exp} match={got == exp}')
    assert got == exp
t = didx['2025-03-26']
print(f'ANCHORPOOL913 entry=2025-03-26 syms={sorted(syms[i] for i in pool[t])} (902载sh600421/sh603001/sz002082/sz003030)')
assert sorted(syms[i] for i in pool[t]) == ['sh600421', 'sh603001', 'sz002082', 'sz003030']
print(f'TRADES913 total_seedpool={len(trades)} per_seed_min={min(ntr)} med={np.median(ntr):.0f} max={max(ntr)} distinct_entry_sym={len(set((x["entry"],x["sym"]) for x in trades))} distinct_entry_days={len(set(x["entry"] for x in trades))}')
for x in trades:
    x['ret05'] = float(P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1-COSTS[1])
    x['ret_gross'] = float(P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1)
    x['hold'] = x['exit']-x['entry']; x['delay'] = x['exit']-x['exd']

def q(x):
    x = np.asarray(x, float)
    if len(x) == 0: return 'n=0'
    return (f'n={len(x)} mean={x.mean():.6f} med={np.median(x):.6f} p10={np.percentile(x,10):.6f} '
            f'p25={np.percentile(x,25):.6f} p75={np.percentile(x,75):.6f} p90={np.percentile(x,90):.6f} '
            f'min={x.min():.6f} max={x.max():.6f}')
def qi(x):
    x = np.asarray(x, float)
    if len(x) == 0: return 'n=0'
    return (f'n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} '
            f'p25={np.percentile(x,25):.4f} p75={np.percentile(x,75):.4f} p90={np.percentile(x,90):.4f} '
            f'min={x.min():.0f} max={x.max():.0f}')

# ---- 913: 窄池(pool<=4)逐年构成(只描述,trials=0) ----
# 门状态构成:分析日 t in [S,E) 按908门定义 above[t]=(等权指数lvl>ma20,同日收盘口径)
# 分为 门关 / 门开pool=0 / 门开窄池(1<=pool<=4) / 门开宽池(pool>4),四者互斥且和=分析日数.
# pool仅门开日定义:=|mask[t-1]&traded[t]&~luS[t]&elig[t]|(未剔已持有,908/902口径).
# 入场笔数/收益:seed池化实际入场笔(30 seeds,非独立),按入场年归属;
# ret05=P[exit_actual]/P[entry]-1-0.005(908口径).收益贡献份额=窄池ret05之和/全部入场ret05之和,
# 分母逐年可正可负可近零,份额可<0或>1,不可读作占比;另报abs_share=窄池和/(|窄池和|+|宽池和|)仅作符号稳健的描述补充.
pool_ts = sorted(pool)                       # 门开日(含pool=0)
pool_pos = [t for t in pool_ts if len(pool[t]) > 0]
narrow_ts = [t for t in pool_pos if len(pool[t]) <= 4]
narrow_tr = [x for x in trades if x['pool_n'] <= 4]
wide_tr = [x for x in trades if x['pool_n'] > 4]
print(f'POOL913 gate_open_days={len(pool_ts)} pool_pos_days={len(pool_pos)} pool_zero_days={len(pool_ts)-len(pool_pos)} '
      f'narrow_days={len(narrow_ts)} narrow_freq_poolpos={len(narrow_ts)/len(pool_pos):.6f} '
      f'narrow_freq_gateopen={len(narrow_ts)/len(pool_ts):.6f} narrow_freq_analysis={len(narrow_ts)/(E-S):.6f}')
# 908锚点复现(任务给定:pool<=4占302/738=0.409,窄池入场ret05均值0.0164)
r_narrow = np.array([x['ret05'] for x in narrow_tr])
print(f'ANCHOR913 narrow_days={len(narrow_ts)} pool_pos_days={len(pool_pos)} freq={len(narrow_ts)/len(pool_pos):.6f} '
      f'narrow_trades_seedpool={len(narrow_tr)} narrow_ret05_mean={r_narrow.mean():.6f} '
      f'narrow_ret05_med={np.median(r_narrow):.6f} narrow_ret05_sum={r_narrow.sum():.6f} '
      f'(908载302/738=0.409,ret05均值0.0164)')
assert len(narrow_ts) == 302 and len(pool_pos) == 738
assert f'{len(narrow_ts)/len(pool_pos):.3f}' == '0.409'
assert f'{r_narrow.mean():.4f}' == '0.0164'

def year_row(y):
    ts_all = [t for t in range(S, E) if days[t][:4] == str(y)]
    ts_open = [t for t in ts_all if t in pool]
    ts_zero = [t for t in ts_open if len(pool[t]) == 0]
    ts_pos = [t for t in ts_open if len(pool[t]) > 0]
    ts_nar = [t for t in ts_pos if len(pool[t]) <= 4]
    ts_wide = [t for t in ts_pos if len(pool[t]) > 4]
    assert len(ts_all) == (len(ts_all)-len(ts_open)) + len(ts_zero) + len(ts_nar) + len(ts_wide)
    tr = [x for x in trades if days[x['entry']][:4] == str(y)]
    tr_n = [x for x in tr if x['pool_n'] <= 4]
    tr_w = [x for x in tr if x['pool_n'] > 4]
    s_n = float(np.sum([x['ret05'] for x in tr_n])) if tr_n else 0.0
    s_w = float(np.sum([x['ret05'] for x in tr_w])) if tr_w else 0.0
    s_a = s_n + s_w
    share = s_n/s_a if s_a != 0 else float('nan')
    abs_share = s_n/(abs(s_n)+abs(s_w)) if (abs(s_n)+abs(s_w)) > 0 else float('nan')
    m_n = float(np.mean([x['ret05'] for x in tr_n])) if tr_n else float('nan')
    m_w = float(np.mean([x['ret05'] for x in tr_w])) if tr_w else float('nan')
    m_a = float(np.mean([x['ret05'] for x in tr])) if tr else float('nan')
    print(f'YEAR913 year={y} analysis_days={len(ts_all)} gate_closed={len(ts_all)-len(ts_open)} '
          f'gate_open={len(ts_open)} pool_zero={len(ts_zero)} pool_pos={len(ts_pos)} '
          f'narrow_days={len(ts_nar)} wide_days={len(ts_wide)} '
          f'narrow_share_poolpos={len(ts_nar)/len(ts_pos) if ts_pos else float("nan"):.6f} '
          f'narrow_share_gateopen={len(ts_nar)/len(ts_open) if ts_open else float("nan"):.6f} '
          f'narrow_share_analysis={len(ts_nar)/len(ts_all):.6f} '
          f'gate_comp_closed={ (len(ts_all)-len(ts_open))/len(ts_all):.6f} '
          f'gate_comp_open_zero={len(ts_zero)/len(ts_all):.6f} '
          f'gate_comp_open_narrow={len(ts_nar)/len(ts_all):.6f} '
          f'gate_comp_open_wide={len(ts_wide)/len(ts_all):.6f} '
          f'pool_pos_mean={np.mean([len(pool[t]) for t in ts_pos]) if ts_pos else float("nan"):.4f} '
          f'pool_pos_med={np.median([len(pool[t]) for t in ts_pos]) if ts_pos else float("nan"):.4f}')
    print(f'TRADES913 year={y} entry_trades_all_seedpool={len(tr)} narrow={len(tr_n)} wide={len(tr_w)} '
          f'narrow_count_share={len(tr_n)/len(tr) if tr else float("nan"):.6f} '
          f'narrow_entry_days={len(set(x["entry"] for x in tr_n))} wide_entry_days={len(set(x["entry"] for x in tr_w))} '
          f'narrow_distinct_entry_sym_exit={len(set((x["entry"],x["sym"],x["exit"]) for x in tr_n))} '
          f'all_distinct_entry_sym_exit={len(set((x["entry"],x["sym"],x["exit"]) for x in tr))} '
          f'ret05_sum_narrow={s_n:.6f} ret05_sum_wide={s_w:.6f} ret05_sum_all={s_a:.6f} '
          f'contrib_share_narrow={share:.6f} abs_share_narrow={abs_share:.6f} '
          f'ret05_mean_narrow={m_n:.6f} ret05_mean_wide={m_w:.6f} ret05_mean_all={m_a:.6f} '
          f'narrow_win_rate={float(np.mean([x["ret05"]>0 for x in tr_n])) if tr_n else float("nan"):.6f}')
    return dict(year=y, analysis=len(ts_all), closed=len(ts_all)-len(ts_open), open=len(ts_open),
                zero=len(ts_zero), pos=len(ts_pos), narrow=len(ts_nar), wide=len(ts_wide),
                tr=len(tr), tr_n=len(tr_n), tr_w=len(tr_w), s_n=s_n, s_w=s_w, s_a=s_a,
                share=share, abs_share=abs_share, m_n=m_n)

rows = [year_row(y) for y in range(2021, 2027)]
# 全期汇总行(同口径)
s_n = float(r_narrow.sum()); s_w = float(np.sum([x['ret05'] for x in wide_tr])); s_a = s_n+s_w
print(f'TOTAL913 analysis_days={E-S} gate_closed={E-S-len(pool_ts)} gate_open={len(pool_ts)} '
      f'pool_zero={len(pool_ts)-len(pool_pos)} pool_pos={len(pool_pos)} narrow_days={len(narrow_ts)} '
      f'wide_days={len(pool_pos)-len(narrow_ts)} '
      f'gate_comp_closed={(E-S-len(pool_ts))/(E-S):.6f} gate_comp_open_zero={(len(pool_ts)-len(pool_pos))/(E-S):.6f} '
      f'gate_comp_open_narrow={len(narrow_ts)/(E-S):.6f} gate_comp_open_wide={(len(pool_pos)-len(narrow_ts))/(E-S):.6f} '
      f'entry_trades_all_seedpool={len(trades)} narrow={len(narrow_tr)} wide={len(wide_tr)} '
      f'narrow_count_share={len(narrow_tr)/len(trades):.6f} '
      f'ret05_sum_narrow={s_n:.6f} ret05_sum_wide={s_w:.6f} ret05_sum_all={s_a:.6f} '
      f'contrib_share_narrow={s_n/s_a:.6f} abs_share_narrow={s_n/(abs(s_n)+abs(s_w)):.6f} '
      f'ret05_mean_narrow={r_narrow.mean():.6f} '
      f'ret05_mean_wide={np.mean([x["ret05"] for x in wide_tr]):.6f} '
      f'ret05_mean_all={np.mean([x["ret05"] for x in trades]):.6f}')
# 逐年符号核对(908载窄池ret05均值逐年三正三负)
signs = {r['year']: ('+' if r['m_n'] > 0 else '-' if r['m_n'] < 0 else '0') for r in rows}
print(f'SIGNS913 narrow_ret05_mean_by_year_sign={signs} n_pos={sum(1 for r in rows if r["m_n"]>0)} '
      f'n_neg={sum(1 for r in rows if r["m_n"]<0)} denom_all_sum_sign_by_year='
      f'{ {r["year"]: ("+" if r["s_a"]>0 else "-" if r["s_a"]<0 else "0") for r in rows} }')
assert sum(1 for r in rows if r['m_n'] > 0) == 3 and sum(1 for r in rows if r['m_n'] < 0) == 3
# P2辅助(908同口径,中位曲线)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29'); i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE913 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr} (908载-0.1956/1.1748/2.1578)')
print('TRIALS913 trials=0 零新参零参数搜索;窄池阈值<=4由908/任务给定;只描述逐年构成不立规则')
print('NOTE913 paper only;pool=门开日mask[t-1]&traded[t]&~luS[t]&elig[t]只数(未剔已持有),门关日无pool无入场;'
      '门above[t]=等权指数lvl>ma20同日收盘口径(348错位已知,lag1差未核实);ret05=P[exit_actual]/P[entry]-1-0.005'
      '(引擎Rc口径,|R|>0.25置0),exit_actual含顺延与E强制离场;seed池化笔非独立(同日同票多seed重复计),distinct另报;'
      '贡献份额分母=全部入场ret05之和逐年可正可负可近零,份额可<0或>1不可读作占比,abs_share仅描述补充;'
      'ret05之和为逐笔等权求和非组合收益贡献(未按槽位资金/复利加权);滑点未核实;2026年为截至2026-11-30的部分年')
print('DONE913')
