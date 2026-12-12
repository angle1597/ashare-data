#!/usr/bin/env python3
"""1251 SUMMARY补1242-1246: 生成5行+合并后SUMMARY_new.md并核数字逐字溯源。

只读 helper-0227-1213/1246_summary-add-1237-1241/SUMMARY_new.md(139数据行) 与
1242_*/...1246_*/report.md+output.txt;不推仓库、不改源文件。
1243 只读 report.md/output.txt,不读其 workflow 快照,交付不复制其中邮箱。
每行每个数字token须在对应report.md或output.txt中逐字出现,否则计fail。
trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent / "helper-0227-1213"
SUMMARY_SRC = BASE / "1246_summary-add-1237-1241" / "SUMMARY_new.md"

ROWS = [
 (1242, "eps确定性2026低落点主因九月槽位cap权重错配＋带入仓漏大赢家，只描述不选参",
  "det 2026因子1.0654 below 1/30、种子中位1.1661，正贡献0.4732 below 0/30，绑定组贡献below 11/30，sh605058毛0.8542贡献0.1132",
  "单路径是分布的一抽；构成描述不改规则；无过线"),
 (1243, "crawl/common.py HEAD签名与1238草案及schedule环境兼容，未推未dispatch",
  "checks=86/fails=0，残余WARN 6条，schedule下LIMIT空串不误触发拦截、CODES_SHARD workflow未设",
  "gh预装与schedule空串语义未实测未核实；无过线"),
 (1244, "恐慌离场日段全期正负抵消、收益在hold9段，只描述不立过滤",
  "全期120笔exitd均值-0.0004、c_exit合计0.0052占净贡献0.0052，hold9 c_hold 1.3471，2026-06-24批exitd均值-0.0324",
  "事后挑批只描述不立过滤不改冻结；无过线"),
 (1245, "eps冷门池全期本就是小池，1240的7/3/3为常态，只描述不立过滤",
  "门开820日池≤8占0.8902、中位3只，入选0.6576来自非绑定事件，全期HHI中位0.0035、月HHI中位0.0846，Spearman -0.8116",
  "描述性关联非因果；只描述不立过滤不改冻结；无过线"),
 (1246, "SUMMARY补1237–1241五项补入总表，溯源全过",
  "总表134→139数据行；checks=102 fails=0",
  "汇总核对无新回测；正式过线0"),
]

INTRO_ADD = ("1242–1246已于1251补入下表（结论逐条溯源各 report.md/output.txt，"
             "核对见 research/helper/1251_summary-add-1242-1246/），"
             "五项均无过线候选，正式过线仍为0（无）。")
SENTENCE_ADD = ("1242的eps确定性2026因子1.0654 below 1/30、正贡献0.4732 below 0/30，"
                "低落点主因九月槽位cap权重错配＋带入仓漏大赢家只描述不选参，"
                "1243的crawl/common.py HEAD签名与1238草案及schedule环境兼容、"
                "checks=86/fails=0且残余WARN 6条、未推未dispatch，"
                "1244的恐慌离场日段全期120笔均值-0.0004、c_exit合计0.0052，"
                "收益在hold9段只描述不立过滤，"
                "1245的eps冷门门开820日池≤8占0.8902、入选0.6576来自非绑定事件，"
                "小池为常态只描述不立过滤，"
                "1246补1237–1241五项134→139数据行且checks=102 fails=0，"
                "1242–1246五项均未产生过线候选，正式过线仍为0（无）。")

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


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
    print(f"summary_src=helper-0227-1213/1246_summary-add-1237-1241/SUMMARY_new.md "
          f"file_lines={file_lines} data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 139, "SUMMARY_src_data_rows=139_after1246")
    chk(len(ids) == len(set(ids)), "SUMMARY_src_ids_unique_dedup")
    chk("1246补1237–1241" in text.splitlines()[0],
        "SUMMARY_src_title_has_1246add")
    in_src = [i for i in ids if i.isdigit() and 1237 <= int(i) <= 1241]
    chk(len(in_src) == 5, "SUMMARY_src_has_1237_1241_5rows")
    chk(ids.index("1241") + 1 == ids.index("1107"),
        "insert_point_after1241_before1107")

    chk(len(ROWS) == 5, "pending_rows=5 (1242-1246)")
    chk([r[0] for r in ROWS] == list(range(1242, 1247)),
        "pending_range_contiguous_1242_1246")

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

    # 1243 workflow 快照含邮箱:本脚本不读快照,新增文本不得含邮箱
    additions = INTRO_ADD + SENTENCE_ADD + "".join(row_md(r) for r in ROWS)
    chk(EMAIL_RE.search(additions) is None, "additions_no_email_1243_snapshot_not_copied")

    # 合并:标题/首段/插入5行(1241后1107前)/一句话段尾
    merged = text
    chk(merged.splitlines()[0].endswith("1246补1237–1241）"),
        "merge_title_anchor_ok")
    merged = merged.replace("1246补1237–1241）",
                            "1246补1237–1241，1251补1242–1246）", 1)
    chk("纸面研究，不下单、不动真钱。" in merged, "merge_intro_anchor_ok")
    merged = merged.replace("纸面研究，不下单、不动真钱。",
                            INTRO_ADD + "纸面研究，不下单、不动真钱。", 1)
    anchor_row = next(l for l in merged.splitlines()
                      if l.startswith("| 1241 |"))
    merged = merged.replace(anchor_row + "\n",
                            anchor_row + "\n"
                            + "\n".join(row_md(r) for r in ROWS) + "\n", 1)
    merged = merged.rstrip("\n") + "\n" + SENTENCE_ADD + "\n"

    m_ids = ids_of(merged)
    chk(len(m_ids) == 144, f"merged_data_rows=144 got={len(m_ids)}")
    chk(len(m_ids) == len(set(m_ids)), "merged_ids_unique_dedup")
    chk([i for i in m_ids if i.isdigit() and 1242 <= int(i) <= 1246]
        == [str(n) for n in range(1242, 1247)], "merged_has_1242_1246_5rows")
    chk(m_ids.index("1246") + 1 == m_ids.index("1107"),
        "merged_insert_after1241_before1107")
    chk("1251补1242–1246" in merged.splitlines()[0], "merged_title_has_1251add")
    chk(INTRO_ADD in merged, "merged_intro_add_present")
    chk(SENTENCE_ADD in merged, "merged_sentence_add_present")
    for r in ROWS:
        chk(row_md(r) in merged, f"merged_row_{r[0]}_verbatim")
    chk(EMAIL_RE.search(merged) is None, "merged_summary_no_email")
    chk(pass_candidates == 0, "formal_pass_candidates=0_none")

    print("trials=0")
    print(f"summary_data_rows_before={len(ids)} pending_new={len(ROWS)} "
          f"summary_data_rows_after={len(m_ids)}")
    print(f"merged_file_lines={len(merged.splitlines())}")
    print(f"checks={checks} fails={fails}")
    print(f"formal_pass_candidates={pass_candidates} (无)")

    out = []
    out.append("# SUMMARY 待合并段落（1251补1242–1246，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1246合并后的139数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1246补1237–1241」，1237–1241共5行已入表，"
               "来源id去重无重复）。1242–1246均未入表、无重复；"
               "合并后139→144数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1251补1242–1246`"
               "（接在「1246补1237–1241」之后、右括号之前）。\n")
    out.append(f"2) 首段「纸面研究」之前追加：`{INTRO_ADD}`\n")
    out.append("3) 插入点：总表139行后追加下列5行（139→144数据行）；"
               "具体位置在1241行之后、1107行之前，沿既有顺序"
               "（1107–1120为表尾旧行，不动）：\n")
    out.append("```markdown")
    out.extend(row_md(r) for r in ROWS)
    out.append("```\n")
    out.append(f"4) 末尾「一句话」段尾追加：`{SENTENCE_ADD}`\n")
    summary_rows = "\n".join(out) + "\n"
    assert EMAIL_RE.search(summary_rows) is None
    (HERE / "summary_rows.md").write_text(summary_rows, encoding="utf-8")
    (HERE / "SUMMARY_new.md").write_text(merged, encoding="utf-8")
    print("wrote summary_rows.md SUMMARY_new.md")


if __name__ == "__main__":
    main()
