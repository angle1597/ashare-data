#!/usr/bin/env python3
"""1231 SUMMARY补1222-1226: 生成待合并5行并核数字逐字溯源。

只读本地文件,不推仓库、不改 HELPER_TODO/SUMMARY 本体,只产待合并段落。
SUMMARY现状核对:同级 helper-0147-1213/ 下 SUMMARY.md 与 SUMMARY_new.md,
以数据行数/标题/1192-1221入表情况判哪份是1226合并后的119数据行最新版,
记录两份文件行数与 sha256;去重以最新版现有来源id清单为准。
结论源:上级 HELPER_TODO.md 第1569-1573行打勾注记 + 各项 report.md
(helper-0147-1213/1222_*/ ... 1226_*/)。每行每个数字token须在对应
TODO行或 report.md 中逐字出现,否则计 fail。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
BASE0147 = HERE.parent.parent / "helper-0147-1213"
SUMMARY_OLD = BASE0147 / "SUMMARY.md"
SUMMARY_NEW = BASE0147 / "SUMMARY_new.md"

# (来源, 结论, 数字, 局限) 与 SUMMARY 总表四列一致
ROWS = [
 (1222, "eps两腿12-14纸面未就绪，只能record-only不得编候选",
  "checks=14 pass=8 gap=6；门开恐慌不触发，12-11信号/两腿下单表/种子选股/三字段真值全缺",
  "缺失补齐前不得编候选；无过线"),
 (1223, "crawl-auction最小修复只改auction.py单日分支，未改workflow未dispatch",
  "缺口回补上限15日+合法SKIP+响亮失败；模拟10场景静默丢8→0日、迟到40/40全丢→0",
  "修复设计项无候选；未dispatch；无过线"),
 (1224, "2026两腿全靠eps冷门抵恐慌拖累，只描述",
  "2026两腿1.0506（0.5%）、eps冷门1.1661、恐慌0.9284；最差三月10/06/07恐慌份额0.82-1.00占负月对数亏损0.9318",
  "只描述；无过线"),
 (1225, "W4 2026再拖累入场与离场占大头，只描述不立过滤",
  "2026再拖累14笔合计-1.4167，入场占48.54%/离场40.93%/隔夜10.53%；12/14扎堆06-08月",
  "只描述不立过滤；无过线"),
 (1226, "SUMMARY合并1192-1221三十行待合并段落备齐，溯源全过",
  "总表89→119行；361checks/0fails",
  "汇总核对无新回测；正式过线0"),
]


def row_md(r):
    return f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |"


def summary_stats(path):
    text = path.read_text(encoding="utf-8")
    ids = re.findall(r"^\| (P\d+|\d+) \|", text, re.M)
    return {
        "path": path,
        "text": text,
        "file_lines": len(text.splitlines()),
        "data_rows": len(ids),
        "ids": ids,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def main():
    checks = fails = 0

    def chk(ok, label):
        nonlocal checks, fails
        checks += 1
        if not ok:
            fails += 1
        print(f"{'PASS' if ok else 'FAIL'} {label}")

    # --- SUMMARY现状:核哪份是119数据行最新版 ---
    old = summary_stats(SUMMARY_OLD)
    new = summary_stats(SUMMARY_NEW)
    for s in (old, new):
        print(f"summary_file={s['path'].name} file_lines={s['file_lines']} "
              f"data_rows={s['data_rows']} sha256={s['sha256']}")
    chk(old["data_rows"] == 89, "SUMMARY.md_data_rows=89_pre1226")
    chk(new["data_rows"] == 119, "SUMMARY_new.md_data_rows=119_latest")
    chk("1226合并1192–1221" in new["text"].splitlines()[0],
        "SUMMARY_new.md_title_has_1226merge")
    chk("1226合并1192–1221" not in old["text"].splitlines()[0],
        "SUMMARY.md_title_lacks_1226merge")
    in_new = [i for i in new["ids"] if i.isdigit() and 1192 <= int(i) <= 1221]
    chk(len(in_new) == 30, "SUMMARY_new.md_has_1192_1221_30rows")
    existing_ids = new["ids"]

    # --- TODO行与各report ---
    todo_lines = {}
    todo_lineno = {}
    for lineno, line in enumerate(
            TODO.read_text(encoding="utf-8").splitlines(), start=1):
        m = re.match(r"^(\d+)\. ", line)
        if m:
            todo_lines[int(m.group(1))] = line
            todo_lineno[int(m.group(1))] = lineno

    chk(len(ROWS) == 5, "pending_rows=5 (1222-1226)")
    chk([r[0] for r in ROWS] == list(range(1222, 1227)),
        "pending_range_contiguous_1222_1226")

    pass_candidates = 0
    for r in ROWS:
        n = r[0]
        line = todo_lines.get(n, "")
        chk(bool(line) and "✅" in line, f"{n}_todo_done")
        chk(todo_lineno.get(n) == 1569 + (n - 1222),
            f"{n}_todo_lineno={todo_lineno.get(n)}")
        chk(str(n) not in existing_ids, f"{n}_not_in_summary_dedup")
        reports = sorted(BASE0147.glob(f"{n}_*/report.md"))
        chk(len(reports) == 1, f"{n}_report_found={len(reports)}")
        report_text = reports[0].read_text(encoding="utf-8") if reports else ""
        # 正式过线判定:TODO注记或report明说无过线/正式过线0
        concl = line.split("✅", 1)[1] if "✅" in line else ""
        no_pass = ("无过线" in concl or "正式过线0" in concl
                   or "无过线候选" in report_text)
        chk(no_pass, f"{n}_no_formal_pass_stated")
        if not no_pass:
            pass_candidates += 1
        # 数字逐字溯源:每行每个数字token须在TODO行或report.md逐字出现
        tokens = re.findall(r"\d+(?:\.\d+)?", r[1] + r[2] + r[3])
        for tok in tokens:
            src = "todo" if tok in line else ("report" if tok in report_text else "MISSING")
            chk(src != "MISSING", f"{n}_num={tok}_in_{src}")

    chk(pass_candidates == 0, "formal_pass_candidates=0_none")
    print(f"summary_data_rows_before=119 pending_new={len(ROWS)} "
          f"summary_data_rows_after={119 + len(ROWS)}")
    print(f"checks={checks} fails={fails}")
    print(f"formal_pass_candidates={pass_candidates} (无)")

    # --- 待合并段落 ---
    out = []
    out.append("# SUMMARY 待合并段落（1231补1222–1226，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1226合并后的119数据行最新版"
               f"（文件{new['file_lines']}行，sha256 `{new['sha256']}`，"
               "标题含「1226合并1192–1221」，1192–1221共30行已入表）；"
               f"`SUMMARY.md` 为合并前89数据行版（文件{old['file_lines']}行，"
               f"sha256 `{old['sha256']}`）。1222–1226均未入表、无重复；"
               "合并后119→124数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1231补1222–1226`"
               "（接在「1226合并1192–1221」之后、右括号之前）。\n")
    out.append("2) 首段「纸面研究」之前追加：`1222–1226已于1231补入下表"
               "（结论逐条溯源 HELPER_TODO 打勾注记与各 report.md，核对见 "
               "research/helper/1231_summary-add-1222-1226/），五项均无过线候选，"
               "正式过线仍为0（无）。`\n")
    out.append("3) 插入点：总表119行后追加下列5行（119→124数据行）；"
               "具体位置在1221行之后、1107行之前，沿1226既有顺序"
               "（1107–1120为表尾旧行，不动）：\n")
    out.append("```markdown")
    out.extend(row_md(r) for r in ROWS)
    out.append("```\n")
    out.append("4) 末尾「一句话」段尾追加：`1222的eps两腿12-14纸面未就绪"
               "（checks=14 pass=8 gap=6）只能record-only、1223的crawl-auction"
               "最小修复模拟静默丢8→0日且未dispatch、1224的2026两腿1.0506全靠"
               "eps冷门1.1661抵恐慌0.9284、1225的W4再拖累14笔-1.4167入场占"
               "48.54%、1226合并三十行89→119行且361checks/0fails，"
               "1222–1226五项均未产生过线候选，正式过线仍为0（无）。`\n")
    (HERE / "summary_rows.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote summary_rows.md")


if __name__ == "__main__":
    main()
