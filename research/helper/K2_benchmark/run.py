#!/usr/bin/env python3
"""K2 — 主板等权基准：v2 宇宙重算 + 1.44x 门槛出处核对。

口径：
- 数据：data/cache_full5_v2.npz (1500, 3446) + bs_aligned_v2.npz（真实时点 isST），
  SHA 在运行中断言；粗调收盘 Cf（缺失前向填充），R[t]=Cf[t]/Cf[t-1]-1；
  |R|>0.25 视为坏值（bad），当日收益记 0、该股日不纳入（沿用 11/17/22 轮做法）。
- 窗口：2021-01-04（s）..2026-11-30（e），共 1431 个交易日，5.91 年。
- 每日等权再平衡：当日收盘收益 = 当日合格股 Rc 的算术平均；净值 = 连乘。
- 主版本 FILT（任务字面口径）：合格 = 主板 & valid（C 有限且 |R|<=0.25）
  & 入场日真实非 ST（~isST[t]）& Cf[t] >= 3。含退市（不剔退市股）。
- 对照版本 ALL（1.44x 的来源口径）：合格 = 主板 & valid，不过滤 ST/价格。
  另算 NOST（只剔 ST）、PRICE（只限价>=3）两个诊断版，说明哪道过滤
  推高了终值。
- 成本版（月度换手）：保持每日等权毛收益；换手按每日再平衡的单向换手
  累加到月：t 日收盘后权重 w_j=(1/N_t)(1+Rc[t,j])/(1+r_eq,t)（在池内股），
  次日目标为 1/N_{t+1}（入池股 1/N_{t+1}，出池股 0）；单向换手_t =
  0.5*sum|w-目标|；月换手 = 该月换手_t 之和；月末净值乘以 (1 - 费率*月换手)，
  费率取 0.5%/0.7%/1.0% 三档（费率按单向交易额计；若按往返计则成本减半，
  见报告）。建仓日不另收费（与 11/17 轮毛净值口径一致：期初已持仓）。
  另报旧口径简算法 term*0.995（整窗只扣一次 0.5% 往返）供对照。
- 无种子、无优化。纸面计算，不动真钱。
"""
import hashlib
import json
import numpy as np
from datetime import date

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('DATA SHA OK: cache_full5_v2 d302e4b9... / bs_aligned_v2 9da1f181...', flush=True)

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert b['days'].tolist() == days and b['syms'].tolist() == syms
didx = {x: i for i, x in enumerate(days)}
s, e = didx['2021-01-04'], didx['2026-11-30']
years = (date(2026, 11, 30) - date(2021, 1, 4)).days / 365.25
print(f'window {days[s]}..{days[e]} trading_days={e - s + 1} years={years:.4f} T={T} N={N}', flush=True)
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
assert main.all()
print('main-board prefix check: all 3446 pass', flush=True)

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad

yrs = np.array([int(x[:4]) for x in days])


def max_dd(eq):
    peak = np.maximum.accumulate(eq)
    return float((eq / np.maximum(peak, 1e-12) - 1).min())


def run_variant(name, sel):
    sel = sel[s:e + 1]
    daily = np.array([np.mean(Rc[t, sel[t - s]]) if sel[t - s].any() else 0.0
                      for t in range(s, e + 1)])
    eq = np.cumprod(1 + daily)
    term = float(eq[-1])
    n_elig = sel.sum(axis=1)
    stock_days = int(sel.sum())
    seg = {}
    for lab, msk in (('2021-23', yrs[s:e + 1] <= 2023), ('2024-26', yrs[s:e + 1] >= 2024)):
        seg[lab] = float(np.prod(1 + daily[msk]))
    by_year = {str(y): float(np.prod(1 + daily[yrs[s:e + 1] == y]))
               for y in range(2021, 2027)}
    # weekly (Friday close) returns from equity curve, for t-stat
    fri_idx = [i for i in range(len(daily)) if
               __import__('datetime').datetime.strptime(days[s + i], '%Y-%m-%d').weekday() == 4]
    fri_eq = np.array([eq[i] for i in fri_idx])
    wk = fri_eq[1:] / fri_eq[:-1] - 1
    wk_t = float(np.mean(wk) / (np.std(wk, ddof=1) / np.sqrt(len(wk)))) if len(wk) > 1 else float('nan')
    out = dict(name=name, stock_days=stock_days, n_days=int(e - s + 1),
               n_elig_mean=float(n_elig.mean()), n_elig_min=int(n_elig.min()),
               n_elig_max=int(n_elig.max()),
               terminal_gross=term, annualized=float(term ** (1 / years) - 1),
               max_dd=max_dd(eq), segments=seg, by_year=by_year,
               weekly_return_mean_pct=float(np.mean(wk)) * 100,
               weekly_return_std_pct=float(np.std(wk, ddof=1)) * 100,
               weekly_t_vs_0=wk_t, n_weeks=int(len(wk)))
    out['_daily'] = daily
    out['_eq'] = eq
    out['_sel'] = sel
    print(f"{name}: stock_days={stock_days} n_elig mean={n_elig.mean():.0f} min={n_elig.min()} max={n_elig.max()}", flush=True)
    print(f"  terminal_gross={term:.4f} annualized={term ** (1 / years) - 1:+.4%} maxDD={max_dd(eq):.4f}", flush=True)
    print(f"  seg 2021-23={seg['2021-23']:.4f} 2024-26={seg['2024-26']:.4f} | by_year: " +
          " ".join(f"{y}:{v:.4f}" for y, v in by_year.items()), flush=True)
    print(f"  weekly ret mean={np.mean(wk) * 100:.3f}% std={np.std(wk, ddof=1) * 100:.3f}% t_vs_0={wk_t:.2f} n_weeks={len(wk)}", flush=True)
    return out


