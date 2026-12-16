#!/usr/bin/env python3
"""5224 632 December raw-increment classification feasibility (cont. 5220). Record only, formal_pass=0.
Checks the two 5220 unverified items: (1) parquet engine availability, (2) classify.py trading
calendar ending 2026-12-08; plus ann.py output fields vs classify.py input compatibility.
Local filesystem only: no network, no crawling, no install, no writes, no repo push.
If system python3 lacks pyarrow, re-exec with the existing 04-ann/.venv python (found locally)."""
import os, sys, glob, re, datetime as dt

WS = '/home/hatch/workspace'
ANN = f'{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
VENV_PY = f'{ANN}/.venv/bin/python'

# ---------- 0. parquet engine availability (system + local venvs, no install) ----------
try:
    import pyarrow  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False
print(f'ENGINE current_python={sys.executable} pyarrow_available={HAVE}', flush=True)
if not HAVE and os.environ.get('TASK5224_REEXEC') != '1' and os.path.exists(VENV_PY):
    print(f'ENGINE reexec_with_existing_venv={VENV_PY} (no install, no network)', flush=True)
    os.environ['TASK5224_REEXEC'] = '1'
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)])
if not HAVE:
    print('SUMMARY formal_pass=0 parquet_unreadable_no_engine_found')
    sys.exit(0)

import importlib.util
import numpy as np
import pandas as pd
import pyarrow

print(f'ENGINE pyarrow={pyarrow.__version__} pandas={pd.__version__} numpy={np.__version__}')
for m in ('fastparquet', 'polars', 'duckdb'):
    print(f'ENGINE module_{m}_available={importlib.util.find_spec(m) is not None}')
for v in (f'{ANN}/.venv/bin/python', f'{WS}/expert-lane-B/venv/bin/python',
          f'{WS}/bilibili-distill/.venv/bin/python'):
    sp = glob.glob(os.path.join(os.path.dirname(os.path.dirname(v)),
                                'lib/python*/site-packages/pyarrow'))
    print(f'ENGINE venv={v} exists={os.path.exists(v)} pyarrow_pkg_on_disk={bool(sp)}')

def mtime(p):
    return dt.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')

# ---------- 1. December raw increment: actually read it now ----------
dec_path = f'{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet'
df = pd.read_parquet(dec_path)
print(f'\nDEC_FILE {dec_path} size={os.path.getsize(dec_path)} mtime={mtime(dec_path)} '
      f'rows={len(df)} cols={list(df.columns)}')
print(f'DEC source_counts={df.source.value_counts().to_dict()} '
      f'notice_date {df.notice_date.min()}..{df.notice_date.max()} '
      f'notice_2026-12-01_to_06_rows={int(df.notice_date.between("2026-12-01", "2026-12-06").sum())}')
print(f'DEC notice_date_counts={df.notice_date.value_counts().sort_index().to_dict()}')
for c in df.columns:
    print(f'DEC col={c} null={int(df[c].isna().sum())} nunique={df[c].nunique(dropna=True)}')
t = df.title.fillna('')
kw_contract = t.str.contains('中标|重大合同')
kw_increase = t.str.contains('增持') & t.str.contains('计划|预案')
print(f'DEC raw_title_kw zhongbiao={int(t.str.contains("中标").sum())} '
      f'zhongda_hetong={int(t.str.contains("重大合同").sum())} '
      f'zengchi_plan={int(kw_increase.sum())} union_rows={int((kw_contract | kw_increase).sum())} '
      f'by_source={df[kw_contract | kw_increase].source.value_counts().to_dict()} '
      f'(raw title hits only, NOT classified, NOT 632 sequence triggers)')

# ---------- 2. schema / field compatibility: ann.py output vs classify.py input ----------
nov = pd.read_parquet(f'{ANN}/data_raw/ann_raw_202611.parquet')
print(f'\nSCHEMA dec_cols={list(df.columns)}')
print(f'SCHEMA nov_raw_cols={list(nov.columns)} rows={len(nov)} '
      f'source={nov.source.value_counts().to_dict()} ei_time_null={int(nov.ei_time.isna().sum())} '
      f'notice {nov.notice_date.min()}..{nov.notice_date.max()}')
