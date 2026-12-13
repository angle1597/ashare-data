#!/usr/bin/env python3
"""2079 末段组停牌行形态: 7只固定窗60停牌/终止行tradestatus与末有价日距离逐只,
只描述不猜类型, 回收率未核实.
口径沿2069/2074: A组9只去重名单, L=最后有价日(面板C有限), 窗末60面板日L-59..L,
base=L-59..L-20共40面板日amt>0中位, r=amt/base, 峰日=末60日内r最大日(事件日,k=0),
末段组=A9中峰off落[-9,0]的7只(葛洲坝+未核实6只). 固定窗=事件后k=1..10面板日
(7只x10=70股日). 可交易(面板)=C有限且amt>0; tradestatus取自daily_bs.parquet
(baostock日线, code形如sh.600068), 窗内逐日对齐面板日历, 无行单列不并入任一取值.
末有价日=窗内最后可交易日, 窗内无可交易日则回退事件日(k=0,亦即L)并明示;
距离以面板日计: 距事件日=k_last, 距窗末=10-k_last, 另报日历日差.
窗后再有价: 面板查窗末后至面板末日C有限日数, daily_bs查窗末后行数/tradestatus
分布/末行日期. 只描述tradestatus取值与行形态, 不猜停牌类型/原因, 回收率未核实,
无参数搜索trials=0, 不报策略过线.
依赖: pyarrow读parquet(系统python3无此包, 脚本自动加用户site路径; 缺包时
python3 -m pip install --user --break-system-packages pyarrow==17.0.0)."""
import hashlib, os, sys, csv, math, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
import pyarrow.parquet as pq
W = '/home/hatch/workspace/18w-work'
def sha(p):
 h = hashlib.sha256()
 with open(p, 'rb') as f:
  for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
 return h.hexdigest()
print("MANIFEST trials=0")
for p in [f'{W}/data/cache_full5_v2.npz', f'{W}/bs_aligned_v2.npz',
          f'{W}/data/meta.csv', f'{W}/data/daily_bs.parquet']:
 print(f"MANIFEST sha256={sha(p)} bytes={os.path.getsize(p)} path={p}")
checks = []
def ck(n, ok): checks.append((n, bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache', sha(f'{W}/data/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs', sha(f'{W}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d = np.load(f'{W}/data/cache_full5_v2.npz')
C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); IS = b['isST'].astype(bool); AMT = b['amt'].astype(float)
ck('align', b['days'].tolist() == days and b['syms'].tolist() == syms)
meta = {r['code'].replace('.', ''): r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
A9 = ['sh600068', 'sh600723', 'sz002013', 'sz000666', 'sh600837',
      'sh601028', 'sh600705', 'sh601989', 'sh603056']
UNVER = ['sz002013', 'sz000666', 'sh601028', 'sh600705', 'sh601989', 'sh603056']
EXP_LAST = {'sh600068': '2021-09-01', 'sh600723': '2021-09-15', 'sz002013': '2023-02-07',
 'sz000666': '2023-08-31', 'sh600837': '2025-02-05', 'sh601028': '2025-03-26',
 'sh600705': '2025-04-02', 'sh601989': '2025-08-12', 'sh603056': '2026-01-20'}
# daily_bs: 只读所需列, 按(code,date)建索引; 全表tradestatus取值域一并报
tbl = pq.read_table(f'{W}/data/daily_bs.parquet',
                    columns=['date', 'code', 'close', 'volume', 'amount', 'tradestatus', 'isST'])
bs = tbl.to_pylist()
bs_idx = {}
ts_domain = {}
for r in bs:
 r['date'] = str(r['date'])[:10]
 bs_idx[(r['code'], r['date'])] = r
 ts_domain[r['tradestatus']] = ts_domain.get(r['tradestatus'], 0) + 1
bs_max_date = max(r['date'] for r in bs)
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} panel_days={days[0]}..{days[-1]} A9={A9} "
 f"unverified6={UNVER} fixed_window=k1..10_after_peakday daily_bs_rows={len(bs)} "
 f"daily_bs_max_date={bs_max_date} daily_bs_tradestatus_domain={dict(sorted(ts_domain.items()))} trials=0")
S = {}
for code in A9:
 j = syms.index(code); priced = np.where(np.isfinite(C[:, j]))[0]; L = int(priced[-1])
 w = np.arange(L - 59, L + 1); cw, aw = C[w, j], AMT[w, j]
 ok = np.isfinite(cw) & np.isfinite(aw) & (aw > 0)
 seg = AMT[L - 59:L - 19, j]; base = float(np.median(seg[np.isfinite(seg) & (seg > 0)]))
 r = np.where(ok, aw / base, np.nan); peak = int(np.nanargmax(r))
 S[code] = dict(j=j, L=L, peak_off=peak - 59, peak_r=float(r[peak]),
  peak_idx=L + peak - 59, name=meta[code]['name'], last=days[L],
  lastprice=float(C[L, j]), isst_ever=int(IS[:, j].sum()), amt_last=float(AMT[L, j]))
