#!/usr/bin/env python3
"""771 全市场基准: 主板等权含退市 K2 口径逐月对账. Paper only, no orders, no parameter search.

K2 定义 (HELPER_TODO K2): v2 宇宙, 含退市, 剔真实 ST, 每日等权再平衡, 不扣成本,
2021-01-04~2026-11-30, 并给扣 0.5% 月度换手版本. 已知答案约 1.41-1.44;
TODO 记录 v2 任务口径毛 1.5202 / 0.5% 成本版 1.4140.
本脚本逐项复现并对账四种等权口径 (同一面板, 只改过滤时点/起止日/聚合方式):
  K2   : mask[t] = main & valid[t] & ~isST[t]   & Cf[t]>=3   (当日过滤), 收益日 S..E 连乘
  PIT  : mask[t] = main & valid[t] & valid[t-1] & ~isST[t-1] & Cf[t-1]>=3 (434/472 规范), S..E
  761  : mask[t] = main & valid[t] & ~isST[t-1] & Cf[t-1]>=3, 收益日 S..E-1 (761 EW761 原样)
  769  : mask[t] = main & traded[t] & ~bad[t] (无 ST/价过滤), 收益日 S+1..E,
         终值 = exp(sum(日等权简单收益)) (769 原样, 非连乘)
其中 valid = isfinite(C) & |R|<=0.25; R 由前向填充 Cf 计算, 停牌/消失日 R=0 且
valid=False 被剔出当日均值; traded = isfinite(C) & V>0; bad = |R|>0.25 (769 置 0).
退市处理: 面板内保留至最后有价日, 之后 valid=False 自动退出等权池, 消失后收益
不计 (无价); 本脚本量化消失样本与漏计敏感性. Cf 为面板价格 (复权口径未核实),
Cf>=3 不是名义股价>=3 元的已核实等价物.
成本: 基准毛口径无成本; 另按日再平衡漂移换手 (0.5*sum|w-w_drift|) 给
0.25%/0.5%/1% 换手成本敏感性, 与 K2 记录的 1.4140 对照 (换手定义差未核实).
数据: cache_full5_v2.npz + bs_aligned_v2.npz (env W4_DATA_DIR 覆盖目录).
"""
import os
from datetime import date
import numpy as np

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{BASE}/data/cache_full5_v2.npz', allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
b = np.load(f'{BASE}/bs_aligned_v2.npz', allow_pickle=True)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
T, N = C.shape
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
print(f'PANEL771 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} (全主板)')
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
yrs = np.array([int(x[:4]) for x in days])
print(f'WINDOW771 S={days[S]}(idx{S}) E={days[E]}(idx{E}) prev_day={days[S-1]} ndays_S_E={E-S+1}')

# ---- masks ----
k2 = main[None, :] & valid & ~ISST & (Cf >= 3)
pit = np.zeros_like(valid)
m761 = np.zeros_like(valid)
pit_price = np.zeros_like(valid)
pit_st = np.zeros_like(valid)
for t in range(1, T):
    pit[t] = main & valid[t] & valid[t - 1] & ~ISST[t - 1] & (Cf[t - 1] >= 3)
    m761[t] = main & valid[t] & ~ISST[t - 1] & (Cf[t - 1] >= 3)
    pit_price[t] = main & valid[t] & valid[t - 1] & (Cf[t - 1] >= 3)
    pit_st[t] = main & valid[t] & valid[t - 1] & ~ISST[t - 1]
sd_price = main[None, :] & valid & (Cf >= 3)
sd_st = main[None, :] & valid & ~ISST
nofilt = main[None, :] & valid
m769 = main[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)


def series(mask, lo, hi, ret=R):
    r = np.array([ret[t, mask[t]].mean() if mask[t].any() else 0.0 for t in range(lo, hi + 1)])
    n = np.array([int(mask[t].sum()) for t in range(lo, hi + 1)])
    return r, n


