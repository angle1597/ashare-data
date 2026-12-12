#!/usr/bin/env python3
"""918 913窄池2024贡献集中:逐月构成(纸面,只描述不立规则,trials=0).

复用913/908/902口径原样:902冷门引擎(mask[t-1]候选、门above[t]同日收盘口径、
8槽持10日、入场t收盘、离场扣往返成本、30 seeds;锚终值2.5349/675笔/
门关613/窄池302日占pool>0日738的0.409/窄池入场ret05均值0.0164;
913锚:2024窄池入场1110笔、ret05和70.509065、均值0.063522、入场日22、distinct38).
新增:2024年窄池(pool<=4)入场按入场月(1-12月,含零入场月)逐月笔数/ret05和构成,
份额=该月窄池ret05和/2024窄池ret05和(分母为正70.509065,但单月和可负,份额可<0),
最大单月份额、top2/top3月份额、笔数份额HHI与|月和|份额HHI(仅描述集中度).
零新参零搜索,不立规则.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST918 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL918 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW918 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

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
print(f'ANCHOR918 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (902载3.1188/2.5349/1.6756 p10=2.1854 p90=2.9467,675笔)')
assert f'{np.median(fin[:,1]):.4f}' == '2.5349' and np.median(ntr) == 675
print(f'GATE918 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} share_open_mean={share[:,gate].mean():.4f} (902载613/1430,0.2628,2.1204)')
assert int((~gate).sum()) == 613
# 902 ENTRYPOOL锚:2025-03-26 pool=4四票;2024-04-01/02/03/09 pool=65/85/91/70
for dt, exp in (('2024-04-01', 65), ('2024-04-02', 85), ('2024-04-03', 91),
                ('2024-04-09', 70), ('2025-03-26', 4)):
    t = didx[dt]; got = len(pool[t]) if t in pool else -1
    print(f'ANCHORPOOL918 entry={dt} pool_n={got} pool902={exp} match={got == exp}')
    assert got == exp
t = didx['2025-03-26']
print(f'ANCHORPOOL918 entry=2025-03-26 syms={sorted(syms[i] for i in pool[t])} (902载sh600421/sh603001/sz002082/sz003030)')
assert sorted(syms[i] for i in pool[t]) == ['sh600421', 'sh603001', 'sz002082', 'sz003030']
print(f'TRADES918 total_seedpool={len(trades)} per_seed_min={min(ntr)} med={np.median(ntr):.0f} max={max(ntr)} distinct_entry_sym={len(set((x["entry"],x["sym"]) for x in trades))} distinct_entry_days={len(set(x["entry"] for x in trades))}')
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


# ---- 918: 2024窄池(pool<=4)入场逐月构成(只描述,trials=0) ----
# pool仅门开日定义:=|mask[t-1]&traded[t]&~luS[t]&elig[t]|(未剔已持有,913/908/902口径);
# 窄池=入场日1<=pool_n<=4.入场笔为seed池化实际入场笔(30 seeds,非独立),按入场日历月归属;
# ret05=P[exit_actual]/P[entry]-1-0.005(913口径).月份额=该月窄池ret05和/2024窄池ret05和,
# 分母为正,但单月和可负则份额可<0、其余月份额和可>1,不可机械读作占比;另报|月和|份额作符号稳健补充.
pool_ts = sorted(pool)
pool_pos = [t for t in pool_ts if len(pool[t]) > 0]
narrow_ts = [t for t in pool_pos if len(pool[t]) <= 4]
narrow_tr = [x for x in trades if x['pool_n'] <= 4]
r_narrow = np.array([x['ret05'] for x in narrow_tr])
print(f'ANCHOR918 narrow_days={len(narrow_ts)} pool_pos_days={len(pool_pos)} '
      f'freq={len(narrow_ts)/len(pool_pos):.6f} narrow_trades_seedpool={len(narrow_tr)} '
      f'narrow_ret05_mean={r_narrow.mean():.6f} (913载302/738=0.409214,均值0.016404)')
assert len(narrow_ts) == 302 and len(pool_pos) == 738
assert f'{r_narrow.mean():.6f}' == '0.016404'

tr24 = [x for x in trades if days[x['entry']][:4] == '2024']
nar24 = [x for x in tr24 if x['pool_n'] <= 4]
wide24 = [x for x in tr24 if x['pool_n'] > 4]
s24 = float(np.sum([x['ret05'] for x in nar24]))
print(f'TOTAL2024_918 entry_trades_all_seedpool={len(tr24)} narrow={len(nar24)} wide={len(wide24)} '
      f'narrow_count_share={len(nar24)/len(tr24):.6f} narrow_entry_days={len(set(x["entry"] for x in nar24))} '
      f'narrow_distinct_entry_sym_exit={len(set((x["entry"],x["sym"],x["exit"]) for x in nar24))} '
      f'ret05_sum_narrow={s24:.6f} ret05_sum_wide={np.sum([x["ret05"] for x in wide24]):.6f} '
      f'ret05_sum_all={np.sum([x["ret05"] for x in tr24]):.6f} '
      f'contrib_share_narrow={s24/np.sum([x["ret05"] for x in tr24]):.6f} '
      f'ret05_mean_narrow={np.mean([x["ret05"] for x in nar24]):.6f} '
      f'narrow_win_rate={np.mean([x["ret05"]>0 for x in nar24]):.6f} '
      f'(913载1110笔/和70.509065/均值0.063522/入场日22/distinct38/贡献份额1.110691)')
assert len(nar24) == 1110 and f'{s24:.6f}' == '70.509065'
assert len(set(x['entry'] for x in nar24)) == 22
assert len(set((x['entry'], x['sym'], x['exit']) for x in nar24)) == 38

rows = []
for m in range(1, 13):
    mm = f'2024-{m:02d}'
    tr_m = [x for x in nar24 if days[x['entry']][:7] == mm]
    all_m = [x for x in tr24 if days[x['entry']][:7] == mm]
    wide_m = [x for x in all_m if x['pool_n'] > 4]
    # 当月窄池日(门开pool 1-4)与实际窄池入场日,区分"有窄池日但槽满未入场"
    nar_days_m = [t for t in narrow_ts if days[t][:7] == mm]
    r = np.array([x['ret05'] for x in tr_m]) if tr_m else np.array([])
    s = float(r.sum()) if len(r) else 0.0
    s_wide = float(np.sum([x['ret05'] for x in wide_m])) if wide_m else 0.0
    rows.append(dict(month=mm, n=len(tr_m), s=s, share=s/s24, count_share=len(tr_m)/len(nar24),
                     mean=float(r.mean()) if len(r) else float('nan'),
                     med=float(np.median(r)) if len(r) else float('nan'),
                     win=float(np.mean(r > 0)) if len(r) else float('nan'),
                     entry_days=len(set(x['entry'] for x in tr_m)),
                     distinct=len(set((x['entry'], x['sym'], x['exit']) for x in tr_m)),
                     narrow_days=len(nar_days_m), all_n=len(all_m), wide_n=len(wide_m),
                     s_wide=s_wide, s_all=s + s_wide))
    print(f'MONTH918 month={mm} narrow_days={len(nar_days_m)} narrow_entry_days={rows[-1]["entry_days"]} '
          f'narrow_trades_seedpool={len(tr_m)} narrow_count_share={rows[-1]["count_share"]:.6f} '
          f'narrow_distinct_entry_sym_exit={rows[-1]["distinct"]} '
          f'ret05_sum_narrow={s:.6f} share_of_2024_narrow_sum={s/s24:.6f} '
          f'ret05_mean_narrow={rows[-1]["mean"]:.6f} ret05_med_narrow={rows[-1]["med"]:.6f} '
          f'narrow_win_rate={rows[-1]["win"]:.6f} '
          f'all_trades={len(all_m)} wide_trades={len(wide_m)} ret05_sum_wide={s_wide:.6f} '
          f'ret05_sum_all={s+s_wide:.6f}')
assert sum(r['n'] for r in rows) == len(nar24)
assert abs(sum(r['s'] for r in rows) - s24) < 1e-9
assert abs(sum(r['share'] for r in rows) - 1.0) < 1e-9

by_sum = sorted(rows, key=lambda r: r['s'], reverse=True)
by_abs = sorted(rows, key=lambda r: abs(r['s']), reverse=True)
by_n = sorted(rows, key=lambda r: r['n'], reverse=True)
abs_total = sum(abs(r['s']) for r in rows)
hhi_count = sum(r['count_share']**2 for r in rows)
hhi_abs = sum((abs(r['s'])/abs_total)**2 for r in rows) if abs_total else float('nan')
print(f'CONC918 max_month_by_sum={by_sum[0]["month"]} sum={by_sum[0]["s"]:.6f} '
      f'share_of_2024_narrow_sum={by_sum[0]["share"]:.6f} trades={by_sum[0]["n"]} '
      f'count_share={by_sum[0]["count_share"]:.6f} mean={by_sum[0]["mean"]:.6f}')
print(f'CONC918 top2_months={[r["month"] for r in by_sum[:2]]} sum={sum(r["s"] for r in by_sum[:2]):.6f} '
      f'share={sum(r["s"] for r in by_sum[:2])/s24:.6f} '
      f'top3_months={[r["month"] for r in by_sum[:3]]} sum={sum(r["s"] for r in by_sum[:3]):.6f} '
      f'share={sum(r["s"] for r in by_sum[:3])/s24:.6f}')
print(f'CONC918 min_month_by_sum={by_sum[-1]["month"]} sum={by_sum[-1]["s"]:.6f} '
      f'share={by_sum[-1]["share"]:.6f} trades={by_sum[-1]["n"]} '
      f'n_months_pos_sum={sum(1 for r in rows if r["s"]>0)} n_months_neg_sum={sum(1 for r in rows if r["s"]<0)} '
      f'n_months_zero_trades={sum(1 for r in rows if r["n"]==0)} '
      f'zero_trade_months={[r["month"] for r in rows if r["n"]==0]}')
print(f'CONC918 max_month_by_abs_sum={by_abs[0]["month"]} abs_sum={abs(by_abs[0]["s"]):.6f} '
      f'abs_share={abs(by_abs[0]["s"])/abs_total:.6f} abs_total={abs_total:.6f} '
      f'max_month_by_trades={by_n[0]["month"]} trades={by_n[0]["n"]} count_share={by_n[0]["count_share"]:.6f} '
      f'hhi_count_share={hhi_count:.6f} hhi_abs_sum_share={hhi_abs:.6f} '
      f'effective_months_count={1/hhi_count:.4f} effective_months_abs={1/hhi_abs:.4f}')
# 最大单月内部:入场日构成(描述集中是否再集中于单日)
top = by_sum[0]
top_tr = [x for x in nar24 if days[x['entry']][:7] == top['month']]
for t in sorted(set(x['entry'] for x in top_tr)):
    d_tr = [x for x in top_tr if x['entry'] == t]
    print(f'TOPMONTHDAY918 month={top["month"]} entry={days[t]} pool_n={len(pool[t])} '
          f'trades_seedpool={len(d_tr)} distinct_sym={len(set(x["sym"] for x in d_tr))} '
          f'ret05_sum={np.sum([x["ret05"] for x in d_tr]):.6f} '
          f'share_of_month={np.sum([x["ret05"] for x in d_tr])/top["s"] if top["s"] else float("nan"):.6f} '
          f'share_of_2024_narrow={np.sum([x["ret05"] for x in d_tr])/s24:.6f} '
          f'ret05_mean={np.mean([x["ret05"] for x in d_tr]):.6f}')
# P2辅助(913同口径,中位曲线)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29'); i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE918 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr} (913载-0.1956/1.1748/2.1578)')
print('TRIALS918 trials=0 零新参零参数搜索;窄池阈值<=4与2024年份由913/任务给定;只描述逐月构成不立规则')
print('NOTE918 paper only;pool=门开日mask[t-1]&traded[t]&~luS[t]&elig[t]只数(未剔已持有),门关日无pool无入场;'
      '门above[t]=等权指数lvl>ma20同日收盘口径(348错位已知,lag1差未核实);ret05=P[exit_actual]/P[entry]-1-0.005'
      '(引擎Rc口径,|R|>0.25置0),exit_actual含顺延与E强制离场,按入场月归属(离场可跨月);'
      'seed池化笔非独立(同日同票多seed重复计),distinct另报;月份额分母=2024窄池ret05和70.509065为正,'
      '但单月和可负则份额可<0;ret05之和为逐笔等权求和非组合收益贡献(未按槽位资金/复利加权);滑点未核实')
print('DONE918')