TAIL7 = [c for c in A9 if -9 <= S[c]['peak_off'] <= 0]
print(f"GROUPS tail7_peak[-9,0]={TAIL7} tail7_peak_off_sorted={sorted(S[c]['peak_off'] for c in TAIL7)}")
def bscode(code): return code[:2] + '.' + code[2:]
def cal(a, b_):  # 日历日差 b-a
 return (datetime.date.fromisoformat(b_) - datetime.date.fromisoformat(a)).days
tot = dict(stock_days=0, tradable=0, ts1=0, ts0=0, norow=0, ts_other=0)
per_k = {k: dict(tradable=0, ts1=0, ts0=0, norow=0) for k in range(1, 11)}
rows_out = {}
for code in TAIL7:
 s = S[code]; j, P, L = s['j'], s['peak_idx'], s['L']
 win = list(range(P + 1, P + 11))  # k=1..10 面板下标
 rec = []
 for k, i in enumerate(win, start=1):
  row = bs_idx.get((bscode(code), days[i]))
  tradable = bool(np.isfinite(C[i, j]) and np.isfinite(AMT[i, j]) and AMT[i, j] > 0)
  ts = row['tradestatus'] if row else None
  rec.append(dict(k=k, date=days[i], tradable=tradable, ts=ts, row=row,
                  panel_close=float(C[i, j]) if np.isfinite(C[i, j]) else None,
                  panel_amt=float(AMT[i, j]) if np.isfinite(AMT[i, j]) else None))
  tot['stock_days'] += 1; tot['tradable'] += tradable
  per_k[k]['tradable'] += tradable
  if ts is None: tot['norow'] += 1; per_k[k]['norow'] += 1
  elif ts == 1: tot['ts1'] += 1; per_k[k]['ts1'] += 1
  elif ts == 0: tot['ts0'] += 1; per_k[k]['ts0'] += 1
  else: tot['ts_other'] += 1
 ts1 = [x for x in rec if x['ts'] == 1]; ts0 = [x for x in rec if x['ts'] == 0]
 norow = [x for x in rec if x['ts'] is None]
 trad = [x for x in rec if x['tradable']]
 # 末有价日: 窗内最后可交易日; 无则事件日 k=0
 if trad:
  k_last, last_date, last_src = trad[-1]['k'], trad[-1]['date'], 'in_window'
 else:
  k_last, last_date, last_src = 0, days[P], 'event_day_no_tradable_in_window'
 # ts0行形态: close是否等于L收盘(冻结值), amount/volume nan或0计数, isST取值
 ts0_close_eq_L = sum(1 for x in ts0 if x['row']['close'] == s['lastprice'])
 ts0_amt_nan = sum(1 for x in ts0 if x['row']['amount'] is None or
                   (isinstance(x['row']['amount'], float) and math.isnan(x['row']['amount'])))
 ts0_amt_zero = sum(1 for x in ts0 if x['row']['amount'] == 0)
 ts0_vol_nan = sum(1 for x in ts0 if x['row']['volume'] is None or
                   (isinstance(x['row']['volume'], float) and math.isnan(x['row']['volume'])))
 ts0_vol_zero = sum(1 for x in ts0 if x['row']['volume'] == 0)
 isst_win = sorted({x['row']['isST'] for x in rec if x['row']})
 # 窗后: 面板再有价 / daily_bs行
 win_end = days[win[-1]]
 panel_priced_after = int(np.isfinite(C[win[-1] + 1:, j]).sum())
 panel_priced_after_L = int(np.isfinite(C[L + 1:, j]).sum())
 after = sorted([r for (c, dt), r in bs_idx.items() if c == bscode(code) and dt > win_end],
                key=lambda r: r['date'])
 after_ts = {}
 for r in after: after_ts[r['tradestatus']] = after_ts.get(r['tradestatus'], 0) + 1
 rows_out[code] = dict(rec=rec, k_last=k_last, last_date=last_date, after=after)
 print(f"STOCK {code} {s['name']} peak_event={days[P]} peak_off={s['peak_off']} peak_r={s['peak_r']:.4f} "
  f"L_last_priced={s['last']} L_close={s['lastprice']:.2f} window_k1_10={days[win[0]]}..{win_end} "
  f"tradable_panel={len(trad)}/10 tradestatus1={len(ts1)} tradestatus0={len(ts0)} no_row={len(norow)} "
  f"ts1_k={[x['k'] for x in ts1]} ts0_k={[x['k'] for x in ts0]} norow_k={[x['k'] for x in norow]} "
  f"last_priced_in_window_k={k_last} last_priced_date={last_date} last_priced_src={last_src} "
  f"dist_to_event_paneldays={k_last} dist_to_window_end_paneldays={10 - k_last} "
  f"cal_days_event_to_lastpriced={cal(days[P], last_date)} cal_days_lastpriced_to_window_end={cal(last_date, win_end)} "
  f"ts0_close_eq_Lclose={ts0_close_eq_L}/{len(ts0)} ts0_amount_nan={ts0_amt_nan} ts0_amount_zero={ts0_amt_zero} "
  f"ts0_volume_nan={ts0_vol_nan} ts0_volume_zero={ts0_vol_zero} isST_in_window_rows={isst_win} "
  f"panel_priced_after_window={panel_priced_after} panel_priced_after_L={panel_priced_after_L} "
  f"daily_bs_rows_after_window={len(after)} after_tradestatus={dict(sorted(after_ts.items()))} "
  f"after_last_row_date={after[-1]['date'] if after else 'none'} recovery=未核实")
 for x in rec:
  row = x['row']
  print(f"  DAY {code} k={x['k']} date={x['date']} tradable_panel={int(x['tradable'])} "
   f"tradestatus={x['ts'] if x['ts'] is not None else 'NO_ROW'} "
   f"bs_close={row['close'] if row else 'na'} bs_amount={row['amount'] if row else 'na'} "
   f"bs_volume={row['volume'] if row else 'na'} bs_isST={row['isST'] if row else 'na'} "
   f"panel_close={x['panel_close'] if x['panel_close'] is not None else 'nan'} "
   f"panel_amt={x['panel_amt'] if x['panel_amt'] is not None else 'nan'}")
