#!/usr/bin/env python3
"""2084 末段组7只冻结价形态: tradestatus=0行冻结close相对峰价/L收盘距离逐只,
与葛洲坝记录终止日对照, 只描述不猜类型, 回收率未核实.
口径沿2079: A组9只, L=最后有价日(面板C有限), 末60面板日L-59..L,
base=L-59..L-20共40面板日amt>0中位, r=amt/base, 峰日=末60日内r最大日(k=0,
量峰日, 非价格峰日), 末段组=峰off落[-9,0]的7只, 固定窗k=1..10面板日(70股日).
峰价口径: 主口径=峰日close(面板C, 与daily_bs峰日close交叉核对);
附报峰日最高价(面板H)及冻结价相对它的距离, 不混用.
冻结close=daily_bs.parquet窗内tradestatus=0行close(逐只唯一值核对);
相对峰价涨跌=冻结/峰日close-1; 相对L收盘距离=冻结/L收盘-1(应≈0, 校验).
记录终止日=daily_bs该股全部行中末行日期(另报其tradestatus/close、
相对L与窗末的日历日差、L后tradestatus=0行总数), 葛洲坝与其余6只对照.
只描述, 不猜停牌类型/原因, 回收率未核实, trials=0, 不报策略过线.
依赖: pyarrow读parquet(系统python3无此包, 脚本自动加用户site路径; 缺包时
python3 -m pip install --user --break-system-packages pyarrow==17.0.0)."""
import hashlib, os, sys, csv, datetime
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
C = d['C'].astype(float); H = d['H'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); IS = b['isST'].astype(bool); AMT = b['amt'].astype(float)
ck('align', b['days'].tolist() == days and b['syms'].tolist() == syms)
meta = {r['code'].replace('.', ''): r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
A9 = ['sh600068', 'sh600723', 'sz002013', 'sz000666', 'sh600837',
      'sh601028', 'sh600705', 'sh601989', 'sh603056']
EXP_LAST = {'sh600068': '2021-09-01', 'sh600723': '2021-09-15', 'sz002013': '2023-02-07',
 'sz000666': '2023-08-31', 'sh600837': '2025-02-05', 'sh601028': '2025-03-26',
 'sh600705': '2025-04-02', 'sh601989': '2025-08-12', 'sh603056': '2026-01-20'}
tbl = pq.read_table(f'{W}/data/daily_bs.parquet',
                    columns=['date', 'code', 'close', 'volume', 'amount', 'tradestatus', 'isST'])
bs = tbl.to_pylist()
bs_idx = {}; bs_by_code = {}
for r in bs:
 r['date'] = str(r['date'])[:10]
 bs_idx[(r['code'], r['date'])] = r
 bs_by_code.setdefault(r['code'], []).append(r)
for v in bs_by_code.values(): v.sort(key=lambda r: r['date'])
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} panel_days={days[0]}..{days[-1]} A9={A9} "
 f"fixed_window=k1..10_after_peakday daily_bs_rows={len(bs)} "
 f"daily_bs_max_date={max(r['date'] for r in bs)} trials=0")
S = {}
for code in A9:
 j = syms.index(code); priced = np.where(np.isfinite(C[:, j]))[0]; L = int(priced[-1])
 w = np.arange(L - 59, L + 1); cw, aw = C[w, j], AMT[w, j]
 ok = np.isfinite(cw) & np.isfinite(aw) & (aw > 0)
 seg = AMT[L - 59:L - 19, j]; base = float(np.median(seg[np.isfinite(seg) & (seg > 0)]))
 r = np.where(ok, aw / base, np.nan); peak = int(np.nanargmax(r)); P = L + peak - 59
 S[code] = dict(j=j, L=L, P=P, peak_off=peak - 59, peak_r=float(r[peak]),
  name=meta[code]['name'], last=days[L], lastprice=float(C[L, j]),
  peak_close=float(C[P, j]), peak_high=float(H[P, j]))
