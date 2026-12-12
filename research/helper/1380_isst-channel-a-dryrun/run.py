#!/usr/bin/env python3
"""1380 isST补数A渠道干跑: 只读本地, 不爬取不联网.
核: daily_bs增量路径存在性/字段isST/21只覆盖/12-09~11 isST是否全空/最近非空值.
21只来源: 1359 isst_21_register.csv (eps sz001234 + W4 20)."""
import csv, gzip, os, re, struct, sys
import numpy as np

HOME = os.path.expanduser('~')
CSV_GZ = f'{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
PARQUET = f'{HOME}/workspace/18w-work/data/daily_bs.parquet'
PKL = f'{HOME}/workspace/18w-work/daily_bs_head.pkl'
NPZ_V2 = f'{HOME}/workspace/18w-work/bs_aligned_v2.npz'
NPZ_9Y = f'{HOME}/workspace/18w-work/bs_aligned_9y.npz'
CODES = [('eps_cold','sz001234'),('w4','sh600127'),('w4','sh600149'),('w4','sh600396'),
 ('w4','sh600682'),('w4','sh600706'),('w4','sh600719'),('w4','sh601086'),('w4','sh603696'),
 ('w4','sh603755'),('w4','sh603991'),('w4','sh605011'),('w4','sz000759'),('w4','sz001219'),
 ('w4','sz001230'),('w4','sz002162'),('w4','sz002432'),('w4','sz002623'),('w4','sz003039'),
 ('w4','sh600818'),('w4','sh603825')]
CODESET = {c for _, c in CODES}
GAP = ['2026-12-09', '2026-12-10', '2026-12-11']

def stat(p):
    if os.path.exists(p):
        return f'EXISTS size={os.path.getsize(p)} mtime={os.path.getmtime(p):.0f}'
    return 'MISSING'

print('== A渠道本地路径盘点 (只读) ==')
for p in [CSV_GZ, PARQUET, PKL, NPZ_V2, NPZ_9Y,
          f'{HOME}/workspace/data-3y/collect_3y.py',
          f'{HOME}/workspace/18w-work/03_align_bs.py']:
    print(f'PATH {p} {stat(p)}')
# 增量爬取脚本存在性: 18w-work/data-3y 顶层 .py 中含 baostock 登录/查询调用者
hits = []
for d in [f'{HOME}/workspace/18w-work', f'{HOME}/workspace/data-3y']:
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.py'):
            try:
                t = open(os.path.join(d, fn), encoding='utf-8', errors='ignore').read()
            except OSError:
                continue
            if 'query_history_k_data' in t or 'bs.login' in t or 'import baostock' in t:
                hits.append(os.path.join(d, fn))
print(f'BAOSTOCK_FETCH_SCRIPTS count={len(hits)} {hits}')
try:
    import pyarrow  # noqa
    print('PARQUET_READER pyarrow=available')
except ImportError:
    print('PARQUET_READER pyarrow=MISSING fastparquet=未核实(本脚本只试pyarrow) -> parquet本体不可直接读, 用同源pkl+footer核')

print()
print('== parquet footer (只读尾部元数据) ==')
sz = os.path.getsize(PARQUET)
with open(PARQUET, 'rb') as f:
    magic_head = f.read(4); f.seek(sz - 8); tail = f.read(8)
    flen = struct.unpack('<I', tail[:4])[0]
    f.seek(sz - 8 - flen); foot = f.read(flen)
strs = [s.decode() for s in re.findall(rb'[ -~]{3,}', foot)]
schema_fields = [s.rstrip('%') for s in strs[:14]]
dates_in_footer = sorted(set(s for s in strs if re.fullmatch(r'20\d\d-\d\d-\d\d', s)))
print(f'PARQUET magic_head={magic_head} magic_tail={tail[4:]} footer_len={flen}')
print(f'PARQUET schema_strings={schema_fields}')
print(f'PARQUET footer_date_strings={dates_in_footer} (row-group统计字符串, 非逐行核实)')

