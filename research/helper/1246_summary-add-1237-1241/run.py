#!/usr/bin/env python3
"""1246 SUMMARY补1237-1241: 生成5行+合并后SUMMARY_new.md并核数字逐字溯源。

只读 helper-0217-1213/1241_summary-add-1232-1236/SUMMARY_new.md(134数据行) 与
1237_*/...1241_*/report.md+output.txt;不推仓库、不改源文件。
每行每个数字token须在对应report.md或output.txt中逐字出现,否则计fail。
trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent / "helper-0217-1213"
SUMMARY_SRC = BASE / "1241_summary-add-1232-1236" / "SUMMARY_new.md"

ROWS = [
 (1237, "eps确定性单路径系统性低于30种子中位，只描述不选参",
  "单路径终值三档2.0094/1.6774/1.1702，种子中位2.3912/1.9868/1.3652，百分位6.7/10.0/10.0，回撤-0.2041/-0.2320/-0.2874",
  "单路径是分布的一抽；不生成真实候选；无过线"),
 (1238, "crawl-auction hunk2重生成草案双法可应用，未推未dispatch",
  "HEAD 97行、diff 124行2 hunk、patched 185行，25场景checks=68/fails=0、静默丢总计0",
  "未推仓库未dispatch未改workflow；无过线"),
 (1239, "恐慌2026-06-24批占06六笔贡献0.6287，单笔sh601778占本批0.7187，只描述",
  "本批贡献-0.1357、06-01批-0.0802，sh601778贡献-0.0976占06六笔0.4518",
  "事后挑批只描述不立过滤；无过线"),
 (1240, "eps冷门2026-09 sh605058为同一段行情被30种子重复装入，只描述",
  "30/30种子每种恰入场1笔、入场09-08占23/30，净贡献中位0.2400占正贡献份额中位0.8388、剔票余数中位-0.1460且30/30为负",
  "伪样本外真样本外未核实；只描述不立过滤；无过线"),
 (1241, "SUMMARY补1232–1236五项补入总表，溯源全过",
  "总表129→134数据行；checks=78 fails=0",
  "汇总核对无新回测；正式过线0"),
]

INTRO_ADD = ("1237–1241已于1246补入下表（结论逐条溯源各 report.md/output.txt，"
             "核对见 research/helper/1246_summary-add-1237-1241/），"
             "五项均无过线候选，正式过线仍为0（无）。")
SENTENCE_ADD = ("1237的eps确定性单路径终值三档2.0094/1.6774/1.1702落在30种子分布"
                "第6.7/10.0/10.0百分位、系统性低于中位只描述不选参，"
                "1238的crawl-auction hunk2重生成草案25场景checks=68/fails=0且静默丢总计0、"
                "未推未dispatch，1239的恐慌2026-06-24批贡献-0.1357占06六笔0.6287、"
                "单笔sh601778占本批0.7187，1240的eps冷门2026-09 sh605058净贡献中位0.2400"
                "占正贡献份额中位0.8388、剔票余数30/30为负为同一段行情重复装入，"
                "1241补1232–1236五项129→134数据行且checks=78 fails=0，"
                "1237–1241五项均未产生过线候选，正式过线仍为0（无）。")


def row_md(r):
    return f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |"


def ids_of(text):
    return re.findall(r"^\| (P\d+|\d+) \|", text, re.M)


def main():
    checks = fails = 0

    def chk(ok, label):
        nonlocal checks, fails
        checks += 1
        if not ok:
            fails += 1
        print(f"{'PASS' if ok else 'FAIL'} {label}")

    text = SUMMARY_SRC.read_text(encoding="utf-8")
    ids = ids_of(text)
    sha = hashlib.sha256(SUMMARY_SRC.read_bytes()).hexdigest()
    file_lines = len(text.splitlines())
    print(f"summary_src=helper-0217-1213/1241_summary-add-1232-1236/SUMMARY_new.md "
          f"file_lines={file_lines} data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 134, "SUMMARY_src_data_rows=134_after1241")
    chk(len(ids) == len(set(ids)), "SUMMARY_src_ids_unique_dedup")
    chk("1241补1232–1236" in text.splitlines()[0],
        "SUMMARY_src_title_has_1241add")
    in_src = [i for i in ids if i.isdigit() and 1232 <= int(i) <= 1236]
    chk(len(in_src) == 5, "SUMMARY_src_has_1232_1236_5rows")
    chk(ids.index("1236") + 1 == ids.index("1107"),
        "insert_point_after1236_before1107")

    chk(len(ROWS) == 5, "pending_rows=5 (1237-1241)")
    chk([r[0] for r in ROWS] == list(range(1237, 1242)),
        "pending_range_contiguous_1237_1241")

    pass_candidates = 0
    for r in ROWS:
        n = r[0]
        chk(str(n) not in ids, f"{n}_not_in_summary_dedup")
        reports = sorted(BASE.glob(f"{n}_*/report.md"))
        outputs = sorted(BASE.glob(f"{n}_*/output.txt"))
        chk(len(reports) == 1, f"{n}_report_found={len(reports)}")
        chk(len(outputs) == 1, f"{n}_output_found={len(outputs)}")
        report_text = reports[0].read_text(encoding="utf-8") if reports else ""
        output_text = outputs[0].read_text(encoding="utf-8") if outputs else ""
        no_pass = ("无过线" in report_text or "正式过线候选 0" in report_text
                   or "正式过线0" in report_text
                   or "正式过线候选：**0" in report_text)
        chk(no_pass, f"{n}_no_formal_pass_stated")
        if not no_pass:
            pass_candidates += 1
        tokens = re.findall(r"\d+(?:\.\d+)?", r[1] + r[2] + r[3])
        for tok in tokens:
            src = ("report" if tok in report_text
                   else ("output" if tok in output_text else "MISSING"))
            chk(src != "MISSING", f"{n}_num={tok}_in_{src}")

    # 合并:标题/首段/插入5行(1236后1107前)/一句话段尾
    merged = text
    chk(merged.splitlines()[0].endswith("1241补1232–1236）"),
        "merge_title_anchor_ok")
    merged = merged.replace("1241补1232–1236）",
                            "1241补1232–1236，1246补1237–1241）", 1)
    chk("纸面研究，不下单、不动真钱。" in merged, "merge_intro_anchor_ok")
    merged = merged.replace("纸面研究，不下单、不动真钱。",
                            INTRO_ADD + "纸面研究，不下单、不动真钱。", 1)
    anchor_row = next(l for l in merged.splitlines()
                      if l.startswith("| 1236 |"))
    merged = merged.replace(anchor_row + "\n",
                            anchor_row + "\n"
                            + "\n".join(row_md(r) for r in ROWS) + "\n", 1)
    merged = merged.rstrip("\n") + "\n" + SENTENCE_ADD + "\n"

    m_ids = ids_of(merged)
    chk(len(m_ids) == 139, f"merged_data_rows=139 got={len(m_ids)}")
    chk(len(m_ids) == len(set(m_ids)), "merged_ids_unique_dedup")
    chk([i for i in m_ids if i.isdigit() and 1237 <= int(i) <= 1241]
        == [str(n) for n in range(1237, 1242)], "merged_has_1237_1241_5rows")
    chk(m_ids.index("1241") + 1 == m_ids.index("1107"),
        "merged_insert_after1236_before1107")
    chk("1246补1237–1241" in merged.splitlines()[0], "merged_title_has_1246add")
    chk(INTRO_ADD in merged, "merged_intro_add_present")
    chk(SENTENCE_ADD in merged, "merged_sentence_add_present")
    for r in ROWS:
        chk(row_md(r) in merged, f"merged_row_{r[0]}_verbatim")
    chk(pass_candidates == 0, "formal_pass_candidates=0_none")

    print("trials=0")
    print(f"summary_data_rows_before={len(ids)} pending_new={len(ROWS)} "
          f"summary_data_rows_after={len(m_ids)}")
    print(f"merged_file_lines={len(merged.splitlines())}")
    print(f"checks={checks} fails={fails}")
    print(f"formal_pass_candidates={pass_candidates} (无)")

    out = []
    out.append("# SUMMARY 待合并段落（1246补1237–1241，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1241合并后的134数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1241补1232–1236」，1232–1236共5行已入表，"
               "来源id去重无重复）。1237–1241均未入表、无重复；"
               "合并后134→139数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1246补1237–1241`"
               "（接在「1241补1232–1236」之后、右括号之前）。\n")
    out.append(f"2) 首段「纸面研究」之前追加：`{INTRO_ADD}`\n")
    out.append("3) 插入点：总表134行后追加下列5行（134→139数据行）；"
               "具体位置在1236行之后、1107行之前，沿既有顺序"
               "（1107–1120为表尾旧行，不动）：\n")
    out.append("```markdown")
    out.extend(row_md(r) for r in ROWS)
    out.append("```\n")
    out.append(f"4) 末尾「一句话」段尾追加：`{SENTENCE_ADD}`\n")
    (HERE / "summary_rows.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (HERE / "SUMMARY_new.md").write_text(merged, encoding="utf-8")
    print("wrote summary_rows.md SUMMARY_new.md")


if __name__ == "__main__":
    main()
