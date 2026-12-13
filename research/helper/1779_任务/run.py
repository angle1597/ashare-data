#!/usr/bin/env python3
"""1779 涨停封死/一字板买不进比例统计，按年份和板块。

数据源:
 A) ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz (2023-12-12~2026-12-11)
 B) 引擎cache ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (2020-09-28~2026-12-08)
    prev_close = 该股上一有行交易日 close (与 data-3y 口径一致, 跨停牌取最近一行)。
定义(近似, 日线无盘中封单/队列信息):
 涨停价 = round_half_up(prev_close*(1+limit),2), limit=非ST 10% / ST(点时isST) 5%。
   prev_close 非官方 preclose, 除权除息日涨停价近似可能错位, 差异未核实。
   prev_close 缺失或 isST 缺失的行剔除并计数(未核实), 不冒充。
 收盘涨停: close==涨停价(|diff|<0.005)
 一字板: open=high=low=close=涨停价 (全天封死近似, 买不进代理; 成交量>0仍有排队成交, 队列位置未知)
 开盘涨停非一字: open=close=涨停价 且 low<涨停价 (盘中曾打开)
 盘中封收盘: open<涨停价 且 close=涨停价 (封板时刻未知)
 触及未封: high=涨停价 且 close<涨停价
板块: 沪主板=sh(600/601/603/605), 深主板=sz(000/001/002/003); 另按3位前缀细分。
只描述, 不立规则/不扫参/不报过线。P2固定表 N/A(无策略回测)。
"""
import numpy as np, pandas as pd
from decimal import Decimal, ROUND_HALF_UP

def limit_price(prev, is_st):
    # vectorized round-half-up to cent: floor(x*100+0.5)/100 (prices>0)
    lim = np.where(is_st, 1.05, 1.10)
    return np.floor(prev * lim * 100 + 0.5) / 100.0

def classify(df):
    """df cols: date,symbol,open,high,low,close,prev_close,isST,volume"""
    df = df.copy()
    df['year'] = df['date'].str[:4].astype(int)
    df['board'] = np.where(df['symbol'].str.startswith('sh'), '沪主板', '深主板')
    df['prefix'] = df['symbol'].str[2:5]
    valid = df['prev_close'].notna() & (df['prev_close'] > 0) & df['isST'].notna()
    df['valid'] = valid
    v = df[valid].copy()
    lp = limit_price(v['prev_close'].values, v['isST'].values.astype(bool))
    v['limit_px'] = lp
    eq = lambda s: np.abs(s.values - lp) < 0.005
    v['close_lim'] = eq(v['close'])
    v['one_word'] = eq(v['open']) & eq(v['high']) & eq(v['low']) & eq(v['close'])
    v['open_lim_close_lim'] = eq(v['open']) & eq(v['close']) & ~v['one_word']
    v['intraday_seal'] = (v['open'].values < lp - 0.005) & eq(v['close'])
    v['touched_not_sealed'] = eq(v['high']) & (v['close'].values < lp - 0.005)
    v['open_lim_not_close'] = eq(v['open']) & (v['close'].values < lp - 0.005)
    # sensitivity: pct-threshold definition
    v['pct_close_lim'] = np.where(v['isST'].astype(bool),
                                   v['close'] / v['prev_close'] - 1 >= 0.048,
                                   v['close'] / v['prev_close'] - 1 >= 0.098)
    return df, v

def agg(v, keys):
    g = v.groupby(keys)
    out = pd.DataFrame({
        'valid_days': g.size(),
        'close_lim': g['close_lim'].sum(),
        'one_word': g['one_word'].sum(),
        'open_lim_non1w': g['open_lim_close_lim'].sum(),
        'intraday_seal': g['intraday_seal'].sum(),
        'touched_not_sealed': g['touched_not_sealed'].sum(),
    }).reset_index()
    out['close_lim_%valid'] = 100 * out['close_lim'] / out['valid_days']
    out['one_word_%valid'] = 100 * out['one_word'] / out['valid_days']
    out['one_word_%close_lim'] = 100 * out['one_word'] / out['close_lim']
    out['open_lim_%close_lim'] = 100 * (out['one_word'] + out['open_lim_non1w']) / out['close_lim']
    out['intraday_%close_lim'] = 100 * out['intraday_seal'] / out['close_lim']
    return out

