#!/usr/bin/env python3
"""HELPER 4911: Dec narrow-gate dedup-189 cross-category code overlap matrix.
Cont. 4906 six-category composition. Counts only, no returns, no param scan.
formal_pass=0.
Recipe replicated from 4906: raw ann_202612.parquet -> classify.match (priority
single primary category) -> dedup[art_code,code]=372 -> audit
dedup[code,norm_title,notice_date]=189. Asserts 372/189, fail-closed.
Overlap = same code appearing under >=2 primary categories among the 189.
Also counts title-level all_matches multi-hits (suppressed by priority) as a
diagnostic for disclosure-batch / double-count interpretation. No isST filter
(point-in-time isST missing, fail-closed for any return claim; counts only).
"""
import os, sys, re, importlib.util
from itertools import combinations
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
print("priority_order=ctrl_change>restructure>earn_up>buyback>increase>contract (single primary cat per announcement)")

df = pd.read_parquet(RAW)
nd = df["notice_date"].astype(str).str[:10]
print(f"raw_rows={len(df)} notice_date {nd.min()}..{nd.max()}")
print(f"gap_2026-12-01_to_2026-12-06_rows={int(((nd>='2026-12-01')&(nd<='2026-12-06')).sum())} status=UNVERIFIED_GAP")

recs = []
for _, r in df.iterrows():
    cat, allm, kw = mod.match(str(r.get("title") or ""), str(r.get("type_name") or ""))
    if cat is None:
        continue
    recs.append(dict(code=str(r["code"]).zfill(6), category=cat, all_matches="+".join(allm),
                     n_all_matches=len(allm), stage=mod.stage_of(str(r.get("title") or "")),
                     notice_date=str(r.get("notice_date") or "")[:10],
                     art_code=str(r.get("art_code")), source=r.get("source"),
                     title=str(r.get("title") or "")))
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
print(f"dedup189_notice {a.notice_date.min()}..{a.notice_date.max()} uniq_codes={a.code.nunique()}")

# ---- per-category code sets (primary category) ----
sets = {cat: set(a.loc[a.category == cat, "code"]) for cat in CATS}
print("\n== per-category [dedup189] ==")
for cat in CATS:
    n = int((a.category == cat).sum())
    print(f"{cat:12s} {mod.CATS[cat]} events={n} uniq_codes={len(sets[cat])}")
sum_uniq = sum(len(s) for s in sets.values())
print(f"sum_cat_uniq={sum_uniq} total_uniq={a.code.nunique()} excess_memberships={sum_uniq - a.code.nunique()}")

# ---- cats per code ----
cats_per_code = a.groupby("code").category.nunique()
print("\n== cats-per-code distribution ==")
for k, v in cats_per_code.value_counts().sort_index().items():
    print(f"{k}cat: {v} codes ({v/len(cats_per_code):.1%} of {len(cats_per_code)})")
multi_codes = sorted(cats_per_code[cats_per_code >= 2].index)
print(f"multi_cat_codes={len(multi_codes)}/{len(cats_per_code)} ({len(multi_codes)/len(cats_per_code):.1%})")
print(f"single_cat_codes={int((cats_per_code == 1).sum())}")
# identity: excess memberships == sum over multi codes of (cats-1)
assert sum_uniq - a.code.nunique() == int(sum(int(cats_per_code[code]) - 1 for code in multi_codes))

# ---- pairwise overlap matrix (common codes) ----
print("\n== pairwise common-code matrix (diag=uniq codes in category) ==")
header = "cat\\cat     " + " ".join(f"{cat[:10]:>10s}" for cat in CATS)
print(header)
matrix = {}
for c1 in CATS:
    row = []
    for c2 in CATS:
        v = len(sets[c1] & sets[c2]); matrix[(c1, c2)] = v; row.append(v)
    print(f"{c1:12s}" + " ".join(f"{v:10d}" for v in row))
for c1, c2 in combinations(CATS, 2):
    assert matrix[(c1, c2)] == matrix[(c2, c1)]
    assert matrix[(c1, c1)] == len(sets[c1])