TAIL7 = [c for c in A9 if -9 <= S[c]['peak_off'] <= 0]
print(f"GROUPS tail7_peak[-9,0]={TAIL7} tail7_peak_off_sorted={sorted(S[c]['peak_off'] for c in TAIL7)}")
def bscode(code): return code[:2] + '.' + code[2:]
def cal(a, b_): return (datetime.date.fromisoformat(b_) - datetime.date.fromisoformat(a)).days
tot = dict(stock_days=0, tradable=0, ts1=0, ts0=0, norow=0)
out = {}
for code in TAIL7:
 s = S[code]; j, P, L = s['j'], s['P'], s['L']
 win = list(range(P + 1, P + 11)); win_end = days[win[-1]]
 rec = []
 for k, i in enumerate(win, start=1):
  row = bs_idx.get((bscode(code), days[i]))
  tradable = bool(np.isfinite(C[i, j]) and np.isfinite(AMT[i, j]) and AMT[i, j] > 0)
  rec.append(dict(k=k, date=days[i], tradable=tradable,
                  ts=row['tradestatus'] if row else None, row=row))
  tot['stock_days'] += 1; tot['tradable'] += tradable
  tot['ts1' if rec[-1]['ts'] == 1 else 'ts0' if rec[-1]['ts'] == 0 else 'norow'] += 1
 ts0 = [x for x in rec if x['ts'] == 0]
 frozen_vals = sorted({x['row']['close'] for x in ts0})
 frozen = frozen_vals[0] if len(frozen_vals) == 1 else None
 peak_bs = bs_idx.get((bscode(code), days[P]))
 allrows = bs_by_code[bscode(code)]; lastrow = allrows[-1]
 after_L = [r for r in allrows if r['date'] > s['last']]
 after_L_ts0 = [r for r in after_L if r['tradestatus'] == 0]
 after_win = [r for r in allrows if r['date'] > win_end]
 # 终止行相对峰日的k(面板日历内才有; 窗后终止则k>10, 以面板下标差计, 终止日不在面板日历则na)
 k_term = (days.index(lastrow['date']) - P) if lastrow['date'] in days else None
 out[code] = dict(rec=rec, frozen=frozen, frozen_vals=frozen_vals, lastrow=lastrow,
                  k_term=k_term, win_end=win_end)
 print(f"STOCK {code} {s['name']} peak_day={days[P]} peak_off={s['peak_off']} peak_r={s['peak_r']:.4f} "
  f"peak_close_panel={s['peak_close']:.2f} peak_close_bs={peak_bs['close'] if peak_bs else 'na'} "
  f"peak_high_panel={s['peak_high']:.2f} L={s['last']} L_close={s['lastprice']:.2f} "
  f"window_k1_10={days[win[0]]}..{win_end} ts1={sum(1 for x in rec if x['ts']==1)} "
  f"ts0={len(ts0)} ts0_k={[x['k'] for x in ts0]} norow_k={[x['k'] for x in rec if x['ts'] is None]} "
  f"frozen_close_vals={frozen_vals} frozen_close={frozen} "
  f"frozen_vs_peak_close_pct={(frozen/s['peak_close']-1)*100:+.4f} "
  f"frozen_vs_peak_high_pct={(frozen/s['peak_high']-1)*100:+.4f} "
  f"frozen_vs_L_close_pct={(frozen/s['lastprice']-1)*100:+.4f} "
  f"frozen_minus_L_close={frozen-s['lastprice']:+.10f} "
  f"record_last_row={lastrow['date']} record_last_ts={lastrow['tradestatus']} "
  f"record_last_close={lastrow['close']} k_of_last_row={k_term} "
  f"cal_L_to_last_row={cal(s['last'], lastrow['date'])} cal_winend_to_last_row={cal(win_end, lastrow['date'])} "
  f"rows_after_L={len(after_L)} ts0_rows_after_L={len(after_L_ts0)} rows_after_window={len(after_win)} "
  f"panel_priced_after_window={int(np.isfinite(C[win[-1]+1:, j]).sum())} recovery=未核实")
