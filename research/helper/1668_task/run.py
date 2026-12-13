#!/usr/bin/env python3
"""1668 校验脚本：核对 report.md 六源缺口关键词/时点/责任栏齐全，
并逐字核对引用的1663关键结论存在于 ~/workspace/1663_task/report.md。
只读本地文件，不联网。"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "report.md")
SRC1663 = os.path.expanduser("~/workspace/1663_task/report.md")
SRC1648 = os.path.expanduser("~/workspace/1648_task/report.md")
SRC1653 = os.path.expanduser("~/workspace/1653_task/report.md")

checks = []


def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())


def main():
    with open(REPORT, encoding="utf-8") as f:
        rep = f.read()
    with open(SRC1663, encoding="utf-8") as f:
        src1663 = f.read()
    with open(SRC1648, encoding="utf-8") as f:
        src1648 = f.read()
    with open(SRC1653, encoding="utf-8") as f:
        src1653 = f.read()

    # 1. 六源缺口关键词齐全（report.md 内）
    six_sources = ["isST", "amount", "官方preclose", "name", "竞价", "首分钟"]
    for kw in six_sources:
        check(f"six_source_keyword:{kw}", kw in rep)

    gap_keywords = [
        "止于2026-12-08", "12-09~11", "本地无字段", "测试快照",
        "非09:25", "无数据无抽取脚本", "可达性未核实",
        "missing_first_min", "PROVISIONAL", "只记录不判定", "不冻结名单",
    ]
    for kw in gap_keywords:
        check(f"gap_keyword:{kw}", kw in rep)

    # 2. 五时点齐全
    for tp in ["盘前", "09:25", "09:32", "盘中", "收盘后"]:
        check(f"timepoint:{tp}", tp in rep)

    # 3. 责任栏与降级栏齐全（每时点表头）
    check("column:补齐责任>=5", rep.count("补齐责任") >= 5, f"count={rep.count('补齐责任')}")
    check("column:降级动作>=5", rep.count("降级动作") >= 5, f"count={rep.count('降级动作')}")
    check("column:当前缺口>=5", rep.count("当前缺口") >= 5, f"count={rep.count('当前缺口')}")
    check("responsibility:未核实标注", rep.count("未核实") >= 10, f"count={rep.count('未核实')}")
    for script in ["fetch_bs.py", "helper-02", "auction.py", "hf_backfill"]:
        check(f"candidate_script:{script}", script in rep)

    # 4. P2固定表与v1差异
    check("p2_table_header", "P2固定表" in rep and "样本数（笔数/独立周数）" in rep
          and "成本0.25/0.5/1%三列" in rep and "滚动样本外" in rep)
    check("v1_diff_section", "与v1（1648）差异" in rep)

    # 5. 逐字核对引用的1663关键结论存在于1663 report，且被引用于本report
    quotes1663 = [
        "isST/amount止于2026-12-08",
        "官方preclose与name本地无字段无表",
        "竞价仅有12-11测试快照（非09:25）",
        "首分钟无数据无抽取脚本",
        "fetch_bs.py与helper-02脚本字段上可覆盖前五源但可达性未核实",
        "六源外部可达性一律记未核实",
        "面板npz三件末日均为2026-12-08",
        "无09:31/first_min显式抽取",
    ]
    for q in quotes1663:
        check(f"quote1663_in_source:{q[:24]}", q in src1663)
        check(f"quote1663_in_report:{q[:24]}", q in rep)

    # 6. 1653/1648锚点数字逐字核对
    check("anchor1653_in_source:59字段可填20", "59字段可填20" in src1653)
    check("anchor1653_in_report:59字段可填20", "59字段可填20" in rep)
    check("anchor1648_in_source:第120个交易日", "第120个交易日" in src1648)
    check("anchor1648_in_report:第120交易日", "第120" in rep and "交易日" in rep)

    # 7. 纪律词：不判定/不生成真实名单/不动真钱
    for kw in ["不生成真实名单", "不动真钱", "不下单", "403/429停采"]:
        check(f"discipline:{kw}", kw in rep)

    n_pass = sum(1 for _, ok, _ in checks if ok)
    n_total = len(checks)
    print(f"SUMMARY checks={n_total} pass={n_pass} fail={n_total - n_pass}")
    print("RESULT " + ("ALL_PASS" if n_pass == n_total else "HAS_FAIL"))
    return 0 if n_pass == n_total else 1


if __name__ == "__main__":
    sys.exit(main())