for k in range(1, 11):
 print(f"PERK k={k} tradable={per_k[k]['tradable']}/7 tradestatus1={per_k[k]['ts1']}/7 "
  f"tradestatus0={per_k[k]['ts0']}/7 no_row={per_k[k]['norow']}/7")
print(f"TOTAL stock_days={tot['stock_days']} tradable_panel={tot['tradable']} tradestatus1={tot['ts1']} "
 f"tradestatus0={tot['ts0']} no_row={tot['norow']} tradestatus_other={tot['ts_other']} "
 f"check_sum={tot['ts1'] + tot['ts0'] + tot['norow'] + tot['ts_other']} "
 f"k_ge4_tradable_stocks={sum(1 for c in TAIL7 if any(x['tradable'] for x in rows_out[c]['rec'] if x['k'] >= 4))}/7 "
 f"stocks_with_any_tradable_in_window={sum(1 for c in TAIL7 if any(x['tradable'] for x in rows_out[c]['rec']))}/7 "
 f"last_priced_k_sorted={sorted(rows_out[c]['k_last'] for c in TAIL7)} "
 f"dist_to_window_end_sorted={sorted(10 - rows_out[c]['k_last'] for c in TAIL7)} "
 f"panel_priced_after_window_total={sum(int(np.isfinite(C[S[c]['peak_idx'] + 11:, S[c]['j']]).sum()) for c in TAIL7)} "
 f"daily_bs_ts1_after_window_total={sum(1 for c in TAIL7 for r in rows_out[c]['after'] if r['tradestatus'] == 1)} "
 f"daily_bs_rows_after_window_total={sum(len(rows_out[c]['after']) for c in TAIL7)} recovery=未核实")
# 锚点复现断言(2069/2074)
ck('last_dates_match', all(S[c]['last'] == EXP_LAST[c] for c in EXP_LAST))
ck('all9_never_isST_last_amt_pos_price_ge3',
   all(S[c]['isst_ever'] == 0 and S[c]['amt_last'] > 0 and S[c]['lastprice'] >= 3 for c in A9))
ck('tail7_peak_off_sorted_-3_-2_-2_-1_0_0_0',
   sorted(S[c]['peak_off'] for c in TAIL7) == [-3, -2, -2, -1, 0, 0, 0] and len(TAIL7) == 7)
ck('anchor_stock_days_70', tot['stock_days'] == 70)
ck('anchor_tradable_8', tot['tradable'] == 8 and tot['ts1'] == 8)
ck('anchor_tradestatus0_60', tot['ts0'] == 60)
ck('norow_2_sum_70', tot['norow'] == 2 and tot['ts1'] + tot['ts0'] + tot['norow'] == 70
   and tot['ts_other'] == 0)
ck('anchor_k_ge4_tradable_0_of_7',
   all(not x['tradable'] for c in TAIL7 for x in rows_out[c]['rec'] if x['k'] >= 4))
ck('tradable_eq_ts1_each_day',
   all(x['tradable'] == (x['ts'] == 1) for c in TAIL7 for x in rows_out[c]['rec']))
ck('no_panel_priced_after_L_all7',
   all(int(np.isfinite(C[S[c]['L'] + 1:, S[c]['j']]).sum()) == 0 for c in TAIL7))
ck('no_daily_bs_ts1_after_window_all7',
   all(r['tradestatus'] != 1 for c in TAIL7 for r in rows_out[c]['after']))
print(f"CHECKS {sum(v for _, v in checks)}/{len(checks)} trials=0")
assert all(v for _, v in checks)
print('2079 DONE')
