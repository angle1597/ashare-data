#!/usr/bin/env python3
"""HELPER 4823: classify Dec raw announcements (14682) with existing classify.py rules.
Counts only; no return test, no parameter scan. Run: PYTHONPATH=~/workspace/.pylibs python3 run.py
"""
import os, sys, re, importlib.util
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
OLD = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_202611.parquet")

spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
CATS = list(mod.CATS)

df = pd.read_parquet(RAW)
print(f"raw_file={RAW}")
print(f"classify_file={CLS}")
print(f"raw_rows={len(df)} cols={list(df.columns)}")
nd = df["notice_date"].astype(str).str[:10]
print(f"notice_date_min={nd.min()} notice_date_max={nd.max()}")
print("notice_date_counts=" + ",".join(f"{k}:{v}" for k, v in nd.value_counts().sort_index().items()))
gap = int(((nd >= "2026-12-01") & (nd <= "2026-12-06")).sum())
print(f"gap_2026-12-01_to_2026-12-06_rows={gap} status=UNVERIFIED_GAP")
print("source_counts=" + ",".join(f"{k}:{v}" for k, v in df["source"].value_counts(dropna=False).items()))

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    ts, tq = mod.parse_ts(r)
    b, sig = mod.bucket(ts)
    recs.append(dict(code=str(r["code"]), category=cat, stage=mod.stage_of(str(r.get("title") or "")),
                     all_matches="|".join(allm), notice_date=str(r.get("notice_date") or "")[:10],
                     disclose_ts=ts, bucket=b, signal_date=sig, art_code=str(r.get("art_code")),
                     source=r.get("source"), title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
print(f"classified_before_dedup={len(c)}")
# classify.py dedup rule verbatim: drop_duplicates(["art_code","code"], keep="first")
d = c.drop_duplicates(["art_code", "code"], keep="first") if len(c) else c
print(f"classified_after_classify_dedup_artcode_code={len(d)}")
for cat in CATS:
    sub = d[d["category"] == cat] if len(d) else d
    stages = ",".join(f"{k}:{v}" for k, v in sub["stage"].value_counts().sort_index().items()) if len(sub) else "-"
    srcs = ",".join(f"{k}:{v}" for k, v in sub["source"].value_counts().items()) if len(sub) else "-"
    print(f"cat {cat} ({mod.CATS[cat]}) n={len(sub)} stages[{stages}] sources[{srcs}]")
# audit only (not replacing classify口径): cross-source same code+title+notice_date
if len(d):
    a = d.drop_duplicates(["code", "title", "notice_date"], keep="first")
    print(f"audit_dedup_code_title_noticedate={len(a)} " +
          " ".join(f"{cat}={int((a['category']==cat).sum())}" for cat in CATS))
    print("bucket_counts=" + ",".join(f"{k}:{v}" for k, v in d["bucket"].value_counts().items()))
    print(f"signal_date_none={int(d['signal_date'].isna().sum())} calendar_last={mod.TDAYS[-1]}")
    print(f"classified_notice_min={d['notice_date'].min()} classified_notice_max={d['notice_date'].max()}")
    print(f"multi_match_rows={int(d['all_matches'].str.contains(chr(124), regex=False).sum())}")
    # audit: EM titles carry a "简称:" prefix, cninfo titles do not -> exact-title dedup misses cross-source dupes
    def norm(s):
        s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
        return re.sub(r"[\s:：,，.。()（）\[\]【】\-—_/]", "", s)
    d2 = d.assign(nt=d["title"].map(norm)).drop_duplicates(["code", "nt", "notice_date"], keep="first")
    print(f"audit_dedup_code_normtitle_noticedate={len(d2)} " +
          " ".join(f"{cat}={int((d2['category']==cat).sum())}" for cat in CATS))

old = pd.read_parquet(OLD)
print(f"prev_classified_202611_rows={len(old)} announce_max={str(old['announce_date'].max())[:10]} signal_max={str(old['signal_date'].max())[:10]}")
print("increment_note=Dec raw classified above is increment vs classified<=2026-11-30; 12-01..12-06 gap unverified")
print("formal_pass=0 strategy_return_tested=0")
