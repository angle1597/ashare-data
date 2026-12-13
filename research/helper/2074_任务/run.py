#!/usr/bin/env python3
"""2074 末段组7只L截断后窗核查: 事件后固定10日窗(不依赖L)重算峰后r路径
vs 首商熄火段同口径, 判未熄火是截断假象还是真差异, 回收率未核实.
口径逐字沿2069(其沿2064/2059/2054): A组9只去重名单, L=最后有价日,
窗=末60面板日L-59..L, off=L为0; base=L-59..L-20共40面板日amt>0中位,
r=amt/base(amt取bs_aligned_v2 float32矩阵, 与2069同源同值); 高量日r>=2.
末段组=A9中峰off落[-9,0]的7只. 首商 sh600723 峰off=-29,
爆发段B=off[-29,-23](k=0..6), 熄火段Q=off[-22,-13](k=7..16, 10面板日).
本项新窗(固定, 不依赖L): 每只峰日为k=0, 固定窗F10=k=1..10面板日
(面板日历取cache_full5_v2 days, 峰后逐面板日, 不因L提前结束而缩短);
逐日状态用daily_bs.parquet原始行核: T=有行且tradestatus=1且amount>0(可算r),
S=有行且tradestatus=0(停牌/终止交易行, amount为0或NaN, close为末价 stale, r记na不记0),
A=无行. 同口径对照: 首商F10(k=1..10)与首商Q(k=7..16)及同k段k=1..3/k=1..6.
另算naive反事实: 若把S/A误记r=0的池化中位, 仅示其为机械假象, 不作结论.
无参数搜索, trials=0, 不换分半, 不报策略过线; 类型/回收率未核实不赋值.
运行需pyarrow: ~/workspace/.venv-realtime/bin/python run.py > output.txt 2>&1
"""
import hashlib, os, math, statistics, csv
import numpy as np
import pyarrow.parquet as pq

W = '/home/hatch/workspace/18w-work'
PARQUET = f'{W}/data/daily_bs.parquet'

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

print("MANIFEST trials=0")
for p in [PARQUET, f'{W}/data/cache_full5_v2.npz', f'{W}/bs_aligned_v2.npz', f'{W}/data/meta.csv']:
    print(f"MANIFEST sha256={sha(p)} bytes={os.path.getsize(p)} path={p}")

