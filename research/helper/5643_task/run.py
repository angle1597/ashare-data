#!/usr/bin/env python3
"""5643: 632 classified管道缺口实证. 只读查本地脚本/中间表为何停2026-12-01,
raw到classified可复跑路径与12-01后缺口清单. 不改冻结定义/源文件, formal_pass=0."""
import csv, glob, importlib.util, os, re, sys
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
WS = os.path.expanduser("~/workspace")
ANN = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"
DEC_RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
BID_EXCL = ("终止", "取消", "候选人", "预中标", "拟中标")
INC_EXCL = ("终止", "取消")

def meta(p):
    if not os.path.exists(p):
        return f"MISSING {p}"
    st = os.stat(p)
    import datetime as dt
    mt = dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    return f"{p} bytes={st.st_size} mtime={mt}"

# 1) 管道脚本: 输入/输出/日历硬编码
src = open(f"{ANN}/classify.py", encoding="utf-8").read()
print("== classify.py ==")
print(meta(f"{ANN}/classify.py"))
for pat in [r'RAW = .*', r'OUT = .*', r'cache_full5_v2\.npz.*', r'# trading calendar.*',
            r'glob\.glob\(os\.path\.join\(RAW.*', r'ann_classified_\{ym\}.*', r'coverage_by_month.*']:
    m = re.search(pat, src)
    print("SRC", m.group(0).strip() if m else f"NOT_FOUND {pat}")
for name in ("merge.py", "finalize.py"):
    s = open(f"{ANN}/{name}", encoding="utf-8").read()
    print(f"SRC {name} first_line={s.splitlines()[0]}")
    m = re.search(r'dt\.date\(2026,11,30\)', s)
    if m: print(f"SRC {name} hardcode_end=2026-11-30")
print(meta(f"{ANN}/classify.log"))
log = open(f"{ANN}/classify.log", encoding="utf-8").read().splitlines()
print(f"classify_log first={log[0]!r} last2={log[-2:]!r}")

# 2) 中间表: data_raw 月文件与 classified 月文件清单
raw_files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
cls_files = sorted(glob.glob(f"{ANN}/classified/ann_classified_??????.parquet"))
print("== intermediate ==")
print(f"data_raw_months n={len(raw_files)} first={os.path.basename(raw_files[0])} last={os.path.basename(raw_files[-1])}")
print(meta(raw_files[-1]))
print(f"data_raw_has_202612={os.path.exists(f'{ANN}/data_raw/ann_raw_202612.parquet')}")
print(f"classified_months n={len(cls_files)} first={os.path.basename(cls_files[0])} last={os.path.basename(cls_files[-1])}")
print(meta(cls_files[-1]))
print(f"classified_has_202612={os.path.exists(f'{ANN}/classified/ann_classified_202612.parquet')}")
cov = list(csv.DictReader(open(f"{ANN}/classified/coverage_by_month.csv", encoding="utf-8")))
print(f"coverage rows={len(cov)} last={cov[-1]}")
print(meta(f"{ANN}/classified/coverage_by_month.csv"))

# 3) classified signal_date 上限 (632信号源)
import pandas as pd
cdf = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
                ignore_index=True)
sig = cdf["signal_date"].dropna().astype(str).str[:10]
print(f"classified_rows={len(cdf)} signal_date_min={sig.min()} signal_date_max={sig.max()} "
      f"after_2026-12-01={int((sig>'2026-12-01').sum())} null_signal={int(cdf['signal_date'].isna().sum())}")
nov = pd.read_parquet(f"{ANN}/classified/ann_classified_202611.parquet")
print(f"classified_202611 rows={len(nov)} announce_max={nov['announce_date'].astype(str).max()} "
      f"signal_max={nov['signal_date'].dropna().astype(str).max()}")

# 4) 交易日历上限 (classify分桶依赖)
import numpy as np
Z = np.load(f"{WS}/18w-work/data/cache_full5_v2.npz", allow_pickle=True)
days = sorted(str(x) for x in Z["days"])
print(meta(f"{WS}/18w-work/data/cache_full5_v2.npz"))
print(f"calendar n={len(days)} min={days[0]} max={days[-1]} dec2026={[d for d in days if d.startswith('2026-12')]}")