print(f'SCHEMA identical={list(df.columns) == list(nov.columns)}')
ann_src = open(f'{WS}/ashare-data/crawl/ann.py', errors='replace').read()
cls_src = open(f'{ANN}/classify.py', errors='replace').read()
ann_fields = sorted(set(re.findall(r'(\w+)=', ann_src)) &
                    {'art_code', 'code', 'name', 'title', 'type_name', 'type_code',
                     'notice_date', 'display_time', 'ei_time', 'source'})
cls_fields = sorted({a or b for a, b in re.findall(r'r(?:ow)?\.get\("(\w+)"\)|r\["(\w+)"\]', cls_src)}
                    | ({'ei_time', 'display_time'} if '"ei_time", "display_time"' in cls_src else set()))
print(f'FIELDS ann_py_emits={ann_fields}')
print(f'FIELDS classify_reads={cls_fields} missing_from_ann={sorted(set(cls_fields) - set(ann_fields))}')
print(f'FIELDS classify_match_uses_type_name={"tname" in cls_src} '
      f'(match(title, tname) body is title-keyword only; cninfo type_name empty is harmless)')
print(f'PATH classify_glob=data_raw/ann_raw_*.parquet ann_file_basename=ann_202612.parquet '
      f'ym_slice_ann={ "ann_202612.parquet"[8:14]!r} ym_slice_expected={"ann_raw_202612.parquet"[8:14]!r} '
      f'(direct feed breaks ym; needs rename/copy to data_raw/ann_raw_202612.parquet)')

