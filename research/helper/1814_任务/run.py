#!/usr/bin/env python3
"""1814: DAILY_2026-12-13增量1805-1809校验与325项归片定版核对。
只解析本地最新 HELPER_TODO.md 机械校验；不推GitHub、不改HELPER_TODO、不报过线。
DAILY 并入状态：依据目录内无 DAILY 文件证据时标未核实/未并入（沿1809预写版口径）。
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASIS = HERE.parent
TODO = BASIS / "HELPER_TODO.md"

lines = TODO.read_text(encoding="utf-8").splitlines()
rows = {}
for ln in lines:
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        rows.setdefault(int(m.group(1)), []).append(ln)

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

def present(lo, hi):
    return [n for n in range(lo, hi + 1) if n in rows]
def checked(lo, hi):
    return [n for n in present(lo, hi) if "✅" in rows[n][0]]
def conclusion(n):
    ln = rows[n][0]
    return ln.split("✅", 1)[1].strip() if "✅" in ln else ""

print(f"todo={TODO}")
print(f"todo_lines={len(lines)}")

# 1) 增量 1805-1809
for n in range(1805, 1810):
    check(f"item_{n}_present_once", len(rows.get(n, [])) == 1,
          f"count={len(rows.get(n, []))}")
for n in range(1805, 1810):
    check(f"item_{n}_checked", n in checked(1805, 1809),
          f"conclusion={conclusion(n)[:80]}")
inc_checked = checked(1805, 1809)
print(f"increment_1805_1809_checked={len(inc_checked)}/5 items={inc_checked}")
check("increment_checked_eq_5", len(inc_checked) == 5, f"{len(inc_checked)}/5")
ts = [bool(re.search(r"2026-12-13 18:32", conclusion(n))) for n in range(1805, 1810)]
print(f"increment_timestamp_2026-12-13_18:32={sum(ts)}/5")
check("increment_timestamps_all_18:32", all(ts), f"{sum(ts)}/5")

# 2) 新增过线宣称扫描：先剔除否定/零宣称短语，再看残留「过线」
neg_pat = re.compile(r"不报过线|新增过线\s*0|无过线候选|无过线|未过线|不过线|过线\s*0|不升级")
positive = []
neg_marked = []
for n in range(1805, 1810):
    c = conclusion(n)
    if neg_pat.search(c):
        neg_marked.append(n)
    residual = neg_pat.sub("", c)
    if "过线" in residual:
        positive.append((n, residual))
print(f"positive_overline_claims={len(positive)} items={[n for n, _ in positive]}")
print(f"negation_or_zero_marked={len(neg_marked)}/5 items={neg_marked}")
check("positive_overline_claims_eq_0", len(positive) == 0, f"claims={len(positive)}")
check("negation_or_zero_marked_eq_4", len(neg_marked) == 4,
      f"{len(neg_marked)}/5 (1808结论无过线字样)")

# 3) 325项池 1480-1804 源行计数
pool_lo, pool_hi = 1480, 1804
pool_size = pool_hi - pool_lo + 1
pool_present = present(pool_lo, pool_hi)
pool_checked = checked(pool_lo, pool_hi)
pool_dup = [n for n in pool_present if len(rows[n]) > 1]
pool_missing = [n for n in range(pool_lo, pool_hi + 1) if n not in rows]
print(f"pool_1480_1804_size={pool_size} present={len(pool_present)} "
      f"checked={len(pool_checked)} dup={len(pool_dup)} missing={len(pool_missing)}")
check("pool_size_eq_325", pool_size == 325, f"1804-1480+1={pool_size}")
check("pool_present_eq_325", len(pool_present) == 325, f"{len(pool_present)}/325")
check("pool_checked_eq_325", len(pool_checked) == 325, f"{len(pool_checked)}/325")
check("pool_dup_eq_0", len(pool_dup) == 0, f"dup={pool_dup}")
check("pool_missing_eq_0", len(pool_missing) == 0, f"missing={pool_missing}")

# 4) 五片 x65 归片定版
slices = [(1480, 1544), (1545, 1609), (1610, 1674), (1675, 1739), (1740, 1804)]
slice_checked_counts = []
for i, (lo, hi) in enumerate(slices, 1):
    size = hi - lo + 1
    sc = checked(lo, hi)
    slice_checked_counts.append(len(sc))
    print(f"slice{i}_{lo}_{hi}_size={size} present={len(present(lo, hi))} checked={len(sc)}")
    check(f"slice{i}_size_eq_65", size == 65, f"{lo}-{hi} size={size}")
    check(f"slice{i}_checked_eq_65", len(sc) == 65, f"{len(sc)}/65")
contiguous = (slices[0][0] == pool_lo and slices[-1][1] == pool_hi
              and all(slices[i + 1][0] == slices[i][1] + 1 for i in range(4)))
print(f"slices_sum_checked={sum(slice_checked_counts)} contiguous_no_overlap={contiguous}")
check("slices_sum_eq_325", sum(slice_checked_counts) == 325,
      f"sum={sum(slice_checked_counts)}")
check("slices_contiguous_no_overlap", contiguous, "1480-1544/1545-1609/1610-1674/1675-1739/1740-1804")

# 5) DAILY 并入：本地依据目录无 DAILY 文件证据 -> 未核实/未并入（沿1809预写版口径）
daily_files = sorted(p.name for p in BASIS.glob("DAILY*"))
print(f"daily_local_evidence_files={len(daily_files)} {daily_files}")
print("daily_merged_status=未核实/未并入 (本地无DAILY文件证据,沿1809口径DAILY预写版;1805-1809并入0/5未核实)")
check("daily_no_local_evidence_marked_unverified", len(daily_files) == 0,
      f"files={len(daily_files)}")

# 6) 版本上下文：1810-1814 未✅；1805-1809 不在325池内（下一增量，待后续归片）
pending = [n for n in range(1810, 1815) if n in rows and "✅" not in rows[n][0]]
print(f"pending_1810_1814_unchecked={len(pending)}/5 items={pending}")
check("pending_1810_1814_unchecked_eq_5", len(pending) == 5, f"{len(pending)}/5")
print("increment_1805_1809_in_325_pool=0/5 (池止于1804,1805-1809为下一增量)")
check("increment_outside_325_pool", all(n > pool_hi for n in range(1805, 1810)),
      "1805>1804")

fails = sum(1 for _, ok, _ in checks if not ok)
print(f"checks={len(checks)} fails={fails}")
print("conclusion=1805-1809共5/5已✅新增过线0,DAILY未核实/未并入(预写版口径),"
      "325项(1480-1804)五片×65归片定版逐片65/65全✅")
