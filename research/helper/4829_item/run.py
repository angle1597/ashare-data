#!/usr/bin/env python3
"""HELPER 4829: extend classify calendar past 2026-12-08, recompute empty signal_date.
Replicates 4823 (372 narrow-gate, 294 empty signal), then extends calendar with
daily-bar-verified trading days through 2026-12-15 plus PROVISIONAL 2026-12-16
(weekday inference only, holiday status UNVERIFIED). Counts only; no returns, no scan.
Run: PYTHONPATH=~/workspace/.pylibs python3 run.py
"""
import os, sys, re, importlib.util, datetime as dt
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PROVISIONAL = "2026-12-16"  # Wednesday by weekday calendar; trading/holiday status UNVERIFIED

spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
CATS = list(mod.CATS)

# ---- 1. replicate 4823 exactly (original calendar, stops 2026-12-08) ----
df = pd.read_parquet(RAW)
print(f"raw_file={RAW}")
print(f"classify_file={CLS}")
print(f"daily_file={DAILY}")
print(f"raw_rows={len(df)}")
nd = df["notice_date"].astype(str).str[:10]
print(f"notice_date_min={nd.min()} notice_date_max={nd.max()}")
print(f"gap_2026-12-01_to_2026-12-06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    ts, tq = mod.parse_ts(r)
    b, sig = mod.bucket(ts)  # original calendar
    recs.append(dict(code=str(r["code"]), category=cat, stage=mod.stage_of(str(r.get("title") or "")),
                     all_matches="|".join(allm), notice_date=str(r.get("notice_date") or "")[:10],
                     disclose_ts=ts, time_quality=tq, bucket_orig=b, signal_orig=sig,
                     art_code=str(r.get("art_code")), source=r.get("source"),
                     title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
d = c.drop_duplicates(["art_code", "code"], keep="first") if len(c) else c
d = d.reset_index(drop=True)
print(f"replicate4823_classified_before_dedup={len(c)} after_dedup={len(d)} expected=372 match={len(d)==372}")
for cat in CATS:
    print(f"cat {cat} n={int((d['category']==cat).sum())}")
print("bucket_orig_counts=" + ",".join(f"{k}:{v}" for k, v in d["bucket_orig"].value_counts().items()))
n_none_orig = int(d["signal_orig"].isna().sum())
print(f"replicate4823_signal_date_none={n_none_orig} expected=294 match={n_none_orig==294} calendar_last_orig={mod.TDAYS[-1]}")
print(f"signal_orig_filled={len(d)-n_none_orig}")
print("signal_orig_counts=" + ",".join(f"{k}:{v}" for k, v in d["signal_orig"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()))

# ---- 2. extended calendar: daily-bar-verified days + provisional 12-16 ----
daily_dates = pd.read_csv(DAILY, usecols=["date"], dtype=str)["date"]
dcnt = daily_dates.value_counts().sort_index()
print(f"daily_rows={len(daily_dates)} daily_date_min={dcnt.index.min()} daily_date_max={dcnt.index.max()}")
print("daily_dec2026_rows_by_date=" + ",".join(f"{k}:{v}" for k, v in dcnt[dcnt.index >= "2026-12-01"].items()))
verified_new = [x for x in dcnt.index if x > mod.TDAYS[-1]]
print(f"verified_trading_days_after_{mod.TDAYS[-1]}={','.join(verified_new)}")
dec_le = [x for x in dcnt.index if "2026-12-01" <= x <= mod.TDAYS[-1]]
print(f"daily_dec_le_calendar_last={','.join(dec_le)} all_in_orig_calendar={all(x in mod.TSET for x in dec_le)}")
wd = dt.date.fromisoformat(PROVISIONAL).strftime("%A")
print(f"provisional_day={PROVISIONAL} weekday={wd} in_daily={PROVISIONAL in set(dcnt.index)} status=PROVISIONAL_UNVERIFIED_HOLIDAY_UNKNOWN")

TDAYS_EXT = sorted(set(mod.TDAYS) | set(verified_new) | {PROVISIONAL})
TSET_EXT = set(TDAYS_EXT)
print(f"calendar_ext_last={TDAYS_EXT[-1]} calendar_ext_added={','.join(x for x in TDAYS_EXT if x > mod.TDAYS[-1])}")

def bucket_ext(ts):
    """classify.bucket logic verbatim, on extended calendar."""
    if not ts:
        return "unknown", None
    dd, tm = ts[:10], ts[11:19]
    if tm < "09:15:00":
        b = "pre"
    elif "09:30:00" <= tm < "15:00:00":
        b = "intra"
    else:
        b = "post"
    if dd not in TSET_EXT:
        b = "post"
    if b == "pre" and dd in TSET_EXT:
        sig = dd
    else:
        sig = next((t for t in TDAYS_EXT if t > dd), None)
    return b, sig

ext = [bucket_ext(ts) for ts in d["disclose_ts"]]
d["bucket_ext"] = [x[0] for x in ext]
d["signal_ext"] = [x[1] for x in ext]
def sig_status(s):
    if pd.isna(s) or s is None:
        return "still_none_needs_after_2026-12-16"
    return "provisional_2026-12-16" if s == PROVISIONAL else "verified"
d["signal_status"] = d["signal_ext"].map(sig_status)

# ---- 3. recompute results ----
print("bucket_ext_counts=" + ",".join(f"{k}:{v}" for k, v in d["bucket_ext"].value_counts().items()))
print("signal_ext_counts=" + ",".join(f"{k}:{v}" for k, v in d["signal_ext"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()))
print("signal_status_counts=" + ",".join(f"{k}:{v}" for k, v in d["signal_status"].value_counts().items()))
empty = d[d["signal_orig"].isna()]
print(f"orig_empty_294_subset_n={len(empty)}")
print("orig_empty_now_status=" + ",".join(f"{k}:{v}" for k, v in empty["signal_status"].value_counts().items()))
print("orig_empty_now_signal_counts=" + ",".join(f"{k}:{v}" for k, v in empty["signal_ext"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()))
filled = d[d["signal_orig"].notna()]
print(f"orig_filled_n={len(filled)} signal_unchanged={int((filled['signal_orig']==filled['signal_ext']).sum())} changed={int((filled['signal_orig']!=filled['signal_ext']).sum())}")
for cat in CATS:
    sub = d[d["category"] == cat]
    st = ",".join(f"{k}:{v}" for k, v in sub["signal_status"].value_counts().items()) if len(sub) else "-"
    print(f"cat_ext {cat} n={len(sub)} orig_none={int(sub['signal_orig'].isna().sum())} status[{st}]")
still = d[d["signal_ext"].isna()]
print(f"still_none_n={len(still)}")
if len(still):
    print("still_none_disclose_date_counts=" + ",".join(f"{k}:{v}" for k, v in still["disclose_ts"].str[:10].value_counts().sort_index().items()))
    print("still_none_bucket_counts=" + ",".join(f"{k}:{v}" for k, v in still["bucket_ext"].value_counts().items()))
    print("still_none_cat_counts=" + ",".join(f"{k}:{v}" for k, v in still["category"].value_counts().items()))
prov = d[d["signal_ext"] == PROVISIONAL]
print(f"provisional_signal_n={len(prov)} note=NOT_verified_entry_day")
if len(prov):
    print("provisional_disclose_date_counts=" + ",".join(f"{k}:{v}" for k, v in prov["disclose_ts"].str[:10].value_counts().sort_index().items()))
    print("provisional_bucket_counts=" + ",".join(f"{k}:{v}" for k, v in prov["bucket_ext"].value_counts().items()))
    print("provisional_cat_counts=" + ",".join(f"{k}:{v}" for k, v in prov["category"].value_counts().items()))
def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]【】\-—_/]", "", s)
a = d.assign(nt=d["title"].map(norm)).drop_duplicates(["code", "nt", "notice_date"], keep="first")
print(f"audit_dedup_normtitle_n={len(a)} expected4823=189 match={len(a)==189}")
print("audit_dedup_signal_status=" + ",".join(f"{k}:{v}" for k, v in a["signal_status"].value_counts().items()))
print("audit_dedup_signal_ext_counts=" + ",".join(f"{k}:{v}" for k, v in a["signal_ext"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()))
print("formal_pass=0 strategy_return_tested=0 parameter_scan=0")
