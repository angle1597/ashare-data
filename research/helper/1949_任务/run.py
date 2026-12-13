#!/usr/bin/env python3
"""1949 DAILY_2026-12-14 首片预填: 1940-1944 按 1944 归片规则预填骨架并校验。
只准备: 不建仓库 DAILY 文件、不改 HELPER_TODO、不推 GitHub(推送由外层做三文件)。
同目录 todo.md/report1944.md/output1944.txt 副本优先, 无则经 PAT helper 只读拉取。
生成 output.txt (脚本输出原样)。"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")

def load(local, repo_path):
    p = os.path.join(HERE, local)
    if os.path.exists(p):
        return open(p, encoding="utf-8").read(), f"local {local}"
    out = subprocess.run([sys.executable, PAT, "get-file", "angle1597", "ashare-data", repo_path],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return d["content"], f"PAT {repo_path} sha={d.get('sha','未核实')}"

todo, todo_src = load("todo.md", "research/HELPER_TODO.md")
rep44, rep44_src = load("report1944.md", "research/helper/1944_任务/report.md")
out44, out44_src = load("output1944.txt", "research/helper/1944_任务/output.txt")

lines = todo.splitlines()
# 解析编号行: ^1940\. ... ✅ 时间 结论
items = {}   # num -> list of (time, conclusion, raw)
for ln in lines:
    m = re.match(r"^(\d{4})\.\s", ln)
    if not m:
        continue
    n = int(m.group(1))
    if 1939 <= n <= 1949:
        items.setdefault(n, []).append(ln)

def parse_checked(n):
    rows = []
    for ln in items.get(n, []):
        m = re.search(r"✅\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+(.+)$", ln)
        if m:
            rows.append((m.group(1), m.group(2).strip()))
    return rows

slice_nums = list(range(1940, 1945))
concl = {n: parse_checked(n) for n in slice_nums}
pending = [n for n in range(1945, 1950) if not parse_checked(n)]
# 预填骨架 (1944 模板, 占位填实; 22:00 清单占位保留待终版)
entry_lines = []
for n in slice_nums:
    for t, c in concl[n]:
        entry_lines.append(f"- **{n}**：✅ {t} {c}")
pending_lines = [f"- {n}：进行中，结论待填。" for n in pending] or ["- 无（1945–1949 均已✅，下一增量并入时再列）。"]
skel = "\n".join([
    "# DAILY 2026-12-14（预写版，2026-12-13 21:37 更新）",
    "",
    "> 状态：**预写版**（增量并入至 1944，22:00 前改终版）；**正式过线候选：0，无过线候选上报。**",
    "> 纸面 only，不下单、不动真钱；数字均引 HELPER_TODO ✅ 结论行，不确定处写「未核实」，不编。",
    "> 边界锚：1939 为 2026-12-13 终版合并项本身（✅ 21:24），只作分界、不重复计入本日结论行；本日结论自 1940 起，1939 终版之后完成的一律归本日、不回填 12-13。",
    "",
    "## 结论先行",
    "",
    "- **正式过线候选：0，无过线候选。**（292 号门槛：五线全过后还须横截面代码末位奇偶分半、每半单独五线判定，两半都过才可改此行；任一半不过只写文件、降级观察。）",
    "- 增量进度：已并入 1940–1944 共 5 个唯一编号 / 5 行（重号 无）。",
    "- 今日无过线候选上报用户；本文件只作汇总留档。",
    "",
    "## 1940–1944 增量（1949 并入，仍预写版）",
    "",
] + entry_lines + [
    "",
    "### 待填（进行中，下一增量并入，不得预写结论）",
    "",
] + pending_lines + [
    "",
    "## 22:00 终版待填项",
    "",
    "- [ ] 22:00 前合并当日全部增量（1940 起至终版时最大已✅编号），缺号明说、不补编。",
    "- [ ] 标题改「终版，2026-12-14 {HH:MM} 更新」，状态行改终版并写合并范围/唯一编号数/结论行数/重号并列情况。",
    "- [ ] 结论先行首条插入终版条；正式过线 0 在状态行、结论先行、合并节首、文末关闭行四处明说（有正式过线时按 292 号门槛改写并注明分半结果）。",
    "- [ ] 文末关闭行：— 终版合并完（{合并项编号}，2026-12-14 {HH:MM}）：{结论行数} 行并入，正式过线 {0 或候选编号}。",
    "- [ ] 22:00 后完成项归次日 DAILY，不回填本日终版。",
])

checks = []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok), detail))

chk("todo_1940_1944_each_once", all(len(items.get(n, [])) == 1 for n in slice_nums),
    str({n: len(items.get(n, [])) for n in slice_nums}))
chk("todo_1940_1944_all_checked", all(len(concl[n]) == 1 for n in slice_nums))
chk("todo_1939_boundary_checked", len(parse_checked(1939)) == 1 and "21:24" in parse_checked(1939)[0][0])
chk("rep44_rules_present", all(s in rep44 for s in ["1939 本身是", "连续 5 项一片", "重号并列不去重", "22:00 终版", "正式过线 0 明说"]))
chk("out44_checks_28_28", "checks 28/28" in out44)
for n in slice_nums:
    t, c = concl[n][0] if concl[n] else ("", "")
    chk(f"skel_{n}_verbatim", f"- **{n}**：✅ {t} {c}" in skel and c in todo)
    chk(f"skel_{n}_has_checks_tag", bool(re.search(r"checks\d+/\d+", c)), re.search(r"checks\d+/\d+", c).group(0) if re.search(r"checks\d+/\d+", c) else "missing")
chk("skel_order_ascending", [skel.index(f"**{n}**") for n in slice_nums] == sorted(skel.index(f"**{n}**") for n in slice_nums))
chk("skel_5_unique_5_lines_no_dup", "共 5 个唯一编号 / 5 行（重号 无）" in skel and len(entry_lines) == 5)
chk("skel_slice_title", "## 1940–1944 增量（1949 并入，仍预写版）" in skel)
chk("skel_no_1939_entry", "- **1939**" not in skel)
chk("skel_boundary_anchor", "边界锚：1939" in skel and "本日结论自 1940 起" in skel and "不回填 12-13" in skel)
chk("skel_formal_zero_status_and_conclusion", skel.count("正式过线候选：0") >= 2)
chk("skel_292_gate", "横截面代码末位奇偶分半" in skel and "任一半不过只写文件、降级观察" in skel)
chk("skel_paper_only_unverified", "纸面 only，不下单、不动真钱" in skel and "未核实" in skel)
chk("skel_pending_no_prewrite", all(f"- {n}：进行中，结论待填。" in skel for n in pending), f"pending={pending}")
chk("skel_no_filled_placeholder_left_except_2200",
    "{已并入最大编号}" not in skel and "{编号}" not in skel and "{HH:MM}" in skel)
chk("skel_2200_checklist_5", skel.count("- [ ]") == 5)
chk("skel_no_positive_pass_claim", "正式过线候选：0" in skel and not re.search(r"过线候选[：:]\s*[1-9]", skel))
chk("no_daily_repo_file_created_locally", not os.path.exists(os.path.join(HERE, "DAILY_2026-12-14.md")))

out = []
out.append("1949 DAILY_2026-12-14 首片预填（1940-1944 按1944归片规则，只准备不建仓库DAILY文件、不改TODO）")
out.append(f"todo_source={todo_src} lines={len(lines)}")
out.append(f"rep44_source={rep44_src} lines={len(rep44.splitlines())}")
out.append(f"out44_source={out44_src} lines={len(out44.splitlines())}")
out.append(f"slice=1940-1944 unique=5 entry_lines={len(entry_lines)} dups=无 pending={pending}")
for n in slice_nums:
    t, c = concl[n][0]
    out.append(f"{n} ✅ {t} {c}")
out.append("")
out.append("预填骨架（只准备，未建仓库 DAILY_2026-12-14.md）:")
out.append(skel)
out.append("")
out.append("checks:")
for name, ok, detail in checks:
    out.append(f"  {'PASS' if ok else 'FAIL'} {name}" + (f" {detail}" if detail else ""))
passed = sum(1 for _, ok, _ in checks if ok)
out.append(f"\nchecks {passed}/{len(checks)}")
text = "\n".join(out) + "\n"
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write(text)
print(text)
sys.exit(0 if passed == len(checks) else 1)