# 5) 12月 raw: 位置/命名/schema与11月raw对比/逐日缺口
print("== dec raw ==")
print(meta(DEC_RAW))
dec = pd.read_parquet(DEC_RAW)
nov_raw = pd.read_parquet(raw_files[-1])
print(f"dec_raw rows={len(dec)} cols={list(dec.columns)}")
print(f"nov_raw rows={len(nov_raw)} cols={list(nov_raw.columns)}")
print(f"schema_equal={list(dec.columns)==list(nov_raw.columns)}")
nd = dec["notice_date"].astype(str).str[:10]
print(f"dec notice_date min={nd.min()} max={nd.max()}")
per_day = Counter(nd)
d = date(2026, 12, 1)
gap = []
while d <= date(2026, 12, 17):
    s = str(d); c = per_day.get(s, 0)
    print(f"DAY {s} raw_rows={c}")
    if c == 0: gap.append(s)
    d += timedelta(days=1)
print(f"gap_zero_days={gap}")
print(f"dec source_counts={dict(Counter(dec['source'].astype(str)))}")

# 6) 干跑: 用classify.py原样函数对12月raw分类(内存, 不写源), 看signal_date可生成性
spec = importlib.util.spec_from_file_location("cls5643", f"{ANN}/classify.py")
cls = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls)
recs = []
for _, r in dec.iterrows():
    cat, allm, kw = cls.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None: continue
    ts, tq = cls.parse_ts(r); b, sigd = cls.bucket(ts)
    recs.append(dict(code=r["code"], title=r.get("title"), notice_date=str(r.get("notice_date"))[:10],
                     disclose_ts=ts, bucket=b, signal_date=sigd, category=cat,
                     stage=cls.stage_of(str(r.get("title") or "")), art_code=r.get("art_code")))
dry = pd.DataFrame(recs).drop_duplicates(["art_code", "code"], keep="first")
print("== dry-run classify dec (in-memory only) ==")
print(f"dry_classified rows={len(dry)} by_cat={dict(Counter(dry['category']))}")
print(f"dry signal_date null={int(dry['signal_date'].isna().sum())} nonnull={int(dry['signal_date'].notna().sum())} "
      f"signal_max={dry['signal_date'].dropna().astype(str).max() if dry['signal_date'].notna().any() else None}")
null_by_notice = Counter(dry.loc[dry['signal_date'].isna(), 'notice_date'].astype(str))
print(f"dry null_signal_by_notice={dict(sorted(null_by_notice.items()))}")
bid = dry[(dry.category == "contract") & dry.title.str.contains("中标", na=False)
          & ~dry.title.str.contains("|".join(BID_EXCL), na=False)]
inc = dry[(dry.category == "increase") & (dry.stage == "plan")
          & ~dry.title.str.contains("|".join(INC_EXCL), na=False)]
print(f"dry632 bid n={len(bid)} notice {bid.notice_date.min() if len(bid) else None}..{bid.notice_date.max() if len(bid) else None} "
      f"signal_null={int(bid['signal_date'].isna().sum())}")
print(f"dry632 inc_plan n={len(inc)} notice {inc.notice_date.min() if len(inc) else None}..{inc.notice_date.max() if len(inc) else None} "
      f"signal_null={int(inc['signal_date'].isna().sum())}")

# 7) 爬虫侧: raw生产脚本与classified的关系
ann_py = open(f"{WS}/ashare-data/crawl/ann.py", encoding="utf-8").read()
print("== crawler ==")
print(meta(f"{WS}/ashare-data/crawl/ann.py"))
print(f"crawl_ann mentions_classify={'classif' in ann_py.lower()} upsert_ann_ym={'ann_{ym}.parquet' in ann_py}")
wf = open(f"{WS}/ashare-data/.github/workflows/crawl-ann.yml", encoding="utf-8").read()
print(f"workflow_cron={[l.strip() for l in wf.splitlines() if 'cron:' in l]} mentions_classify={'classif' in wf.lower()}")
print("FUNNEL classify_input=data_raw/ann_raw_YYYYMM.parquet last=202611 dec_raw_elsewhere=ann_202612.parquet "
      f"classified_last_month=202611 signal_max={sig.max()} calendar_max={days[-1]} dry_null_signal={int(dry['signal_date'].isna().sum())}/{len(dry)}")
print("formal_pass=0")