print()
print('== csv.gz 21只覆盖 (流式全表) ==')
per = {c: dict(rows=0, last_nonblank=None, gap={g: 'NO_ROW' for g in GAP}, gap_src={}) for c in CODESET}
total = 0; dmin = dmax = None; gap_blank_all = 0; gap_rows_all = 0; header = None
with gzip.open(CSV_GZ, 'rt', newline='') as f:
    r = csv.DictReader(f); header = r.fieldnames
    for row in r:
        total += 1
        d = row['date']; sym = row['symbol']
        dmin = d if dmin is None or d < dmin else dmin
        dmax = d if dmax is None or d > dmax else dmax
        if d in GAP:
            gap_rows_all += 1
            if row['isST'] == '':
                gap_blank_all += 1
        if sym in CODESET:
            p = per[sym]; p['rows'] += 1
            if row['isST'] != '':
                if p['last_nonblank'] is None or d > p['last_nonblank'][0]:
                    p['last_nonblank'] = (d, row['isST'])
            if d in GAP:
                p['gap'][d] = row['isST'] if row['isST'] != '' else 'BLANK'
                p['gap_src'][d] = row['source']
print(f'CSV header={header}')
print(f'CSV total_rows={total} date_range={dmin}..{dmax} has_isST={"isST" in header}')
print(f'CSV gap_all rows={gap_rows_all} isST_blank={gap_blank_all}')
for line, c in CODES:
    p = per[c]
    print(f'CSV21 {line} {c} rows={p["rows"]} last_nonblank_isST={p["last_nonblank"]} '
          f'gap={[p["gap"][g] for g in GAP]} gap_src={[p["gap_src"].get(g) for g in GAP]}')
n_gap_blank = sum(1 for c in CODESET for g in GAP if per[c]['gap'][g] == 'BLANK')
n_gap_rows = sum(1 for c in CODESET for g in GAP if per[c]['gap'][g] != 'NO_ROW')
print(f'CSV21_SUMMARY codes_in_table={sum(1 for c in CODESET if per[c]["rows"]>0)}/21 '
      f'gap_rows={n_gap_rows}/63 gap_isST_blank={n_gap_blank}/63 '
      f'last_isST_eq1={[c for _,c in CODES if per[c]["last_nonblank"] and per[c]["last_nonblank"][1] in ("1","1.0")]}')

print()
print('== daily_bs_head.pkl (01_gate.py 由 daily_bs.parquet 全量 to_pickle, 同源) ==')
import pandas as pd
df = pd.read_pickle(PKL)
print(f'PKL shape={df.shape} cols={list(df.columns)} has_isST={"isST" in df.columns}')
df['date'] = df['date'].astype(str).str[:10]
df['code_nodot'] = df['code'].astype(str).str.replace('.', '', regex=False)
print(f'PKL date_range={df["date"].min()}..{df["date"].max()} codes={df["code_nodot"].nunique()}')
sub = df[df['code_nodot'].isin(CODESET)]
print(f'PKL21 codes_present={sub["code_nodot"].nunique()}/21 rows={len(sub)}')
for line, c in CODES:
    s = sub[sub['code_nodot'] == c].sort_values('date')
    if len(s) == 0:
        print(f'PKL21 {line} {c} NO_ROWS'); continue
    last = s.iloc[-1]
    gap = {g: ('NO_ROW' if g not in set(s['date']) else
               str(s.loc[s['date'] == g, 'isST'].iloc[0])) for g in GAP}
    nn = s[s['isST'].notna()]
    print(f'PKL21 {line} {c} rows={len(s)} date={s["date"].min()}..{s["date"].max()} '
          f'last_isST={last["isST"]}@{last["date"]} last_nonnull_isST='
          f'{nn.iloc[-1]["isST"] if len(nn) else None}@{nn.iloc[-1]["date"] if len(nn) else None} gap={gap}')
del df, sub

print()
print('== bs_aligned npz (daily_bs 对齐矩阵) ==')
for name, path in [('v2', NPZ_V2), ('9y', NPZ_9Y)]:
    z = np.load(path, allow_pickle=True)
    days = [str(x)[:10] for x in z['days']]; syms = [str(s) for s in z['syms']]
    isst = z['isST']
    present = [c for _, c in CODES if c in syms]
    vals_last = {c: int(isst[-1, syms.index(c)]) for c in present}
    print(f'NPZ_{name} keys={list(z.files)} isST_shape={isst.shape} days={days[0]}..{days[-1]} '
          f'nsyms={len(syms)} codes21_present={len(present)}/21 '
          f'last_day_isST_eq1={[c for c,v in vals_last.items() if v==1]} '
          f'gap_days_in_grid={[g for g in GAP if g in days]}')

print()
print('== 干跑结论计数 ==')
print('DRYRUN A渠道本地存量: csv.gz/parquet/pkl/npz 均存在且含isST字段; '
      '但存量最新isST日期与12-09~11覆盖见上表; 增量抓取脚本存在性见 BAOSTOCK_FETCH_SCRIPTS')
print('DRYRUN 本轮未爬取未联网未改任何数据文件')
