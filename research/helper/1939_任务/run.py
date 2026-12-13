#!/usr/bin/env python3
"""1939: DAILY_2026-12-13 22:00终版合并.

把 HELPER_TODO 1480-1934 已✅结论逐行并入 DAILY（1835-1839 重号两版并列、
不去重），再并入刚完成尚未写入 TODO 的 1935-1938 结论（下方 EXTRA 原样）；
标题改终版注明时间，正式过线 0 明说无过线候选。
DAILY 原有 <=1479 内容不删改其结论；仅替换标题/状态行、在结论先行插入终版
一条，并以终版合并节替换文末 1480-1483 待填 + 22:00 待填项占位节。
幂等：若拉到的 DAILY 已是终版，先剥掉旧终版节/终版条再重合并，不重复并入。

来源：同目录 todo.md/daily.md 副本优先（若有），否则经 PAT helper 拉
angle1597/ashare-data 的 research/HELPER_TODO.md 与
research/helper/DAILY_2026-12-13.md。只读仓库，不推送、不改 HELPER_TODO。
输出：同目录 DAILY_2026-12-13.md 与 output.txt。
时间可用环境变量 HELPER1939_TIME=HH:MM 覆盖（默认 Asia/Shanghai 当前时间）。
"""
import collections
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAT = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
FINAL_MARKER = "## 1480–1938 并入（1939 终版合并）"
FINAL_BULLET_PREFIX = "- **终版（1939 合并）"

# 1935-1938 刚完成、尚未写入 HELPER_TODO，结论由父级原样给出，逐字并入。
EXTRA = {
    1935: "✅ 2026-12-13 21:22 未齐备15段中从未再成立4段剩余窗256/310/513/582日中位411.5全>250日窗内29次披露全netProfit>0,gate非卡点(开日占比中位0.5635),构成是披露符号持续为正,只描述不报过线(1935_任务)。",
    1936: "✅ 2026-12-13 21:22 2021少数侧6笔nseed30/21/13/12/11/10全高毛额0.5733pp,be=450/49=9.1837∈[9,10)中段无整数逐年唯一be≥9源于U=49异常小,两尾对齐逐年唯一,只描述不报过线(1936_任务)。",
    1937: "✅ 2026-12-13 21:22 np=1贴上限10配置小池簇nb均值3.3000对对照7.5926,去重前91/215 episode,去重后同锚残留零仅结构签名重复,精确值未核实只描述不报过线(1937_任务)。",
    1938: "✅ 2026-12-13 21:22 v1933模板回填viaE1新层步1/步2主账0.1944/0.1918pp双列差0残差0.0000pp,六种篡改均被拦,只设计行业未核实不报过线,checks20/20(1938_任务)。",
}


