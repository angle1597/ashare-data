#!/usr/bin/env python3
"""4117 回购七格2101篇合并字段表与硬异常标注（只落表，不测收益）。
Inputs (local workspace layout):
  ../4041_task/merged_fields_600.csv   (4026+4036, source_grid column)
  ../4084_task/parsed_fields3_4076.csv (4076)
  ../4081_task/parsed_fields4.csv      (4081)
  ../4086_task/parsed_fields5.csv      (4086)
  ../4111_task/parsed_fields6.csv      (4111)
  ../4116_task/parsed_fields7.csv      (4116, 301 rows)
  ../4084_task/anomalies.csv           (4084 audit reference)
Output: merged_fields.csv (2101 rows + hard_anomaly/hard_anomaly_note columns) + stdout ledger.
Hard anomalies: annotate only, numbers unchanged, not excluded.
Rerun: python3 -u run.py > output.txt
"""
import csv, os, collections, itertools
BASE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(BASE)
GRIDS = ("4026", "4036", "4076", "4081", "4086", "4111", "4116")

def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rows = []
for r in load(os.path.join(W, "4041_task", "merged_fields_600.csv")):
    rows.append(dict(source_grid=r["source_grid"], announce_date=r["announce_date"], code=r["code"],
                     name=r["name"], art_code=r["art_code"], title=r["title"],
                     title_cat=r["title_cat"], title_group=r["title_group"],
                     http_status=r["http_status"], body_chars=r["body_chars"],
                     amt_low_wan=r["amt_low_wan"], amt_high_wan=r["amt_high_wan"], amt_rule=r["amt_rule"],
                     cap_yuan=r["cap_yuan"], cap_rule=r["cap_rule"]))
for grid, path in [("4076", os.path.join(W, "4084_task", "parsed_fields3_4076.csv")),
                   ("4081", os.path.join(W, "4081_task", "parsed_fields4.csv")),
                   ("4086", os.path.join(W, "4086_task", "parsed_fields5.csv")),
                   ("4111", os.path.join(W, "4111_task", "parsed_fields6.csv")),
                   ("4116", os.path.join(W, "4116_task", "parsed_fields7.csv"))]:
    for r in load(path):
        rows.append(dict(source_grid=grid, announce_date=r["announce_date"], code=r["code"],
                         name=r["name"], art_code=r["art_code"], title=r["title"],
                         title_cat=r["class4031"], title_group=r["group4031"],
                         http_status=r["http_status"], body_chars=r["body_chars"],
                         amt_low_wan=r["amt_low_wan"], amt_high_wan=r["amt_high_wan"], amt_rule=r["amt_rule"],
                         cap_yuan=r["cap_yuan"], cap_rule=r["cap_rule"]))

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None

# hard anomaly scan over all 2101 (same bands as 4084/4087): low>high; amt_high outside [100,2000000]wan; cap outside [0.5,2000]yuan
for r in rows:
    lo, hi, cap = num(r["amt_low_wan"]), num(r["amt_high_wan"]), num(r["cap_yuan"])
    notes = []
    if lo is not None and hi is not None and lo > hi:
        notes.append(f"amt_low_gt_high low_wan={lo} high_wan={hi}")
    if hi is not None and not (100 <= hi <= 2000000):
        notes.append(f"amt_high_outside_100wan_200yi high_wan={hi}")
    if cap is not None and not (0.5 <= cap <= 2000):
        notes.append(f"cap_outside_0.5_2000 cap_yuan={cap}")
    r["both_fields"] = 1 if (hi is not None and cap is not None) else 0
    r["hard_anomaly"] = 1 if notes else 0
    r["hard_anomaly_note"] = "; ".join(notes) + ("; annotate_only_numbers_unchanged" if notes else "")

