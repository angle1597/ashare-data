#!/usr/bin/env python3
"""288 冷门池候选买前检查清单（一页自动化）：ST / 涨停 / 财报 / 价格 / 停牌。

用法:
  python3 run.py                      # 默认查 62 定稿首批候选，最新数据日
  python3 run.py 600000 000001        # 查指定代码（6 位，可带 sh/sz 前缀）
  python3 run.py --asof 2026-12-08 001234 002999
  python3 run.py --funnel             # 附全宇宙当日各关卡漏斗计数

判定（买前硬门，任一 FAIL = 不买；未核实 = 不买，先补数据）:
  1 ST    : point-in-time isST（bs_aligned_v2）当日为 True -> FAIL；近 20 交易日曾 ST -> WARN
  2 涨停  : 当日收益 R>=9.5% 且收盘==最高（封板代理）-> FAIL（买不进）；R>=9.5% 未封 -> WARN
  3 财报  : 最近一期已披露（pubDate<=asof）netProfit<=0 或 epsTTM<=0 -> FAIL；
            无财报记录 / pubDate 距 asof >200 天 -> 未核实/WARN
  4 价格  : 收盘 <3 元 -> FAIL（62 定稿口径）；成交额 <1000 万元 -> WARN（流动性）
  5 停牌  : 当日无收盘/成交量（NaN）-> FAIL；最近有成交日距 asof >1 交易日 -> FAIL
  附 主板 : 非沪深主板代码段 -> FAIL；meta 有 outDate<=asof（已退市）-> FAIL

数据: cache_full5_v2.npz（OHLCV）+ bs_aligned_v2.npz（isST/amt）+ meta.csv + fin_bs.parquet。
财报腿需要 pyarrow/fastparquet；缺失时财报项标「未核实」，不崩、不放行。
纸面检查，不下单。数字全部由本脚本打印，report.md 原样引用。
"""
import argparse, csv, os, sys
from datetime import date
import numpy as np

def find(names):
    for p in names:
        if os.path.exists(p):
            return p
    return names[0]

ap = argparse.ArgumentParser()
ap.add_argument('codes', nargs='*', default=['001234', '002999'],
                help='候选代码，默认 62 首批 泰慕士001234 天禾股份002999')
ap.add_argument('--asof', default='', help='检查日 YYYY-MM-DD，默认数据最新日')
ap.add_argument('--funnel', action='store_true', help='附全宇宙漏斗计数')
ap.add_argument('--cache', default=find([os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz'),
                                         'research/data/v2/cache_full5_v2.npz']))
ap.add_argument('--bs', default=find([os.path.expanduser('~/workspace/18w-work/bs_aligned_v2.npz'),
                                      'research/data/v2/bs_aligned_v2.npz']))
ap.add_argument('--meta', default=find([os.path.expanduser('~/workspace/18w-work/data/meta.csv'),
                                        'research/data/v2/meta.csv']))
ap.add_argument('--fin', default=find([os.path.expanduser('~/workspace/18w-work/data/fin_bs.parquet'),
                                       'research/data/fin_bs.parquet',
                                       'research/data/cache_fin_bs.parquet']))
a = ap.parse_args()