def stats(label, mask, lo, hi, ret=R, agg='prod'):
    r, n = series(mask, lo, hi, ret)
    term = float(np.prod(1 + r)) if agg == 'prod' else float(np.exp(r.sum()))
    curve = np.cumprod(1 + r)
    dd = float(np.min(curve / np.maximum.accumulate(curve) - 1))
    yy = yrs[lo:hi + 1]
    seg1 = float(np.prod(1 + r[yy <= 2023]))
    seg2 = float(np.prod(1 + r[yy >= 2024]))
    yr = {int(y): round(float(np.prod(1 + r[yy == y])), 4) for y in range(2021, 2027) if (yy == y).any()}
    # weekly (ISO) log-return t vs 0
    wk = {}
    for i, t in enumerate(range(lo, hi + 1)):
        y, w, _ = date.fromisoformat(days[t]).isocalendar()
        wk.setdefault((y, w), 0.0)
        wk[(y, w)] += np.log1p(r[i])
    wm = np.array([wk[k] for k in sorted(wk)])
    tstat = float(wm.mean() / (wm.std(ddof=1) / np.sqrt(len(wm))))
    print(f'STAT771 {label} term={term:.4f} mdd={dd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} '
          f'yr={yr} weekly_n={len(wm)} weekly_meanlog={wm.mean():.5f} weekly_t={tstat:.2f} '
          f'n_mean={n.mean():.1f} n_min={n.min()} n_max={n.max()} ndays={hi-lo+1}')
    return r, n, term


print('== 锚点复现 (与 TODO/761/769 记录对照) ==')
rk, nk, tk = stats('K2_sameday_ST+price_S..E_prod', k2, S, E)
rp, npit, tp = stats('PIT_elig_t-1_S..E_prod(434/472)', pit, S, E)
r761, n761, t761 = stats('761mask_PIT_no_valid_t-1_S..E_prod', m761, S, E)
r761a, _, t761a = stats('761_as-run_S..E-1_prod', m761, S, E - 1)
rnf, nnf, tnf = stats('nofilt_valid_S..E_prod', nofilt, S, E)
r769p, n769, t769p = stats('769mask_prod_S+1..E', m769, S + 1, E, ret=Rc)
r769e, _, t769e = stats('769_as-run_exp_S+1..E', m769, S + 1, E, ret=Rc, agg='exp')
print(f'ANCHOR771 K2={tk:.4f}(记录1.5202) PIT={tp:.4f}(记录1.3380) 761={t761a:.4f}(记录1.3050) '
      f'769exp={t769e:.4f}(记录1.5252) 769prod={t769p:.4f} nofilt={tnf:.4f}(TODO记1.3631)')

print('== 桥分解: 逐项因子 (连乘口径统一 S..E, 除标注外) ==')
_, _, t_sdp = stats('sameday_price_only', sd_price, S, E)
_, _, t_pitp = stats('pit_price_only', pit_price, S, E)
_, _, t_sds = stats('sameday_ST_only', sd_st, S, E)
_, _, t_pits = stats('pit_ST_only', pit_st, S, E)
print(f'BRIDGE771 K2/PIT={tk/tp:.4f} (当日过滤总抬高) price_sameday/pit={t_sdp/t_pitp:.4f} '
      f'ST_sameday/pit={t_sds/t_pits:.4f} PIT/761mask_samewindow={tp/t761:.4f} '
      f'761_Eday_factor={t761/t761a:.4f} (2026-11-30单日) 769exp/prod={t769e/t769p:.4f} '
      f'769prod/nofilt_S..E={t769p/tnf:.4f} K2/nofilt={tk/tnf:.4f} PIT/nofilt={tp/tnf:.4f}')
# first/last day returns
print(f'EDGE771 K2 first_day {days[S]} r={rk[0]:.4f} n={nk[0]} last_day {days[E]} r={rk[-1]:.4f} n={nk[-1]}; '
      f'761mask last_day r={r761[-1]:.4f}; 769 first_included {days[S+1]} r={r769p[0]:.4f} '
      f'excluded {days[S]} r={float(Rc[S, m769[S]].mean()):.4f}')

