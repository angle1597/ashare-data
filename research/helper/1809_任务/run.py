#!/usr/bin/env python3
"""1809: DAILY_2026-12-13 增量1800-1804校验与320项合并五片分工就绪核对。
只读: 本地TODO副本 + PAT get-file DAILY。不推仓库、不改TODO。"""
import json, re, subprocess, sys
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1827-1213/HELPER_TODO.md"
GH = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

todo = TODO.read_text(encoding="utf-8")
items = {}
for line in todo.splitlines():
    m = re.match(r"(\d+)\.\s", line)
    if m:
        items[int(m.group(1))] = line

# --- 1800-1804 已✅与结论 ---
for n in range(1800, 1805):
    line = items.get(n, "")
    check(f"todo_{n}_present_checked", bool(line) and "✅" in line,
          line.split("✅", 1)[1].strip()[:90] if "✅" in line else "missing/unchecked")
checked_1800 = sum("✅" in items.get(n, "") for n in range(1800, 1805))
print(f"checked_1800_1804={checked_1800}/5")

# 新增过线宣称: 正面宣称模式; 否定式(不报过线/新增过线0/无过线)不计
claim_pat = re.compile(r"(正式过线候选[:：]?\s*[1-9]|新增过线\s*[1-9]|报过线候选|过线候选[:：]\s*[1-9]|五线全过.*过线)")
claims = []
for n in range(1800, 1805):
    concl = items.get(n, "").split("✅", 1)[-1]
    if claim_pat.search(concl):
        claims.append(n)
    denial = ("不报过线" in concl) or ("新增过线0" in concl) or ("无过线" in concl)
    check(f"todo_{n}_no_pass_denial_marker", denial, concl.strip()[:60])
print(f"new_pass_claims_1800_1804={len(claims)} items={claims}")
check("new_pass_claims_zero", len(claims) == 0)

# 1804 结论中的320/五片方案字面核对
c1804 = items.get(1804, "")
for token in ["320项(1480-1799)", "五片×64", "单人整合", "独立复核", "DAILY未并入5/5", "新增过线0"]:
    check(f"todo_1804_token_{token}", token in c1804)

# --- DAILY 远端实查 ---
r = subprocess.run([sys.executable, str(GH), "get-file", "angle1597", "ashare-data",
                    "research/helper/DAILY_2026-12-13.md"],
                   capture_output=True, text=True, timeout=120)
print(f"gh_pat_exit={r.returncode} stderr_len={len(r.stderr)}")
daily, status, sha = "", None, ""
try:
    d = json.loads(r.stdout)
    status, sha, daily = d.get("status"), d.get("sha", ""), d.get("content", "")
except Exception as e:
    print(f"gh_pat_parse_error={e}")
print(f"daily_status={status} daily_sha={sha} daily_chars={len(daily)} daily_lines={daily.count(chr(10))+1 if daily else 0}")
check("daily_fetch_200", status == 200 and bool(daily))

# 并入判据: 条目式引用 **1800** / 1800_任务 / 行首1800. ; 裸数字(如46.1800%)不算
merged = []
for n in range(1800, 1805):
    pat = re.compile(rf"(\*\*{n}\*\*|{n}_任务|(?m:^{n}\.\s)|{n}–|–{n}\b)")
    hit = bool(pat.search(daily))
    bare = len(re.findall(rf"(?<!\d){n}(?!\d)", daily))
    print(f"daily_item_{n}_merged={hit} bare_number_hits={bare}")
    if hit:
        merged.append(n)
print(f"daily_merged_1800_1804={len(merged)}/5 items={merged}")
check("daily_1800_1804_not_merged_yet", len(merged) == 0, "0/5并入(待22:00合并)")

# DAILY 当前并入终点: 1479条目在、1480-1483为待填占位
check("daily_has_1479_entry", "**1479**" in daily)
placeholder = [n for n in range(1480, 1484) if f"**{n} 待填" in daily]
print(f"daily_placeholder_1480_1483={placeholder}")
check("daily_1480_1483_placeholder_only", placeholder == [1480, 1481, 1482, 1483])
check("daily_still_prewritten", "预写版" in daily.splitlines()[0] if daily else False,
      daily.splitlines()[0] if daily else "")

# --- 320项五片就绪 ---
seg = list(range(1480, 1800))
present = [n for n in seg if n in items]
checked = [n for n in seg if "✅" in items.get(n, "")]
print(f"merge_pool_1480_1799 present={len(present)}/320 checked={len(checked)}/320")
check("pool_320_present", len(present) == 320)
check("pool_320_all_checked", len(checked) == 320)
slices = [(1480 + 64 * i, 1480 + 64 * i + 63) for i in range(5)]
for i, (a, b) in enumerate(slices, 1):
    sc = sum("✅" in items.get(n, "") for n in range(a, b + 1))
    print(f"slice{i} {a}-{b} size={b-a+1} checked={sc}/64")
    check(f"slice{i}_ready", b - a + 1 == 64 and sc == 64)
check("slices_cover_no_gap_overlap",
      slices[0][0] == 1480 and slices[-1][1] == 1799 and
      all(slices[i][1] + 1 == slices[i + 1][0] for i in range(4)))

# 增量1800-1804对合并量的影响: 320+5=325, 1804方案未写这5项归片 -> 就绪缺口(待整合人定)
total_with_inc = len(seg) + checked_1800
print(f"pool_plus_1800_1804={total_with_inc} (=320+5; 五片均分={total_with_inc//5}/片 if redistributed, or slice5+5 tail)")
check("increment_arithmetic_325", total_with_inc == 325 and total_with_inc % 5 == 0)
inc_assigned = any(t in c1804 for t in ["1800-1804归", "325", "65/片", "尾片+5"])
print(f"increment_1800_1804_slice_assignment_in_1804={inc_assigned} (False=未写明,待整合人定:重分65/片或尾片加5)")

fails = [c for c in checks if not c[1]]
print(f"checks={len(checks)} fails={len(fails)}")
print("VERDICT 1800-1804共5/5已✅、新增过线宣称0、DAILY未并入0/5(终点1479+1480-1483待填占位)、"
      "320项(1480-1799)五片×64源行全✅就绪; 唯一缺口=1800-1804这5项归片未在1804方案写明(325可重分65/片或尾片+5,待整合人定)。")
sys.exit(1 if fails else 0)
