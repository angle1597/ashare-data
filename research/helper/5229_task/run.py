#!/usr/bin/env python3
"""5229 classify four must-fix items: fix-path & risk audit (cont. 5224). Record only, formal_pass=0.
Verifies current state of (1) ei_time NaN crash, (2) dual-source dedup, (3) ym filename slice,
(4) finalize yearly/monthly double-count; simulates each fix path in memory only.
No source edits, no classification writes, no crawling, no network, no repo push.
Re-execs with existing 04-ann/.venv python if system python lacks pyarrow (no install)."""
import os, sys, glob, re, ast, json, datetime as dt

WS = '/home/hatch/workspace'
ANN = f'{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
VENV_PY = f'{ANN}/.venv/bin/python'
try:
    import pyarrow  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False
print(f'ENGINE current_python={sys.executable} pyarrow_available={HAVE}', flush=True)
if not HAVE and os.environ.get('TASK5229_REEXEC') != '1' and os.path.exists(VENV_PY):
    print(f'ENGINE reexec_with_existing_venv={VENV_PY} (no install, no network)', flush=True)
    os.environ['TASK5229_REEXEC'] = '1'
    os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)])
if not HAVE:
    print('SUMMARY formal_pass=0 parquet_unreadable_no_engine_found'); sys.exit(0)

import numpy as np
import pandas as pd
import pyarrow
import pyarrow.parquet as pq
print(f'ENGINE pyarrow={pyarrow.__version__} pandas={pd.__version__} numpy={np.__version__}')

cls_src = open(f'{ANN}/classify.py', errors='replace').read()
fin_src = open(f'{ANN}/finalize.py', errors='replace').read()
ann_src = open(f'{WS}/ashare-data/crawl/ann.py', errors='replace').read()
dec_path = f'{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet'
df = pd.read_parquet(dec_path)
print(f'DEC rows={len(df)} source={df.source.value_counts().to_dict()} '
      f'notice={df.notice_date.min()}..{df.notice_date.max()}')

# extract classify match()/has() by AST only (no import: import would load calendar + makedirs)
tree = ast.parse(cls_src)
ns = {'re': re}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ('has', 'match'):
        exec(compile(ast.Module(body=[node], type_ignores=[]), 'classify.py', 'exec'), ns)
match = ns['match']

# ---------- Fix 1: ei_time NaN ----------
print('\n== FIX1 ei_time NaN ==')
for src, g in df.groupby('source'):
    print(f'FIX1 source={src} rows={len(g)} ei_time_null={int(g.ei_time.isna().sum())} '
          f'display_time_null={int(g.display_time.isna().sum())} '
          f'notice_date_null={int(g.notice_date.isna().sum())} title_null={int(g.title.isna().sum())} '
          f'type_name_null={int(g.type_name.isna().sum())} name_null={int(g.name.isna().sum())}')
print(f'FIX1 ann_py_cninfo_ei_time_none={"ei_time=None" in ann_src} '
      f'ann_py_em_ei_time_from_eiTime={"ei_time=a.get(" in ann_src} '
      f'classify_parse_ts_line_present={"(row.get(col) or " in cls_src}')
