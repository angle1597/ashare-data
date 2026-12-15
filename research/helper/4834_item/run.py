#!/usr/bin/env python3
"""HELPER 4834: freeze entry-date list for 189 dedup pool (续4829).
Replicates 4829 exactly (372 narrow-gate, extended calendar verified to
2026-12-15 + provisional 2026-12-16, norm-title dedup audit pool 189 =
188 verified + 1 provisional), then freezes the 189 entry list:
verified 188 by category x signal_date + date distribution, provisional 1
isolated. Writes entry_list.csv (code,class,signal_date,status) next to
this script. Counts only; no returns, no parameter scan, formal_pass=0.
Run: PYTHONPATH=~/workspace/.pylibs python3 run.py
"""
import os, sys, re, importlib.util, datetime as dt
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PROVISIONAL = "2026-12-16"
HERE = os.path.dirname(os.path.abspath(__file__))

spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
CATS = list(mod.CATS)

df = pd.read_parquet(RAW)
print(f"raw_file={RAW}")
print(f"classify_file={CLS}")
print(f"daily_file={DAILY}")
print(f"raw_rows={len(df)} expected4829=14682 match={len(df)==14682}")
nd = df["notice_date"].astype(str).str[:10]
print(f"notice_date_min={nd.min()} notice_date_max={nd.max()}")
print(f"gap_2026-12-01_to_2026-12-06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    ts, tq = mod.parse_ts(r)
    b, sig = mod.bucket(ts)
    recs.append(dict(code=str(r["code"]), category=cat, stage=mod.stage_of(str(r.get("title") or "")),
                     all_matches="|".join(allm), notice_date=str(r.get("notice_date") or "")[:10],
                     disclose_ts=ts, time_quality=tq, bucket_orig=b, signal_orig=sig,
                     art_code=str(r.get("art_code")), source=r.get("source"),
                     title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
d = c.drop_duplicates(["art_code", "code"], keep="first") if len(c) else c
d = d.reset_index(drop=True)
print(f"replicate4829_classified_before_dedup={len(c)} after_dedup={len(d)} expected=372 match={len(d)==372}")
for cat in CATS:
    print(f"cat372 {cat} n={int((d['category']==cat).sum())}")
n_none_orig = int(d["signal_orig"].isna().sum())
print(f"replicate4829_signal_orig_none={n_none_orig} expected=294 match={n_none_orig==294} calendar_last_orig={mod.TDAYS[-1]}")

daily_dates = pd.read_csv(DAILY, usecols=["date"], dtype=str)["date"]
dcnt = daily_dates.value_counts().sort_index()
print(f"daily_rows={len(daily_dates)} daily_date_min={dcnt.index.min()} daily_date_max={dcnt.index.max()}")
print("daily_dec2026_rows_by_date=" + ",".join(f"{k}:{v}" for k, v in dcnt[dcnt.index >= "2026-12-01"].items()))
verified_new = [x for x in dcnt.index if x > mod.TDAYS[-1]]
print(f"verified_trading_days_after_{mod.TDAYS[-1]}={','.join(verified_new)}")
wd = dt.date.fromisoformat(PROVISIONAL).strftime("%A")
print(f"provisional_day={PROVISIONAL} weekday={wd} in_daily={PROVISIONAL in set(dcnt.index)} status=PROVISIONAL_UNVERIFIED_HOLIDAY_UNKNOWN")

TDAYS_EXT = sorted(set(mod.TDAYS) | set(verified_new) | {PROVISIONAL})
TSET_EXT = set(TDAYS_EXT)
print(f"calendar_ext_last={TDAYS_EXT[-1]} calendar_ext_added={','.join(x for x in TDAYS_EXT if x > mod.TDAYS[-1])}")

def bucket_ext(ts):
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
        return "still_none"
    return "provisional" if s == PROVISIONAL else "verified"

d["signal_status"] = d["signal_ext"].map(sig_status)
print("signal_ext372_counts=" + ",".join(f"{k}:{v}" for k, v in d["signal_ext"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()))
print("signal_status372_counts=" + ",".join(f"{k}:{v}" for k, v in d["signal_status"].value_counts().items()))

def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]【】\-—_/]", "", s)

a = d.assign(nt=d["title"].map(norm)).drop_duplicates(["code", "nt", "notice_date"], keep="first")
a = a.reset_index(drop=True)
print(f"dedup189_n={len(a)} expected4829=189 match={len(a)==189}")
print("dedup189_signal_status=" + ",".join(f"{k}:{v}" for k, v in a["signal_status"].value_counts().items()) + " expected4829=verified:188,provisional:1")
print("dedup189_signal_counts=" + ",".join(f"{k}:{v}" for k, v in a["signal_ext"].value_counts(dropna=False).sort_index(key=lambda s: s.astype(str)).items()) + " expected4829=2026-12-07:6,2026-12-08:33,2026-12-09:26,2026-12-10:29,2026-12-11:15,2026-12-14:47,2026-12-15:32,2026-12-16:1")

ver = a[a["signal_status"] == "verified"].copy()
prov = a[a["signal_status"] == "provisional"].copy()
print(f"verified_n={len(ver)} provisional_n={len(prov)} still_none_n={int((a['signal_status']=='still_none').sum())}")
print("verified_date_distribution=" + ",".join(f"{k}:{v}" for k, v in ver["signal_ext"].value_counts().sort_index().items()))
print("verified_cat_counts=" + ",".join(f"{cat}:{int((ver['category']==cat).sum())}" for cat in CATS))
print("dedup189_cat_counts=" + ",".join(f"{cat}:{int((a['category']==cat).sum())}" for cat in CATS))
ver_dates = sorted(ver["signal_ext"].unique())
print("verified_dates=" + ",".join(ver_dates))
for cat in CATS:
    sub = ver[ver["category"] == cat]
    cells = ",".join(f"{d_}:{int((sub['signal_ext']==d_).sum())}" for d_ in ver_dates)
    print(f"matrix_verified {cat} total={len(sub)} {cells}")
print(f"verified_unique_codes={ver['code'].nunique()} dedup189_unique_codes={a['code'].nunique()}")
print("verified_bucket_counts=" + ",".join(f"{k}:{v}" for k, v in ver["bucket_ext"].value_counts().items()))
print("verified_stage_counts=" + ",".join(f"{k}:{v}" for k, v in ver["stage"].value_counts().items()))

print(f"provisional_isolated_n={len(prov)} note=UNVERIFIED_NOT_ENTRY_DAY")
for _, r in prov.iterrows():
    print(f"provisional_row code={r['code']} class={r['category']} notice_date={r['notice_date']} disclose_ts={r['disclose_ts']} bucket={r['bucket_ext']} signal_date={r['signal_ext']} status=provisional")

entry = pd.DataFrame({
    "code": a["code"].astype(str).str.zfill(6),
    "class": a["category"],
    "signal_date": a["signal_ext"],
    "status": a["signal_status"],
}).sort_values(["signal_date", "class", "code"], kind="mergesort").reset_index(drop=True)
out_csv = os.path.join(HERE, "entry_list.csv")
entry.to_csv(out_csv, index=False)
print(f"entry_list_file={out_csv} entry_list_rows={len(entry)}")
print("entry_list_status_counts=" + ",".join(f"{k}:{v}" for k, v in entry["status"].value_counts().items()))
print("entry_list_class_counts=" + ",".join(f"{cat}:{int((entry['class']==cat).sum())}" for cat in CATS))
chk = pd.read_csv(out_csv, dtype=str)
print(f"entry_list_reread_rows={len(chk)} reread_verified={int((chk['status']=='verified').sum())} reread_provisional={int((chk['status']=='provisional').sum())} reread_signal_counts=" + ",".join(f"{k}:{v}" for k, v in chk["signal_date"].value_counts().sort_index().items()))
print("formal_pass=0 strategy_return_tested=0 parameter_scan=0")
