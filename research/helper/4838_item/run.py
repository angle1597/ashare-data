#!/usr/bin/env python3
"""HELPER 4838: preregister same-code/same-class/same-signal-date merge rule
for the 189 announcement narrow-gate dedup pool frozen in 4834.
Counts multi-row groups and freezes two weighting schemes ONLY:
  W = row-count weight (each entry_list row weight 1)
  D = code-dedup (each (code,class,signal_date) group weight 1) [primary]
Also counts D2=(code,signal_date) across classes descriptively to prevent
later cherry-picking. No returns, no parameter scan, formal_pass=0.
Input: 4834 entry_list.csv (code,class,signal_date,status); 188 verified
+ 1 provisional isolated. Provisional excluded from primary counts.
Run: python3 run.py
"""
import csv, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = [
    os.path.join(HERE, "..", "4834_item", "entry_list.csv"),
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0627-1216/4834_item/entry_list.csv"),
    os.path.join(HERE, "entry_list.csv"),
]
SRC = next((p for p in CANDIDATES if os.path.exists(p)), None)
assert SRC, "entry_list.csv not found in candidates"
print(f"entry_list_file={os.path.abspath(SRC)}")

with open(SRC, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
print(f"funnel_input_rows={len(rows)} expected4834=189 match={len(rows)==189}")
print("funnel_columns=" + ",".join(rows[0].keys()) if rows else "funnel_columns=NONE")
status = Counter(r["status"] for r in rows)
print("funnel_status=" + ",".join(f"{k}:{status[k]}" for k in sorted(status))
      + " expected4834=provisional:1,verified:188")
ver = [r for r in rows if r["status"] == "verified"]
prov = [r for r in rows if r["status"] == "provisional"]
other = [r for r in rows if r["status"] not in ("verified", "provisional")]
print(f"funnel_verified={len(ver)} funnel_provisional_isolated={len(prov)} funnel_other_status={len(other)}")
for r in prov:
    print(f"provisional_row code={r['code']} class={r['class']} signal_date={r['signal_date']} status={r['status']} primary_included=0")

# --- primary grouping: (code, class, signal_date) on verified rows ---
g = Counter((r["code"], r["class"], r["signal_date"]) for r in ver)
sizes = Counter(g.values())
multi = {k: v for k, v in g.items() if v > 1}
print(f"group_key=code+class+signal_date")
print(f"W_row_weight_units={len(ver)}")
print(f"D_code_dedup_units={len(g)}")
print(f"excess_rows_W_minus_D={len(ver)-len(g)}")
print(f"excess_share_of_W_pct={100*(len(ver)-len(g))/len(ver):.4f}" if ver else "excess_share_of_W_pct=NA")
print("group_size_distribution=" + ",".join(f"size{s}:{sizes[s]}groups" for s in sorted(sizes)))
print(f"multi_row_groups={len(multi)} multi_row_rows={sum(multi.values())} singleton_groups={sizes.get(1,0)}")
print(f"max_group_size={max(g.values()) if g else 0}")
for (code, cls, date), n in sorted(multi.items(), key=lambda kv: (-kv[1], kv[0][2], kv[0][1], kv[0][0])):
    print(f"multi_group code={code} class={cls} signal_date={date} rows={n} W_weight_pct={100*n/len(ver):.4f} D_weight_pct={100/len(g):.4f}")

# weight concentration (descriptive counting only)
w_hhi = sum((n/len(ver))**2 for n in g.values()) if ver else 0
d_hhi = sum((1/len(g))**2 for _ in g) if g else 0
print(f"W_group_HHI={w_hhi:.6f} D_group_HHI={d_hhi:.6f} note=descriptive_only")
print(f"multi_row_rows_share_of_W_pct={100*sum(multi.values())/len(ver):.4f} multi_groups_share_of_D_pct={100*len(multi)/len(g):.4f}")
top3 = sorted(g.values(), reverse=True)[:3]
print(f"top3_groups_rows={sum(top3)} top3_W_share_pct={100*sum(top3)/len(ver):.4f} top3_D_share_pct={100*3/len(g):.4f}")

# --- per class W vs D ---
classes = sorted(set(r["class"] for r in ver))
for cls in classes:
    sub = [r for r in ver if r["class"] == cls]
    gd = Counter((r["code"], r["class"], r["signal_date"]) for r in sub)
    mg = sum(1 for v in gd.values() if v > 1)
    print(f"class {cls} W={len(sub)} D={len(gd)} excess={len(sub)-len(gd)} multi_groups={mg} max_group={max(gd.values()) if gd else 0}")

# --- per signal_date W vs D ---
for date in sorted(set(r["signal_date"] for r in ver)):
    sub = [r for r in ver if r["signal_date"] == date]
    gd = Counter((r["code"], r["class"], r["signal_date"]) for r in sub)
    mg = sum(1 for v in gd.values() if v > 1)
    print(f"date {date} W={len(sub)} D={len(gd)} excess={len(sub)-len(gd)} multi_groups={mg}")

# --- D2 sensitivity count only: (code, signal_date) across classes ---
g2 = Counter((r["code"], r["signal_date"]) for r in ver)
sizes2 = Counter(g2.values())
multi2 = {k: v for k, v in g2.items() if v > 1}
print(f"D2_code_signal_across_class_units={len(g2)} D2_excess_vs_W={len(ver)-len(g2)} D_minus_D2={len(g)-len(g2)}")
print("D2_group_size_distribution=" + ",".join(f"size{s}:{sizes2[s]}groups" for s in sorted(sizes2)))
# cross-class same code+date groups (where D keeps >1 unit but D2 keeps 1)
by_cd = defaultdict(set)
for r in ver:
    by_cd[(r["code"], r["signal_date"])].add(r["class"])
cross = {k: sorted(v) for k, v in by_cd.items() if len(v) > 1}
print(f"cross_class_code_date_groups={len(cross)}")
for (code, date), clss in sorted(cross.items()):
    nrows = g2[(code, date)]
    print(f"cross_class code={code} signal_date={date} classes={'|'.join(clss)} rows={nrows} D_units={len(clss)} D2_units=1")

# --- same code repeated across dates/classes (frozen: NOT collapsed) ---
by_code = Counter(r["code"] for r in ver)
code_sizes = Counter(by_code.values())
print(f"verified_unique_codes={len(by_code)} expected4834=127 match={len(by_code)==127}")
print("rows_per_code_distribution=" + ",".join(f"rows{s}:{code_sizes[s]}codes" for s in sorted(code_sizes)))
print(f"max_rows_per_code={max(by_code.values()) if by_code else 0}")
for code, n in sorted(by_code.items(), key=lambda kv: (-kv[1], kv[0])):
    if n >= 3:
        dates = sorted(set(r["signal_date"] for r in ver if r["code"] == code))
        clss = sorted(set(r["class"] for r in ver if r["code"] == code))
        print(f"repeat_code code={code} rows={n} signal_dates={'|'.join(dates)} classes={'|'.join(clss)}")

# --- provisional group check (if it were verified, would it merge?) ---
for r in prov:
    key = (r["code"], r["class"], r["signal_date"])
    print(f"provisional_group_key={key} existing_verified_rows_same_key={g.get(key,0)} note=HOLD_until_calendar_verified")

# --- exact duplicate rows in entry_list (titles lost upstream, unverified) ---
exact = Counter((r["code"], r["class"], r["signal_date"], r["status"]) for r in rows)
print(f"exact_duplicate_keys_in_189={sum(1 for v in exact.values() if v>1)} note=titles_not_in_entry_list_UNVERIFIED")

print("preregistered_primary=W_vs_D_only D2=descriptive_count_only")
print("formal_pass=0 strategy_return_tested=0 parameter_scan=0 merge_rule_frozen=1")