print("\n== nonzero off-diagonal pairs ==")
nz = [(c1, c2, matrix[(c1, c2)]) for c1, c2 in combinations(CATS, 2) if matrix[(c1, c2)] > 0]
if nz:
    for c1, c2, v in sorted(nz, key=lambda x: -x[2]):
        common = sorted(sets[c1] & sets[c2])
        print(f"{c1} x {c2}: {v} codes {','.join(common)} "
              f"(jaccard={v/len(sets[c1]|sets[c2]):.3f} of union {len(sets[c1]|sets[c2])})")
else:
    print("none")
print(f"pairs_total={len(list(combinations(CATS,2)))} pairs_nonzero={len(nz)} pairs_zero={len(list(combinations(CATS,2)))-len(nz)}")
# pair incidences identity: sum over codes C(cats,2)
from math import comb
assert sum(v for _, _, v in nz) == int(sum(comb(int(k), 2) for k in cats_per_code))

# ---- multi-category code list ----
print("\n== multi-category code list ==")
if multi_codes:
    for code in multi_codes:
        s = a[a.code == code].sort_values(["notice_date", "category"])
        cats = sorted(s.category.unique(), key=CATS.index)
        dates = sorted(s.notice_date.unique())
        # same-date cross-category? dates where >=2 categories appear
        same_date = [dt for dt, g in s.groupby("notice_date") if g.category.nunique() >= 2]
        print(f"{code} cats={len(cats)}[{'+'.join(cats)}] events={len(s)} "
              f"dates={','.join(dates)} same_date_cross_cat={','.join(same_date) if same_date else '-'}")
        for _, r in s.iterrows():
            print(f"    {r.notice_date} {r.category:12s} stage={r.stage:8s} title={r.title[:80]}")
else:
    print("none")
multi_events = int(a.code.isin(multi_codes).sum()) if multi_codes else 0
print(f"multi_cat_events={multi_events}/{len(a)} ({multi_events/len(a):.1%})")

# ---- exact category-combination counts ----
print("\n== exact category combination per code ==")
combo = a.groupby("code").category.apply(lambda x: "+".join(sorted(set(x), key=CATS.index)))
for k, v in combo.value_counts().items():
    print(f"{k}: {v} codes")
assert int(combo.value_counts().sum()) == a.code.nunique()

# ---- diagnostic: title-level all_matches suppressed by priority ----
print("\n== diagnostic: title-level all_matches (priority-suppressed) ==")
for label, frame in (("dedup189", a), ("control372", d)):
    mh = frame[frame.n_all_matches >= 2]
    print(f"{label}: multi_hit_events={len(mh)}/{len(frame)} uniq_codes={mh.code.nunique()}")
    for k, v in mh.all_matches.value_counts().items():
        print(f"    {k}: {v}")
    for _, r in mh.iterrows():
        print(f"    {r.code} {r.notice_date} primary={r.category} all={r.all_matches} title={r.title[:80]}")

# ---- control: overlap before audit dedup (372) ----
print("\n== control [372 before audit dedup] ==")
sets372 = {cat: set(d.loc[d.category == cat, "code"]) for cat in CATS}
cpc372 = d.groupby("code").category.nunique()
print("cats_per_code_372=" + ",".join(f"{k}cat:{v}codes" for k, v in cpc372.value_counts().sort_index().items()))
print(f"multi_cat_codes_372={int((cpc372>=2).sum())}/{d.code.nunique()} uniq372={d.code.nunique()}")
for c1, c2 in combinations(CATS, 2):
    v = len(sets372[c1] & sets372[c2])
    if v:
        print(f"372 {c1} x {c2}: {v} codes {','.join(sorted(sets372[c1]&sets372[c2]))}")

print("\nnote: primary category is priority-single; a single announcement hitting 2 classes counts once (see all_matches diagnostic).")
print("note: counts only; no isST filter (point-in-time isST missing=fail-closed); 12-01..06 gap unverified; main-board raw universe only (4906).")
print("formal_pass=0 strategy_return_tested=0 all_asserts_pass exit=0")
