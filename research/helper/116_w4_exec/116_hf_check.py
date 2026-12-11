#!/usr/bin/env python3
"""116 HF check: minute-level first-trade check for W4 band hits.
Only for W4 signal stocks present in the HF pilot parquet (73 stocks,
2021-01-04..2026-08-06, daily aggregates from 1-min bars). The pilot has NO
09:25 auction price and NO tick data, so what can be checked is:
  (a) HF 09:30 open (open_px) vs cache daily open O — same price?
  (b) open5_vol > 0 — did the stock actually trade in the first 5 minutes
      (09:30-09:34) at/near that open (fill plausibility proxy)?
  (c) HF open / prior close still inside [0.96, 0.97]?
Signals whose stock is NOT in the pilot, or whose entry date is after
2026-08-06, are reported as 未核实 — never fabricated.
"""
import json
import numpy as np
import pandas as pd

WORK = '/home/hatch/workspace/18w-work'
OUT = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/116-w4'

ev = pd.read_csv(f'{OUT}/w4_trades_event_level.csv', dtype={'sym': str})
pilot = pd.read_parquet('/home/hatch/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet')
pilot['date'] = pd.to_datetime(pilot['date']).dt.strftime('%Y-%m-%d')
pilot['code'] = pilot['code'].astype(str)
pilot_codes = set(pilot['code'].unique())

d = np.load(f'{WORK}/data/cache_full5_v2.npz', allow_pickle=False)
C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
sym2idx = {s: i for i, s in enumerate(syms)}
# syms in cache are like '600001.SH'? check format
print('sample syms:', syms[:5])
# pilot codes are 6-digit; map cache sym -> 6-digit prefix
def code6(s):
    return s[2:8] if s[:2] in ('sh', 'sz') else s[:6]
ev['code6'] = ev['sym'].apply(code6)

pilot_index = {(r.code, r.date): r for r in pilot.itertuples()}
res = dict(total_signals=int(len(ev)), in_pilot_stock=int(ev['code6'].isin(pilot_codes).sum()),
           checked=0, open_match=0, open_mismatch=0, open5_traded=0, open5_zero=0,
           hf_ratio_in_band=0, hf_ratio_out_band=0, unchecked_reasons={})
rows = []
for r in ev.itertuples():
    if r.code6 not in pilot_codes:
        res['unchecked_reasons']['stock_not_in_pilot_73'] = res['unchecked_reasons'].get('stock_not_in_pilot_73', 0) + 1
        rows.append(dict(sym=r.sym, entry_date=r.entry_date, code6=r.code6,
                         hf_status='未核实：股票不在73只HF试点内'))
        continue
    key = (r.code6, r.entry_date)
    prow = pilot_index.get(key)
    if prow is None:
        res['unchecked_reasons']['date_not_in_pilot'] = res['unchecked_reasons'].get('date_not_in_pilot', 0) + 1
        rows.append(dict(sym=r.sym, entry_date=r.entry_date, code6=r.code6,
                         hf_status='未核实：该日不在HF试点区间内（试点止于2026-08-06或该股当日无数据）'))
        continue
    res['checked'] += 1
    cache_open = float(r.open)
    hf_open = float(prow.open_px)
    match = abs(hf_open - cache_open) < 0.005 + 1e-9 or abs(hf_open - cache_open) / cache_open < 0.001
    res['open_match' if match else 'open_mismatch'] += 1
    traded = float(prow.open5_vol) > 0
    res['open5_traded' if traded else 'open5_zero'] += 1
    # HF open / prior close: prior close from cache
    di = days.index(r.entry_date)
    i = sym2idx[r.sym]
    prev_close = float(C[di - 1, i])
    hf_ratio = hf_open / prev_close if prev_close else float('nan')
    in_band = 0.96 <= hf_ratio <= 0.97
    res['hf_ratio_in_band' if in_band else 'hf_ratio_out_band'] += 1
    rows.append(dict(sym=r.sym, entry_date=r.entry_date, code6=r.code6,
                     hf_status='已核实', cache_open=cache_open, hf_open_0930=hf_open,
                     open_match=bool(match), open5_vol=float(prow.open5_vol),
                     open5_ret=float(prow.open5_ret), hf_open_ratio=round(hf_ratio, 4),
                     hf_ratio_in_band=bool(in_band),
                     day_high_time=str(prow.high_time), day_low_time=str(prow.low_time)))
res['checked_share_of_signals'] = round(res['checked'] / res['total_signals'], 4)
res['note'] = ('试点parquet只有日度聚合（09:30开盘价、09:30-09:34量/额），无09:25集合竞价价、'
               '无逐笔成交；本检查只能验证09:30开盘价与日线缓存一致且开盘后5分钟有成交，'
               '不能验证09:25竞价能否以96-97%带价格成交；其余信号一律写未核实。')
pd.DataFrame(rows).to_csv(f'{OUT}/w4_hf_check.csv', index=False)
with open(f'{OUT}/116_hf_check.json', 'w') as f:
    json.dump(res, f, indent=2, ensure_ascii=False)
print(json.dumps(res, ensure_ascii=False, indent=2))
