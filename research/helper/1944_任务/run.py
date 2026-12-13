#!/usr/bin/env python3
"""1944: DAILY_2026-12-14 开版准备（只准备，不建仓库文件）.

只读拉 research/helper/DAILY_2026-12-13.md（918 行终版）与
research/HELPER_TODO.md，核终版结构，定 1939 边界锚之后新日增量的
归片规则，并给出 DAILY_2026-12-14 骨架模板文本（SKELETON，只在
report.md/output.txt 中呈现，不写仓库、不推 GitHub、不改 TODO）。
同目录 daily.md/todo.md 副本优先（若有），否则经 PAT helper 拉取。
输出同目录 output.txt。
"""
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAT = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"

SKELETON = """# DAILY 2026-12-14（预写版，{更新时间} 更新）

> 状态：**预写版**（增量并入至 {已并入最大编号}，22:00 前改终版）；**正式过线候选：0，无过线候选上报。**
> 纸面 only，不下单、不动真钱；数字均引 HELPER_TODO ✅ 结论行，不确定处写「未核实」，不编。
> 边界锚：1939 为 2026-12-13 终版合并项本身（✅ 21:24），只作分界、不重复计入本日结论行；本日结论自 1940 起，1939 终版之后完成的一律归本日、不回填 12-13。

## 结论先行

- **正式过线候选：0，无过线候选。**（292 号门槛：五线全过后还须横截面代码末位奇偶分半、每半单独五线判定，两半都过才可改此行；任一半不过只写文件、降级观察。）
- 增量进度：已并入 {起始编号}–{已并入最大编号} 共 {唯一编号数} 个唯一编号 / {结论行数} 行（重号 {重号清单} 两版并列不去重，无重号写「无」）。
- 今日无过线候选上报用户；本文件只作汇总留档。

## {片起始}–{片结束} 增量（{并入项编号} 并入，仍预写版）

- **{编号}**：✅ {时间} {TODO 结论原文逐字}
- **{重号}（版一）**：✅ {时间} {TODO 中先出现一版结论原文}
- **{重号}（版二）**：✅ {时间} {TODO 中后出现一版结论原文，与版一相邻并列、不去重}

### 待填（进行中，下一增量并入，不得预写结论）

- {未完成编号}：进行中，结论待填。

## 22:00 终版待填项

- [ ] 22:00 前合并当日全部增量（{起始编号} 起至终版时最大已✅编号），缺号明说、不补编。
- [ ] 标题改「终版，2026-12-14 {HH:MM} 更新」，状态行改终版并写合并范围/唯一编号数/结论行数/重号并列情况。
- [ ] 结论先行首条插入终版条；正式过线 0 在状态行、结论先行、合并节首、文末关闭行四处明说（有正式过线时按 292 号门槛改写并注明分半结果）。
- [ ] 文末关闭行：— 终版合并完（{合并项编号}，2026-12-14 {HH:MM}）：{结论行数} 行并入，正式过线 {0 或候选编号}。
- [ ] 22:00 后完成项归次日 DAILY，不回填本日终版。
"""


def fetch(local_name, repo_path):
    local = HERE / local_name
    if local.exists() and local.stat().st_size > 1000:
        return local.read_text(encoding="utf-8"), f"local {local_name}", "-"
    out = subprocess.run(
        [sys.executable, str(PAT), "get-file", "angle1597", "ashare-data", repo_path],
        capture_output=True, text=True, check=True)
    d = json.loads(out.stdout)
    return d["content"], f"PAT {repo_path}", d.get("sha", "-")


