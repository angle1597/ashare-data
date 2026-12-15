#!/usr/bin/env python3
"""4084 回购三格900篇字段质量审计: 只审计不改数不测收益.
Inputs: ../4041_task/merged_fields_600.csv (4026+4036)
        ./parsed_fields3_4076.csv (4076, PAT get-file from research/helper/4076_回购第三格解析/parsed_fields3.csv)
Output: stdout (redirect to output.txt) + anomalies.csv
"""
import csv, collections, datetime, statistics, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
rows = []
with open(os.path.join(BASE, "..", "4041_task", "merged_fields_600.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows.append(dict(grid=r["source_grid"], date=r["announce_date"], code=r["code"], name=r["name"],
                         art=r["art_code"], title=r["title"], cat=r["title_cat"], group=r["title_group"],
                         http=r["http_status"], body=r["body_chars"], low=r["amt_low_wan"],
                         high=r["amt_high_wan"], amt_rule=r["amt_rule"], cap=r["cap_yuan"],
                         cap_rule=r["cap_rule"], both_stored=r["both_fields"]))
with open(os.path.join(BASE, "parsed_fields3_4076.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows.append(dict(grid="4076", date=r["announce_date"], code=r["code"], name=r["name"],
                         art=r["art_code"], title=r["title"], cat=r["class4031"], group=r["group4031"],
                         http=r["http_status"], body=r["body_chars"], low=r["amt_low_wan"],
                         high=r["amt_high_wan"], amt_rule=r["amt_rule"], cap=r["cap_yuan"],
                         cap_rule=r["cap_rule"], both_stored=""))

def num(s):
    try: return float(s) if s not in ("", None) else None
    except ValueError: return "PARSE_ERR"
for r in rows:
    r["low_n"], r["high_n"], r["cap_n"] = num(r["low"]), num(r["high"]), num(r["cap"])
    try: r["body_n"] = int(float(r["body"])) if r["body"] != "" else None
    except ValueError: r["body_n"] = None
    try: r["date_d"] = datetime.date.fromisoformat(r["date"])
    except ValueError: r["date_d"] = None

anomalies = []  # (check, row, detail)
def flag(check, r, detail=""):
    anomalies.append((check, r, detail))

print(f"ROWS total={len(rows)} by_grid={dict(sorted(collections.Counter(r['grid'] for r in rows).items()))}")
print(f"CLASS by_cat={dict(sorted(collections.Counter(r['cat'] for r in rows).items()))} by_group={dict(sorted(collections.Counter(r['group'] for r in rows).items()))}")
print(f"DATE min={min(r['date'] for r in rows)} max={max(r['date'] for r in rows)} parse_err={sum(r['date_d'] is None for r in rows)}")
for r in rows:
    if r["date_d"] is None: flag("date_parse_err", r, r["date"])
    elif not (2021 <= r["date_d"].year <= 2026): flag("date_out_of_2021_2026", r, r["date"])
    m = re.match(r"^AN(\d{8})", r["art"] or "")
    if not m: flag("art_code_format", r, r["art"])
    elif r["date_d"]:
        try:
            ad = datetime.datetime.strptime(m.group(1), "%Y%m%d").date()
            diff = (r["date_d"] - ad).days
            if diff < -1 or diff > 30: flag("art_date_vs_announce_diff", r, f"art_date={ad} diff_days={diff}")
        except ValueError: flag("art_date_parse_err", r, r["art"])
    if not re.fullmatch(r"\d{6}", r["code"] or ""): flag("code_format", r, r["code"])
    elif r["code"][:3] not in ("000","001","002","003","600","601","603","605"): flag("code_non_mainboard_prefix", r, r["code"])
    if not r["name"]: flag("name_empty", r)
    if not r["title"]: flag("title_empty", r)
    if r["http"] != "200": flag("http_not_200", r, r["http"])
    if r["body_n"] is None: flag("body_chars_missing", r, r["body"])
    elif r["body_n"] <= 200: flag("body_chars_le200", r, str(r["body_n"]))

# duplicates
for key, label in [(lambda r: r["art"], "art_code"), (lambda r: (r["date"], r["code"], r["title"]), "date_code_title"),
                   (lambda r: (r["date"], r["code"]), "date_code")]:
    c = collections.Counter(key(r) for r in rows)
    dups = {k: v for k, v in c.items() if v > 1}
    print(f"DUP {label} dup_keys={len(dups)} dup_rows={sum(dups.values())} examples={list(dups.items())[:10]}")
    if label != "date_code":
        for r in rows:
            if c[key(r)] > 1: flag(f"dup_{label}", r, str(key(r)))
