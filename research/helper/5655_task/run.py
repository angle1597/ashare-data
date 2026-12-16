#!/usr/bin/env python3
"""5655: 632 classified残余10条逐条复原 + 12-01~06 raw缺口清单/补数路径核对.
只读源表+内存干跑(复用classify.py match/parse_ts/bucket,日历按5650法延至本地日线max),
不写源表/不联网爬取/不改冻结定义. formal_pass=0."""
import hashlib, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd
WS = os.path.expanduser("~/workspace")
ANN = f"{WS}/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"
DEC_RAW = f"{WS}/.crawl-tmp/run/ann/data/ann_202612.parquet"
BARS = f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
BID_EXCL = ("终止", "取消", "候选人", "预中标", "拟中标"); INC_EXCL = ("终止", "取消")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:16]

src = [f"{ANN}/classify.py", f"{ANN}/classified/ann_classified_202611.parquet", DEC_RAW]
before = {p: sha(p) for p in src}
print("== source hashes before =="); [print(p, v) for p, v in before.items()]

# --- classified源表状态 ---
cls_files = sorted(os.listdir(f"{ANN}/classified"))
import re
months = [f for f in cls_files if re.fullmatch(r"ann_classified_\d{6}\.parquet", f)]
print(f"classified_months n={len(months)} last={months[-1]} has_202612={any('202612' in f for f in months)}")
print(f"data_raw_has_202612={os.path.exists(f'{ANN}/data_raw/ann_raw_202612.parquet')}")

# --- 12月raw逐日 + 缺口 ---
dec = pd.read_parquet(DEC_RAW)
nd = dec["notice_date"].astype(str).str[:10]
print(f"dec_raw rows={len(dec)} notice {nd.min()}..{nd.max()} sources={dec['source'].value_counts().to_dict()}")
for d in [f"2026-12-{i:02d}" for i in range(1, 18)]:
    print(f"DAY {d} raw_rows={int((nd==d).sum())}")
gap = [d for d in [f"2026-12-{i:02d}" for i in range(1, 7)] if int((nd==d).sum()) == 0]
print(f"gap_zero_days={gap}")

# --- 日历(5650法: cache + 本地日线实有日期) ---
sys.path.insert(0, ANN)
import classify as C
bar_dates = sorted(pd.read_csv(BARS, usecols=["date"])["date"].astype(str).str[:10].unique())
ext = [d for d in bar_dates if d > C.TDAYS[-1]]
print(f"cache_calendar n={len(C.TDAYS)} max={C.TDAYS[-1]} bar_dates_max={bar_dates[-1]} extension_days={ext}")
C.TDAYS = sorted(set(C.TDAYS) | set(ext)); C.TSET = set(C.TDAYS)
print(f"extended_calendar max={C.TDAYS[-1]}")

# --- 内存干跑分类, 复原残余10条 ---
recs = []
for _, r in dec.iterrows():
    cat, allm, kw = C.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None: continue
    ts, tq = C.parse_ts(r); b, sig = C.bucket(ts)
    recs.append(dict(code=r["code"], name=r.get("name"), announce_date=(r.get("notice_date") or "")[:10],
                     disclose_ts=ts, bucket=b, signal_date=sig, category=cat,
                     stage=C.stage_of(str(r.get("title") or "")), title=r.get("title"),
                     art_code=r.get("art_code"), source=r.get("source")))
cdf = pd.DataFrame(recs).drop_duplicates(["art_code", "code"], keep="first")
print(f"dry_classified rows={len(cdf)} by_cat={cdf['category'].value_counts().to_dict()}")
print(f"signal_null={int(cdf['signal_date'].isna().sum())} signal_max={cdf['signal_date'].dropna().max()}")
def is_bid(r): return r.category == "contract" and "中标" in str(r.title) and not any(k in str(r.title) for k in BID_EXCL)
def is_inc(r): return r.category == "increase" and r.stage == "plan" and not any(k in str(r.title) for k in INC_EXCL)
cdf["is632_bid"] = [is_bid(r) for r in cdf.itertuples()]
cdf["is632_inc"] = [is_inc(r) for r in cdf.itertuples()]
for k in ("is632_bid", "is632_inc"):
    s = cdf[cdf[k]]; print(f"632 {k} n={len(s)} signal_null={int(s['signal_date'].isna().sum())}")
res = cdf[cdf["signal_date"].isna()].sort_values(["disclose_ts", "code"])
print(f"== residual signal_date null n={len(res)} ==")
for i, r in enumerate(res.itertuples(), 1):
    print(f"RES{i:02d} code={r.code} name={r.name} cat={r.category} stage={r.stage} "
          f"announce={r.announce_date} disclose_ts={r.disclose_ts} bucket={r.bucket} "
          f"632bid={r.is632_bid} 632inc={r.is632_inc} source={r.source} art={r.art_code} title={r.title}")

# --- 补数路径脚本核对(只读grep) ---
ann_py = open(f"{WS}/ashare-data/crawl/ann.py").read()
print(f"crawl_ann exists=True mentions_START={'START' in ann_py} mentions_END={'END' in ann_py} mentions_classify={'classify' in ann_py}")
import glob
wf = glob.glob(f"{WS}/ashare-data/.github/workflows/*ann*")
print(f"workflow_ann_files={[os.path.basename(x) for x in wf]}")
for f in wf:
    t = open(f).read()
    print(f"workflow {os.path.basename(f)} has_start_input={'start' in t.lower()} mentions_classify={'classify' in t}")

after = {p: sha(p) for p in src}
print("== source hashes after ==")
for p in src: print(p, after[p], "unchanged=", after[p] == before[p])
print("formal_pass=0")
