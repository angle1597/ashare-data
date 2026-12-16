#!/usr/bin/env python3
"""5220 632 announcement-source staleness audit (cont. 5216). Record only, formal_pass=0.
Scans local filesystem only: classified announcement CSVs (the 632 source), raw parquet
snapshots, the local ann crawler output/log, and crawler/classifier scripts' existence.
No network, no crawling, no 403/429 bypass, no registration. Parquet contents that cannot
be read in this env (no pyarrow/fastparquet) are reported unverified, never guessed."""
import glob, os, re, datetime as dt
import pandas as pd

WS = '/home/hatch/workspace'
ASOF = dt.date(2026, 12, 16)   # audit date (5216 anchor; latest local daily-bar date)
ANN = f'{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'

def mtime(p):
    return dt.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')

def gap(dstr):
    return (ASOF - dt.date.fromisoformat(dstr)).days

# ---------- 1. classified CSVs: the actual 632 contract/increase source ----------
rows = []
for fn in sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv')):
    d = pd.read_csv(fn, usecols=['code', 'signal_date', 'category', 'stage', 'title'],
                    dtype={'code': str})
    d['signal_date'] = d.signal_date.astype(str).str[:10]
    rows.append(d)
    print(f'CLASSIFIED {fn} rows={len(d)} signal_date {d.signal_date.min()}..{d.signal_date.max()} '
          f'size={os.path.getsize(fn)} mtime={mtime(fn)}')
a = pd.concat(rows, ignore_index=True)
print(f'CLASSIFIED total_rows={len(a)} signal_date_max={a.signal_date.max()} '
      f'gap_days_vs_asof={gap(a.signal_date.max())}')
for cat in sorted(a.category.dropna().unique()):
    s = a[a.category == cat]
    print(f'CLASSIFIED category={cat} rows={len(s)} signal_date_max={s.signal_date.max()} '
          f'gap_days={gap(s.signal_date.max())} rows_after_2026-11-30={int((s.signal_date > "2026-11-30").sum())}')
# 632-relevant subsets (frozen definitions, same as 5216)
prior = a[(a.category == 'contract') & (a.title.str.contains('中标', na=False)) &
          (~a.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
trig = a[(a.category == 'increase') & (a.stage == 'plan') &
         (~a.title.str.contains('终止|取消', na=False))]
print(f'632_SUBSET contract_zhongbiao rows={len(prior)} max={prior.signal_date.max()} gap_days={gap(prior.signal_date.max())}')
print(f'632_SUBSET increase_plan rows={len(trig)} max={trig.signal_date.max()} gap_days={gap(trig.signal_date.max())}')
cov = f'{ANN}/classified/coverage_by_month.csv'
if os.path.exists(cov):
    c = pd.read_csv(cov)
    print(f'COVERAGE {cov} rows={len(c)} last_month_row={c.tail(1).to_dict("records")} mtime={mtime(cov)}')
dec = glob.glob(f'{ANN}/classified/ann_classified_202612*')
print(f'CLASSIFIED 202612_files={dec}  (empty => December never classified into the 632 source)')

# ---------- 2. raw announcement snapshots (parquet: existence/mtime only if unreadable) ----------
try:
    import pyarrow  # noqa: F401
    HAVE_PARQUET = True
except ImportError:
    HAVE_PARQUET = False
print(f'\nPARQUET_ENGINE pyarrow_available={HAVE_PARQUET}')
raw_files = sorted(glob.glob(f'{ANN}/data_raw*/ann_raw_2026*.parquet'))
for fn in raw_files:
    line = f'RAW {fn} size={os.path.getsize(fn)} mtime={mtime(fn)}'
    if HAVE_PARQUET:
        d = pd.read_parquet(fn)
        date_cols = [c for c in d.columns if 'date' in c.lower() or 'time' in c.lower()]
        line += f' rows={len(d)} date_max=' + ','.join(f'{c}:{d[c].max()}' for c in date_cols)
    else:
        line += ' rows=unverified(no parquet engine) date_max=unverified'
    print(line)
print(f'RAW 202612_files={glob.glob(f"{ANN}/data_raw*/ann_raw_202612*.parquet")}')

# ---------- 3. local incremental crawler output (.crawl-tmp) + its logs ----------
inc = f'{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet'
print(f'\nINCREMENTAL file={inc} exists={os.path.exists(inc)}', end='')
if os.path.exists(inc):
    print(f' size={os.path.getsize(inc)} mtime={mtime(inc)} rows=unverified(no parquet engine)')
else:
    print()
for log in sorted(glob.glob(f'{WS}/.crawl-tmp/run/ann.2026-12-*.log')):
    txt = open(log, errors='replace').read()
    dates = re.findall(r'^(2026-12-\d\d) (\d+)$', txt, re.M)
    rows_m = re.findall(r'ann_202612\.parquet: (\d+) rows', txt)
    print(f'INCREMENTAL_LOG {log} mtime={mtime(log)} notice_date_counts={dates} '
          f'parquet_rows_claimed={rows_m} skip_publish={"skip publish" in txt}')

# ---------- 4. crawler / classifier scripts: existence only (not run, no network) ----------
scripts = [
    f'{WS}/ashare-data/crawl/ann.py',
    f'{WS}/ashare-data/research/crawl_draft/ann.py',
    f'{WS}/ashare-data/.github/workflows/crawl-ann.yml',
    f'{WS}/ashare-data/.github/workflows/backfill-ann.yml',
    f'{ANN}/classify.py',
    f'{ANN}/backfill.py',
    f'{ANN}/fill_missing.py',
    f'{WS}/custom-skills/ashare_announcement_search/SKILL.md',
]
for s in scripts:
    if os.path.exists(s):
        txt = open(s, errors='replace').read()
        print(f'SCRIPT {s} exists=True size={os.path.getsize(s)} mtime={mtime(s)} '
              f'has_contract_kw={"contract" in txt or "中标" in txt} '
              f'has_increase_kw={"increase" in txt or "增持" in txt}')
    else:
        print(f'SCRIPT {s} exists=False')
cls = open(f'{ANN}/classify.py', errors='replace').read()
print(f'CLASSIFY reads_data_raw_parquet={"data_raw" in cls} '
      f'trading_calendar_end_2026-12-08={"2026-12-08" in cls} '
      f'(calendar from cache_full5_v2.npz; signal_date beyond it unverified)')

print(f'\nSUMMARY formal_pass=0 asof={ASOF} '
      f'contract_max={a[a.category=="contract"].signal_date.max()} '
      f'increase_max={a[a.category=="increase"].signal_date.max()} '
      f'gap_days={gap("2026-11-30")} classified_202612=absent '
      f'incremental_raw_dec=present_unclassified_contents_unverified paper_632=0/30 HOLD')
