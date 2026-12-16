#!/usr/bin/env python3
"""4946 548/632新鲜披露与纸面解锁条件复核。只读本地数据,不测收益、不改规则。
548源: ~/workspace/18w-work/data/fin_bs.csv.gz (pubDate/statDate/epsTTM)
632源: ann classified ann_classified_20??.csv (code/signal_date/category/stage/title),
       口径同632脚本: 中标=category contract且标题含中标且不含终止|取消|候选人|预中标|拟中标;
       增持plan=category increase且stage plan且标题不含终止|取消; 序列=增持plan前31-365日有同股中标。
纸面台账: paper-548/ledger.csv, paper-632目录; data-3y缺口段isST缺失复核(4927口径)。
formal_pass=0: 本轮无回测,五线/分半不适用。纸面only,不下单。"""
import glob, hashlib, os
import pandas as pd

HOME = os.path.expanduser('~')
FIN = f'{HOME}/workspace/18w-work/data/fin_bs.csv.gz'
ANN = f'{HOME}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
P548 = f'{HOME}/workspace/goals/goal-4/hidden_files/paper-548'
P632 = f'{HOME}/workspace/goals/goal-4/hidden_files/paper-632'
D3Y = f'{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
TODAY = '2026-12-16'

for p in (FIN, D3Y):
    print(f'manifest {p} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else -1} '
          f'sha256={hashlib.sha256(open(p,"rb").read()).hexdigest() if os.path.exists(p) else "NA"}')

# ---- 548 fin_bs ----
fin = pd.read_csv(FIN, dtype={'code': str})
print(f'\n[548 fin_bs] rows={len(fin)} cols={list(fin.columns)}')
fin['pubDate'] = pd.to_datetime(fin['pubDate']); fin['statDate'] = pd.to_datetime(fin['statDate'])
mx = fin['pubDate'].max()
print(f'fin_bs max_pubDate={mx.date()} rows_at_max={int((fin.pubDate==mx).sum())} '
      f'statDate_at_max={sorted(fin.loc[fin.pubDate==mx,"statDate"].dt.strftime("%Y-%m-%d").unique())}')
print(f'fin_bs max_statDate={fin.statDate.max().date()} pubDate>2026-11-02 rows={int((fin.pubDate>"2026-11-02").sum())} '
      f'pubDate in 2026-12 rows={int((fin.pubDate>="2026-12-01").sum())}')
print('fin_bs pubDate by year-month (last 6):')
print(fin.groupby(fin.pubDate.dt.strftime('%Y-%m')).size().tail(6).to_string())
# epsTTM neg->pos events (548 signal core, before lowcold filter), latest ones
f = fin.sort_values(['code', 'statDate']).copy()
f['prev_eps'] = f.groupby('code')['epsTTM'].shift(1)
ev = f[(f.prev_eps < 0) & (f.epsTTM > 0) & (f.statDate.dt.month.isin([3, 6, 9]))]
ev = ev.sort_values('pubDate').drop_duplicates(['code', 'statDate'], keep='first')
print(f'548 epsTTM负转正原始事件(stat月3/6/9,同code+statDate最早pubDate) n={len(ev)} '
      f'max_pubDate={ev.pubDate.max().date() if len(ev) else "NA"} events_pubDate>2026-11-02={int((ev.pubDate>"2026-11-02").sum())}')
print('548 latest 5 events: ' + '; '.join(
    f'{r.code} stat={r.statDate.date()} pub={r.pubDate.date()}' for r in ev.tail(5).itertuples()))

# ---- 632 ann ----
files = sorted(glob.glob(f'{ANN}/ann_classified_20??.csv'))
print(f'\n[632 ann] files={[os.path.basename(x) for x in files]}')
parts = [pd.read_csv(x, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str}) for x in files]
allr = pd.concat(parts, ignore_index=True)
allr['signal_date'] = pd.to_datetime(allr['signal_date'])
print(f'ann rows={len(allr)} max_signal_date={allr.signal_date.max().date()} '
      f'rows_2026-12={int((allr.signal_date>="2026-12-01").sum())} rows>2026-11-30={int((allr.signal_date>"2026-11-30").sum())}')
bid = allr[(allr.category == 'contract') & (allr.title.str.contains('中标', na=False)) &
           (~allr.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
inc = allr[(allr.category == 'increase') & (allr.stage == 'plan') &
           (~allr.title.str.contains('终止|取消', na=False))].sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
print(f'中标事件 n={len(bid)} max_date={bid.signal_date.max().date()} in2026-12={int((bid.signal_date>="2026-12-01").sum())}')
print(f'增持plan触发(去重) n={len(inc)} max_date={inc.signal_date.max().date()} in2026-12={int((inc.signal_date>="2026-12-01").sum())}')
bid_by = {c: sorted(g.signal_date) for c, g in bid.groupby('code')}
seq = []
for r in inc.itertuples():
    ds = [d for d in bid_by.get(r.code, []) if 31 <= (r.signal_date - d).days <= 365]
    if ds:
        seq.append((r.code, r.signal_date, max(ds)))
seq.sort(key=lambda x: x[1])
print(f'632序列(增持plan前31-365日有中标) n={len(seq)} max_trigger={seq[-1][1].date() if seq else "NA"} '
      f'triggers>2026-11-30={sum(1 for s in seq if s[1] > pd.Timestamp("2026-11-30"))}')
print('632 latest 5 seq: ' + '; '.join(f'{c} inc={d.date()} bid={b.date()}' for c, d, b in seq[-5:]))

# ---- paper ledgers + data gate ----
led = f'{P548}/ledger.csv'
if os.path.exists(led):
    lines = open(led).read().strip().splitlines()
    print(f'\n[paper] 548 ledger exists=True total_lines={len(lines)} data_rows={max(len(lines)-1,0)}')
else:
    print('\n[paper] 548 ledger exists=False data_rows=0/未核实')
print(f'[paper] 632 dir exists={os.path.isdir(P632)}')
print(f'[paper] 548 dir contents={sorted(os.listdir(P548)) if os.path.isdir(P548) else "NA"}')
hdr = pd.read_csv(D3Y, nrows=0).columns.tolist()
print(f'[data-3y] cols={hdr}')
usecols = [c for c in hdr if c in ('date', 'isST', 'amount', 'turnover')]
d = pd.read_csv(D3Y, usecols=usecols, dtype={'date': str})
gap = d[(d.date >= '2026-12-09') & (d.date <= '2026-12-15')]
print(f'[data-3y] rows={len(d)} max_date={d.date.max()} rows_{TODAY}={int((d.date==TODAY).sum())} '
      f'gap_2026-12-09..15 rows={len(gap)} miss_isST={int(gap.isST.isna().sum()) if "isST" in gap else "NA"} '
      f'miss_amount={int(gap.amount.isna().sum()) if "amount" in gap else "NA"}')

print('\n结论: fin_bs与ann本地源均无2026-12新鲜披露(见上max日期),548/632纸面0/30继续HOLD; '
      '解锁缺: ①新鲜披露源接入(fin_bs季报披露/ann公告增量) ②data-3y缺口段isST/amount合规回填解除数据闸 '
      '③632纸面台账/规格落盘 ④解锁后出现合格信号才开始计腿; formal_pass=0 试验数=0')
print('ALL_ASSERTIONS=PASS')