print('== K2 逐月表 2021-01..2026-11 (日再平衡, 毛, 无成本) ==')
months = sorted(set(days[t][:7] for t in range(S, E + 1)))
cum = 1.0
mret = {}
for mm in months:
    idx = [t - S for t in range(S, E + 1) if days[t][:7] == mm]
    mr = float(np.prod(1 + rk[idx]) - 1)
    cum *= 1 + mr
    mret[mm] = mr
    print(f'MONTH771 {mm} ndays={len(idx)} n_mean={nk[idx].mean():.1f} ret={mr:+.4f} cum={cum:.4f}')
print(f'MONTH771 check cum_final={cum:.4f} vs term={tk:.4f} n_months={len(months)}')
print('MATRIX771 月收益% (行=年, 列=01..12, 2026止11月)')
for y in range(2021, 2027):
    cells = []
    for mo in range(1, 13):
        key = f'{y}-{mo:02d}'
        cells.append(f'{mret[key]*100:+.2f}' if key in mret else '  -- ')
    print(f'MATRIX771 {y} ' + ' '.join(cells))
best = max(mret, key=mret.get)
worst = min(mret, key=mret.get)
print(f'MONTH771 best={best} {mret[best]:+.4f} worst={worst} {mret[worst]:+.4f} '
      f'pos_months={sum(1 for v in mret.values() if v > 0)}/{len(mret)}')

print('== 逐年/两段/滚动 (K2 与 PIT 并列) ==')
for label, r in (('K2', rk), ('PIT', rp)):
    yy = yrs[S:E + 1]
    for y in range(2021, 2027):
        print(f'YEAR771 {label} {y} term={np.prod(1+r[yy==y]):.4f} ndays={int((yy==y).sum())}')
    for a in range(2021, 2025):  # 24m rolling, step 12m, 无参数=无重估
        m = (yy >= a) & (yy <= a + 1)
        print(f'ROLL771 {label} {a}-{a+1} term={np.prod(1+r[m]):.4f}')

print('== 配对周差 t (ISO周对数收益, 同周配对) ==')


def weekly(r, lo):
    wk = {}
    for i in range(len(r)):
        y, w, _ = date.fromisoformat(days[lo + i]).isocalendar()
        wk.setdefault((y, w), 0.0)
        wk[(y, w)] += np.log1p(r[i])
    return wk


wk_k, wk_p, wk_nf = weekly(rk, S), weekly(rp, S), weekly(rnf, S)
for label, other in (('K2-PIT', wk_p), ('K2-nofilt', wk_nf), ('PIT-nofilt', wk_nf)):
    base = wk_k if label.startswith('K2') else wk_p
    keys = sorted(set(base) & set(other))
    diff = np.array([base[k] - other[k] for k in keys])
    tstat = diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff)))
    print(f'PAIR771 {label} weeks={len(keys)} mean_weekly_logdiff={diff.mean():.5f} t={tstat:.2f}')

print('== 成本敏感性: 日再平衡漂移换手 (基准毛口径无成本, 此为附加) ==')


def weights(mask, t):
    idx = np.where(mask[t])[0]
    w = np.zeros(N)
    w[idx] = 1.0 / len(idx)
    return w


for label, mask, r in (('K2', k2, rk), ('PIT', pit, rp)):
    turn = []
    prev = weights(mask, S)
    for t in range(S + 1, E + 1):
        cur = weights(mask, t)
        wd = prev * (1 + R[t])
        wd = wd / wd.sum()
        turn.append(0.5 * np.abs(cur - wd).sum())
        prev = cur
    turn = np.array(turn)
    gross = float(np.prod(1 + r))
    out = ' '.join(f'cost{c:.3%}={gross*np.prod(1-c*turn):.4f}' for c in (0.0025, 0.005, 0.01))
    print(f'COST771 {label} gross={gross:.4f} turn_daily_mean={turn.mean():.4f} turn_sum={turn.sum():.4f} {out}')
