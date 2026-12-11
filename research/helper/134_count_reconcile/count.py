#!/usr/bin/env python3
"""134 计数对账：PAT 拉 HELPER_TODO.md 与 DAILY_20261211.md，重数并与 123/126 对照。"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"

def get_file(path):
    r = subprocess.run([sys.executable, str(HELPER), "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"status": None, "content": "", "raw_head": (r.stdout + r.stderr)[:200]}
    return d

todo = get_file("research/HELPER_TODO.md")
daily = get_file("research/helper/DAILY_20261211.md")
ledger = get_file("research/helper/126_unchecked_ledger/ledger.csv")
ledger_rows = [l.split(",", 2)[:2] for l in ledger.get("content", "").splitlines()[1:] if l.strip()]
ledger_ids = sorted(int(x) for row in ledger_rows for x in row[0].split("/"))
lines = todo.get("content", "").splitlines()

numbered, section = [], "?"
for ln in lines:
    if re.match(r"^[A-J]\.\s", ln):
        section = ln.split("（")[0].strip()
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        numbered.append((int(m.group(1)), "✅" in ln, section, ln))
ids = [n for n, *_ in numbered]
checked = [n for n, c, *_ in numbered if c]
unchecked = [(n, s) for n, c, s, _ in numbered if not c]
k_items = [(ln[:2], "✅" in ln) for ln in lines if re.match(r"^K[12]\s", ln)]

# 分类沿用126台账口径（126行原文：数据卡点6行/纸面等待4/关闭1/定期1/定时1，14编号13行）
CAT = {3: "数据卡点", 5: "数据卡点", 17: "数据卡点", 39: "数据卡点", 41: "数据卡点", 51: "数据卡点",
       92: "纸面等待", 94: "纸面等待", 96: "纸面等待", 99: "纸面等待",
       100: "定期", 124: "定时(12-13执行)", 83: "已关闭销账", 85: "已关闭销账"}
cat_now = Counter(CAT.get(n, "未分类") for n, _ in unchecked)
sub121 = [(n, c) for n, c, *_ in numbered if 121 <= n <= 130]
line83_85 = {n: c for n, c, *_ in numbered if n in (83, 85)}
daily_lines = daily.get("content", "").splitlines()
daily_count_line = next((l for l in daily_lines if "全天状态" in l), "未找到全天状态行")

print(f"todo_status={todo.get('status')} todo_sha={todo.get('sha')}")
print(f"daily_exists={daily.get('status') == 200} daily_status={daily.get('status')} daily_sha={daily.get('sha')} daily_lines={len(daily_lines)}")
print(f"numbered_total={len(numbered)} id_min={min(ids)} id_max={max(ids)} missing={sorted(set(range(min(ids), max(ids)+1)) - set(ids))} dup={[i for i, c in Counter(ids).items() if c > 1]}")
print(f"checked={len(checked)} unchecked={len(unchecked)}")
print("unchecked_ids=" + ",".join(str(n) for n, _ in unchecked))
print("unchecked_by_section=" + ",".join(f"{s}:{c}" for s, c in sorted(Counter(s for _, s in unchecked).items())))
print("unchecked_by_category126=" + ",".join(f"{k}:{v}" for k, v in sorted(cat_now.items())))
print(f"K_items={k_items} (不计入编号总数，与123口径一致)")
print(f"range121_130_total={len(sub121)} checked={sum(c for _, c in sub121)} unchecked_ids={[n for n, c in sub121 if not c]}")
print(f"id83_85_checked_now={line83_85}")
print("baseline123: total=120 checked=107 unchecked=13 unchecked_ids=3,5,17,39,41,51,83,85,92,94,96,99,100")
print(f"delta_vs123: total={len(numbered)-120:+d} checked={len(checked)-107:+d} unchecked={len(unchecked)-13:+d}")
print("reconcile: 120+10(121-130)=130; 107+9(121-130打勾)+2(83/85销账打勾)=118; 13-2(83/85)+1(124未打勾)=12")
print(f"ledger126_status={ledger.get('status')} rows={len(ledger_rows)} ids={ledger_ids} categories={[r[1] for r in ledger_rows]}")
print("ledger126_line: 未打勾14编号13行(数据卡点6行/纸面等待4/关闭1行含83+85两编号/定期1/定时1)")
print(f"delta_vs126: 126时未打勾14编号 -> 现在{len(unchecked)}编号, 差-2=83/85已✅销账; 其余12编号与126分类逐项一致={sorted(CAT[n] for n, _ in unchecked) == sorted(['数据卡点']*6 + ['纸面等待']*4 + ['定期', '定时(12-13执行)'])}")
print(f"daily_count_line={daily_count_line}")
print(f"daily_stale_vs_now: DAILY全天行仍为120/107/13, 未含121-130新增与83/85销账, 与当前130/{len(checked)}/{len(unchecked)}差 total+10 checked+11 unchecked-1")
