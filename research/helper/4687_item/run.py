#!/usr/bin/env python3
"""4687 isST 2026破裂码清单（续4676）。只读本地数据，不推仓库。
口径: ret=close/prev_close-1; 破裂 = isST==1 且 |ret|>0.055 且 ret 可算(prev_close>0, close>0)。
gap_20261214/15.csv 先查: 含2026-12行但无 isST 列; 且主文件已含该两日(isST留空),
故不合并(合并=重复行+isST仍缺, 用旧值冒充违反fail-closed)。脚本内实测验证此判断。
"""
import csv, gzip, collections, statistics, os

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
GAPS = [os.path.join(BASE, "gap_20261214.csv"), os.path.join(BASE, "gap_20261215.csv")]

def pct(n, d):
    return f"{100*n/d:.4f}%" if d else "NA"

# --- gap 文件检查 ---
print("== gap文件检查 ==")
for g in GAPS:
    with open(g, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        cols = r.fieldnames
        dates = collections.Counter()
        n = 0
        for row in r:
            n += 1
            dates[row["date"]] += 1
    print(f"{os.path.basename(g)}: rows={n} cols={cols} has_isST={'isST' in cols} dates={dict(sorted(dates.items()))}")

# --- 主文件扫描 ---
total = 0
date_min, date_max = None, None
rows_by_date_tail = collections.Counter()          # 2026-12 各日行数
isst_nonnull_by_date_tail = collections.Counter() # 2026-12 各日 isST 非空行数
isst_missing_by_year = collections.Counter()
rows_by_year = collections.Counter()
max_date_isst_nonnull = None
# year -> [isST1行, isST1且ret可算行, 破裂行, set(破裂码), set(isST1码)]
yr = collections.defaultdict(lambda: [0, 0, 0, set(), set()])
# 2026 破裂明细
brk_month = collections.Counter()                 # month -> 破裂行
brk_month_codes = collections.defaultdict(set)
isst_month_2026 = collections.Counter()           # month -> isST1行
isst_month_valid_2026 = collections.Counter()     # month -> isST1且ret可算
band = collections.Counter()                      # |ret|分档
sign = collections.Counter()
per_code = collections.Counter()                  # code -> 破裂行数
code_first, code_last, code_maxabs = {}, {}, {}
brk_dates = []
max_abs_ret = 0.0
over_105 = 0                                      # |ret|>=10.5% 子集
isst1_2026_invalid_ret = 0
# 2026 isST码的非破裂侧: 每码 isST1行数 / 最大|ret|
code_isst_rows_2026 = collections.Counter()
code_maxabs_all_2026 = {}
code_isst_first_2026, code_isst_last_2026 = {}, {}
code_isst_prejul_2026 = collections.Counter()   # 2026-01~06 isST1行
code_maxabs_prejul_2026 = {}

with gzip.open(MAIN, "rt", newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)
    print(f"\n== 主文件 ==\n{MAIN}\ncols={r.fieldnames}")
    for row in r:
        total += 1
        d = row["date"]; y = d[:4]; code = row["code"]
        rows_by_year[y] += 1
        if date_min is None or d < date_min: date_min = d
        if date_max is None or d > date_max: date_max = d
        isst_raw = (row["isST"] or "").strip()
        if d >= "2026-12-01":
            rows_by_date_tail[d] += 1
            if isst_raw != "":
                isst_nonnull_by_date_tail[d] += 1
        if isst_raw == "":
            isst_missing_by_year[y] += 1
        else:
            if max_date_isst_nonnull is None or d > max_date_isst_nonnull:
                max_date_isst_nonnull = d
        # isST 解析: 容忍 '1' / '1.0'
        try:
            isst = float(isst_raw) if isst_raw != "" else None
        except ValueError:
            isst = None
        if isst != 1.0:
            continue
        e = yr[y]
        e[0] += 1
        e[4].add(code)
        try:
            close = float(row["close"]); prev = float(row["prev_close"])
        except (ValueError, TypeError):
            close = prev = 0.0
        valid = prev > 0 and close > 0
        if y == "2026":
            isst_month_2026[d[:7]] += 1
            code_isst_rows_2026[code] += 1
            if code not in code_isst_first_2026 or d < code_isst_first_2026[code]: code_isst_first_2026[code] = d
            if code not in code_isst_last_2026 or d > code_isst_last_2026[code]: code_isst_last_2026[code] = d
            if d < "2026-07-01": code_isst_prejul_2026[code] += 1
            if not valid:
                isst1_2026_invalid_ret += 1
        if not valid:
            continue
        ret = close / prev - 1.0
        e[1] += 1
        if y == "2026":
            isst_month_valid_2026[d[:7]] += 1
            a = abs(ret)
            if a > code_maxabs_all_2026.get(code, -1):
                code_maxabs_all_2026[code] = a
            if d < "2026-07-01" and a > code_maxabs_prejul_2026.get(code, -1):
                code_maxabs_prejul_2026[code] = a
        if abs(ret) > 0.055:
            e[2] += 1
            e[3].add(code)
            if y == "2026":
                a = abs(ret)
                brk_month[d[:7]] += 1
                brk_month_codes[d[:7]].add(code)
                if a < 0.07: band["5.5-7%"] += 1
                elif a < 0.095: band["7-9.5%"] += 1
                else: band[">=9.5%"] += 1
                if a >= 0.105: over_105 += 1
                sign["ret>0" if ret > 0 else "ret<0"] += 1
                per_code[code] += 1
                brk_dates.append(d)
                if code not in code_first or d < code_first[code]: code_first[code] = d
                if code not in code_last or d > code_last[code]: code_last[code] = d
                if a > code_maxabs.get(code, -1): code_maxabs[code] = a
                if a > max_abs_ret: max_abs_ret = a

print(f"total_rows={total} date_range={date_min}..{date_max}")
print(f"rows_by_year={dict(sorted(rows_by_year.items()))}")
print(f"isST_missing_by_year={dict(sorted(isst_missing_by_year.items()))}")
print(f"max_date_with_isST_nonnull={max_date_isst_nonnull}")
print("2026-12各日: date rows isST_nonnull")
for d in sorted(rows_by_date_tail):
    print(f"  {d} {rows_by_date_tail[d]} {isst_nonnull_by_date_tail[d]}")

print("\n== 分年对照 (isST=1, 破裂=|ret|>5.5%) ==")
print("year isST1_rows isST1_valid_ret break_rows break_rate_of_valid break_codes isST1_codes")
for y in sorted(yr):
    e = yr[y]
    print(f"{y} {e[0]} {e[1]} {e[2]} {pct(e[2], e[1])} {len(e[3])} {len(e[4])}")
pool = [sum(yr[y][i] for y in ("2023", "2024", "2025")) for i in range(3)]
pool_brk_codes = set().union(*[yr[y][3] for y in ("2023", "2024", "2025")])
pool_isst_codes = set().union(*[yr[y][4] for y in ("2023", "2024", "2025")])
print(f"2023-2025 pooled {pool[0]} {pool[1]} {pool[2]} {pct(pool[2], pool[1])} {len(pool_brk_codes)} {len(pool_isst_codes)}")
print("注: 2023仅2023-12-12起(见manifest口径, 本脚本实测date_min如上)")

e26 = yr["2026"]
print("\n== 2026破裂汇总 ==")
print(f"2026_isST1_rows={e26[0]} valid_ret={e26[1]} invalid_ret={isst1_2026_invalid_ret}")
print(f"break_rows={e26[2]} break_share_of_isST1_rows={pct(e26[2], e26[0])} break_share_of_valid={pct(e26[2], e26[1])}")
print(f"break_codes={len(per_code)} isST1_codes_2026={len(e26[4])} break_code_share={pct(len(per_code), len(e26[4]))}")
print(f"nonbreak_isST1_codes_2026={len(e26[4]) - len(per_code)}")
print(f"break_first_date={min(brk_dates) if brk_dates else None} break_last_date={max(brk_dates) if brk_dates else None}")
print(f"max_abs_ret_break={max_abs_ret:.6f} rows_absret>=10.5%={over_105}")
print(f"band_5.5-7={band['5.5-7%']} ({pct(band['5.5-7%'], e26[2])}) "
      f"band_7-9.5={band['7-9.5%']} ({pct(band['7-9.5%'], e26[2])}) "
      f"band_>=9.5={band['>=9.5%']} ({pct(band['>=9.5%'], e26[2])})")
print(f"sign: ret>0={sign['ret>0']} ret<0={sign['ret<0']}")

print("\n== 2026按月 ==")
print("month isST1_rows isST1_valid break_rows break_rate_of_valid break_codes")
for m in sorted(isst_month_2026):
    print(f"{m} {isst_month_2026[m]} {isst_month_valid_2026[m]} {brk_month[m]} "
          f"{pct(brk_month[m], isst_month_valid_2026[m])} {len(brk_month_codes[m])}")

print("\n== 每码破裂行数分布 (2026) ==")
counts = sorted(per_code.values())
if counts:
    print(f"codes={len(counts)} min={counts[0]} median={statistics.median(counts)} "
          f"mean={statistics.mean(counts):.4f} max={counts[-1]}")
    bins = [("1", lambda c: c == 1), ("2-5", lambda c: 2 <= c <= 5),
            ("6-10", lambda c: 6 <= c <= 10), ("11-20", lambda c: 11 <= c <= 20),
            ("21-50", lambda c: 21 <= c <= 50), (">50", lambda c: c > 50)]
    for name, fn in bins:
        cs = [c for c in per_code if fn(per_code[c])]
        print(f"  rows_per_code {name}: codes={len(cs)} break_rows={sum(per_code[c] for c in cs)}")
    top10_rows = sum(sorted(counts, reverse=True)[:10])
    print(f"  top10_codes_break_rows={top10_rows} share={pct(top10_rows, e26[2])}")
    # 破裂码在其自身2026 isST1行中的破裂占比分布(陈旧vs偶发判别线索, 只描述)
    ratios = sorted(per_code[c] / code_isst_rows_2026[c] for c in per_code)
    print(f"  per_code_break_ratio_of_own_isST1_rows: median={statistics.median(ratios):.4f} "
          f"codes_ratio>=10%={sum(1 for x in ratios if x >= 0.10)} codes_ratio<2%={sum(1 for x in ratios if x < 0.02)}")
    # 未破裂码的最大|ret|分布
    nb_max = sorted(code_maxabs_all_2026[c] for c in e26[4] if c not in per_code and c in code_maxabs_all_2026)
    if nb_max:
        print(f"  nonbreak_codes_max_abs_ret: n={len(nb_max)} median={statistics.median(nb_max):.6f} max={nb_max[-1]:.6f}")

print("\n== 结构断点诊断 (只描述, 原因未核实) ==")
h1_brk = sum(v for m, v in brk_month.items() if m <= "2026-06")
h1_valid = sum(v for m, v in isst_month_valid_2026.items() if m <= "2026-06")
h2_brk = e26[2] - h1_brk
h2_valid = e26[1] - h1_valid
print(f"2026-01~06 break={h1_brk} valid={h1_valid} rate={pct(h1_brk, h1_valid)}")
print(f"2026-07~12 break={h2_brk} valid={h2_valid} rate={pct(h2_brk, h2_valid)}")
fb_month = collections.Counter(d[:7] for d in code_first.values())
print(f"first_break_by_month={dict(sorted(fb_month.items()))}")
fb_date = collections.Counter(code_first.values())
print(f"first_break_top_dates={fb_date.most_common(5)}")
print(f"codes_first_break_2026-07-06_or_07={fb_date['2026-07-06'] + fb_date['2026-07-07']}")
for label, codes in [("break_codes", list(per_code)),
                     ("nonbreak_codes", [c for c in e26[4] if c not in per_code])]:
    pre = [c for c in codes if code_isst_prejul_2026[c] > 0]
    print(f"{label}: n={len(codes)} with_isST1_rows_2026-01~06={len(pre)} without={len(codes)-len(pre)}")
    pm = sorted(code_maxabs_prejul_2026[c] for c in pre if c in code_maxabs_prejul_2026)
    if pm:
        print(f"  {label}_prejul_max_abs_ret: n={len(pm)} median={statistics.median(pm):.6f} max={pm[-1]:.6f} codes_max>5.5%={sum(1 for x in pm if x>0.055)}")
    fm = collections.Counter(code_isst_first_2026[c][:7] for c in codes)
    lm = collections.Counter(code_isst_last_2026[c][:7] for c in codes)
    print(f"  {label}_isST1_first_month={dict(sorted(fm.items()))}")
    print(f"  {label}_isST1_last_month={dict(sorted(lm.items()))}")
    print(f"  {label}_with_isST1_last_month>=2026-07={sum(1 for c in codes if code_isst_last_2026[c] >= '2026-07-01')}")

print("\n== 破裂码清单全表 (2026, 按破裂行数降序) ==")
print("code break_rows isST1_rows_2026 break_ratio first_break last_break max_abs_ret")
for code, n in sorted(per_code.items(), key=lambda kv: (-kv[1], kv[0])):
    print(f"{code} {n} {code_isst_rows_2026[code]} {n/code_isst_rows_2026[code]:.4f} "
          f"{code_first[code]} {code_last[code]} {code_maxabs[code]:.6f}")
print("\nformal_pass=0")