gz = out['sh600068']; others = [c for c in TAIL7 if c != 'sh600068']
print(f"CONTRAST gezhouba_last_row={gz['lastrow']['date']} k={gz['k_term']} rows_after_window=0 "
 f"others_last_rows={[(c, out[c]['lastrow']['date'], out[c]['k_term']) for c in others]} "
 f"others_rows_after_window={[sum(1 for r in bs_by_code[bscode(c)] if r['date'] > out[c]['win_end']) for c in others]} "
 f"others_cal_winend_to_last={[cal(out[c]['win_end'], out[c]['lastrow']['date']) for c in others]} "
 f"ts0_rows_after_L_all7={[sum(1 for r in bs_by_code[bscode(c)] if r['date'] > S[c]['last'] and r['tradestatus'] == 0) for c in TAIL7]}")
print(f"TOTAL stock_days={tot['stock_days']} tradable_panel={tot['tradable']} tradestatus1={tot['ts1']} "
 f"tradestatus0={tot['ts0']} no_row={tot['norow']} "
 f"frozen_vs_peak_close_pct_sorted={sorted(round((out[c]['frozen']/S[c]['peak_close']-1)*100, 4) for c in TAIL7)} "
 f"frozen_vs_peak_high_pct_sorted={sorted(round((out[c]['frozen']/S[c]['peak_high']-1)*100, 4) for c in TAIL7)} "
 f"frozen_vs_L_close_pct_all={[round((out[c]['frozen']/S[c]['lastprice']-1)*100, 4) for c in TAIL7]} recovery=未核实")
# 锚点复现(2079) + 本项校验
ck('last_dates_match', all(S[c]['last'] == EXP_LAST[c] for c in EXP_LAST))
ck('tail7_peak_off_sorted_-3_-2_-2_-1_0_0_0',
   sorted(S[c]['peak_off'] for c in TAIL7) == [-3, -2, -2, -1, 0, 0, 0] and len(TAIL7) == 7)
ck('anchor_stock_days_70', tot['stock_days'] == 70)
ck('anchor_tradable_8', tot['tradable'] == 8 and tot['ts1'] == 8)
ck('anchor_tradestatus0_60_frozen', tot['ts0'] == 60)
ck('anchor_norow_2_gezhouba_k9_k10', tot['norow'] == 2 and
   [x['k'] for x in out['sh600068']['rec'] if x['ts'] is None] == [9, 10] and
   all(x['ts'] is not None for c in others for x in out[c]['rec']))
ck('frozen_unique_per_stock_all7', all(len(out[c]['frozen_vals']) == 1 for c in TAIL7))
ck('frozen_eq_L_close_all7_dist0', all(out[c]['frozen'] == S[c]['lastprice'] for c in TAIL7))
ck('peak_close_panel_eq_bs_all7',
   all(bs_idx[(bscode(c), days[S[c]['P']])]['close'] == S[c]['peak_close'] for c in TAIL7))
ck('peak_off0_frozen_vs_peak0',
   all(out[c]['frozen'] == S[c]['peak_close'] for c in TAIL7 if S[c]['peak_off'] == 0))
ck('gezhouba_record_ends_k8', gz['k_term'] == 8 and gz['lastrow']['date'] == '2021-09-13'
   and gz['lastrow']['tradestatus'] == 0)
ck('others_record_ends_after_window_all6',
   all(out[c]['lastrow']['date'] > out[c]['win_end'] and out[c]['k_term'] > 10 for c in others))
ck('last_row_ts0_close_eq_frozen_all7',
   all(out[c]['lastrow']['tradestatus'] == 0 and out[c]['lastrow']['close'] == out[c]['frozen']
       for c in TAIL7))
ck('no_panel_priced_after_window_all7',
   all(int(np.isfinite(C[S[c]['P'] + 11:, S[c]['j']]).sum()) == 0 for c in TAIL7))
print(f"CHECKS {sum(v for _, v in checks)}/{len(checks)} trials=0")
assert all(v for _, v in checks)
print('2084 DONE')