grids = {g: {r["art"] for r in rows if r["grid"] == g} for g in ("4026", "4036", "4076")}
print(f"DUP intersection 4026&4036={len(grids['4026']&grids['4036'])} 4026&4076={len(grids['4026']&grids['4076'])} 4036&4076={len(grids['4036']&grids['4076'])} unique_art={len(set(r['art'] for r in rows))} unique_code={len(set(r['code'] for r in rows))} empty_art={sum(not r['art'] for r in rows)}")

# numeric sanity. Prior sane bands (4026/4036/4041/4076): amt_high 100万~200亿元 => high_wan in [100,2000000]; cap in [0.5,2000] yuan.
for r in rows:
    for field in ("low_n", "high_n", "cap_n"):
        if r[field] == "PARSE_ERR": flag(f"{field}_parse_err", r, r[field[:-2]])
    lo, hi, cap = r["low_n"], r["high_n"], r["cap_n"]
    if isinstance(lo, float) and lo <= 0: flag("amt_low_le0", r, str(lo))
    if isinstance(hi, float) and hi <= 0: flag("amt_high_le0", r, str(hi))
    if isinstance(lo, float) and isinstance(hi, float):
        if lo > hi: flag("amt_low_gt_high", r, f"low_wan={lo} high_wan={hi}")
        if lo == hi: flag("amt_low_eq_high", r, f"low_wan={lo} high_wan={hi} amt_rule={r['amt_rule']}")
        if hi > 0 and lo / hi > 1: pass  # covered above
        if lo > 0 and hi / lo > 10: flag("amt_high_low_ratio_gt10", r, f"low={lo} high={hi} ratio={hi/lo:.2f}")
        if lo > 0 and 1 < hi / lo < 1.1: flag("amt_range_narrow_ratio_lt1.1", r, f"low={lo} high={hi} ratio={hi/lo:.4f}")
    if isinstance(hi, float) and not (100 <= hi <= 2000000): flag("amt_high_outside_100wan_200yi", r, f"high_wan={hi}")
    if isinstance(lo, float) and not (10 <= lo <= 2000000): flag("amt_low_outside_10wan_200yi", r, f"low_wan={lo}")
    if isinstance(hi, float) and hi >= 500000: flag("amt_high_ge50yi_wan500000", r, f"high_wan={hi}")
    if isinstance(cap, float):
        if cap <= 0: flag("cap_le0", r, str(cap))
        if not (0.5 <= cap <= 2000): flag("cap_outside_0.5_2000", r, str(cap))
        if cap > 200: flag("cap_gt200", r, str(cap))
        if cap < 2: flag("cap_lt2", r, str(cap))
        if round(cap, 2) != cap: flag("cap_decimals_gt2", r, str(cap))
    # rule/value consistency
    if r["amt_rule"] == "miss" and hi is not None: flag("amt_rule_miss_but_high_present", r, f"high={hi}")
    if r["amt_rule"] != "miss" and hi is None: flag("amt_rule_nonmiss_but_high_missing", r, r["amt_rule"])
    if r["cap_rule"] == "miss" and cap is not None: flag("cap_rule_miss_but_cap_present", r, f"cap={cap}")
    if r["cap_rule"] != "miss" and cap is None: flag("cap_rule_nonmiss_but_cap_missing", r, r["cap_rule"])
    if r["both_stored"] != "":
        expect = "1" if (hi is not None and cap is not None) else "0"
        if r["both_stored"] != expect: flag("both_fields_inconsistent", r, f"stored={r['both_stored']} expect={expect}")

def pct(vals):
    v = sorted(vals); n = len(v)
    q = lambda p: v[min(n-1, int(p*n))]
    return f"n={n} min={v[0]} p1={q(0.01)} p5={q(0.05)} median={statistics.median(v)} p95={q(0.95)} p99={q(0.99)} max={v[-1]}"
for field in ("low_n", "high_n", "cap_n", "body_n"):
    vals = [r[field] for r in rows if isinstance(r[field], (int, float))]
    print(f"DIST {field} {pct(vals)} missing={len(rows)-len(vals)}")
ratios = [r["high_n"]/r["low_n"] for r in rows if isinstance(r["low_n"], float) and isinstance(r["high_n"], float) and r["low_n"] > 0]
print(f"DIST amt_high_low_ratio {pct(ratios)}")
for field in ("high_n", "cap_n"):
    srt = sorted([r for r in rows if isinstance(r[field], float)], key=lambda r: r[field])
    print(f"EXTREME {field} smallest5=" + "; ".join(f"{r['date']} {r['code']} {r['name']} grid={r['grid']} {field}={r[field]} low={r['low_n']} high={r['high_n']} cap={r['cap_n']} art={r['art']}" for r in srt[:5]))
    print(f"EXTREME {field} largest5=" + "; ".join(f"{r['date']} {r['code']} {r['name']} grid={r['grid']} {field}={r[field]} low={r['low_n']} high={r['high_n']} cap={r['cap_n']} art={r['art']}" for r in srt[-5:]))

