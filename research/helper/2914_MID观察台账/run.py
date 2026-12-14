#!/usr/bin/env python3
"""2914 MID降级后观察台账：只解析2907 prior提取关键字段打印台账，不重跑回测、不救活。"""
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
PRIOR = BASE.parent / "prior"
REPORT = PRIOR / "2907_MID时段归因_report.md"
OUTPUT = PRIOR / "2907_MID时段归因_output.txt"

def grab(text, pattern, group=1):
    m = re.search(pattern, text)
    return m.group(group) if m else "未核实"

def main():
    rep = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    out = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    print(f"SOURCE report={REPORT.name} exists={REPORT.exists()} output={OUTPUT.name} exists={OUTPUT.exists()}")
    if not rep or not out:
        print("台账状态=未核实（prior缺失） formal_pass=未核实")
        return

    # 原窗终值中位与五线（output REPL / VERDICT）
    repl = {g: grab(out, rf"REPL {g} strat_med05=([0-9.]+)") for g in ("FULL", "ODD", "EVEN")}
    verdict = grab(out, r"(VERDICT .*formal_pass=0.*)")
    # 时段集中（output CONC / RELIANCE）
    share = {g: grab(out, rf"CONC {g} share2025_med=([0-9.]+)") for g in ("FULL", "ODD", "EVEN")}
    reliance = grab(out, r"(RELIANCE .*)")
    # 剔2025禁入/拼接五线 0.5%（output EX2025_* FIVELINE）
    ex = {}
    for kind in ("BAN", "SPLICE"):
        for g in ("FULL", "ODD", "EVEN"):
            pat = rf"EX2025_{kind} FIVELINE {g} cost=0\.005 .*TOTAL ([0-9]/5) med=([0-9.]+) p10=([0-9.]+)"
            m = re.search(pat, out)
            ex[(kind, g)] = m.groups() if m else ("未核实", "未核实", "未核实")
    # 污染源与未核实（report原文短语）
    contam = "2893污染" if "2893污染" in rep else "未核实"
    paper = "纸面0笔" if "纸面0笔" in rep else "未核实"
    unverified = grab(rep, r"- 未核实：(.+)")
    formal = grab(out, r"DONE formal_pass=(\d+)")

    print("=== 2914 MID观察台账（源=2907，只台账不重跑不救活）===")
    print(f"对象=MID(2907时段归因) 状态=降级观察 formal_pass={formal}")
    print(f"原窗0.5%中位 FULL={repl['FULL']} ODD={repl['ODD']} EVEN={repl['EVEN']}（原窗三组5/5，不作过线依据）")
    print(f"污染源={contam}；{paper}；历史窗含2893污染、真OOS=纸面0笔（见2907 P2）")
    print(f"时段集中 2025对数份额中位 FULL={share['FULL']} ODD={share['ODD']} EVEN={share['EVEN']}")
    print(f"依赖判定 {reliance}")
    for kind, label in (("BAN", "剔2025禁入重跑(主)"), ("SPLICE", "剔2025曲线拼接(副)")):
        for g in ("FULL", "ODD", "EVEN"):
            tot, med, p10 = ex[(kind, g)]
            print(f"剔年结果 {label} {g} 五线={tot} 中位={med} p10={p10}")
    print("降级理由=剔2025后FULL/ODD任一半不过（主副口径一致）；全/奇靠2025单年、偶靠2024单年，时段稳定性不成立")
    print("复活禁则=不换分半方式重跑；不扫阈值救活；不改规则；不以剔年结果反推新规则；不以原窗中位作锚；只台账不重跑不救活")
    print("复活条件=未核实（2907未给出；本项不新设）")
    print(f"未核实={unverified}")
    print(f"VERDICT原文 {verdict}")
    print(f"结论=降级观察入台账 formal_pass={formal} 不报过线")

if __name__ == "__main__":
    main()
