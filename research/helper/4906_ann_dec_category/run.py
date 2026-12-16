#!/usr/bin/env python3
"""HELPER 4906: Dec narrow-gate dedup-189 six-category composition + main-board share.
Cont. 4897/4902. Counts only, no returns, no param scan. formal_pass=0.
Recipe (4823/4897): raw ann_202612.parquet -> classify match -> dedup[art_code,code]=372
-> audit dedup[code,norm_title,notice_date]=189. Main: prefix 60/00 (incl 001/002/003);
non-main 688/300/301. Fail-closed on missing source / count mismatch.
"""
import os, sys, re, importlib.util
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd
RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
for p in (RAW, CLS):
    if not os.path.exists(p):
        print(f"HOLD missing_source={p} rows_claimed=0 formal_pass=0"); sys.exit(1)
print(f"raw_file={RAW}\nclassify_file={CLS}")
spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
CATS = list(mod.CATS)
print(f"CATS={mod.CATS}")
def is_main(code):
    return code[:2] in ("60", "00")
df = pd.read_parquet(RAW)
nd = df["notice_date"].astype(str).str[:10]
print(f"raw_rows={len(df)} notice_date {nd.min()}..{nd.max()}")
print("notice_date_counts=" + ",".join(f"{k}:{v}" for k, v in nd.value_counts().sort_index().items()))
print(f"gap_2026-12-01_to_2026-12-06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")
raw_code = df["code"].astype(str).str.zfill(6)
print("raw_code_prefix3=" + ",".join(f"{k}:{v}" for k, v in raw_code.str[:3].value_counts().items()))
print(f"raw_unique_codes={raw_code.nunique()} raw_main_rows={int(raw_code.map(is_main).sum())}/{len(df)}")
recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat, stage=mod.stage_of(str(r.get("title") or "")), notice_date=str(r.get("notice_date") or "")[:10], art_code=str(r.get("art_code")), source=r.get("source"), title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
d = c.drop_duplicates(["art_code", "code"], keep="first").copy()
print(f"\nfunnel: raw={len(df)} -> classify_hits={len(c)} -> dedup[art_code,code]={len(d)} (given 372)")
assert len(d) == 372, f"HOLD replicated {len(d)}!= 372"
def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]\-—_/]", "", s)
a = d.assign(nt=d.title.map(norm)).drop_duplicates(["code", "nt", "notice_date"], keep="first").copy()
print(f"funnel: audit_dedup[code,norm_title,notice_date]={len(a)} (given 189)")
assert len(a) == 189, f"HOLD dedup {len(a)}!= 189"
print(f"dedup189_notice {a.notice_date.min()}..{a.notice_date.max()}")
print("dedup189_source_kept=" + ",".join(f"{k}:{v}" for k, v in a.source.value_counts(dropna=False).items()))
print("dedup189_stage=" + ",".join(f"{k}:{v}" for k, v in a.stage.value_counts().items()))
print("\n== six-category composition [dedup189] ==")
for cat in CATS:
    s = a[a.category == cat]; uniq = s.code.nunique(); m = s.code.map(is_main)
    main_uniq = s.loc[m, "code"].nunique(); non = s[~m]
    st = ",".join(f"{k}:{v}" for k, v in s.stage.value_counts().sort_index().items()) if len(s) else "-"
    print(f"{cat:12s} {mod.CATS[cat]} n={len(s)} share={len(s)/len(a):.1%} uniq={uniq} per_code={(len(s)/uniq if uniq else 0):.2f} main_events={int(m.sum())}/{len(s)} ({(m.mean() if len(s) else 0):.1%}) main_uniq={main_uniq}/{uniq} ({(main_uniq/uniq if uniq else 0):.1%}) nonmain_events={len(non)} nonmain_prefix3={dict(non['code'].str[:3].value_counts()) if len(non) else {}} stages[{st}]")
assert sum(int((a.category == cat).sum()) for cat in CATS) == len(a)
m_all = a.code.map(is_main)
print(f"\nTOTAL n={len(a)} uniq_codes={a.code.nunique()} per_code={len(a)/a.code.nunique():.3f}")
print(f"TOTAL main_events={int(m_all.sum())}/{len(a)} ({m_all.mean():.1%}) main_uniq={a.loc[m_all,'code'].nunique()}/{a.code.nunique()} ({a.loc[m_all,'code'].nunique()/a.code.nunique():.1%}) nonmain_events={int((~m_all).sum())} nonmain_codes={a.loc[~m_all,'code'].nunique()}")
print("prefix3_189=" + ",".join(f"{k}:{v}" for k, v in a.code.str[:3].value_counts().items()))
print("prefix2_189=" + ",".join(f"{k}:{v}" for k, v in a.code.str[:2].value_counts().items()))
cats_per_code = a.groupby("code").category.nunique()
print("cats_per_code_dist=" + ",".join(f"{k}cat:{v}codes" for k, v in cats_per_code.value_counts().sort_index().items()))
per = a.groupby("code").size().sort_values(ascending=False)
print("per_code_dist=" + ",".join(f"k={k}:{v}codes" for k, v in per.value_counts().sort_index().items()))
print("top_codes: " + ",".join(f"{code}:{n}" for code, n in per.head(10).items()))
print("\n== control [372 before audit dedup] ==")
for cat in CATS:
    s = d[d.category == cat]
    print(f"{cat:12s} {mod.CATS[cat]} n={len(s)} share={len(s)/len(d):.1%} uniq={s.code.nunique()}")
print(f"control372 main_events={int(d.code.map(is_main).sum())}/{len(d)} uniq={d.code.nunique()}")
print("\nnote: main share reflects raw crawl universe (main-board-only), not screening effect; full-market share unverified.")
print("note: 12-01..06 gap unverified; no point-in-time isST filter (missing=fail-closed); counts only.")
print("formal_pass=0 strategy_return_tested=0 all_asserts_pass exit=0")
