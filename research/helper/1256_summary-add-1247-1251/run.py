#!/usr/bin/env python3
"""1256 SUMMARY补1247-1251: 生成5行+合并后SUMMARY_new.md并核数字逐字溯源。

照1251先例:合并后总表放本目录SUMMARY_new.md+summary_rows.md,不覆盖旧SUMMARY原文件。
只读 src/ 下 PAT 拉取的快照:1251_SUMMARY_new.md(144数据行,源自
research/helper/1251_summary-add-1242-1246/SUMMARY_new.md)与
1247..1251 的 report.md+output.txt 快照;不改源文件。
每行每个数字token须在对应report.md或output.txt中逐字出现,否则计fail。
trials=0。
"""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
SUMMARY_SRC = SRC / "1251_SUMMARY_new.md"

ROWS = [
 (1247, "eps确定性槽位cap错配在对齐方向、赢家系统性落小槽，只描述不改规则",
  "全期gap=-0.0017 below 2/30、相关-0.0373 below 4/30、赢家平均槽份额0.1196 below 0/30、亏家0.1245 below 17/30，日均CV 0.1138→0.4680",
  "单路径事后解剖多格比较未校正；无过线"),
 (1248, "crawl/common.py publish/fetch_asset两条WARN属实且更重，只读设计未改代码",
  "publish在403下共打5次请求才停、fetch失败与资产不存在不可区分可静默覆盖旧资产，checks=44/fails=0、WARN=7",
  "gh真实stderr未实测未核实、其他调用方未核实；无过线"),
 (1249, "恐慌2024 exitd最差年高度集中于2024-06-07一批，hold9仍盖住拖累，只描述不立过滤",
  "c_exit=-0.1929、一批-0.0997占全年0.5167、最差3批占0.9262，c_hold +0.5083、c_net=+0.2446",
  "事后挑年、27笔独立单位更接近10批；无过线"),
 (1250, "eps冷门2024大池均值是3–4月尾部簇算术产物、被8槽截断，只描述不立过滤",
  "池均值8.1933、25个门开日占0.2101贡献池和份额0.6667，raw>20的13日占池和0.6308只占入选0.1024",
  "单年事后与月份/槽位混杂、剔簇非反事实；无过线"),
 (1251, "SUMMARY补1242–1246五项补入总表，溯源全过",
  "总表139→144数据行；checks=92 fails=0",
  "汇总核对无新回测；正式过线0"),
]

INTRO_ADD = ("1247–1251已于1256补入下表（结论逐条溯源各 report.md/output.txt，"
             "核对见 research/helper/1256_summary-add-1247-1251/），"
             "五项均无过线候选，正式过线仍为0（无）。")
SENTENCE_ADD = ("1247的eps确定性槽位cap全期gap=-0.0017 below 2/30、相关-0.0373 below 4/30、"
                "赢家平均槽份额0.1196 below 0/30，错配在对齐方向只描述不改规则，"
                "1248的crawl/common.py publish在403下共打5次请求才停、"
                "fetch失败与资产不存在不可区分可静默覆盖旧资产、checks=44/fails=0且WARN=7、只读设计未改代码，"
                "1249的恐慌2024 c_exit=-0.1929、2024-06-07一批-0.0997占全年0.5167，"
                "hold9的c_hold +0.5083仍盖住拖累只描述不立过滤，"
                "1250的eps冷门2024池均值8.1933、3–4月25个门开日占0.2101贡献池和份额0.6667，"
                "大池被8槽截断只描述不立过滤，"
                "1251补1242–1246五项139→144数据行且checks=92 fails=0，"
                "1247–1251五项均未产生过线候选，正式过线仍为0（无）。")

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
    print(f"summary_src=research/helper/1251_summary-add-1242-1246/SUMMARY_new.md "
          f"file_lines={file_lines} data_rows={len(ids)} sha256={sha}")
    chk(len(ids) == 144, "SUMMARY_src_data_rows=144_after1251")
    chk(len(ids) == len(set(ids)), "SUMMARY_src_ids_unique_dedup")
    chk("1251补1242–1246" in text.splitlines()[0],
        "SUMMARY_src_title_has_1251add")
    in_src = [i for i in ids if i.isdigit() and 1242 <= int(i) <= 1246]
    chk(len(in_src) == 5, "SUMMARY_src_has_1242_1246_5rows")
    chk(ids.index("1246") + 1 == ids.index("1107"),
        "insert_point_after1246_before1107")

    chk(len(ROWS) == 5, "pending_rows=5 (1247-1251)")
    chk([r[0] for r in ROWS] == list(range(1247, 1252)),
        "pending_range_contiguous_1247_1251")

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

    # 合并:标题/首段/插入5行(1246后1107前)/一句话段尾
    merged = text
    chk(merged.splitlines()[0].endswith("1251补1242–1246）"),
        "merge_title_anchor_ok")
    merged = merged.replace("1251补1242–1246）",
                            "1251补1242–1246，1256补1247–1251）", 1)
    chk("纸面研究，不下单、不动真钱。" in merged, "merge_intro_anchor_ok")
    merged = merged.replace("纸面研究，不下单、不动真钱。",
                            INTRO_ADD + "纸面研究，不下单、不动真钱。", 1)
    anchor_row = next(l for l in merged.splitlines()
                      if l.startswith("| 1246 |"))
    merged = merged.replace(anchor_row + "\n",
                            anchor_row + "\n"
                            + "\n".join(row_md(r) for r in ROWS) + "\n", 1)
    merged = merged.rstrip("\n") + "\n" + SENTENCE_ADD + "\n"

    m_ids = ids_of(merged)
    chk(len(m_ids) == 149, f"merged_data_rows=149 got={len(m_ids)}")
    chk(len(m_ids) == len(set(m_ids)), "merged_ids_unique_dedup")
    chk([i for i in m_ids if i.isdigit() and 1247 <= int(i) <= 1251]
        == [str(n) for n in range(1247, 1252)], "merged_has_1247_1251_5rows")
    chk(m_ids.index("1251") + 1 == m_ids.index("1107"),
        "merged_insert_after1246_before1107")
    chk("1256补1247–1251" in merged.splitlines()[0], "merged_title_has_1256add")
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
    out.append("# SUMMARY 待合并段落（1256补1247–1251，主控合并用）\n")
    out.append("现状核对：`SUMMARY_new.md` 为1251合并后的144数据行最新版"
               f"（文件{file_lines}行，sha256 `{sha}`，"
               "标题含「1251补1242–1246」，1242–1246共5行已入表，"
               "来源id去重无重复）。1247–1251均未入表、无重复；"
               "合并后144→149数据行。正式过线候选：**0（无）**。\n")
    out.append("## 合并动作\n")
    out.append("1) 标题行尾追加：`，1256补1247–1251`"
               "（接在「1251补1242–1246」之后、右括号之前）。\n")
    out.append(f"2) 首段「纸面研究」之前追加：`{INTRO_ADD}`\n")
    out.append("3) 插入点：总表144行后追加下列5行（144→149数据行）；"
               "具体位置在1246行之后、1107行之前，沿既有顺序"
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
