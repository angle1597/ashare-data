#!/usr/bin/env python3
"""HELPER 4897: Dec narrow-gate 372 code concentration (cont. 4823/4887/4892).
Counts only: replicate 372 via 4823 recipe (raw ann_202612.parquet + classify.py
match, drop_duplicates[art_code,code]); unique codes / per-code repeats /
main-board share / six-cat mix. Control: 4823 audit dedup 189.
No returns, no param scan. formal_pass=0.
"""
import os, sys, re, importlib.util
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import pandas as pd

RAW = os.path.expanduser("~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet")
CLS = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py")
MAIN3 = ("600", "601", "603", "605", "000", "001", "002", "003")

spec = importlib.util.spec_from_file_location("ann_classify", CLS)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
CATS = list(mod.CATS)
print(f"raw_file={RAW}\nclassify_file={CLS}\nCATS={mod.CATS}")

df = pd.read_parquet(RAW)
nd = df["notice_date"].astype(str).str[:10]
print(f"raw_rows={len(df)} notice_date {nd.min()}..{nd.max()}")
print("notice_date_counts=" + ",".join(f"{k}:{v}" for k, v in nd.value_counts().sort_index().items()))
gap = int(((nd >= "2026-12-01") & (nd <= "2026-12-06")).sum())
raw_code=df["code"].astype(str).str.zfill(6)
print("raw_code_prefix3=" + ",".join(f"{k}:{v}" for k, v in raw_code.str[:3].value_counts().items()))
print(f"raw_unique_codes={raw_code.nunique()} raw_main_board_rows={int(raw_code.str[:3].isin(MAIN3).sum())}/{len(df)}")
print(f"gap_2026-12-01_to_2026-12-06_rows={gap} status=UNVERIFIED_GAP")

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    ts, tq = mod.parse_ts(r)
    b, sig = mod.bucket(ts)
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat,
                     stage=mod.stage_of(str(r.get("title") or "")),
                     all_matches="|".join(allm),
                     notice_date=str(r.get("notice_date") or "")[:10],
                     bucket=b, signal_date=sig, art_code=str(r.get("art_code")),
                     source=r.get("source"), title=str(r.get("title") or "")))
c = pd.DataFrame(recs)
print(f"\nfunnel: raw={len(df)} -> classify_hits_before_dedup={len(c)}")
d = c.drop_duplicates(["art_code", "code"], keep="first").copy()
print(f"funnel: after drop_duplicates[art_code,code]={len(d)} (4823 given 372)")
assert len(d) == 372, f"replicated {len(d)} != 372, HOLD"
print(f"classified_notice {d.notice_date.min()}..{d.notice_date.max()} "
      f"signal_none={int(d.signal_date.isna().sum())} calendar_last={mod.TDAYS[-1]}")
print("source_counts=" + ",".join(f"{k}:{v}" for k, v in d.source.value_counts(dropna=False).items()))
print("stage_counts=" + ",".join(f"{k}:{v}" for k, v in d.stage.value_counts().items()))
print(f"multi_match_rows={int(d.all_matches.str.contains(chr(124), regex=False).sum())}")


def concentration(x, label):
    print(f"\n== concentration [{label}] n={len(x)} ==")
    per = x.groupby("code").size().sort_values(ascending=False)
    print(f"unique_codes={per.size} events_per_code_mean={len(x)/per.size:.3f} "
          f"median={per.median():.0f} max={per.max()}")
    dist = per.value_counts().sort_index()
    print("per_code_event_count_dist (k: codes, %codes, events, %events):")
    for k, v in dist.items():
        print(f"  k={k}: codes={v} ({v/per.size:.1%}) events={k*v} ({k*v/len(x):.1%})")
    rep = per[per >= 2]
    print(f"repeat_codes_ge2={len(rep)} ({len(rep)/per.size:.1%} of codes) "
          f"their_events={int(rep.sum())} ({rep.sum()/len(x):.1%} of events)")
    for topn in (1, 5, 10, 20):
        s = int(per.head(topn).sum())
        print(f"  top{topn}_codes_events={s} share={s/len(x):.1%}")
    hhi = float(((per / len(x)) ** 2).sum())
    print(f"HHI_code_share={hhi:.4f} effective_codes_1_over_HHI={1/hhi:.1f}")
    print("top_codes: " + ",".join(f"{code}:{n}" for code, n in per.head(15).items()))
    is_main = x.code.str[:3].isin(MAIN3)
    main_codes = x.loc[is_main, "code"].nunique()
    print(f"main_board_events={int(is_main.sum())}/{len(x)} ({is_main.mean():.1%}) "
          f"main_board_unique_codes={main_codes}/{per.size} ({main_codes/per.size:.1%})")
    print("code_prefix3=" + ",".join(f"{k}:{v}" for k, v in x.code.str[:3].value_counts().items()))
    nonmain = x[~is_main]
    print(f"non_main_events={len(nonmain)} non_main_codes={nonmain.code.nunique()} "
          f"non_main_prefix3={dict(nonmain.code.str[:3].value_counts())}")
    print("six_cat: cat cn events share unique_codes events_per_code stages")
    for cat in CATS:
        s = x[x.category == cat]
        st = ",".join(f"{k}:{v}" for k, v in s.stage.value_counts().sort_index().items()) if len(s) else "-"
        uniq = s.code.nunique()
        print(f"  {cat:12s} {mod.CATS[cat]} n={len(s)} share={len(s)/len(x):.1%} "
              f"uniq={uniq} per_code={(len(s)/uniq if uniq else 0):.2f} stages[{st}]")
    assert sum(int((x.category == cat).sum()) for cat in CATS) == len(x)
    cats_per_code = x.groupby("code").category.nunique()
    print("cats_per_code_dist=" + ",".join(
        f"{k}cat:{v}codes" for k, v in cats_per_code.value_counts().sort_index().items()))
    cc = x.groupby(["code", "category"]).size()
    print(f"code_cat_groups={len(cc)} groups_ge2={int((cc >= 2).sum())} max_same_code_cat={int(cc.max())}")
    same_day = x.groupby(["code", "notice_date"]).size()
    print(f"code_date_groups={len(same_day)} groups_ge2={int((same_day >= 2).sum())} "
          f"max_same_code_date={int(same_day.max())}")
    return per


concentration(d, "main_372 classify_dedup[art_code,code]")


def norm(s):
    s = re.sub(r"^[^:：]{1,12}[:：]", "", str(s))
    return re.sub(r"[\s:：,，.。()（）\[\]【】\-—_/]", "", s)


a = d.assign(nt=d.title.map(norm)).drop_duplicates(
    ["code", "nt", "notice_date"], keep="first").copy()
print(f"\naudit_dedup[code,norm_title,notice_date]={len(a)} (4823 given 189)")
assert len(a) == 189, len(a)
concentration(a, "control_189 audit_dedup")

print("\nnote: 372 includes dual-source double-count of same announcement; "
      "189 is cross-source merged control.")
print("note: 12-01..06 gap unverified; no point-in-time isST filter "
      "(missing=fail-closed, return scope HOLD); counts only.")
print("formal_pass=0 strategy_return_tested=0 all_asserts_pass exit=0")