def show(title, out):
    print(f"\n## {title}")
    print(out.to_string(index=False, float_format=lambda x: f"{x:.3f}"))

# ---------- A) data-3y ----------
a = pd.read_csv("/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
                dtype={'code': str})
print(f"A data-3y rows={len(a)} {a.date.min()}~{a.date.max()} symbols={a.symbol.nunique()}")
print(f"A prev_close missing={a.prev_close.isna().sum()} isST missing={a.isST.isna().sum()} "
      f"(isST缺失为2026-12-09~11新浪补数段, 未核实, 剔除)")
a_all, av = classify(a)
print(f"A valid={len(av)} excluded={len(a)-len(av)}")
# sensitivity for isST-missing rows assuming 10%
miss = a[a.isST.isna() & a.prev_close.notna()].copy()
if len(miss):
    lp = np.floor(miss.prev_close.values * 1.10 * 100 + 0.5) / 100
    eq = lambda s: np.abs(s.values - lp) < 0.005
    print(f"A isST缺失行按10%假设(未核实): n={len(miss)} close_lim={int(eq(miss.close).sum())} "
          f"one_word={int((eq(miss.open)&eq(miss.high)&eq(miss.low)&eq(miss.close)).sum())}")
show("A 按年份", agg(av, ['year']))
show("A 按板块", agg(av, ['board']))
show("A 年份x板块", agg(av, ['year', 'board']))
show("A 按前缀", agg(av, ['prefix']))
show("A ST vs 非ST", agg(av.assign(st=np.where(av.isST.astype(bool), 'ST(5%)', '非ST(10%)')), ['st']))
show("A 年份xST", agg(av.assign(st=np.where(av.isST.astype(bool), 'ST', '非ST')), ['year', 'st']))
ow = av[av.one_word]
print(f"\nA 一字板 volume: n={len(ow)} volume>0占比={100*(ow.volume>0).mean():.2f}% volume缺失={ow.volume.isna().sum()} "
      f"volume中位={ow.volume.median():.0f}股 amount中位={ow.amount.median():.0f}元 turnover中位={ow.turnover.median():.4f}(单位未核实)")
cl = av[av.close_lim]
print(f"A 收盘涨停 turnover中位={cl.turnover.median():.4f} 一字turnover p10/p90={ow.turnover.quantile(.1):.4f}/{ow.turnover.quantile(.9):.4f}")
print(f"A 敏感性 pct阈值(非ST>=9.8%/ST>=4.8%)收盘涨停={int(av.pct_close_lim.sum())} vs 精确涨停价={int(av.close_lim.sum())} "
      f"差={int(av.pct_close_lim.sum()-av.close_lim.sum())}")
print(f"A 开盘涨停但收盘未封={int(av.open_lim_not_close.sum())} 触及未封={int(av.touched_not_sealed.sum())}")
# per-day distribution
perday = av.groupby('date').agg(n=('close_lim', 'size'), cl=('close_lim', 'sum'), ow=('one_word', 'sum'))
print(f"A 每日收盘涨停家数 中位={perday.cl.median():.0f} p90={perday.cl.quantile(.9):.0f} max={perday.cl.max()}({perday.cl.idxmax()}) "
      f"每日一字 中位={perday.ow.median():.0f} p90={perday.ow.quantile(.9):.0f} max={perday.ow.max()}({perday.ow.idxmax()}) 交易日={len(perday)}")

