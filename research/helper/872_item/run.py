#!/usr/bin/env python3
"""872 冷门最差10关门段共同状态(纸面,只描述不立规则不扫参).

对象:869最差10关门段(占全部78段贡献合计42.03%).对照同期市场状态:
主板等权收益/涨停家数/成交额(补充跌停家数).市场数据data-3y主板日线
2023-12-12起,故2022/2023年初3段未覆盖,市场量未核实,如实标注只算7段.
口径:日收益=close/prev_close-1(prev_close为上一交易日close非官方
preclose,除权除息日差异未核实;价格不复权),成交行volume>0,
|收益|>25%剔除(与869引擎bad口径一致);主板等权日收益=当日个股收益均值;
涨停=收益>=9.5%且close>=high*0.999(869 luS口径),跌停=收益<=-9.5%且
close<=low*1.001(869 dnS口径);成交额=amount求和(元,报亿元).
对照基线=数据窗2023-12-12..2026-11-30全部交易日,及剔除覆盖最差7段
交易日后的其余日.试次=0,零新参,不立规则.
"""
import os, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd

CSV = os.environ.get('DATA3Y_CSV', os.path.expanduser(
    '~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'))
h = hashlib.sha256()
with open(CSV, 'rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
        h.update(chunk)
print(f'MANIFEST872 {os.path.basename(CSV)} sha256={h.hexdigest()}')

# 869 WORST869 原样: rank, spell, start, end, len, contrib_med, c_f3, c_rest
WORST = [
    (1, 43, '2024-04-10', '2024-04-26', 13, -0.1105, -0.0270, -0.0862),
    (2, 58, '2025-03-27', '2025-04-21', 17, -0.0699, -0.0468, -0.0265),
    (3, 77, '2026-09-24', '2026-11-09', 27, -0.0570, -0.0195, -0.0370),
    (4, 75, '2026-05-20', '2026-07-30', 51, -0.0547, -0.0180, -0.0363),
    (5, 50, '2024-09-06', '2024-09-18', 7, -0.0482, -0.0028, -0.0449),
    (6, 44, '2024-05-23', '2024-07-30', 48, -0.0465, -0.0249, -0.0231),
    (7, 16, '2022-07-15', '2022-07-15', 1, -0.0409, -0.0409, 0.0000),
    (8, 23, '2022-12-16', '2023-01-03', 12, -0.0397, -0.0457, 0.0050),
    (9, 72, '2026-03-13', '2026-04-07', 17, -0.0388, -0.0107, -0.0279),
    (10, 14, '2022-04-08', '2022-05-12', 22, -0.0382, -0.0089, -0.0293),
]
tot = sum(w[5] for w in WORST)
print(f'WORST10_872 n=10 contrib_sum={tot:.4f} share_of_all_spell_sum=0.4203 '
      f'(869 CONC869 worst10 contrib_sum=-0.5443 share=0.4203)')

df = pd.read_csv(CSV, usecols=['date', 'close', 'high', 'low', 'volume',
                                'amount', 'prev_close'],
                 dtype={'date': str})
print(f'DATA872 rows={len(df)} dates={df.date.min()}..{df.date.max()} '
      f'trading_days={df.date.nunique()}')
df = df[(df.volume > 0) & (df.prev_close > 0) & df.close.notna()].copy()
df['ret'] = df.close / df.prev_close - 1
df = df[df.ret.abs() <= 0.25]
df['lu'] = (df.ret >= 0.095) & (df.close >= df.high * 0.999)
df['dn'] = (df.ret <= -0.095) & (df.close <= df.low * 1.001)
day = df.groupby('date').agg(
    n=('ret', 'size'), mret=('ret', 'mean'), medret=('ret', 'median'),
    lu=('lu', 'sum'), dn=('dn', 'sum'),
    amt_yi=('amount', lambda s: s.sum() / 1e8),
    amt_nan=('amount', lambda s: int(s.isna().sum()))).reset_index()
print(f'DAILY872 days={len(day)} n_per_day_med={day.n.median():.0f} '
      f'amt_nan_rows_total={int(day.amt_nan.sum())}')

# 基线窗:数据起点..869净值终点2026-11-30
base = day[(day.date >= '2023-12-12') & (day.date <= '2026-11-30')].copy()
covered = [w for w in WORST if w[2] >= '2023-12-12']
uncovered = [w for w in WORST if w[2] < '2023-12-12']
worst_days = set()
for _, _, s, e, *_ in covered:
    worst_days |= set(base[(base.date >= s) & (base.date <= e)].date)
base['in_worst'] = base.date.isin(worst_days)
nonw = base[~base.in_worst]


def agg(d, lab):
    cum = float(np.prod(1 + d.mret.values) - 1)
    print(f'{lab} days={len(d)} mret_mean={d.mret.mean():.4f} '
          f'mret_med={d.mret.median():.4f} cum_ew={cum:.4f} '
          f'frac_neg_day={float((d.mret < 0).mean()):.4f} '
          f'lu_mean={d.lu.mean():.2f} lu_med={d.lu.median():.1f} '
          f'lu_p25={d.lu.quantile(0.25):.1f} lu_p75={d.lu.quantile(0.75):.1f} '
          f'dn_mean={d.dn.mean():.2f} dn_med={d.dn.median():.1f} '
          f'amt_yi_mean={d.amt_yi.mean():.1f} amt_yi_med={d.amt_yi.median():.1f} '
          f'n_med={d.n.median():.0f}')
    return cum


agg(base, 'BASE872 all_20231212_20261130')
agg(nonw, 'BASE872 nonworst_days')
agg(base[base.in_worst], 'POOL872 covered_worst7_days')

rows = []
for rank, spell, s, e, ln, contrib, c_f3, c_rest in WORST:
    if s < '2023-12-12':
        print(f'SEG872 rank={rank} spell={spell} {s}..{e} len869={ln} '
              f'contrib={contrib:.4f} covered=0 市场量=未核实(data-3y始2023-12-12)')
        continue
    d = base[(base.date >= s) & (base.date <= e)]
    d3 = d.head(3)
    cum = float(np.prod(1 + d.mret.values) - 1)
    cum3 = float(np.prod(1 + d3.mret.values) - 1)
    r = dict(rank=rank, spell=spell, s=s, e=e, ln=ln, nd=len(d),
             contrib=contrib, cum=cum, cum3=cum3,
             mret_mean=float(d.mret.mean()),
             frac_neg=float((d.mret < 0).mean()),
             lu_mean=float(d.lu.mean()), lu_med=float(d.lu.median()),
             dn_mean=float(d.dn.mean()), amt_mean=float(d.amt_yi.mean()),
             amt_med=float(d.amt_yi.median()))
    rows.append(r)
    print(f'SEG872 rank={rank} spell={spell} {s}..{e} len869={ln} days_in_data={len(d)} '
          f'contrib={contrib:.4f} c_f3={c_f3:.4f} c_rest={c_rest:.4f} '
          f'mkt_cum_ew={cum:.4f} mkt_cum_f3={cum3:.4f} mret_mean={r["mret_mean"]:.4f} '
          f'frac_neg_day={r["frac_neg"]:.4f} lu_mean={r["lu_mean"]:.2f} '
          f'lu_med={r["lu_med"]:.1f} dn_mean={r["dn_mean"]:.2f} '
          f'amt_yi_mean={r["amt_mean"]:.1f} amt_yi_med={r["amt_med"]:.1f}')

cov_sum = sum(r['contrib'] for r in rows)
unc_sum = sum(w[5] for w in uncovered)
print(f'COVER872 covered_segs={len(rows)} covered_days={sum(r["nd"] for r in rows)} '
      f'covered_contrib_sum={cov_sum:.4f} uncovered_segs={len(uncovered)} '
      f'uncovered_contrib_sum={unc_sum:.4f} '
      f'uncovered_share_of_worst10={unc_sum / tot:.4f}')
# 逐段等权(每段一个观测)中位/均值,避免长段主导
for k in ('cum', 'cum3', 'mret_mean', 'frac_neg', 'lu_mean', 'dn_mean', 'amt_mean'):
    v = np.array([r[k] for r in rows])
    print(f'SEGMED872 {k} seg_mean={v.mean():.4f} seg_med={np.median(v):.4f} '
          f'min={v.min():.4f} max={v.max():.4f} n_neg={int((v < 0).sum())}/{len(v)}')
# 与非最差基线对照比值(池化日口径)
w = base[base.in_worst]
print(f'RATIO872 pool_vs_nonworst lu_mean={w.lu.mean() / nonw.lu.mean():.4f} '
      f'dn_mean={w.dn.mean() / nonw.dn.mean():.4f} '
      f'amt_yi_mean={w.amt_yi.mean() / nonw.amt_yi.mean():.4f} '
      f'mret_mean_diff={w.mret.mean() - nonw.mret.mean():.4f} '
      f'frac_neg_diff={float((w.mret < 0).mean()) - float((nonw.mret < 0).mean()):.4f}')
# 涨停家数在基线分布中的位置:逐段lu_mean对应的基线日分位(描述)
for r in rows:
    pctile = float((base.lu <= r['lu_mean']).mean())
    pct_amt = float((base.amt_yi <= r['amt_mean']).mean())
    print(f'PCT872 rank={r["rank"]} lu_mean_baseline_pctile={pctile:.4f} '
          f'amt_mean_baseline_pctile={pct_amt:.4f}')
# 同年基线归一(描述:剔除成交额/涨停的年代水平差,段均落在单一年内)
for r in rows:
    yb = base[base.date.str[:4] == r['s'][:4]]
    print(f'YEAR872 rank={r["rank"]} year={r["s"][:4]} base_days={len(yb)} '
          f'lu_ratio_vs_year={r["lu_mean"] / yb.lu.mean():.4f} '
          f'amt_ratio_vs_year={r["amt_mean"] / yb.amt_yi.mean():.4f} '
          f'dn_ratio_vs_year={r["dn_mean"] / yb.dn.mean():.4f}')
print(f'AMTNAN872 baseline_window_amt_nan_rows={int(base.amt_nan.sum())} '
      f'covered_worst_days_amt_nan_rows={int(base[base.in_worst].amt_nan.sum())}')
print('TRIALS872 零新参零参数搜索;纯描述统计,不立规则;最差10段清单与贡献抄869 '
      'WORST869/CONC869,本项未重跑策略引擎')
print('NOTE872 paper only;prev_close为上一交易日close非官方preclose,除权除息日差异未核实;'
      '价格不复权;amount缺失行见DAILY872;2022/2023年初3段市场量未核实;'
      '段长为分析日数,days_in_data应与之相等,不等处如实打印')
print('DONE872')
