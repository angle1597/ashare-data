#!/usr/bin/env python3
"""1261 SUMMARY补1252-1256: 生成5行+合并后SUMMARY_new.md并核数字逐字溯源。

照1256先例:合并后总表放本目录SUMMARY_new.md+summary_rows.md,不覆盖旧SUMMARY原文件。
只读 src/ 下 PAT 拉取的快照:1256_SUMMARY_new.md(149数据行,源自
research/helper/1256_summary-add-1247-1251/SUMMARY_new.md)与
1252..1256 的 report.md+output.txt 快照;不改源文件。
每行每个数字token须在对应report.md或output.txt中逐字出现,否则计fail。
1253按当时状态写措辞未核实,不提前写后续项结论。trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
SUMMARY_SRC = SRC / "1256_SUMMARY_new.md"

ROWS = [
 (1252, "eps det赢家落小槽主因池≤空槽分支槽号-cap梯度，只描述不改规则",
  "槽号-份额相关0.4080 below 29/30、赢家cap序0.4026 below 0/30、绑定组赢家份额0.1227 below 19/30不小，hash序经入槽序号传到cap但序号-收益逐年翻号",
  "单路径事后解剖多格比较未校正；无过线"),
 (1253, "crawl common publish/fetch最小修复diff草案，403/429四处立即停零重试、fetch失败响亮停不覆盖、正常路径不变",
  "diff 89行(+52/-10)、checks=50/fails=0",
  "_is_not_found措辞未核实、未改代码未dispatch；无过线"),
 (1254, "恐慌2024-06-07批拖累全在离场日，只描述不立过滤",
  "hold9均值+0.0319不差、exitd均值-0.0575(ew-0.0327叠超额-0.0249)，c_exit=-0.0997占全年0.5167而entcap仅0.1198",
  "事后挑批、独立单位为批非笔；无过线"),
 (1255, "eps冷门2024 raw>20十三日入选高度集中，只描述不立过滤",
  "7日零入选，267笔全来自6日(HHI0.2072，04-10一日87笔norm-0.7214)，逐笔毛中位-0.0174对raw≤8组0.0087、胜率0.4120对0.5437",
  "单年单簇事后、与日历/槽位混杂；无过线"),
 (1256, "SUMMARY补1247-1251五项补入总表，溯源全过",
  "总表144→149数据行；checks=96 fails=0",
  "汇总核对无新回测；正式过线0"),
]

INTRO_ADD = ("1252–1256已于1261补入下表（结论逐条溯源各 report.md/output.txt，"
             "核对见 research/helper/1261_summary-add-1252-1256/），"
             "五项均无过线候选，正式过线仍为0（无）。")
SENTENCE_ADD = ("1252的eps det赢家落小槽主因池≤空槽分支槽号-cap梯度、槽号-份额相关0.4080 below 29/30、"
                "赢家cap序0.4026 below 0/30、绑定组赢家份额0.1227 below 19/30不小、hash序经入槽序号传到cap但序号-收益逐年翻号只描述不改规则，"
                "1253的crawl common publish/fetch最小修复diff草案89行(+52/-10)、403/429四处立即停零重试、fetch失败响亮停不覆盖、正常路径不变、checks=50/fails=0、_is_not_found措辞未核实未改代码未dispatch，"
                "1254的恐慌2024-06-07批hold9均值+0.0319不差、拖累全在离场日exitd均值-0.0575、c_exit=-0.0997占全年0.5167而entcap仅0.1198只描述不立过滤，"
                "1255的eps冷门2024 raw>20十三日7日零入选、267笔全来自6日、逐笔毛中位-0.0174对raw≤8组0.0087、胜率0.4120对0.5437只描述不立过滤，"
                "1256补1247-1251五项144→149数据行且checks=96 fails=0，"
                "1252–1256五项均未产生过线候选，正式过线仍为0（无）。")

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
    print(f"summary_src=research/helper/1256_summary-add-1247-1251/SUMMARY_new.md "
          f"file_lines={file_lines} data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 149, "SUMMARY_src_data_rows=149_after1256")
    chk(len(ids) == len(set(ids)), "SUMMARY_src_ids_unique_dedup")
    chk("1256补1247–1251" in text.splitlines()[0],
        "SUMMARY_src_title_has_1256add")
    in_src = [i for i in ids if i.isdigit() and 1247 <= int(i) <= 1251]
    chk(len(in_src) == 5, "SUMMARY_src_has_1247_1251_5rows")
    chk(ids.index("1251") + 1 == ids.index("1107"),
        "insert_point_after1251_before1107")

    chk(len(ROWS) == 5, "pending_rows=5 (1252-1256)")
    chk([r[0] for r in ROWS] == list(range(1252, 1257)),
        "pending_range_contiguous_1252_1256")

    pass_candidates = 0
    for r in ROWS:
        n = r[0]
        chk(str(n) not in ids, f"{n}_not_in_summary_dedup")
        report_p = SRC / f"{n}_report.md"
        output_p = SRC / f"{n}_output.txt"
        chk(report_p.exists(), f"{n}_report_found={int(report_p.exists())}")
        chk(output_p.exists(), f"{n}_output_found={int(output_p.exists())}")
        report_text = report_p.read_text(encoding="utf-8") if report_p.exists() else ""
        output_text = output_p.read_text(encoding="utf-8") if output_p.exists() else ""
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

    additions = INTRO_ADD + SENTENCE_ADD + "".join(row_md(r) for r in ROWS)
    chk(EMAIL_RE.search(additions) is None, "additions_no_email")

    # 合并:标题/首段/插入5行(1251后1107前)/一句话段尾
    merged = text
    chk(merged.splitlines()[0].endswith("1256补1247–1251）"),
        "merge_title_anchor_ok")
    merged = merged.replace("1256补1247–1251）",
                            "1256补1247–1251，1261补1252–1256）", 1)
    chk("纸面研究，不下单、不动真钱。" in merged, "merge_intro_anchor_ok")
    merged = merged.replace("纸面研究，不下单、不动真钱。",
                            INTRO_ADD + "纸面研究，不下单、不动真钱。", 1)
    anchor_row = next(l for l in merged.splitlines()
                      if l.startswith("| 1251 |"))
    merged = merged.replace(anchor_row + "\n",
                            anchor_row + "\n"
                            + "\n".join(row_md(r) for r in ROWS) + "\n", 1)
    merged = merged.rstrip("\n") + "\n" + SENTENCE_ADD + "\n"

    m_ids = ids_of(merged)
    chk(len(m_ids) == 154, f"merged_data_rows=154 got={len(m_ids)}")
    chk(len(m_ids) == len(set(m_ids)), "merged_ids_unique_dedup")
    chk([i for i in m_ids if i.isdigit() and 1252 <= int(i) <= 1256]
        == [str(n) for n in range(1252, 1257)], "merged_has_1252_1256_5rows")
    chk(m_ids.index("1256") + 1 == m_ids.index("1107"),
        "merged_insert_after1251_before1107")
    chk("1261补1252–1256" in merged.splitlines()[0], "merged_title_has_1261add")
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
    out.append("# SUMMARY 待合并段落（1261补1252–1256，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1256合并后的149数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1256补1247–1251」，1247–1251共5行已入表，"
               "来源id去重无重复）。1252–1256均未入表、无重复；"
               "合并后149→154数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1261补1252–1256`"
               "（接在「1256补1247–1251」之后、右括号之前）。\n")
    out.append(f"2) 首段「纸面研究」之前追加：`{INTRO_ADD}`\n")
    out.append("3) 插入点：总表149行后追加下列5行（149→154数据行）；"
               "具体位置在1251行之后、1107行之前，沿既有顺序"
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
