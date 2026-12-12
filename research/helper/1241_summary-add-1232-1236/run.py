#!/usr/bin/env python3
"""1241 SUMMARY补1232-1236: 生成5行+合并后SUMMARY_new.md并核数字逐字溯源。

只读 helper-0207-1213/ 下 SUMMARY_new.md(1236后129数据行) 与
1232_*/...1236_*/report.md+output.txt;不推仓库、不改源文件。
每行每个数字token须在对应report.md或output.txt中逐字出现,否则计fail。
trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent / "helper-0207-1213"
SUMMARY_SRC = BASE / "SUMMARY_new.md"

ROWS = [
 (1232, "eps两腿确定性规则已定义，单路径≠30种子中位",
  "hash排序+恐慌分数排序并列打破，模拟checks=8 fails=0，同输入同输出、打乱不变",
  "未核实字段未补齐仍blocked；不生成真实候选不dispatch；无过线"),
 (1233, "crawl-auction草案对HEAD不可直接应用，须重生成hunk2",
  "hunk1干净可应用偏移0，hunk2冲突旧侧15行中5行不匹配，checks=16 fails=0",
  "未推仓库未dispatch；无过线"),
 (1234, "恐慌2026-06批次亏损在持有内形成、离场日放大，只描述",
  "6笔贡献-0.2159、0/6胜；入场前均值0.0276、持有内9日均值-0.0789、离场日均值-0.0196",
  "事后挑批只描述不立过滤；无过线"),
 (1235, "eps冷门2026-09集中为单票主导，只描述",
  "HHI中位0.7183、最大单笔中位0.2400占正贡献份额中位0.8388，30/30种子最大单笔同为sh605058",
  "伪样本外真样本外未核实；只描述不立过滤；无过线"),
 (1236, "SUMMARY补1227–1231五项待合并段落备齐，溯源全过",
  "总表124→129数据行；checks=71 fails=0",
  "汇总核对无新回测；正式过线0"),
]

INTRO_ADD = ("1232–1236已于1241补入下表（结论逐条溯源各 report.md/output.txt，"
             "核对见 research/helper/1241_summary-add-1232-1236/），"
             "五项均无过线候选，正式过线仍为0（无）。")
SENTENCE_ADD = ("1232的eps两腿确定性规则已定义（checks=8 fails=0）但单路径≠30种子中位、"
                "未核实字段未补齐仍blocked，1233的crawl-auction草案对HEAD不可直接应用"
                "（hunk2冲突、checks=16 fails=0）须重生成，1234的恐慌2026-06批次6笔"
                "贡献-0.2159且0/6胜、亏损在持有内形成，1235的eps冷门2026-09的HHI中位"
                "0.7183且30/30种子最大单笔同为sh605058为单票主导，1236补1227–1231"
                "五项124→129数据行且checks=71 fails=0，1232–1236五项均未产生过线候选，"
                "正式过线仍为0（无）。")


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
    print(f"summary_src=helper-0207-1213/SUMMARY_new.md file_lines={file_lines} "
          f"data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 129, "SUMMARY_src_data_rows=129_after1236")
    chk(len(ids) == len(set(ids)), "SUMMARY_src_ids_unique_dedup")
    chk("1236补1227–1231" in text.splitlines()[0],
        "SUMMARY_src_title_has_1236add")
    in_src = [i for i in ids if i.isdigit() and 1227 <= int(i) <= 1231]
    chk(len(in_src) == 5, "SUMMARY_src_has_1227_1231_5rows")
    chk(ids.index("1231") + 1 == ids.index("1107"),
        "insert_point_after1231_before1107")

    chk(len(ROWS) == 5, "pending_rows=5 (1232-1236)")
    chk([r[0] for r in ROWS] == list(range(1232, 1237)),
        "pending_range_contiguous_1232_1236")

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
                   or "正式过线0" in report_text)
        chk(no_pass, f"{n}_no_formal_pass_stated")
        if not no_pass:
            pass_candidates += 1
        tokens = re.findall(r"\d+(?:\.\d+)?", r[1] + r[2] + r[3])
        for tok in tokens:
            src = ("report" if tok in report_text
                   else ("output" if tok in output_text else "MISSING"))
            chk(src != "MISSING", f"{n}_num={tok}_in_{src}")

    # 合并:标题/首段/插入5行(1231后1107前)/一句话段尾
    merged = text
    chk(merged.splitlines()[0].endswith("1236补1227–1231）"),
        "merge_title_anchor_ok")
    merged = merged.replace("1236补1227–1231）",
                            "1236补1227–1231，1241补1232–1236）", 1)
    chk("纸面研究，不下单、不动真钱。" in merged, "merge_intro_anchor_ok")
    merged = merged.replace("纸面研究，不下单、不动真钱。",
                            INTRO_ADD + "纸面研究，不下单、不动真钱。", 1)
    anchor_row = next(l for l in merged.splitlines()
                      if l.startswith("| 1231 |"))
    merged = merged.replace(anchor_row + "\n",
                            anchor_row + "\n"
                            + "\n".join(row_md(r) for r in ROWS) + "\n", 1)
    merged = merged.rstrip("\n") + "\n" + SENTENCE_ADD + "\n"

    m_ids = ids_of(merged)
    chk(len(m_ids) == 134, f"merged_data_rows=134 got={len(m_ids)}")
    chk(len(m_ids) == len(set(m_ids)), "merged_ids_unique_dedup")
    chk([i for i in m_ids if i.isdigit() and 1232 <= int(i) <= 1236]
        == [str(n) for n in range(1232, 1237)], "merged_has_1232_1236_5rows")
    chk(m_ids.index("1236") + 1 == m_ids.index("1107"),
        "merged_insert_after1231_before1107")
    chk("1241补1232–1236" in merged.splitlines()[0], "merged_title_has_1241add")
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
    out.append("# SUMMARY 待合并段落（1241补1232–1236，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1236合并后的129数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1236补1227–1231」，1227–1231共5行已入表，"
               "来源id去重无重复）。1232–1236均未入表、无重复；"
               "合并后129→134数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1241补1232–1236`"
               "（接在「1236补1227–1231」之后、右括号之前）。\n")
    out.append(f"2) 首段「纸面研究」之前追加：`{INTRO_ADD}`\n")
    out.append("3) 插入点：总表129行后追加下列5行（129→134数据行）；"
               "具体位置在1231行之后、1107行之前，沿既有顺序"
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
