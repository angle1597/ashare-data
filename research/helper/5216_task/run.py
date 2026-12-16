#!/usr/bin/env python3
"""5216 548/632 paper-freeze weekly status (cont. 5192). Record only, no tuning, formal_pass=0.
Reads local snapshots only; counts what is actually in them. Stale source => real-world
new candidates are unverified, not zero."""
import glob, datetime as dt
import pandas as pd

WS = '/home/hatch/workspace'
ASOF = dt.date(2026, 12, 16)          # latest local daily-bar date (verified below)
FREEZE_548 = '2026-12-15'             # topic-qturn-lowcold.md date
FREEZE_632 = '2026-12-15'             # topic-bidincseq-lowcold.md date
WINDOW_END = '2026-11-30'             # both backtests' window end

# ---------- 1. daily bars: latest date + isST/amount gap (actual count) ----------
p = f'{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
df = pd.read_csv(p, usecols=['date', 'symbol', 'close', 'amount', 'isST'], dtype={'symbol': str})
print(f'DAILY file={p}')
print(f'DAILY rows={len(df)} dup_date_symbol={int(df.duplicated(["date","symbol"]).sum())} '
      f'date_min={df.date.min()} date_max={df.date.max()} trading_days={df.date.nunique()}')
g = df.groupby('date').agg(rows=('symbol', 'size'),
                           isST_miss=('isST', lambda s: int(s.isna().sum())),
                           amt_miss=('amount', lambda s: int(s.isna().sum())))
print('DAILY last_10_days:')
print(g.tail(10).to_string())
gap = g[g.isST_miss > 0]
print(f'GAP isST_missing_days={len(gap)} dates={list(gap.index)}')
print(f'GAP isST_missing_rows={int(df.isST.isna().sum())} amount_missing_rows_total={int(df.amount.isna().sum())} '
      f'both_missing={int((df.isST.isna() & df.amount.isna()).sum())}')
sub = df[df.date >= '2026-12-09']
print(f'GAP since_2026-12-09 rows={len(sub)} days={sub.date.nunique()} '
      f'isST_miss={int(sub.isST.isna().sum())} amt_miss={int(sub.amount.isna().sum())} '
      f'isST_miss_frac={sub.isST.isna().mean():.4f}')
last_full = g[g.isST_miss == 0].index.max()
print(f'GAP last_isST_complete_day={last_full} latest_day_rows={int(g.rows.iloc[-1])} '
      f'latest_day_isST_miss={int(g.isST_miss.iloc[-1])}')
assert str(df.date.max()) == ASOF.isoformat()

# ---------- 2. 548 fin_bs: disclosure calendar / candidate exhaustion ----------
fin = pd.read_csv(f'{WS}/18w-work/data/fin_bs.csv.gz', dtype={'code': str})
fin['pubDate'] = pd.to_datetime(fin.pubDate); fin['statDate'] = pd.to_datetime(fin.statDate)
print(f'\nFIN rows={len(fin)} pubDate_max={fin.pubDate.max().date()} statDate_max={fin.statDate.max().date()} '
      f'pubDate_stale_days_vs_asof={(ASOF - fin.pubDate.max().date()).days}')
print('FIN statDate_months_tail:', dict(fin.groupby(fin.statDate.dt.strftime("%Y-%m")).size().tail(6)))
f = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate']).sort_values(
    ['code', 'statDate', 'pubDate']).drop_duplicates(['code', 'statDate'], keep='first')
f['eps_prev'] = f.groupby('code').epsTTM.shift(1)
m = f[(f.statDate.dt.month.isin([3, 6, 9])) & (f.epsTTM > 0) & (f.eps_prev < 0)]  # frozen 548 signal
print(f'548 qturn_raw_total={len(m)} qturn_pubDate_max={m.pubDate.max().date()} '
      f'qturn_2026={int((m.pubDate.dt.year == 2026).sum())} '
      f'by_pub_month_2026={dict(m[m.pubDate.dt.year == 2026].groupby(m.pubDate.dt.strftime("%Y-%m")).size())}')
for d in [WINDOW_END, FREEZE_548, ASOF.isoformat()]:
    print(f'548 fin_rows_pubDate>{d}: {int((fin.pubDate > d).sum())}  qturn_raw_pubDate>{d}: {int((m.pubDate > d).sum())}')
# eligible stat months {3,6,9}: after 2026-09-30 the next eligible statDate is 2027-03-31
print('548 next_eligible_statDate=2027-03-31 (stat months 3/6/9 only; 2026-12-31 annual excluded by frozen rule)')
print('548 paper=0/30 (topic-qturn-lowcold.md; fin_bs frozen, no fresh disclosure source)')

# ---------- 3. 632 announcements: sequence triggers since freeze ----------
ANN = f'{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified'
rows = []
for fn in sorted(glob.glob(f'{ANN}/ann_classified_20??.csv')):
    d = pd.read_csv(fn, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str})
    rows.append(d)
    print(f'\nANN {fn.split("/")[-1]} rows={len(d)} signal_date {d.signal_date.min()}..{d.signal_date.max()}')
a = pd.concat(rows, ignore_index=True)
a['code'] = a.code.astype(str).str.zfill(6); a['signal_date'] = a.signal_date.astype(str).str[:10]
print(f'ANN total={len(a)} signal_date_max={a.signal_date.max()}')
for cat in ['contract', 'increase']:
    s = a[a.category == cat]
    print(f'ANN category={cat} rows={len(s)} max={s.signal_date.max()} stale_days={(ASOF - dt.date.fromisoformat(s.signal_date.max())).days}')
prior = a[(a.category == 'contract') & (a.title.str.contains('中标', na=False)) &
          (~a.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c, sd in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd))
trig = a[(a.category == 'increase') & (a.stage == 'plan') &
         (~a.title.str.contains('终止|取消', na=False))].sort_values(
    ['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = [(r.code, r.signal_date) for r in trig.itertuples()
       if any(31 <= (dt.date.fromisoformat(r.signal_date) - d0).days <= 365
              for d0 in pmap.get(r.code, []))]
keep, last = [], {}
for c, sd in seq:
    d = dt.date.fromisoformat(sd)
    if c not in last or (d - last[c]).days > 180:
        keep.append((c, sd)); last[c] = d
print(f'632 inc_plan_raw={len(trig)} inc_plan_max={trig.signal_date.max()} '
      f'sequence_raw={len(seq)} sequence_dedup180={len(keep)} '
      f'sequence_max={max(sd for _, sd in keep)}')
print('632 sequence_dedup_by_year:',
      dict(pd.Series([sd[:4] for _, sd in keep]).value_counts().sort_index()))
for d in [WINDOW_END, FREEZE_632, ASOF.isoformat()]:
    print(f'632 ann_rows_signal_date>{d}: {int((a.signal_date > d).sum())}  '
          f'inc_plan>{d}: {int((trig.signal_date > d).sum())}  '
          f'sequence_dedup>{d}: {sum(1 for _, sd in keep if sd > d)}')
print('632 paper=0/30 (topic-bidincseq-lowcold.md; 35 buyable in backtest window)')

print('\nSUMMARY formal_pass=0 new_qualified_local_548=0 new_qualified_local_632=0 '
      'real_world_new=unverified_sources_stale paper_548=0/30 paper_632=0/30 HOLD_fail_closed=both')