d = np.load(a.cache, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(a.bs, allow_pickle=False)
ISST, AMT = b['isST'].astype(bool), b['amt'].astype(float)
assert [str(x)[:10] for x in b['days']] == days and [str(s) for s in b['syms']] == syms

t = max(i for i, x in enumerate(days) if x <= a.asof) if a.asof else T - 1
asof = days[t]
print(f'288 买前检查清单 asof={asof} 数据 {days[0]}..{days[-1]} T={T} N={N}')
print(f'cache={a.cache} bs={a.bs} meta={a.meta} fin={a.fin}')

meta = {}
if os.path.exists(a.meta):
    for r in csv.DictReader(open(a.meta, encoding='utf-8')):
        meta[r['code'].replace('.', '')] = r

# 财报：每股 asof 前最近一期（pubDate<=asof，point-in-time）
fin, fin_err = {}, ''
try:
    import pandas as pd
    f = pd.read_parquet(a.fin)
    f = f[f['pubDate'].astype(str) <= asof].sort_values(['code', 'pubDate'])
    for code, g in f.groupby('code'):
        r = g.iloc[-1]
        fin[str(code).replace('.', '')] = r
    print(f'fin 加载 ok: {len(fin)} 只（pubDate<={asof} 最近一期）')
except Exception as e:
    fin_err = f'{type(e).__name__}: {e}'
    print(f'fin 加载失败，财报项=未核实: {fin_err}')

def norm(code):
    c = code.strip().lower().replace('.', '')
    if c[:2] in ('sh', 'sz'):
        return c
    return ('sh' if c[0] in '69' else 'sz') + c

MAIN = ('600', '601', '603', '605', '000', '001', '002', '003')

def check(sym):
    """返回 (verdict, [(项, 状态, 证据), ...]) 状态 in PASS/WARN/FAIL/未核实"""
    rows = []
    if sym not in syms:
        return 'FAIL', [('宇宙', 'FAIL', f'{sym} 不在 v2 宇宙（未核实身份，不买）')]
    i = syms.index(sym)
    code6 = sym[2:]
    m = meta.get(sym, {})
    name = m.get('name', '未核实')
    # 主板/退市
    if code6[:3] not in MAIN:
        rows.append(('主板', 'FAIL', f'{code6} 非沪深主板代码段'))
    elif m.get('outDate') and m['outDate'] <= asof:
        rows.append(('主板', 'FAIL', f'已退市 outDate={m["outDate"]}'))
    elif not m:
        rows.append(('主板', 'WARN', '主板代码段，但 meta 无记录（名称/退市未核实）'))
    else:
        rows.append(('主板', 'PASS', f'{name} ipo={m.get("ipoDate","未核实")}'))
    # 1 ST
    st_now = bool(ISST[t, i])
    st_20 = int(ISST[max(0, t - 19):t + 1, i].sum())
    if st_now:
        rows.append(('ST', 'FAIL', '当日 isST=True（point-in-time）'))
    elif st_20:
        rows.append(('ST', 'WARN', f'当日非ST，近20交易日曾ST {st_20}天'))
    else:
        rows.append(('ST', 'PASS', '当日非ST，近20交易日无ST'))
    # 5 停牌（先判，停牌时价格/涨停无意义）
    traded = np.isfinite(C[t, i]) and np.isfinite(V[t, i]) and V[t, i] > 0
    last = t
    while last >= 0 and not np.isfinite(C[last, i]):
        last -= 1
    gap = t - last if last >= 0 else 9999
    if not traded or gap > 0:
        rows.append(('停牌', 'FAIL', f'当日无成交，最近成交日={days[last] if last>=0 else "无"} gap={gap}交易日'))
    else:
        rows.append(('停牌', 'PASS', f'当日有成交 V={V[t,i]:,.0f}'))
    # 2 涨停 + 4 价格
    if traded and last == t and t > 0:
        prev = C[t - 1, i] if np.isfinite(C[t - 1, i]) else np.nan
        R = C[t, i] / prev - 1 if np.isfinite(prev) and prev > 0 else np.nan
        sealed = np.isfinite(H[t, i]) and abs(C[t, i] - H[t, i]) < 1e-9
        if np.isfinite(R) and R >= 0.095 and sealed:
            rows.append(('涨停', 'FAIL', f'R={R:.2%} 收盘==最高 {C[t,i]:.2f}，封板代理=买不进'))
        elif np.isfinite(R) and R >= 0.095:
            rows.append(('涨停', 'WARN', f'R={R:.2%} 未封板（H={H[t,i]:.2f} C={C[t,i]:.2f}），追高风险'))
        elif np.isfinite(R):
            rows.append(('涨停', 'PASS', f'R={R:.2%} 距9.5%判定线 {(0.095-R):.2%}'))
        else:
            rows.append(('涨停', '未核实', '前收盘缺失，R 不可算'))
        amt = AMT[t, i]
        if C[t, i] < 3:
            rows.append(('价格', 'FAIL', f'收盘 {C[t,i]:.2f} <3元'))
        elif np.isfinite(amt) and amt < 1e7:
            rows.append(('价格', 'WARN', f'收盘 {C[t,i]:.2f}>=3元，但成交额 {amt/1e4:,.0f}万<1000万'))
        else:
            rows.append(('价格', 'PASS', f'收盘 {C[t,i]:.2f}>=3元 成交额 {amt/1e4:,.0f}万' if np.isfinite(amt)
                         else f'收盘 {C[t,i]:.2f}>=3元 成交额未核实'))
    else:
        rows.append(('涨停', '未核实', '停牌/无成交，不判定'))
        rows.append(('价格', '未核实', '停牌/无成交，不判定'))
    # 3 财报
    if fin_err:
        rows.append(('财报', '未核实', f'fin 不可读（{fin_err}）'))
    elif sym not in fin:
        rows.append(('财报', '未核实', f'无 pubDate<={asof} 的财报记录'))
    else:
        r = fin[sym]
        def num(x):
            try: return float(x)
            except Exception: return np.nan
        np_, eps = num(r.get('netProfit')), num(r.get('epsTTM'))
        stale = (date.fromisoformat(asof) - date.fromisoformat(str(r['pubDate'])[:10])).days
        ev = (f"stat={str(r['statDate'])[:10]} pub={str(r['pubDate'])[:10]}（{stale}天前）"
              f" netProfit={np_:,.0f} epsTTM={eps:.4f}")
        if not (np.isfinite(np_) and np.isfinite(eps)):
            rows.append(('财报', '未核实', ev + ' 字段缺失'))
        elif np_ <= 0 or eps <= 0:
            rows.append(('财报', 'FAIL', ev + ' 亏损'))
        elif stale > 200:
            rows.append(('财报', 'WARN', ev + ' 披露已超200天'))
        else:
            rows.append(('财报', 'PASS', ev + ' 盈利'))
    sts = [s for _, s, _ in rows]
    verdict = 'FAIL 不买' if 'FAIL' in sts else ('未核实 不买（先补数据）' if '未核实' in sts
              else ('PASS 可买（有WARN，人工确认）' if 'WARN' in sts else 'PASS 可买'))
    return verdict, rows

for code in a.codes:
    sym = norm(code)
    verdict, rows = check(sym)
    print(f'\n== {sym} {meta.get(sym, {}).get("name", "未核实")} -> {verdict}')
    for item, st, ev in rows:
        print(f'  [{st:>3}] {item}: {ev}')

if a.funnel:
    print(f'\n-- 全宇宙漏斗 {asof} N={N}（每关独立计数，非顺序过滤）')
    traded = np.isfinite(C[t]) & np.isfinite(V[t]) & (V[t] > 0)
    prev = C[t - 1]
    R = np.where(np.isfinite(prev) & (prev > 0), C[t] / np.where(prev > 0, prev, np.nan) - 1, np.nan)
    sealed_lu = traded & (R >= 0.095) & (np.abs(C[t] - H[t]) < 1e-9)
    print(f'  当日有成交 {int(traded.sum())} / 停牌或无成交 {int((~traded).sum())}')
    print(f'  isST {int(ISST[t].sum())}')
    print(f'  收盘<3元（有成交） {int((traded & (C[t] < 3)).sum())}')
    print(f'  涨停封板代理 R>=9.5%&C==H {int(sealed_lu.sum())}；R>=9.5%未封 {int((traded & (R >= 0.095) & ~sealed_lu).sum())}')
    print(f'  成交额<1000万（有成交） {int((traded & (AMT[t] < 1e7)).sum())}')
    if fin:
        loss = miss = 0
        for s in syms:
            r = fin.get(s)
            if r is None:
                miss += 1
            else:
                try:
                    if float(r['netProfit']) <= 0 or float(r['epsTTM']) <= 0:
                        loss += 1
                except Exception:
                    miss += 1
        print(f'  最近财报亏损 {loss} / 无财报或字段缺失 {miss} / 盈利 {N - loss - miss}')
        ok = traded & ~ISST[t] & (C[t] >= 3) & ~sealed_lu
        ok_fin = sum(1 for j, s in enumerate(syms) if ok[j] and s in fin
                     and float(fin[s]['netProfit']) > 0 and float(fin[s]['epsTTM']) > 0)
        print(f'  五关全过（有成交&非ST&>=3元&非封板&财报盈利） {ok_fin} / {N}')
    else:
        print('  财报漏斗 未核实（fin 不可读）')
print('\n结论口径: 任一 FAIL 或 未核实 = 不买；WARN 需人工确认。纸面检查，不下单。')