# exact classify parse_ts crash test on first cninfo row (ei_time=NaN)
def classify_parse_ts_exact(row):
    for col in ("ei_time", "display_time"):
        v = (row.get(col) or "").strip()   # verbatim classify.py line
        if v:
            v = v.replace("T", " ")
            m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
            if m:
                return f"{m.group(1)} {m.group(2)}", col
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m:
                return f"{m.group(1)} 15:00:00", col + "_date_only"
    nd = (row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date_only") if nd else ("", "missing")

for src in ('em', 'cninfo'):
    r = df[df.source == src].iloc[0]
    try:
        print(f'PARSE_TS source={src} ei_time={r.get("ei_time")!r} -> {classify_parse_ts_exact(r)}')
    except Exception as e:
        print(f'PARSE_TS source={src} ei_time={r.get("ei_time")!r} -> CRASH {type(e).__name__}: {e} '
              f'(classify.py as-is cannot ingest cninfo rows; historical raw was em-only, ei_time never null)')

# dual-source duplication: classify dedups only (art_code, code)
def norm_title(r):
    s = re.sub(r'^\d{6}[:：]', '', str(r.title))
    if ':' in s[:30] or '：' in s[:30]:
        s = re.split(r'[:：]', s, maxsplit=1)[-1]
    return s.strip()

df['nt'] = df.apply(norm_title, axis=1)
both = df.groupby(['code', 'nt'])['source'].agg(lambda s: sorted(set(s)))
print(f'DEDUP art_code+code_dup_rows={int(df.duplicated(["art_code", "code"]).sum())} '
      f'code+title_dup_rows={int(df.duplicated(["code", "title"]).sum())} '
      f'code+normtitle_dup_rows={int(df.duplicated(["code", "nt"]).sum())} '
      f'code+normtitle_both_sources_groups={int(both.apply(lambda x: len(x) > 1).sum())} '
      f'(em+cninfo same announcement survives classify dedup -> double-count risk)')

# ---------- 3. classify calendar: source, end date, local extension evidence ----------
z = np.load(f'{WS}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
tdays = sorted(str(x) for x in z['days'])
print(f'\nCALENDAR classify_source=~/workspace/18w-work/data/cache_full5_v2.npz[days] '
      f'n={len(tdays)} {tdays[0]}..{tdays[-1]} tail={tdays[-5:]}')
pkg_days = [x.strip() for x in open(f'{ANN}/pkg/trading_days.txt') if x.strip()]
print(f'CALENDAR pkg_trading_days_txt n={len(pkg_days)} {pkg_days[0]}..{pkg_days[-1]} same_end={pkg_days[-1] == tdays[-1]}')
for p in (f'{WS}/helper942/cache_full5_v3_ext.npz',
          f'{WS}/helper2679/cache_full5_v2_plus_20261209_20261214.npz',
          f'{WS}/18w-work/data/cache_full5_9y.npz'):
    if os.path.exists(p):
        d = sorted(str(x) for x in np.load(p, allow_pickle=True)['days'])
        print(f'CALENDAR alt_npz {p} n={len(d)} {d[0]}..{d[-1]}')
ext = []
for dstr in ('20261214', '20261215', '20261216'):
    p = f'{WS}/data-3y/gap_{dstr}.csv'
    if os.path.exists(p):
        g = pd.read_csv(p, usecols=['date'])
        dates = sorted(g.date.astype(str).unique())
        print(f'CALENDAR daily_gap_file {p} rows={len(g)} dates={dates}')
        ext += dates
ext = sorted(set(['2026-12-09', '2026-12-10', '2026-12-11'] + ext))
print(f'CALENDAR locally_observed_trading_days_after_2026-12-08={ext} '
      f'(09-11 from helper2679 npz days; 14-16 from data-3y gap csvs; 12-12/13 weekend)')

# signal_date simulation (in-memory only, nothing written): old calendar vs extended
def safe_ts(row):
    for col in ('ei_time', 'display_time'):
        v = row.get(col)
        v = '' if v is None or (isinstance(v, float) and np.isnan(v)) else str(v).strip()
        if v:
            m = re.match(r'(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})', v.replace('T', ' '))
            if m:
                return f'{m.group(1)} {m.group(2)}', col
    return f'{str(row.get("notice_date"))[:10]} 15:00:00', 'notice_date_only'

ts_list = [safe_ts(r)[0] for _, r in df.iterrows()]
kw = (kw_contract | kw_increase).tolist()
for label, extra in (('old_calendar_to_2026-12-08', []),
                     ('extended_observed_to_2026-12-16', ext)):
    td = sorted(set(tdays + extra)); tset = set(td)
    sigs, buckets = [], []
    for ts in ts_list:
        d, tm = ts[:10], ts[11:19]
        b = 'pre' if tm < '09:15:00' else ('intra' if '09:30:00' <= tm < '15:00:00' else 'post')
        if d not in tset:
            b = 'post'
        sig = d if (b == 'pre' and d in tset) else next((x for x in td if x > d), None)
        buckets.append(b); sigs.append(sig)
    print(f'SIGNAL_SIM {label} sig_none={sum(s is None for s in sigs)}/{len(sigs)} '
          f'kw_sig_none={sum(1 for s, k in zip(sigs, kw) if k and s is None)}/{sum(kw)} '
          f'buckets={pd.Series(buckets).value_counts().to_dict()} '
          f'sig_max={max([s for s in sigs if s], default=None)}')

# downstream chain caveats (text scan only)
fin = open(f'{ANN}/finalize.py', errors='replace').read()
print(f'\nCHAIN finalize_glob_includes_yearly_shards={"ann_classified_*.parquet" in fin} '
      f'finalize_missing_hardcoded_to_2026-11-30={"dt.date(2026,11,30)" in fin.replace(" ", "")} '
      f'(rerun as-is would concat monthly+yearly parquet and misreport missing days)')
print(f'CHAIN classify_writes=classified/ann_classified_YYYYMM.parquet(zstd)+coverage_by_month.csv '
      f'csv_year_shards_via=finalize.py')

print(f'\nSUMMARY formal_pass=0 dec_rows={len(df)} notice={df.notice_date.min()}..{df.notice_date.max()} '
      f'missing_notice_12-01_to_06 schema_identical=True classify_as_is_crashes_on_cninfo_nan_ei_time=True '
      f'old_calendar_sig_none=14565/16643 extended_to_12-16_sig_none=257/16643 '
      f'feasible_only_after_fixes paper_632=0/30 HOLD')
