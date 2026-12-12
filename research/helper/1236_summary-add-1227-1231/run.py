#!/usr/bin/env python3
"""1236 SUMMARY补1227-1231: 生成待合并5行并核数字逐字溯源。

只读本地文件,不推仓库、不改 HELPER_TODO/SUMMARY 本体,只产待合并段落。
SUMMARY现状: helper-0157-1213/SUMMARY_new.md (1231合并后124数据行)。
结论源: helper-0207-1213/HELPER_TODO.md 第1576-1580行打勾注记 +
helper-0157-1213/1227_*/ ... 1231_*/report.md。
每行每个数字token须在对应TODO行或report.md中逐字出现,否则计fail。
trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
BASE0157 = HERE.parent.parent / "helper-0157-1213"
SUMMARY_NEW = BASE0157 / "SUMMARY_new.md"

ROWS = [
 (1227, "eps两腿下单表最小schema已定义，样本只能blocked_unverified",
  "schema.json+模拟样本+7负例全拒，checks=12 fails=0",
  "种子/三字段/eps标记未核实；不生成真实候选不dispatch；无过线"),
 (1228, "crawl-auction修复diff草案落成，未dispatch",
  "MAX_GAP=15回补+合法SKIP+响亮失败+403/429停，19场景checks=51 fails=0静默丢0",
  "耗时上界未核实假设下<120分钟；未改workflow；无过线"),
 (1229, "恐慌2026拖累扎堆2026-06，只描述不立过滤",
  "2026因子0.9284复现，入场39笔已平36胜率0.3889贡献-0.1561；2026-06入场6笔-0.2159零胜",
  "只描述不立过滤；无过线"),
 (1230, "eps冷门2026正贡献靠少数大赢家，只描述",
  "2026因子1.1661复现；全年正贡献前5票份额中位0.6058、逐月前5份额中位≥0.8261",
  "只描述；无过线"),
 (1231, "SUMMARY补1222-1226五项待合并段落备齐，溯源全过",
  "总表119→124行；78checks/0fails",
  "汇总核对无新回测；正式过线0"),
]


def row_md(r):
    return f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |"


def main():
    checks = fails = 0

    def chk(ok, label):
        nonlocal checks, fails
        checks += 1
        if not ok:
            fails += 1
        print(f"{'PASS' if ok else 'FAIL'} {label}")

    text = SUMMARY_NEW.read_text(encoding="utf-8")
    ids = re.findall(r"^\| (P\d+|\d+) \|", text, re.M)
    sha = hashlib.sha256(SUMMARY_NEW.read_bytes()).hexdigest()
    file_lines = len(text.splitlines())
    print(f"summary_file={SUMMARY_NEW.name} file_lines={file_lines} "
          f"data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 124, "SUMMARY_new.md_data_rows=124_after1231")
    chk(len(ids) == len(set(ids)), "SUMMARY_new.md_ids_unique_dedup")
    chk("1231补1222–1226" in text.splitlines()[0],
        "SUMMARY_new.md_title_has_1231add")
    in_new = [i for i in ids if i.isdigit() and 1222 <= int(i) <= 1226]
    chk(len(in_new) == 5, "SUMMARY_new.md_has_1222_1226_5rows")
    # 插入点顺序:1226之后紧跟1107(表尾旧行)
    chk(ids.index("1226") + 1 == ids.index("1107"),
        "insert_point_after1226_before1107")
    existing_ids = ids

    todo_lines, todo_lineno = {}, {}
    for lineno, line in enumerate(
            TODO.read_text(encoding="utf-8").splitlines(), start=1):
        m = re.match(r"^(\d+)\. ", line)
        if m:
            todo_lines[int(m.group(1))] = line
            todo_lineno[int(m.group(1))] = lineno

    chk(len(ROWS) == 5, "pending_rows=5 (1227-1231)")
    chk([r[0] for r in ROWS] == list(range(1227, 1232)),
        "pending_range_contiguous_1227_1231")

    pass_candidates = 0
    for r in ROWS:
        n = r[0]
        line = todo_lines.get(n, "")
        chk(bool(line) and "✅" in line, f"{n}_todo_done")
        chk(todo_lineno.get(n) == 1576 + (n - 1227),
            f"{n}_todo_lineno={todo_lineno.get(n)}")
        chk(str(n) not in existing_ids, f"{n}_not_in_summary_dedup")
        reports = sorted(BASE0157.glob(f"{n}_*/report.md"))
        chk(len(reports) == 1, f"{n}_report_found={len(reports)}")
        report_text = reports[0].read_text(encoding="utf-8") if reports else ""
        concl = line.split("✅", 1)[1] if "✅" in line else ""
        no_pass = ("无过线" in concl or "正式过线0" in concl
                   or "无过线" in report_text or "正式过线候选 0" in report_text)
        chk(no_pass, f"{n}_no_formal_pass_stated")
        if not no_pass:
            pass_candidates += 1
        tokens = re.findall(r"\d+(?:\.\d+)?", r[1] + r[2] + r[3])
        for tok in tokens:
            src = "todo" if tok in line else ("report" if tok in report_text else "MISSING")
            chk(src != "MISSING", f"{n}_num={tok}_in_{src}")

    chk(pass_candidates == 0, "formal_pass_candidates=0_none")
    print("trials=0")
    print(f"summary_data_rows_before={len(ids)} pending_new={len(ROWS)} "
          f"summary_data_rows_after={len(ids) + len(ROWS)}")
    print(f"checks={checks} fails={fails}")
    print(f"formal_pass_candidates={pass_candidates} (无)")

    out = []
    out.append("# SUMMARY 待合并段落（1236补1227–1231，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1231合并后的124数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1231补1222–1226」，1222–1226共5行已入表，"
               "来源id去重无重复）。1227–1231均未入表、无重复；"
               "合并后124→129数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1236补1227–1231`"
               "（接在「1231补1222–1226」之后、右括号之前）。\n")
    out.append("2) 首段「纸面研究」之前追加：`1227–1231已于1236补入下表"
               "（结论逐条溯源 HELPER_TODO 打勾注记与各 report.md，核对见 "
               "research/helper/1236_summary-add-1227-1231/），五项均无过线候选，"
               "正式过线仍为0（无）。`\n")
    out.append("3) 插入点：总表124行后追加下列5行（124→129数据行）；"
               "具体位置在1226行之后、1107行之前，沿既有顺序"
               "（1107–1120为表尾旧行，不动）：\n")
    out.append("```markdown")
    out.extend(row_md(r) for r in ROWS)
    out.append("```\n")
    out.append("4) 末尾「一句话」段尾追加：`1227的eps两腿下单表最小schema"
               "已定义（7负例全拒、checks=12 fails=0）但种子/三字段/eps标记未核实"
               "只能blocked_unverified、1228的crawl-auction修复diff草案"
               "MAX_GAP=15且19场景checks=51 fails=0未dispatch、1229的恐慌2026因子"
               "0.9284负贡献扎堆2026-06入场6笔-0.2159零胜、1230的eps冷门2026因子"
               "1.1661全年正贡献前5票份额中位0.6058靠少数大赢家、1231补1222-1226"
               "五项119→124行且78checks/0fails，1227–1231五项均未产生过线候选，"
               "正式过线仍为0（无）。`\n")
    (HERE / "summary_rows.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote summary_rows.md")


if __name__ == "__main__":
    main()