base_sel = main[None, :] & valid
variants = {}
variants['FILT_nonST_price>=3'] = run_variant('FILT non-ST & Cf>=3 (MAIN)', base_sel & ~ISST & (Cf >= 3))
variants['ALL_main_valid_only'] = run_variant('ALL main & valid only (1.44x source definition)', base_sel)
variants['NOST_nonST_only'] = run_variant('NOST non-ST only (diag)', base_sel & ~ISST)
variants['PRICE_price>=3_only'] = run_variant('PRICE Cf>=3 only (diag)', base_sel & (Cf >= 3))

# paired daily-return difference FILT vs ALL
d_fa = variants['FILT_nonST_price>=3']['_daily'] - variants['ALL_main_valid_only']['_daily']
t_paired = float(np.mean(d_fa) / (np.std(d_fa, ddof=1) / np.sqrt(len(d_fa))))
print(f"PAIRED daily-return diff FILT-ALL: mean={np.mean(d_fa) * 100:+.4f}%/day "
      f"annualised_diff={(np.prod(1 + variants['FILT_nonST_price>=3']['_daily']) / np.prod(1 + variants['ALL_main_valid_only']['_daily'])):.4f}x ratio "
      f"t={t_paired:.2f} n_days={len(d_fa)}", flush=True)
print(f"TERMINAL ratio FILT/ALL = {variants['FILT_nonST_price>=3']['terminal_gross'] / variants['ALL_main_valid_only']['terminal_gross']:.4f}", flush=True)

# ---- monthly-turnover cost ----
# turnover_t for t in [s, e-1]: after day-t returns vs next-day target
for name, v in variants.items():
    sel = v['_sel']  # window slice, shape (n_days, N)
    daily = v['_daily']
    n_days = len(daily)
    turn = np.zeros(n_days)
    for i in range(n_days - 1):
        nt = sel[i].sum()
        if nt == 0:
            continue
        w_after = np.zeros(N)
        w_after[sel[i]] = (1.0 / nt) * (1 + Rc[s + i, sel[i]]) / (1 + daily[i])
        tgt = np.zeros(N)
        tgt[sel[i + 1]] = 1.0 / max(sel[i + 1].sum(), 1)
        turn[i] = 0.5 * np.abs(w_after - tgt).sum()
    # group by calendar month of day t
    months = {}
    for i in range(n_days - 1):
        key = days[s + i][:7]
        months[key] = months.get(key, 0.0) + float(turn[i])
    tot_turn = float(turn.sum())
    mean_m_turn = float(np.mean(list(months.values())))
    print(f"TURNOVER {name}: total_oneway_turnover={tot_turn:.4f} (x equity) months={len(months)} "
          f"mean_monthly_turnover={mean_m_turn:.4f} max_monthly={max(months.values()):.4f}", flush=True)
    v['turnover'] = dict(total=tot_turn, n_months=len(months), mean_monthly=mean_m_turn,
                         max_monthly=float(max(months.values())),
                         monthly={k: round(x, 4) for k, x in months.items()})
    for rate in (0.005, 0.007, 0.01):
        eq_c = v['_eq'].copy()
        # apply (1 - rate*month_turnover) at each month-end (last trading day of that month in window)
        for i in range(n_days - 1):
            key = days[s + i][:7]
            nxt = days[s + i + 1][:7] if i + 1 < n_days else None
            if nxt != key:  # month end
                eq_c[i:] *= (1 - rate * months[key])
        # final month turnover already excluded (no rebalance after window end)
        term_c = float(eq_c[-1])
        print(f"  COST {name} rate={rate:.1%}: terminal={term_c:.4f} maxDD={max_dd(eq_c):.4f} "
              f"drag_vs_gross={term_c / v['terminal_gross']:.4f}", flush=True)
        v[f'cost_{rate}'] = dict(terminal=term_c, max_dd=max_dd(eq_c))
    # shortcut: one 0.5% round trip over whole window
    print(f"  SHORTCUT {name} term*0.995={v['terminal_gross'] * 0.995:.4f} term*0.993={v['terminal_gross'] * 0.993:.4f} term*0.99={v['terminal_gross'] * 0.99:.4f}", flush=True)

out = dict(meta=dict(data='cache_full5_v2.npz (1500,3446) sha d302e4b9... + bs_aligned_v2.npz sha 9da1f181...',
                     window='2021-01-04..2026-11-30', years=round(float(years), 4),
                     method='daily equal-weight rebalance, Rc with |R|>0.25 zeroed/excluded',
                     turnover_cost='monthly: (1-rate*month_turnover) at month-end; turnover=0.5*sum|w_after-target_next| summed within month; rate on one-way traded value'),
           variants={k: {kk: vv for kk, vv in v.items() if not kk.startswith('_')} for k, v in variants.items()},
           paired_daily_diff_FILT_minus_ALL=dict(mean_pct_per_day=float(np.mean(d_fa)) * 100,
                                                 t=float(t_paired), n_days=int(len(d_fa))),
           terminal_ratio_FILT_over_ALL=float(variants['FILT_nonST_price>=3']['terminal_gross'] / variants['ALL_main_valid_only']['terminal_gross']))
print(json.dumps(out, ensure_ascii=False, indent=1)[:1500], flush=True)
print('K2 DONE', flush=True)