print('COST771 K2记录0.5%月度换手版=1.4140, 本脚本漂移换手口径见上行, 定义差未核实')

print('== 退市/消失与新上市处理 ==')
last = np.array([np.max(np.where(np.isfinite(C[:, i]))[0]) if np.isfinite(C[:, i]).any() else -1
                 for i in range(N)])
first = np.array([np.min(np.where(np.isfinite(C[:, i]))[0]) if np.isfinite(C[:, i]).any() else -1
                  for i in range(N)])
dis = np.where((last < E) & (last >= S))[0]
new = np.where((first > S) & (first <= E))[0]
print(f'DELIST771 disappear_in_window(last_print<E)={len(dis)} new_first_print_in_window={len(new)} '
      f'never_priced={int((last<0).sum())} last_print_before_S={int(((last<S)&(last>=0)).sum())}')
if len(dis):
    lp = np.array([Cf[last[i], i] for i in dis])
    lr = np.array([R[last[i], i] for i in dis])
    st = np.array([ISST[last[i], i] for i in dis])
    ink2 = np.array([k2[last[i], i] for i in dis])
    r60 = [Cf[last[i], i] / Cf[last[i] - 60, i] - 1 for i in dis
           if last[i] >= 60 and np.isfinite(Cf[last[i] - 60, i]) and Cf[last[i] - 60, i] > 0]
    print(f'DELIST771 last_Cf median={np.median(lp):.4f} p25={np.percentile(lp,25):.4f} '
          f'p75={np.percentile(lp,75):.4f} frac_Cf<3={np.mean(lp<3):.4f} frac_ST_last={st.mean():.4f} '
          f'lastday_ret_mean={lr.mean():.4f} median={np.median(lr):.4f} '
          f'last60d_ret_median={np.median(r60):.4f} n60={len(r60)} inK2_lastday={int(ink2.sum())}/{len(dis)}')
    for label, mask in (('K2', k2), ('nofilt', nofilt)):
        wts = [1.0 / mask[last[i]].sum() for i in dis if mask[last[i], i]]
        sens = ' '.join(f'final-{x:.0%}={np.prod([1-w*x for w in wts]):.4f}' for x in (0.1, 0.3, 1.0))
        print(f'DELIST771 {label} inpool_lastday_n={len(wts)} sum_weight={sum(wts):.4f} '
              f'uncounted_final_return_factor {sens}')
    print('DELIST771 examples ' + str([(syms[i], days[last[i]], round(float(Cf[last[i], i]), 2),
                                         bool(ISST[last[i], i])) for i in dis[:10]]))
if len(new):
    print(f'NEW771 firstday_R_mean={R[first[new], new].mean():.4f} (Cf前值缺失->R置0) '
          f'inK2_firstday_frac={k2[first[new], new].mean():.4f} n={len(new)}')
print(f'BAD771 |R|>25% stockdays_in_window={int(bad[S:E+1].sum())} '
      f'valid_n_mean={valid[S:E+1].sum(1).mean():.1f} traded_n_mean={traded[S:E+1].sum(1).mean():.1f}')
# funnel: filter stages on a mid sample day + window means
for t in (S, didx['2024-06-28'] if '2024-06-28' in didx else S + 800, E):
    print(f'FUNNEL771 {days[t]} main={int(main.sum())} valid={int(valid[t].sum())} '
          f'valid&~ST={int((valid[t]&~ISST[t]).sum())} K2={int(k2[t].sum())} '
          f'PIT={int(pit[t].sum())} 769mask={int(m769[t].sum())}')
print('TRIALS771 零参数搜索; 口径变体=K2/PIT/761/769/nofilt/price-only/ST-only 共8个预定义口径, 只对账不选参')
print('NOTE771 paper only; 基准无成本为毛口径; Cf复权口径与退市最后一段完整性未核实; 未推仓库未改TODO')
print('DONE771')