# completeness + coverage reconcile
def cov(sub, label):
    n = len(sub); both = sum(r["high_n"] is not None and r["cap_n"] is not None for r in sub)
    print(f"COVERAGE {label} n={n} amt_high={sum(r['high_n'] is not None for r in sub)}/{n} cap={sum(r['cap_n'] is not None for r in sub)}/{n} both={both}/{n}={both/n:.4f}" if n else f"COVERAGE {label} n=0")
cov(rows, "all900_uncleaned")
cov([r for r in rows if r["group"] != "pollution"], "all900_main_excl_pollution")
cov([r for r in rows if r["group"] == "keep"], "all900_strict_keep_only")
for g in ("4026", "4036", "4076"):
    cov([r for r in rows if r["grid"] == g], f"grid{g}_uncleaned")
    cov([r for r in rows if r["grid"] == g and r["group"] != "pollution"], f"grid{g}_main")
print(f"COMPLETENESS low={sum(r['low_n'] is not None for r in rows)}/900 high={sum(r['high_n'] is not None for r in rows)}/900 cap={sum(r['cap_n'] is not None for r in rows)}/900 low_and_high={sum(r['low_n'] is not None and r['high_n'] is not None for r in rows)}/900 only_high_no_low={sum(r['low_n'] is None and r['high_n'] is not None for r in rows)} only_low_no_high={sum(r['low_n'] is not None and r['high_n'] is None for r in rows)}")

# miss classification
miss = [r for r in rows if not (r["high_n"] is not None and r["cap_n"] is not None)]
def miss_type(r):
    return "both_miss" if r["high_n"] is None and r["cap_n"] is None else ("amt_only_miss" if r["high_n"] is None else "cap_only_miss")
print(f"MISS total={len(miss)}/900 by_type={dict(sorted(collections.Counter(miss_type(r) for r in miss).items()))}")
for dim in ("grid", "group", "cat"):
    print(f"MISS by_{dim}={dict(sorted(collections.Counter(r[dim] for r in miss).items()))} | by_{dim}_type={dict(sorted(collections.Counter((r[dim], miss_type(r)) for r in miss).items(), key=str))}")
print(f"MISS by_year={dict(sorted(collections.Counter(r['date'][:4] for r in miss).items()))}")
print(f"MISS main_excl_pollution={sum(r['group']!='pollution' for r in miss)} strict_keep={sum(r['group']=='keep' for r in miss)} pollution={sum(r['group']=='pollution' for r in miss)} hetero={sum(r['group']=='hetero' for r in miss)}")
print(f"RULES amt={dict(sorted(collections.Counter(r['amt_rule'] for r in rows).items()))}")
print(f"RULES cap={dict(sorted(collections.Counter(r['cap_rule'] for r in rows).items()))}")
print(f"RULES amt_by_grid=" + " ".join(f"{g}:{dict(sorted(collections.Counter(r['amt_rule'] for r in rows if r['grid']==g).items()))}" for g in ("4026","4036","4076")))
for r in sorted(miss, key=lambda r: (r["date"], r["code"])):
    print(f"MISS_LIST {r['date']} {r['code']} {r['name']} grid={r['grid']} cat={r['cat']} group={r['group']} type={miss_type(r)} amt_rule={r['amt_rule']} cap_rule={r['cap_rule']} low={r['low_n']} high={r['high_n']} cap={r['cap_n']} body={r['body_n']} art={r['art']} title={r['title']}")

cnt = collections.Counter(c for c, _, _ in anomalies)
print(f"ANOMALY total_flags={len(anomalies)} distinct_rows={len(set(id(r) for _, r, _ in anomalies))} by_check={dict(sorted(cnt.items()))}")
for check, r, detail in sorted(anomalies, key=lambda x: (x[0], x[1]["date"], x[1]["code"])):
    print(f"ANOMALY {check} {r['date']} {r['code']} {r['name']} grid={r['grid']} cat={r['cat']} low={r['low_n']} high={r['high_n']} cap={r['cap_n']} amt_rule={r['amt_rule']} cap_rule={r['cap_rule']} body={r['body_n']} art={r['art']} detail={detail} title={r['title']}")
with open(os.path.join(BASE, "anomalies.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["check","grid","announce_date","code","name","art_code","title_cat","title_group","amt_low_wan","amt_high_wan","amt_rule","cap_yuan","cap_rule","body_chars","detail","title"])
    for check, r, detail in sorted(anomalies, key=lambda x: (x[0], x[1]["date"], x[1]["code"])):
        w.writerow([check, r["grid"], r["date"], r["code"], r["name"], r["art"], r["cat"], r["group"], r["low"], r["high"], r["amt_rule"], r["cap"], r["cap_rule"], r["body"], detail, r["title"]])
print("formal_pass=0 (field quality audit only, no values changed, no return test)")
