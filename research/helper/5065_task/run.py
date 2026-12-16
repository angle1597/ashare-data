#!/usr/bin/env python3
"""5065: 62池(seed0台账5017)单票1万/5万/20万占入场日成交额比分布。
台账无成交额字段 -> 用 ~/workspace/data-3y/ 日线 amount(元)按 symbol+entry_date 匹配。
data-3y 始 2023-12-12,此前入场无覆盖,只报覆盖子集,全期结论 HOLD,不外推不造数。
"""
import csv, gzip, statistics, collections, pathlib

LEDGER = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
DAILY = pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SIZES = [10_000, 50_000, 200_000]

rows = list(csv.DictReader(open(LEDGER)))
print(f"ledger_rows={len(rows)} cols={list(rows[0].keys())}")
amt_cols = [c for c in rows[0] if any(k in c.lower() for k in ("amount","amt","turnover","成交"))]
print(f"ledger_amount_cols={amt_cols}")
closed = [r for r in rows if r["status"] == "closed"]
print(f"closed={len(closed)} open_at_end={len(rows)-len(closed)}")
print("entry_by_year=" + str(dict(sorted(collections.Counter(r["entry_date"][:4] for r in closed).items()))))
print(f"entry_range={min(r['entry_date'] for r in closed)}~{max(r['entry_date'] for r in closed)}")

need = {(r["code"], r["entry_date"]) for r in closed}
found = {}
with gzip.open(DAILY, "rt", newline="") as f:
    rd = csv.DictReader(f)
    print(f"daily_cols={rd.fieldnames}")
    for d in rd:
        k = (d["symbol"], d["date"])
        if k in need:
            found[k] = d["amount"]

pre, inrange_nomatch, empty_amt, matched = [], [], [], []
for r in closed:
    k = (r["code"], r["entry_date"])
    if r["entry_date"] < "2023-12-12":
        pre.append(r)
    elif k not in found:
        inrange_nomatch.append(r)
    elif found[k] in ("", None) or float(found[k]) <= 0:
        empty_amt.append(r)
    else:
        matched.append((r, float(found[k])))

print(f"FUNNEL closed={len(closed)} pre_2023-12-12_no_coverage={len(pre)} "
      f"inrange_no_daily_row={len(inrange_nomatch)} inrange_amount_empty_or_le0={len(empty_amt)} matched={len(matched)}")
print(f"coverage_matched_share={len(matched)/len(closed):.4f}")
print("matched_by_year=" + str(dict(sorted(collections.Counter(r["entry_date"][:4] for r,_ in matched).items()))))
if inrange_nomatch:
    print("inrange_nomatch_examples=" + str([(r["code"],r["entry_date"]) for r in inrange_nomatch[:10]]))
if empty_amt:
    print("empty_amt_examples=" + str([(r["code"],r["entry_date"]) for r in empty_amt[:10]]))

def pct(sorted_vals, q):
    # nearest-rank
    import math
    i = max(0, math.ceil(q*len(sorted_vals))-1)
    return sorted_vals[i]

amounts = sorted(a for _, a in matched)
print(f"entry_amount_yuan n={len(amounts)} min={amounts[0]:.0f} p10={pct(amounts,0.10):.0f} "
      f"median={statistics.median(amounts):.0f} p90={pct(amounts,0.90):.0f} max={amounts[-1]:.0f}")
# thinnest 5
thin = sorted(matched, key=lambda x: x[1])[:5]
print("thinnest5=" + str([(r["code"], r["entry_date"], int(a)) for r, a in thin]))

for s in SIZES:
    ratios = sorted(s/a for _, a in matched)
    gt1 = sum(x > 0.01 for x in ratios); gt5 = sum(x > 0.05 for x in ratios)
    gt01 = sum(x > 0.001 for x in ratios)
    print(f"size={s} ratio_median={statistics.median(ratios):.6f} ({statistics.median(ratios)*100:.4f}%) "
          f"p90={pct(ratios,0.90):.6f} ({pct(ratios,0.90)*100:.4f}%) max={ratios[-1]:.6f} ({ratios[-1]*100:.4f}%) "
          f"gt0.1%={gt01}/{len(ratios)}={gt01/len(ratios):.4f} gt1%={gt1}/{len(ratios)}={gt1/len(ratios):.4f} "
          f"gt5%={gt5}/{len(ratios)}={gt5/len(ratios):.4f}")
print("note: ratios are size/entry_day_amount; entry is T+1 close per 5017, amount is full-day amount (not close-auction), so this is a scale gauge, not executable fill share.")
print("formal_pass=0")
keys = collections.Counter((r["code"], r["entry_date"]) for r, _ in matched)
dups = {k: v for k, v in keys.items() if v > 1}
print(f"matched_same_code_same_entry_day_dup_keys={len(dups)} max_multiplicity={max(keys.values())}")