def fetch(local_name, repo_path):
    local = HERE / local_name
    if local.exists() and local.stat().st_size > 1000:
        return local.read_text(encoding="utf-8"), f"local {local_name}"
    out = subprocess.run(
        [sys.executable, str(PAT), "get-file", "angle1597", "ashare-data", repo_path],
        capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["content"], f"PAT {repo_path}"


def now_hhmm():
    override = os.environ.get("HELPER1939_TIME")
    if override:
        return override
    tz = timezone(timedelta(hours=8))  # Asia/Shanghai, 无夏令时
    return datetime.now(tz).strftime("%H:%M")


def main():
    todo_text, todo_src = fetch("todo.md", "research/HELPER_TODO.md")
    daily_text, daily_src = fetch("daily.md", "research/helper/DAILY_2026-12-13.md")
    hhmm = now_hhmm()
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    # ---- 提取 1480-1934 已✅结论（TODO 原序，重号保留） ----
    pat = re.compile(r"^(\d{4})\. ")
    rows = []
    for line in todo_text.splitlines():
        m = pat.match(line)
        if m and 1480 <= int(m.group(1)) <= 1934:
            rows.append((int(m.group(1)), line))
    counts = collections.Counter(n for n, _ in rows)
    dups = sorted(n for n, c in counts.items() if c > 1)
    conclusions = []  # (编号, ✅起的结论原文)
    for n, line in rows:
        conclusions.append((n, line[line.find("✅"):].strip() if "✅" in line else ""))
    for n in sorted(EXTRA):
        conclusions.append((n, EXTRA[n]))
    # 按编号排序，重号两版相邻并列（版一=TODO 中先出现者）
    conclusions.sort(key=lambda x: x[0])  # 稳定排序保版一/版二原序
    total_entries = len(conclusions)
    unique_nums = sorted(set(n for n, _ in conclusions))
    # 历史带降格标注的候选提法（保留原文，不计正式过线）
    hist_claims = [n for n, c in conclusions
                   if re.search(r"(报过线候选|可称过线候选)", c)
                   and "不报" not in c and "无过线" not in c]

    check("todo_1480_1934_rows_460", len(rows) == 460, f"rows={len(rows)}")
    check("todo_unique_455", len(counts) == 455, f"unique={len(counts)}")
    check("todo_all_checked", all("✅" in l for _, l in rows),
          f"checked={sum('✅' in l for _, l in rows)}/{len(rows)}")
    check("todo_no_missing_1480_1934",
          [n for n in range(1480, 1935) if n not in counts] == [])
    check("dups_exactly_1835_1839_x2",
          dups == [1835, 1836, 1837, 1838, 1839] and all(counts[n] == 2 for n in dups),
          f"dups={dups}")
    check("extra_1935_1938_4", sorted(EXTRA) == [1935, 1936, 1937, 1938])
    check("total_entries_464", total_entries == 464, f"entries={total_entries}")
    check("unique_1480_1938_459",
          unique_nums == list(range(1480, 1939)), f"unique={len(unique_nums)}")
    check("hist_downgraded_claims_5_listed",
          hist_claims == [1636, 1645, 1646, 1656, 1660], f"hist={hist_claims}")

    # ---- DAILY 基底：剥旧终版（幂等）、去文末占位节 ----
    base = daily_text
    if FINAL_MARKER in base:
        base = base[:base.index(FINAL_MARKER)].rstrip() + "\n"
    base_lines = base.splitlines()
    placeholder_at = next((i for i, l in enumerate(base_lines)
                           if l.startswith("### 1480–1483 待填")), None)
    kept = base_lines[:placeholder_at] if placeholder_at is not None else base_lines
    while kept and kept[-1].strip() == "":
        kept.pop()
    # 去掉已有的终版条（幂等重跑时）
    kept = [l for l in kept if not l.startswith(FINAL_BULLET_PREFIX)]
    kept_text = "\n".join(kept)
    check("daily_base_has_1479_entry", "**1479**" in kept_text)
    check("daily_base_has_1319_entry", "**1319" in kept_text)
    check("placeholder_removed", "### 1480–1483 待填" not in kept_text
          and "22:00 终版待填项（1484 更新）" not in kept_text)

    # ---- 标题 / 状态 / 结论先行终版化（不改 <=1479 结论原文） ----
    lines = kept_text.splitlines()
    lines[0] = f"# DAILY 2026-12-13（终版，2026-12-13 {hhmm} 更新）"
    for i, l in enumerate(lines[:6]):
        if l.startswith("> 状态："):
            lines[i] = (f"> 状态：**终版**（2026-12-13 {hhmm}，1939 合并："
                        f"1480–1938 共 {total_entries} 行结论并入，1835–1839 重号两版并列不去重）；"
                        f"**正式过线候选：0，无过线候选上报。**")
            break
    final_bullet = (
        f"{FINAL_BULLET_PREFIX}，2026-12-13 {hhmm}）**：1480–1938 共 {len(unique_nums)} 个唯一编号 / "
        f"{total_entries} 行结论已并入文末终版节（1835–1839 重号两版并列）；"
        f"**正式过线候选：0，无过线候选。** 其中 1636/1645/1646/1656/1660 五条历史结论带降格标注"
        f"提及候选，原文保留、不计正式过线、不上报；其余结论均只描述/只设计/校验或明写无过线。")
    for i, l in enumerate(lines):
        if l.startswith("## 结论先行"):
            lines.insert(i + 2, final_bullet)  # 标题+空行之后、原条目之前
            break

    # ---- 终版合并节 ----
    seen = collections.Counter()
    entry_lines = []
    for n, concl in conclusions:
        seen[n] += 1
        label = f"{n}（版{'一' if seen[n] == 1 else '二'}）" if counts.get(n, 1) > 1 else str(n)
        entry_lines.append(f"- **{label}**：{concl}")
    section = [
        "",
        FINAL_MARKER,
        "",
        f"1480–1938 共 {len(unique_nums)} 个唯一编号 / {total_entries} 行结论逐行并入"
        f"（1480–1934 引 HELPER_TODO ✅ 行原文 {len(rows)} 行，含 1835–1839 重号两版并列不去重；"
        f"1935–1938 刚完成尚未写入 TODO，结论原样并入 4 行）。",
        f"**正式过线候选：0，无过线候选上报。** 1636/1645/1646/1656/1660 五条历史带降格标注的"
        f"候选提法原文保留、不计正式过线。纸面 only，不下单、不动真钱；未核实处原文已标注，不编。",
        "",
    ] + entry_lines + [
        "",
        f"— 终版合并完（1939，2026-12-13 {hhmm}）：{total_entries} 行并入，正式过线 0，无过线候选。",
        "",
    ]
    daily_out = "\n".join(lines) + "\n" + "\n".join(section)
    (HERE / "DAILY_2026-12-13.md").write_text(daily_out, encoding="utf-8")
    daily_lines = daily_out.splitlines()

    # ---- 合并校验 ----
    merged = [l for l in daily_lines if re.match(r"^- \*\*\d{4}", l)
              and int(re.match(r"^- \*\*(\d{4})", l).group(1)) >= 1480]
    merged_nums = [int(re.match(r"^- \*\*(\d{4})", l).group(1)) for l in merged]
    check("daily_merged_entries_464", len(merged) == 464, f"merged={len(merged)}")
    check("daily_coverage_1480_1938",
          sorted(set(merged_nums)) == list(range(1480, 1939)))
    check("daily_dup_both_versions",
          sum("（版一）" in l for l in merged) == 5
          and sum("（版二）" in l for l in merged) == 5)
    dup_concls = [c for n, c in conclusions if n in dups]
    check("dup_versions_distinct", len(set(dup_concls)) == 10)
    check("all_conclusions_verbatim_in_daily",
          all(c in daily_out for _, c in conclusions))
    check("extra_verbatim_in_daily", all(EXTRA[n] in daily_out for n in EXTRA))
    check("title_final_with_time",
          daily_lines[0] == f"# DAILY 2026-12-13（终版，2026-12-13 {hhmm} 更新）",
          daily_lines[0])
    check("before_2200", hhmm < "22:00", hhmm)
    check("formal_zero_stated", "正式过线候选：0" in daily_out)
    check("no_candidate_stated", "无过线候选" in daily_out)
    check("hist_not_counted_stated", "不计正式过线" in daily_out)
    check("no_placeholder_left", "1480–1483 待填" not in daily_out)
    check("daily_grew", len(daily_lines) > len(base_lines),
          f"{len(base_lines)}->{len(daily_lines)}")

    passed = sum(ok for _, ok, _ in checks)
    out = [
        "1939 DAILY_2026-12-13 22:00终版合并",
        f"todo_source={todo_src} todo_lines={len(todo_text.splitlines())}",
        f"daily_source={daily_src} daily_base_lines={len(base_lines)}",
        f"merge_time=2026-12-13 {hhmm} (Asia/Shanghai, 22:00前)",
        f"todo_1480_1934: rows={len(rows)} unique={len(counts)} dups={dups} (each x2, 两版并列不去重)",
        f"extra_1935_1938: 4 rows (尚未写入TODO, 原样并入)",
        f"merged_total: entries={total_entries} unique_numbers={len(unique_nums)} (1480-1938)",
        f"hist_downgraded_candidate_mentions={hist_claims} (原文保留, 不计正式过线)",
        "formal_pass_candidates=0 无过线候选",
        f"daily_final_lines={len(daily_lines)}",
        "",
        "checks:",
    ] + [f"  {'PASS' if ok else 'FAIL'} {name} {detail}".rstrip()
         for name, ok, detail in checks] + [
        "",
        f"checks {passed}/{len(checks)}",
    ]
    text = "\n".join(out) + "\n"
    (HERE / "output.txt").write_text(text, encoding="utf-8")
    print(text)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