rows.sort(key=lambda r: (r["announce_date"], r["code"], r["art_code"]))
fields = ["source_grid","announce_date","code","name","art_code","title","title_cat","title_group",
          "http_status","body_chars","amt_low_wan","amt_high_wan","amt_rule","cap_yuan","cap_rule",
          "both_fields","hard_anomaly","hard_anomaly_note"]
with open(os.path.join(BASE, "merged_fields.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def cov(label, sub):
    n = len(sub)
    a = sum(num(r["amt_high_wan"]) is not None for r in sub)
    c = sum(num(r["cap_yuan"]) is not None for r in sub)
    b = sum(r["both_fields"] for r in sub)
    print(f"COVERAGE {label} n={n} amt_high={a}/{n}={a/n:.4f} cap={c}/{n}={c/n:.4f} both={b}/{n}={b/n:.4f}" if n else f"COVERAGE {label} n=0")

print(f"ROWS total={len(rows)} by_grid={dict(sorted(collections.Counter(r['source_grid'] for r in rows).items()))}")
print(f"CLASS by_cat={dict(sorted(collections.Counter(r['title_cat'] for r in rows).items()))} by_group={dict(sorted(collections.Counter(r['title_group'] for r in rows).items()))}")
print(f"DATE min={min(r['announce_date'] for r in rows)} max={max(r['announce_date'] for r in rows)}")
arts = [r["art_code"] for r in rows]
print(f"DUP art_code unique={len(set(arts))}/{len(arts)} dup_rows={len(arts)-len(set(arts))} empty_art={sum(not a for a in arts)} unique_code={len(set(r['code'] for r in rows))}")
grids = {g: {r["art_code"] for r in rows if r["source_grid"] == g} for g in GRIDS}
print("DUP intersections " + " ".join(f"{a}&{b}={len(grids[a]&grids[b])}" for a, b in itertools.combinations(GRIDS, 2)))
cov("all2101_uncleaned", rows)
cov("all2101_main_excl_pollution", [r for r in rows if r["title_group"] != "pollution"])
cov("all2101_strict_keep_only", [r for r in rows if r["title_group"] == "keep"])
for g in GRIDS:
    sub = [r for r in rows if r["source_grid"] == g]
    cov(f"grid{g}_uncleaned", sub)
    cov(f"grid{g}_main", [r for r in sub if r["title_group"] != "pollution"])
    cov(f"grid{g}_strict", [r for r in sub if r["title_group"] == "keep"])
for y in sorted({r["announce_date"][:4] for r in rows}):
    sub = [r for r in rows if r["announce_date"][:4] == y]
    cov(f"year{y}_uncleaned", sub)
    cov(f"year{y}_main", [r for r in sub if r["title_group"] != "pollution"])
    cov(f"year{y}_strict", [r for r in sub if r["title_group"] == "keep"])
hard = [r for r in rows if r["hard_anomaly"]]
print(f"HARD_ANOMALY count={len(hard)} (annotate only, numbers unchanged, still counted in coverage numerator if both_fields=1)")
for r in hard:
    print(f"HARD_ANOMALY {r['announce_date']} {r['code']} {r['name']} grid={r['source_grid']} low={r['amt_low_wan']} high={r['amt_high_wan']} cap={r['cap_yuan']} both={r['both_fields']} art={r['art_code']} note={r['hard_anomaly_note']}")
anom = load(os.path.join(W, "4084_task", "anomalies.csv"))
print(f"ANOMALIES4084 rows={len(anom)} checks={dict(sorted(collections.Counter(a['check'] for a in anom).items()))}")
print(f"MISS both_missing={sum(1-r['both_fields'] for r in rows)} by_group={dict(sorted(collections.Counter(r['title_group'] for r in rows if not r['both_fields']).items()))} by_grid={dict(sorted(collections.Counter(r['source_grid'] for r in rows if not r['both_fields']).items()))}")
print(f"REMAINING standard_pool=2101 parsed={len(rows)} remaining={2101-len(rows)}")
print("formal_pass=0")
