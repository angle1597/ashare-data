#!/usr/bin/env python3
"""5650: 5643五步可复跑路径副本干跑验收. 只在临时副本写, 不写源中间表/不改冻结定义.
步骤1回填12-01~06需联网爬取=干跑不执行只验缺口; 步骤3日历延长仅用本地日线实有日期作证,
不以自然日冒充交易日; 12-17/18无日线证据的signal仍为空并明说. formal_pass=0."""
import hashlib, os, shutil, subprocess, sys, tempfile
from collections import Counter
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd
WS = os.path.expanduser("~/workspace")
ANN = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"
DEC_RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
NOV_RAW = f"{ANN}/data_raw/ann_raw_202611.parquet"
NOV_CLS = f"{ANN}/classified/ann_classified_202611.parquet"
BARS = f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
BID_EXCL = ("终止", "取消", "候选人", "预中标", "拟中标"); INC_EXCL = ("终止", "取消")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:16]

src_files = [f"{ANN}/classify.py", NOV_RAW, NOV_CLS, DEC_RAW]
before = {p: sha(p) for p in src_files}
print("== source hashes before =="); [print(p, v) for p, v in before.items()]

dec = pd.read_parquet(DEC_RAW); nov_raw = pd.read_parquet(NOV_RAW)
print("== step1 backfill gap check (dry-run: no crawl executed) ==")
nd = dec["notice_date"].astype(str).str[:10]
for d in [f"2026-12-0{i}" for i in range(1, 8)]:
    print(f"DAY {d} raw_rows={int((nd==d).sum())}")
print(f"dec_raw rows={len(dec)} notice {nd.min()}..{nd.max()} step1_status=BLOCKED_not_executed_in_dryrun")

print("== step3 calendar evidence from local daily bars ==")
import numpy as np
Z = np.load(f"{WS}/18w-work/data/cache_full5_v2.npz", allow_pickle=True)
cal = sorted(str(x) for x in Z["days"])
bar_dates = sorted(pd.read_csv(BARS, usecols=["date"])["date"].astype(str).str[:10].unique())
ext = [d for d in bar_dates if d > cal[-1]]
print(f"cache_calendar n={len(cal)} max={cal[-1]} dec={[d for d in cal if d.startswith('2026-12')]}")
print(f"bar_dates_max={bar_dates[-1]} extension_days={ext}")

tmp = tempfile.mkdtemp(prefix="5650_copy_")
try:
    os.makedirs(f"{tmp}/data_raw"); os.makedirs(f"{tmp}/classified")
    # step2: copy+rename into copy only
    shutil.copy(DEC_RAW, f"{tmp}/data_raw/ann_raw_202612.parquet")
    shutil.copy(NOV_RAW, f"{tmp}/data_raw/ann_raw_202611.parquet")
    print("== step2 copy/rename (copy dir only) ==")
    print(f"copy_dir=<tmp> schema_equal_dec_nov={list(dec.columns)==list(nov_raw.columns)} cols={list(dec.columns)}")
    print(f"dec dup_art_code_code={int(dec.duplicated(['art_code','code']).sum())} sources={dict(Counter(dec['source'].astype(str)))}")
    # step3+4: copy classify.py, patch ONLY copy's calendar line to append bar-evidenced days
    src = open(f"{ANN}/classify.py", encoding="utf-8").read()
    old = 'TDAYS = sorted(str(x) for x in Z["days"])'
    assert old in src
    src2 = src.replace(old, old + f"\nTDAYS = sorted(set(TDAYS) | {set(ext)!r})  # 5650 copy-only: bar-evidenced days")
    open(f"{tmp}/classify.py", "w", encoding="utf-8").write(src2)
    # baseline: also run unpatched copy for null comparison
    for tag, code in (("baseline", src), ("extended", src2)):
        d = f"{tmp}/{tag}"; os.makedirs(f"{d}/data_raw"); os.makedirs(f"{d}/classified")
        for ym in ("202611", "202612"):
            shutil.copy(f"{tmp}/data_raw/ann_raw_{ym}.parquet", f"{d}/data_raw/")
        open(f"{d}/classify.py", "w", encoding="utf-8").write(code)
        env = dict(os.environ, PYTHONPATH=os.path.expanduser("~/workspace/.pylibs"))
        r = subprocess.run([sys.executable, "classify.py"], cwd=d, capture_output=True, text=True, env=env)
        print(f"== step4 run classify copy[{tag}] exit={r.returncode} ==")
        print(r.stdout.strip()); print(r.stderr.strip()[-500:] if r.stderr.strip() else "stderr_empty")
        assert r.returncode == 0
    print("== step5 acceptance ==")
    cov = pd.read_csv(f"{tmp}/extended/classified/coverage_by_month.csv")
    print("coverage:\n" + cov.to_string(index=False))
    src_nov = pd.read_parquet(NOV_CLS)
    for tag in ("baseline", "extended"):
        nov = pd.read_parquet(f"{tmp}/{tag}/classified/ann_classified_202611.parquet")
        d12 = pd.read_parquet(f"{tmp}/{tag}/classified/ann_classified_202612.parquet")
        print(f"[{tag}] nov rows={len(nov)} src_nov_rows={len(src_nov)} nov_signal_null={int(nov.signal_date.isna().sum())} "
              f"nov_signal_max={nov.signal_date.dropna().astype(str).max()}")
        print(f"[{tag}] dec rows={len(d12)} by_cat={dict(Counter(d12.category))} signal_null={int(d12.signal_date.isna().sum())} "
              f"signal_nonnull={int(d12.signal_date.notna().sum())} signal_max={d12.signal_date.dropna().astype(str).max() if d12.signal_date.notna().any() else None}")
        bid = d12[(d12.category=="contract") & d12.title.str.contains("中标",na=False) & ~d12.title.str.contains("|".join(BID_EXCL),na=False)]
        inc = d12[(d12.category=="increase") & (d12.stage=="plan") & ~d12.title.str.contains("|".join(INC_EXCL),na=False)]
        print(f"[{tag}] 632 bid n={len(bid)} signal_null={int(bid.signal_date.isna().sum())} inc_plan n={len(inc)} signal_null={int(inc.signal_date.isna().sum())}")
        if tag == "extended":
            null_by = Counter(d12.loc[d12.signal_date.isna(), "announce_date"].astype(str))
            print(f"[extended] residual_null_by_announce={dict(sorted(null_by.items()))}")
            print(f"[extended] dec signal_date_counts={dict(sorted(Counter(d12.signal_date.dropna().astype(str)).items()))}")
    b = pd.read_parquet(f"{tmp}/baseline/classified/ann_classified_202612.parquet")
    e = pd.read_parquet(f"{tmp}/extended/classified/ann_classified_202612.parquet")
    print(f"FIXED signal_date_null {int(b.signal_date.isna().sum())} -> {int(e.signal_date.isna().sum())} "
          f"fixed={int(b.signal_date.isna().sum()-e.signal_date.isna().sum())}/{int(b.signal_date.isna().sum())}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"copy_dir_removed=<tmp> exists_after={os.path.exists(tmp)}")

after = {p: sha(p) for p in src_files}
print("== source hashes after (must equal before) ==")
for p in src_files: print(p, after[p], "unchanged=", after[p] == before[p])
print(f"source_classified_has_202612={os.path.exists(f'{ANN}/classified/ann_classified_202612.parquet')} "
      f"source_data_raw_has_202612={os.path.exists(f'{ANN}/data_raw/ann_raw_202612.parquet')}")
print("formal_pass=0")
