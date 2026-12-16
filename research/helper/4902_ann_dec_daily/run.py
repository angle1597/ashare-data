#!/usr/bin/env python3
"""HELPER 4902: Dec narrow-gate dedup-189 daily distribution (cont. 4897).
Counts only: replicate 372 (raw ann_202612.parquet + classify.py match,
drop_duplicates[art_code,code]) then audit dedup [code,norm_title,notice_date]=189;
per notice_date rows / unique codes / six-cat mix. No returns, no scan. formal_pass=0.
"""
import os, sys, re, importlib.util, datetime as dt
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
CATS = list(mod.CATS)
print(f"raw_file={RAW}\nclassify_file={CLS}\nCATS={mod.CATS}")

df = pd.read_parquet(RAW)
nd = df["notice_date"].astype(str).str[:10]
print(f"raw_rows={len(df)} notice_date {nd.min()}..{nd.max()}")
raw_daily = nd.value_counts().sort_index()
print("raw_daily=" + ",".join(f"{k}:{v}" for k, v in raw_daily.items()))
print(f"gap_2026-12-01_to_2026-12-06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat,
                     stage=mod.stage_of(str(r.get("title") or "")),
                     notice_date=str(r.get("notice_date") or "")[:10],
                     art_code=str(r.get("art_code")), source=r.get("source"),
                     title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
d = c.drop_duplicates(["art_code", "code"], keep="first").copy()
print(f"\nfunnel: raw={len(df)} -> classify_hits={len(c)} -> dedup[art_code,code]={len(d)} (4897 given 372)")
assert len(d) == 372, len(d)
assert d.code.nunique() == 128, d.code.nunique()

def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]【】\-—_/]", "", s)

a = d.assign(nt=d.title.map(norm)).drop_duplicates(
    ["code", "nt", "notice_date"], keep="first").copy()
print(f"audit_dedup[code,norm_title,notice_date]={len(a)} (4897 given 189) unique_codes={a.code.nunique()}")
assert len(a) == 189 and a.code.nunique() == 128

days = [f"2026-12-{i:02d}" for i in range(1, 17)]
print("\n== daily distribution [dedup189] ==")
cum_rows, seen = 0, set()
rows_out = []
for day in days:
    s = a[a.notice_date == day]
    cum_rows += len(s); seen |= set(s.code)
    wd = dt.date.fromisoformat(day).strftime("%a")
    cats = [int((s.category == cat).sum()) for cat in CATS]
    assert sum(cats) == len(s)
    uniq = s.code.nunique()
    print(f"{day} {wd} raw={int(raw_daily.get(day,0))} n={len(s)} share={len(s)/len(a):.1%} "
          f"uniq={uniq} per_code={(len(s)/uniq if uniq else 0):.2f} cats=" +
          ",".join(f"{cat}:{n}" for cat, n in zip(CATS, cats)) +
          f" cum_n={cum_rows} cum_uniq={len(seen)}")
    rows_out.append((day, len(s), uniq))
assert cum_rows == 189 and len(seen) == 128
nz = [r for r in rows_out if r[1] > 0]
print(f"\ndays_with_events={len(nz)}/16 zero_days={[r[0] for r in rows_out if r[1]==0]}")
vals = sorted(r[1] for r in nz)
med = vals[len(vals)//2] if len(vals) % 2 else (vals[len(vals)//2-1] + vals[len(vals)//2]) / 2
print(f"per_active_day n: min={vals[0]} median={med} max={vals[-1]} mean={189/len(nz):.1f}")
top = sorted(nz, key=lambda r: -r[1])[:3]
print("top3_days=" + ",".join(f"{d}:{n}({n/189:.1%})" for d, n, u in top) +
      f" top3_share={sum(n for _, n, _ in top)/189:.1%}")
gd = a.groupby(["notice_date", "code"]).size()
print(f"code_date_groups={len(gd)} groups_ge2={int((gd>=2).sum())} max_same_code_date={int(gd.max())}")
print("max_code_date: " + ",".join(f"{k[0]}/{k[1]}:{v}" for k, v in gd.sort_values(ascending=False).head(5).items()))
per_code_days = a.groupby("code").notice_date.nunique()
print("code_active_days_dist=" + ",".join(f"{k}day:{v}codes" for k, v in per_code_days.value_counts().sort_index().items()))
print("six_cat_total=" + ",".join(f"{cat}:{int((a.category==cat).sum())}" for cat in CATS))
print("source_kept_after_dedup=" + ",".join(f"{k}:{v}" for k, v in a.source.value_counts(dropna=False).items()) +
      " (keep=first, source split is order artefact, not coverage)")
print("\nnote: 12-01..06 gap unverified; 12-16 partial (raw 251) unverified completeness; "
      "no point-in-time isST filter (missing=fail-closed); counts only.")
print("formal_pass=0 strategy_return_tested=0 all_asserts_pass exit=0")