# verbatim crash reproduction, count rows that would crash (ei_time NaN float is truthy)
def parse_ts_exact(row):
    for col in ("ei_time", "display_time"):
        v = (row.get(col) or "").strip()
        if v:
            v = v.replace("T", " ")
            m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
            if m: return f"{m.group(1)} {m.group(2)}", col
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m: return f"{m.group(1)} 15:00:00", col + "_date_only"
    nd = (row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date_only") if nd else ("", "missing")
crash = ok = 0; first_crash_idx = None
for i, (_, r) in enumerate(df.iterrows()):
    try:
        parse_ts_exact(r); ok += 1
    except AttributeError:
        crash += 1
        if first_crash_idx is None: first_crash_idx = i
print(f'FIX1 exact_parse_ts ok={ok} crash_rows={crash} first_crash_row_index={first_crash_idx} '
      f'(classify iterates file order; first cninfo row kills whole run, no partial month written '
      f'because to_parquet is after the row loop)')
# guarded variant simulation: pd.isna guard -> fallback display_time
def parse_ts_guarded(row):
    for col in ("ei_time", "display_time"):
        raw = row.get(col)
        v = '' if raw is None or (isinstance(raw, float) and np.isnan(raw)) else str(raw).strip()
        if v:
            v = v.replace("T", " ")
            m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
            if m: return f"{m.group(1)} {m.group(2)}", col
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m: return f"{m.group(1)} 15:00:00", col + "_date_only"
    nd = str(row.get("notice_date") or "")[:10]
    return (f"{nd} 15:00:00", "notice_date_only") if nd and nd != 'nan' else ("", "missing")
tq = pd.Series([parse_ts_guarded(r)[1] for _, r in df.iterrows()])
print(f'FIX1 guarded_parse_ts time_quality={tq.value_counts().to_dict()} missing={int((tq=="missing").sum())} '
      f'(cninfo rows fall back to display_time, which is 0-null; em rows unchanged ei_time)')
# other NaN surfaces in classify main loop
print(f'FIX1 other_nan_surfaces title_null_total={int(df.title.isna().sum())} '
      f'notice_date_null_total={int(df.notice_date.isna().sum())} '
      f'announce_date_slice_on_nan_would_crash=unverified_not_present_in_dec_file '
      f'match_str_nan_becomes_literal_nan_no_crash=True')
# historical raw ei_time null check (2026 months, metadata+column read)
hist = []
for f in sorted(glob.glob(f'{ANN}/data_raw/ann_raw_2026*.parquet')):
    g = pd.read_parquet(f, columns=['source', 'ei_time', 'notice_date'])
    hist.append((os.path.basename(f), len(g), g.source.unique().tolist(),
                 int(g.ei_time.isna().sum()), str(g.notice_date.min()), str(g.notice_date.max())))
for h in hist: print(f'FIX1 hist2026 file={h[0]} rows={h[1]} sources={h[2]} ei_time_null={h[3]} notice={h[4]}..{h[5]}')

# ---------- Fix 2: dual-source dedup ----------
print('\n== FIX2 dual-source dedup ==')
def norm_title(r):
    s = re.sub(r'^\d{6}[:：]', '', str(r.title))
    if ':' in s[:30] or '：' in s[:30]:
        s = re.split(r'[:：]', s, maxsplit=1)[-1]
    return s.strip()
df['nt'] = df.apply(norm_title, axis=1)
cats = [match(str(r.title or ''), str(r.type_name or ''))[0] for _, r in df.iterrows()]
df['cat'] = cats
cl = df[df.cat.notna()].copy()
print(f'FIX2 classify_match_sim all_rows_classified={len(cl)} by_source={cl.source.value_counts().to_dict()} '
      f'by_category={cl.cat.value_counts().to_dict()}')
for cat in ('contract', 'increase'):
    g = cl[cl.cat == cat]
    print(f'FIX2 cat={cat} rows={len(g)} by_source={g.source.value_counts().to_dict()}')
print(f'FIX2 classify_existing_dedup art_code+code_dup_in_classified={int(cl.duplicated(["art_code","code"]).sum())} '
      f'(existing drop_duplicates removes nothing cross-source)')
# Option A: em-only (historical calibre)
em = df[df.source == 'em']; cn = df[df.source == 'cninfo']
em_keys = set(zip(em.code, em.nt, em.notice_date)); cn_keys = set(zip(cn.code, cn.nt, cn.notice_date))
print(f'FIX2 optionA_em_only keep_rows={len(em)} classified={int((em.cat.notna()).sum())} '
      f'contract={int((em.cat=="contract").sum())} increase={int((em.cat=="increase").sum())} '
      f'cninfo_only_normkeys_not_in_em={len(cn_keys - em_keys)} em_only_normkeys_not_in_cninfo={len(em_keys - cn_keys)} '
      f'shared_normkeys={len(em_keys & cn_keys)}')
cl_em_keys = set(zip(cl[cl.source=="em"].code, cl[cl.source=="em"].nt, cl[cl.source=="em"].notice_date))
cl_cn_keys = set(zip(cl[cl.source=="cninfo"].code, cl[cl.source=="cninfo"].nt, cl[cl.source=="cninfo"].notice_date))
print(f'FIX2 optionA_classified_loss cninfo_classified_normkeys_absent_from_em={len(cl_cn_keys - cl_em_keys)} '
      f'(announcements em missed that em-only would drop; norm-title key is approximate)')
# Option B: cross-source dedup code+normtitle+notice_date, em priority
d = df.sort_values('source', ascending=True)  # cninfo < em alphabetically; use explicit priority below
df['prio'] = (df.source != 'em').astype(int)
ded = df.sort_values(['prio']).drop_duplicates(['code', 'nt', 'notice_date'], keep='first')
ded_cl = ded[ded.cat.notna()]
print(f'FIX2 optionB_cross_source_dedup keep_rows={len(ded)} removed={len(df)-len(ded)} '
      f'kept_by_source={ded.source.value_counts().to_dict()} classified={len(ded_cl)} '
      f'contract={int((ded_cl.cat=="contract").sum())} increase={int((ded_cl.cat=="increase").sum())}')
# Option C: keep both (status quo after fix1 only)
print(f'FIX2 optionC_keep_both classified={len(cl)} inflation_vs_em_only={len(cl)/max(int((em.cat.notna()).sum()),1):.3f}x '
      f'contract_inflation={int((cl.cat=="contract").sum())/max(int((em.cat=="contract").sum()),1):.3f}x')
# norm-title key quality: same code+nt+date but different raw titles within em (false-merge risk)
em_dup = em[em.duplicated(['code', 'nt', 'notice_date'], keep=False)]
print(f'FIX2 normkey_false_merge_risk em_internal_dup_rows_same_key={len(em_dup)} '
      f'cninfo_internal_dup_rows_same_key={len(cn[cn.duplicated(["code","nt","notice_date"], keep=False)])} '
      f'(same-day repeat announcements with identical normalised title would merge under option B)')

# ---------- Fix 3: ym slice / path ----------
print('\n== FIX3 ym slice / path ==')
raw_files = sorted(glob.glob(f'{ANN}/data_raw/ann_raw_*.parquet'))
print(f'FIX3 data_raw_month_files={len(raw_files)} first={os.path.basename(raw_files[0])} '
      f'last={os.path.basename(raw_files[-1])} dec202612_present={any("202612" in os.path.basename(f) for f in raw_files)}')
for name in ('ann_202612.parquet', 'ann_raw_202612.parquet'):
    print(f'FIX3 basename={name} slice_8_14={name[8:14]!r} '
          f'output_would_be=ann_classified_{name[8:14]}.parquet coverage_year_month={name[8:14]!r}')
print(f'FIX3 classify_glob_relative=data_raw/ann_raw_*.parquet cwd_must_be=04-ann '
      f'no_argv_single_month_option={"sys.argv" in cls_src} '
      f'rerun_scope=all_{len(raw_files)}_months_plus_dec_overwrites_all_monthly_classified_and_coverage')
cov = pd.read_csv(f'{ANN}/classified/coverage_by_month.csv')
print(f'FIX3 coverage_rows={len(cov)} coverage_last={cov.year_month.iloc[-1]} '
      f'dec_notice_spillover_2026-12-17_rows={int((df.notice_date=="2026-12-17").sum())} '
      f'dec_notice_12-01_to_06_rows={int(df.notice_date.between("2026-12-01","2026-12-06").sum())} '
      f'(renamed file still lacks Dec 1-6; coverage raw_rows would read {len(df)} and hide the gap)')

# ---------- Fix 4: finalize double-count ----------
print('\n== FIX4 finalize double-count ==')
all_cls = sorted(glob.glob(f'{ANN}/classified/ann_classified_*.parquet'))
monthly = [f for f in all_cls if re.search(r'ann_classified_\d{6}\.parquet$', f)]
yearly = [f for f in all_cls if re.search(r'ann_classified_\d{4}\.parquet$', f)]
def nrows(f): return pq.ParquetFile(f).metadata.num_rows
m_rows = sum(nrows(f) for f in monthly); y_rows = sum(nrows(f) for f in yearly)
print(f'FIX4 finalize_glob_files={len(all_cls)} monthly6digit={len(monthly)} yearly4digit={len(yearly)} '
      f'monthly_rows={m_rows} yearly_rows={y_rows} concat_rows_as_is={m_rows+y_rows} '
      f'inflation={(m_rows+y_rows)/m_rows:.3f}x')
for f in yearly:
    y = re.search(r'(\d{4})\.parquet$', f).group(1)
    mm = sum(nrows(x) for x in monthly if f'ann_classified_{y}' in os.path.basename(x))
    print(f'FIX4 year={y} yearly_shard_rows={nrows(f)} monthly_sum_rows={mm} equal={nrows(f)==mm} '
          f'after_one_finalize_rerun_yearly_becomes={mm+nrows(f)}')
print(f'FIX4 compounding each_finalize_rerun_adds_monthly_sum_again '
      f'run1_concat={m_rows+y_rows} run2_concat={m_rows+(m_rows+y_rows)} (yearly shards rewritten inflated, csv too)')
done = set()
for f in glob.glob(f'{ANN}/data_raw*/checkpoint.json'):
    done |= set(json.load(open(f))['done'])
print(f'FIX4 checkpoint_done_days={len(done)} done_min={min(done)} done_max={max(done)} '
      f'finalize_missing_hardcoded_end_2026-11-30={"dt.date(2026,11,30)" in fin_src.replace(" ","")} '
      f'dec2026_days_in_checkpoint={sum(1 for x in done if x.startswith("2026-12"))} '
      f'(extending end-date without Dec checkpoint entries flags every Dec day missing; '
      f'ann.py daily upsert does not write these checkpoints: ann_py_writes_checkpoint={"checkpoint" in ann_src})')
print(f'FIX4 finalize_also_writes_csv_year_shards=True classify_coverage_csv_separate=True')

print(f'\nSUMMARY formal_pass=0 fix1_crash_rows={crash}/{len(df)} guarded_missing=0 '
      f'fix2_classified_all={len(cl)} em_only={int((em.cat.notna()).sum())} dedupB={len(ded_cl)} '
      f'fix3_ym_slice_ann={ "ann_202612.parquet"[8:14]!r} raw_months={len(raw_files)} '
      f'fix4_finalize_concat={m_rows+y_rows}_vs_monthly={m_rows} inflation={(m_rows+y_rows)/m_rows:.3f}x '
      f'audit_only_no_source_edit_no_classification_write paper_632=0/30 HOLD')