checks = []
def ck(n, ok):
    checks.append((n, bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")

ck('sha_cache', sha(f'{W}/data/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs', sha(f'{W}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
ck('sha_parquet', sha(PARQUET) == '4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc')

d = np.load(f'{W}/data/cache_full5_v2.npz')
C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); IS = b['isST'].astype(bool); AMT = b['amt'].astype(float)
ck('align', b['days'].tolist() == days and b['syms'].tolist() == syms)
meta = {r['code'].replace('.', ''): r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}

SS = 'sh600723'
A9 = ['sh600068', 'sh600723', 'sz002013', 'sz000666', 'sh600837', 'sh601028', 'sh600705', 'sh601989', 'sh603056']
EXP_LAST = {'sh600068': '2021-09-01', 'sh600723': '2021-09-15', 'sz002013': '2023-02-07',
            'sz000666': '2023-08-31', 'sh600837': '2025-02-05', 'sh601028': '2025-03-26',
            'sh600705': '2025-04-02', 'sh601989': '2025-08-12', 'sh603056': '2026-01-20'}

# parquet 原始行: 8只(A9去海通sh600837? 保留全A9核对) date/code/close/amount/tradestatus
codes_dot = [c[:2] + '.' + c[2:] for c in A9]
t = pq.read_table(PARQUET, columns=['date', 'code', 'close', 'amount', 'tradestatus', 'isST'],
                  filters=[('code', 'in', codes_dot)])
pq_rows = {}   # (code_nodot, date) -> (close, amount, tradestatus)
for date, code, close, amount, ts, isst in zip(
        t.column('date').to_pylist(), t.column('code').to_pylist(),
        t.column('close').to_pylist(), t.column('amount').to_pylist(),
        t.column('tradestatus').to_pylist(), t.column('isST').to_pylist()):
    pq_rows[(code.replace('.', ''), str(date)[:10])] = (close, amount, ts)
print(f"FUNNEL panel {C.shape[0]}x{C.shape[1]} days {days[0]}..{days[-1]} A9={A9} shoushang={SS} "
      f"parquet_rows_A9={t.num_rows} fixed_window=k1..10panel_after_peak trials=0")

def f4(x):
    return 'na' if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.4f}"
def sf4(x):
    return 'na' if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:+.4f}"

S = {}
for code in A9:
    j = syms.index(code); priced = np.where(np.isfinite(C[:, j]))[0]; L = int(priced[-1])
    w = np.arange(L - 59, L + 1); cw, aw = C[w, j], AMT[w, j]
    ok = np.isfinite(cw) & np.isfinite(aw) & (aw > 0)
    seg = AMT[L - 59:L - 19, j]; base = float(np.median(seg[np.isfinite(seg) & (seg > 0)]))
    r = np.where(ok, aw / base, np.nan)
    peak = int(np.nanargmax(r))
    S[code] = dict(j=j, L=L, base=base, peak=peak, peak_off=peak - 59,
                   peak_idx=L - 59 + peak, peak_r=float(r[peak]),
                   name=meta[code]['name'], last=days[L], peak_date=days[L - 59 + peak],
                   peak_close=float(C[L - 59 + peak, j]), last_close=float(C[L, j]),
                   isst_ever=int(IS[:, j].sum()))
TAIL7 = [c for c in A9 if -9 <= S[c]['peak_off'] <= 0]
print(f"GROUPS tail7_peak[-9,0]={TAIL7} tail7_peak_off_sorted={sorted(S[c]['peak_off'] for c in TAIL7)} "
      f"shoushang_peak_off={S[SS]['peak_off']} shoushang_peak_date={S[SS]['peak_date']}")

def day_state(code, idx):
    """面板日idx的状态与r: T可交易算r / S停牌行r=na / A无行r=na. r沿2069矩阵口径."""
    s = S[code]; date = days[idx]
    row = pq_rows.get((code, date))
    amt_m = float(AMT[idx, s['j']]); c_m = float(C[idx, s['j']])
    if row is None:
        return dict(date=date, state='A', r=None, amt_pq=None, close_pq=None, ts=None,
                    amt_matrix=amt_m, close_matrix=c_m)
    close_pq, amt_pq, ts = row
    traded = (ts == 1) and (amt_pq is not None) and math.isfinite(amt_pq) and amt_pq > 0
    r = amt_m / s['base'] if (traded and math.isfinite(amt_m) and amt_m > 0 and math.isfinite(c_m)) else None
    return dict(date=date, state='T' if traded else 'S', r=r, amt_pq=amt_pq,
                close_pq=close_pq, ts=ts, amt_matrix=amt_m, close_matrix=c_m)

def window(code, k_lo, k_hi, label):
    s = S[code]; rows = []
    for k in range(k_lo, k_hi + 1):
        idx = s['peak_idx'] + k
        st = day_state(code, idx) if idx < len(days) else dict(
            date='beyond_panel', state='A', r=None, amt_pq=None, close_pq=None, ts=None,
            amt_matrix=float('nan'), close_matrix=float('nan'))
        st['k'] = k; rows.append(st)
        print(f"  DAY {label} {code} {s['name']} k={k} {st['date']} state={st['state']} "
              f"tradestatus={st['ts']} amt_pq={f4(st['amt_pq']) if st['amt_pq'] is None or st['amt_pq'] < 1e7 else format(st['amt_pq'], '.0f')} "
              f"close_pq={f4(st['close_pq'])} r={f4(st['r'])} "
              f"close_vs_peakclose={sf4(st['close_matrix'] / s['peak_close'] - 1) if math.isfinite(st['close_matrix']) else 'na'}")
    tr = [x for x in rows if x['state'] == 'T' and x['r'] is not None]
    rs = [x['r'] for x in tr]
    m = dict(code=code, label=label, k_lo=k_lo, k_hi=k_hi, n_panel=len(rows),
             n_T=len(tr), n_S=sum(1 for x in rows if x['state'] == 'S'),
             n_A=sum(1 for x in rows if x['state'] == 'A'),
             states=''.join(x['state'] for x in rows), rs=rs,
             r_med=statistics.median(rs) if rs else None,
             r_min=min(rs) if rs else None, r_max=max(rs) if rs else None,
             ge2=sum(1 for x in rs if x >= 2),
             first_nonT_k=next((x['k'] for x in rows if x['state'] != 'T'), None))
    print(f"WIN {label} {code} {s['name']} k[{k_lo},{k_hi}] peak={s['peak_date']} peak_off={s['peak_off']} "
          f"peak_r={s['peak_r']:.4f} L={s['last']} n_panel={m['n_panel']} T/S/A={m['n_T']}/{m['n_S']}/{m['n_A']} "
          f"states={m['states']} coverage_T={m['n_T']}/{m['n_panel']} r_med_Tonly={f4(m['r_med'])} "
          f"r_range_Tonly=[{f4(m['r_min'])},{f4(m['r_max'])}] rge2={m['ge2']}/{m['n_T']} "
          f"first_nonT_k={m['first_nonT_k']} recovery=未核实")
    return m

# 末段组7只固定窗 F10=k1..10 (不依赖L)
tail_f10 = {c: window(c, 1, 10, 'TAIL7_F10') for c in TAIL7}
# 首商同口径: F10=k1..10, Q=k7..16(熄火段), 同k早段 k1..3 / k1..6
ss_f10 = window(SS, 1, 10, 'SS_F10')
ss_q = window(SS, 7, 16, 'SS_Q_k7_16')
ss_k13 = window(SS, 1, 3, 'SS_k1_3')
ss_k16 = window(SS, 1, 6, 'SS_k1_6')

# 末段组池化(股日非独立, 仅描述)
pool_rs = [r for c in TAIL7 for r in tail_f10[c]['rs']]
nT = sum(tail_f10[c]['n_T'] for c in TAIL7)
nS = sum(tail_f10[c]['n_S'] for c in TAIL7)
nA = sum(tail_f10[c]['n_A'] for c in TAIL7)
naive_rs = pool_rs + [0.0] * (nS + nA)  # 反事实: S/A误记0
print(f"POOL tail7_F10 stock_days={7*10} T/S/A={nT}/{nS}/{nA} coverage_T={nT}/70 "
      f"r_med_Tonly={statistics.median(pool_rs):.4f} r_range_Tonly=[{min(pool_rs):.4f},{max(pool_rs):.4f}] "
      f"rge2_Tonly={sum(1 for x in pool_rs if x >= 2)}/{nT} "
      f"naive_SA_as_r0_med={statistics.median(naive_rs):.4f} naive_rlt2={sum(1 for x in naive_rs if x < 2)}/70 "
      f"per_stock_T_sorted={sorted(tail_f10[c]['n_T'] for c in TAIL7)}")

# 事件对齐 k=1..16: 末段组可观测 vs 首商同k
for k in range(1, 17):
    tr = []
    for c in TAIL7:
        st = day_state(c, S[c]['peak_idx'] + k)
        if st['state'] == 'T' and st['r'] is not None:
            tr.append(st['r'])
    ss_st = day_state(SS, S[SS]['peak_idx'] + k)
    print(f"EVENT k={k} tail7_T={len(tr)}/7 tail7_r_median={f4(statistics.median(tr) if tr else None)} "
          f"tail7_r_range=[{f4(min(tr) if tr else None)},{f4(max(tr) if tr else None)}] "
          f"tail7_rge2={sum(1 for x in tr if x >= 2)}/{len(tr)} "
          f"SS_state={ss_st['state']} SS_r={f4(ss_st['r'])} SS_in_Q={'YES' if 7 <= k <= 16 else 'NO'}")

# 同k早段池化对照: 末段组k1..3可观测日 vs 首商k1..3; 末段组k1..6 vs 首商k1..6
for klo, khi, ss_m in [(1, 3, ss_k13), (1, 6, ss_k16)]:
    tr = []
    for c in TAIL7:
        for k in range(klo, khi + 1):
            st = day_state(c, S[c]['peak_idx'] + k)
            if st['state'] == 'T' and st['r'] is not None:
                tr.append(st['r'])
    print(f"SAMEK k[{klo},{khi}] tail7_T_days={len(tr)}/{7*(khi-klo+1)} tail7_r_med={f4(statistics.median(tr) if tr else None)} "
          f"tail7_r_range=[{f4(min(tr) if tr else None)},{f4(max(tr) if tr else None)}] "
          f"tail7_rge2={sum(1 for x in tr if x >= 2)}/{len(tr)} | SS_T_days={ss_m['n_T']}/{ss_m['n_panel']} "
          f"SS_states={ss_m['states']} SS_r_med={f4(ss_m['r_med'])} SS_r_range=[{f4(ss_m['r_min'])},{f4(ss_m['r_max'])}] "
          f"SS_rge2={ss_m['ge2']}/{ss_m['n_T']}")

# L后原始行总核: 每只L后parquet行数/状态/amount>0行数 (全程, 非仅F10)
for c in TAIL7 + [SS]:
    after = [(dt, v) for (cd, dt), v in pq_rows.items() if cd == c and dt > S[c]['last']]
    after.sort()
    print(f"AFTER_L {c} {S[c]['name']} L={S[c]['last']} parquet_rows_after_L={len(after)} "
          f"tradestatus0={sum(1 for _, v in after if v[2] == 0)} tradestatus1={sum(1 for _, v in after if v[2] == 1)} "
          f"amount_pos={sum(1 for _, v in after if v[1] is not None and math.isfinite(v[1]) and v[1] > 0)} "
          f"amount_zero={sum(1 for _, v in after if v[1] == 0)} "
          f"amount_nan={sum(1 for _, v in after if v[1] is None or not math.isfinite(v[1]))} "
          f"close_all_eq_lastclose={all(abs(v[0] - S[c]['last_close']) < 0.005 for _, v in after) if after else 'na'} "
          f"last_parquet_date={after[-1][0] if after else 'na'}")

print(f"COMPARE F10_vs_Q tail7_F10_T={nT}/70 r_med_Tonly={statistics.median(pool_rs):.4f} rge2={sum(1 for x in pool_rs if x >= 2)}/{nT} | "
      f"SS_F10_T={ss_f10['n_T']}/10 states={ss_f10['states']} r_med={f4(ss_f10['r_med'])} rge2={ss_f10['ge2']}/{ss_f10['n_T']} | "
      f"SS_Q_k7_16_T={ss_q['n_T']}/10 states={ss_q['states']} r_med={f4(ss_q['r_med'])} "
      f"r_range=[{f4(ss_q['r_min'])},{f4(ss_q['r_max'])}] rge2={ss_q['ge2']}/{ss_q['n_T']} | "
      f"tail7_T_in_Q_k7_16=0/70_by_event_table")

# 锚点复现(2069)与本项断言
ck('last_dates_match', all(S[c]['last'] == EXP_LAST[c] for c in EXP_LAST))
ck('tail7_peak_off_sorted_-3_-2_-2_-1_0_0_0',
   sorted(S[c]['peak_off'] for c in TAIL7) == [-3, -2, -2, -1, 0, 0, 0] and len(TAIL7) == 7)
ck('anchor_shoushang_peak8.0832_off-29', f"{S[SS]['peak_r']:.4f}" == '8.0832' and S[SS]['peak_off'] == -29)
ck('SS_Q_10T_all_r_lt2_rmed1.2687', ss_q['n_T'] == 10 and ss_q['ge2'] == 0
   and f"{ss_q['r_med']:.4f}" == '1.2687')
ck('tail7_F10_T8_S60_A2', (nT, nS, nA) == (8, 60, 2))
ck('tail7_F10_all8_rge2_rmed8.2583', all(x >= 2 for x in pool_rs)
   and f"{statistics.median(pool_rs):.4f}" == '8.2583')
ck('tail7_per_stock_T_sorted_0_0_0_1_2_2_3',
   sorted(tail_f10[c]['n_T'] for c in TAIL7) == [0, 0, 0, 1, 2, 2, 3])
ck('SS_F10_states_TTTTSTTTT_T9', ss_f10['states'] == 'TTTTSTTTTT' and ss_f10['n_T'] == 9)
print(f"CHECKS {sum(v for _, v in checks)}/{len(checks)} trials=0")
assert all(v for _, v in checks)
print('2074 DONE')