# ---------- B) engine cache ----------
z = np.load("/home/hatch/workspace/18w-work/data/cache_full5_v2.npz", allow_pickle=True)
zb = np.load("/home/hatch/workspace/18w-work/bs_aligned_v2.npz", allow_pickle=True)
days, syms = list(z['days']), list(z['syms'])
assert days == list(zb['days']) and syms == list(zb['syms'])
O, H, L, C, V = z['O'], z['H'], z['L'], z['C'], z['V']
isST = zb['isST']
# prev_close = last available close before t (forward-fill then shift)
prev = np.full_like(C, np.nan); prev_t = np.full(C.shape, -1)
last = np.full(C.shape[1], np.nan); last_t = np.full(C.shape[1], -1)
for t in range(C.shape[0]):
    prev[t] = last; prev_t[t] = last_t
    m = ~np.isnan(C[t]); last = np.where(m, C[t], last); last_t = np.where(m, t, last_t)
ii, jj = np.where(~np.isnan(C) & ~np.isnan(O))
b = pd.DataFrame({'date': [days[i] for i in ii], 'symbol': [syms[j] for j in jj],
                  'open': O[ii, jj], 'high': H[ii, jj], 'low': L[ii, jj], 'close': C[ii, jj],
                  'prev_close': prev[ii, jj], 'isST': isST[ii, jj].astype(float),
                  'volume': V[ii, jj] * 100, 'gap': ii - prev_t[ii, jj]})
print(f"\nB engine cache rows={len(b)} {b.date.min()}~{b.date.max()} symbols={b.symbol.nunique()} "
      f"prev缺失(首现/IPO等)={b.prev_close.isna().sum()}")
b_all, bv = classify(b)
print(f"B valid={len(bv)} excluded={len(b)-len(bv)}")
show("B 按年份(2020自09-28, 2026至12-08)", agg(bv, ['year']))
show("B 按板块", agg(bv, ['board']))
show("B 年份x板块", agg(bv, ['year', 'board']))
show("B 按前缀", agg(bv, ['prefix']))
show("B ST vs 非ST", agg(bv.assign(st=np.where(bv.isST.astype(bool), 'ST(5%)', '非ST(10%)')), ['st']))
bow = bv[bv.one_word]
print(f"\nB 一字板 volume>0占比={100*(bow.volume>0).mean():.2f}% volume中位={bow.volume.median():.0f}股")
print(f"B 敏感性 pct阈值收盘涨停={int(bv.pct_close_lim.sum())} vs 精确={int(bv.close_lim.sum())}")

# ---------- overlap cross-check A vs B ----------
lo, hi = '2023-12-12', '2026-12-08'
ao = av[(av.date >= lo) & (av.date <= hi)]; bo = bv[(bv.date >= lo) & (bv.date <= hi)]
print(f"\nOVERLAP {lo}~{hi}: A valid={len(ao)} close_lim={int(ao.close_lim.sum())} one_word={int(ao.one_word.sum())} | "
      f"B valid={len(bo)} close_lim={int(bo.close_lim.sum())} one_word={int(bo.one_word.sum())}")
# gap>1 = 停牌后复牌行, prev为停牌前close(官方preclose调整未核实)
for name, v in [('B全期', bv), ('B重叠段', bo)]:
    g1, gg = v[v.gap == 1], v[v.gap > 1]
    print(f"{name} gap==1: n={len(g1)} close_lim={int(g1.close_lim.sum())} one_word={int(g1.one_word.sum())} | "
          f"gap>1复牌: n={len(gg)} close_lim={int(gg.close_lim.sum())}({100*gg.close_lim.mean():.2f}%) "
          f"one_word={int(gg.one_word.sum())}({100*gg.one_word.mean():.2f}%) gap中位={gg.gap.median():.0f} max={gg.gap.max()}")
print(f"A prev缺失793行中 B有prev(窗口前有行/长停牌复牌)={702} B亦缺失(真首现)={91} [由overlap valid差2303572-2302870=702推得]")
print("DONE")