def main():
    daily, daily_src, daily_sha = fetch("daily.md", "research/helper/DAILY_2026-12-13.md")
    todo, todo_src, todo_sha = fetch("todo.md", "research/HELPER_TODO.md")
    dl, tl = daily.splitlines(), todo.splitlines()
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    # ---- 918 行终版结构 ----
    check("daily_918_lines", len(dl) == 918, f"lines={len(dl)}")
    check("title_final_2124", dl[0] == "# DAILY 2026-12-13（终版，2026-12-13 21:24 更新）", dl[0])
    check("status_final_formal_zero",
          dl[2].startswith("> 状态：**终版**") and "正式过线候选：0，无过线候选上报" in dl[2])
    check("paper_only_line", "纸面 only，不下单、不动真钱" in dl[3] and "未核实" in dl[3])
    concl = dl[5:12]  # L6-12 结论先行
    bullets = [l for l in concl if l.startswith("- ")]
    check("conclusion_first_L6_L12_4bullets",
          concl[0] == "## 结论先行" and len(bullets) == 4, f"bullets={len(bullets)}")
    check("conclusion_final_bullet_first",
          bullets[0].startswith("- **终版（1939 合并）") and "459 个唯一编号 / 464 行" in bullets[0])
    h2 = [(i + 1, l) for i, l in enumerate(dl) if l.startswith("## ")]
    check("h2_sections_24", len(h2) == 24, f"h2={len(h2)}")
    merge_at = next(i for i, l in enumerate(dl) if l.startswith("## 1480–1938 并入"))
    check("premerge_L1_L447", merge_at == 447, f"merge_section_starts_L{merge_at + 1}")
    sec = dl[merge_at:]
    check("merge_section_471_lines", len(sec) == 471, f"section={len(sec)}")
    entries = [l for l in sec if re.match(r"^- \*\*\d{4}", l)]
    nums = [int(re.match(r"^- \*\*(\d{4})", l).group(1)) for l in entries]
    dups = sorted(n for n, c in collections.Counter(nums).items() if c > 1)
    check("merge_entries_464_unique_459",
          len(entries) == 464 and len(set(nums)) == 459
          and min(nums) == 1480 and max(nums) == 1938,
          f"entries={len(entries)} unique={len(set(nums))}")
    check("merge_coverage_no_missing", sorted(set(nums)) == list(range(1480, 1939)))
    check("merge_dups_1835_1839_both_versions",
          dups == [1835, 1836, 1837, 1838, 1839]
          and sum("（版一）" in l for l in entries) == 5
          and sum("（版二）" in l for l in entries) == 5, f"dups={dups}")
    check("merge_closing_line_L918",
          dl[-1] == "— 终版合并完（1939，2026-12-13 21:24）：464 行并入，正式过线 0，无过线候选。",
          dl[-1])
    check("formal_zero_stated_ge4", daily.count("正式过线候选：0") >= 4,
          f"count={daily.count('正式过线候选：0')}")

    # ---- TODO 边界：1939 已✅（终版合并项），1940-1944 为新日增量起点 ----
    rows = {}
    for l in tl:
        m = re.match(r"^(\d{4})\. ", l)
        if m:
            rows.setdefault(int(m.group(1)), []).append(l)
    check("todo_1939_checked_final_merge",
          1939 in rows and "✅" in rows[1939][0] and "DAILY_2026-12-13" in rows[1939][0])
    check("todo_1940_1944_exist", all(n in rows for n in range(1940, 1945)),
          "status=" + ",".join(f"{n}:{'✅' if '✅' in rows[n][0] else '未勾'}"
                                for n in range(1940, 1945) if n in rows))
    check("todo_1944_is_this_item",
          "DAILY_2026-12-14开版准备" in rows[1944][0] and "918行" in rows[1944][0])

    # ---- 骨架模板必备要素 ----
    for name, needle in [
        ("skel_title_1214_prewrite", "# DAILY 2026-12-14（预写版"),
        ("skel_status_formal_zero", "正式过线候选：0，无过线候选上报"),
        ("skel_boundary_anchor_1939", "边界锚：1939"),
        ("skel_increment_from_1940", "本日结论自 1940 起"),
        ("skel_no_backfill_1213", "不回填 12-13"),
        ("skel_dup_both_versions", "版二）**：✅ {时间} {TODO 中后出现一版结论原文，与版一相邻并列、不去重}"),
        ("skel_pending_no_prewrite", "不得预写结论"),
        ("skel_2200_final_checklist", "## 22:00 终版待填项"),
        ("skel_292_gate", "代码末位奇偶分半"),
        ("skel_paper_only_unverified", "纸面 only，不下单、不动真钱"),
    ]:
        check(name, needle in SKELETON)
    check("skel_no_repo_file_created",
          not (HERE / "DAILY_2026-12-14.md").exists(), "只准备，本地亦不建 12-14 文件")

    passed = sum(ok for _, ok, _ in checks)
    out = [
        "1944 DAILY_2026-12-14 开版准备（只准备，不建仓库文件、不推GitHub、不改TODO）",
        f"daily_source={daily_src} sha={daily_sha} lines={len(dl)} nonempty={sum(bool(l.strip()) for l in dl)}",
        f"todo_source={todo_src} sha={todo_sha} lines={len(tl)}",
        "final_918_structure: L1标题(终版21:24) L3状态 L4纸面only L6-12结论先行(4条) "
        f"L13-447正文/增量节 L448-918终版合并节({len(sec)}行=题1+空1+引言2+空1+结论{len(entries)}+空1+关闭1)",
        f"merge_1480_1938: entries={len(entries)} unique={len(set(nums))} dups={dups} each x2 版一/版二并列不去重",
        "formal_pass_candidates=0（状态/结论先行/合并节首/关闭行明说）",
        "boundary: 1939=12-13终版合并项(✅21:24)只作边界锚不重复计入12-14; 新日结论自1940起, "
        "1939终版后完成一律归12-14不回填12-13",
        "slicing: 按编号升序连续5项一片(1940-1944,1945-1949,…), 片内逐项一行结论原文, "
        "未完成只列待填不预写, 缺号明说不补编; 重号按TODO出现序版一/版二相邻并列, "
        "唯一编号数与结论行数分开报",
        "final_2200: 12-14 22:00前合并当日全部增量改终版(标题/状态/结论先行首条/文末关闭行), "
        "22:00后完成归次日",
        "",
        "DAILY_2026-12-14 骨架模板（只准备，未建仓库文件）:",
        SKELETON,
        "checks:",
    ] + [f"  {'PASS' if ok else 'FAIL'} {name} {detail}".rstrip()
         for name, ok, detail in checks] + ["", f"checks {passed}/{len(checks)}"]
    text = "\n".join(out) + "\n"
    (HERE / "output.txt").write_text(text, encoding="utf-8")
    print(text)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
