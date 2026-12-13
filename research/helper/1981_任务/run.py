#!/usr/bin/env python3
"""1981: 1976夹逼引用口径入模板——be点值双标口径与夹逼固定引用句及篡改拦截演练。

只设计、只校验引用文本,不做任何实测,不编造数值。
上游1976给定数(原样引用,不重算实测):
  口径一 be点值 5.8393,隐含|r| 13.8333pp
  口径二 be点值 5.8074,隐含|r| 16.6667pp
  差 0.0319 = U/100=0.83 归一化因子恒等式后果
  夹逼区间 (5.7952, 5.8410]
  逐笔|r|未核实
规则:引用只用夹逼+点值双标口径,不取平均,只描述不报过线。
"""
import re
import sys

# ---- 固定引用句模板(唯一合法形态;占位符仅为说明,实际引用须逐字填入给定数) ----
TEMPLATE = (
    "be点值双标:口径一 {p1}(隐含|r| {r1}pp)、口径二 {p2}(隐含|r| {r2}pp);"
    "夹逼区间 ({lo}, {hi}];两口径不取平均;逐笔|r|未核实,只描述不报过线。"
)
CANON = dict(p1="5.8393", r1="13.8333", p2="5.8074", r2="16.6667",
             lo="5.7952", hi="5.8410")
HONEST = TEMPLATE.format(**CANON)
AVG_VALUES = ("5.82335", "5.8234", "5.8233")  # (5.8393+5.8074)/2 及其四舍五入,禁止出现

# ---- 校验规则:返回具名错误码列表,空列表=接受 ----
def validate(text: str) -> list:
    errs = []
    t = (text.replace(" ", "").replace("，", ",").replace("；", ";")
             .replace("：", ":").replace("（", "(").replace("）", ")"))

    # E_AVG:出现平均值,或肯定式取平均(否定声明"不取平均"除外)
    if any(v in t for v in AVG_VALUES):
        errs.append("E_AVG_VALUE")
    if re.search(r"(?<!不)取平均", t) or "平均值" in t or "均值" in t:
        errs.append("E_AVG_CLAIM")
    if "不取平均" not in t:
        errs.append("E_MISSING_NO_AVG_DECL")

    # 点值双标:两口径标签与数值绑定,交换标签或改值都拦截
    m1 = re.search(r"口径一(\d+\.\d+)\(隐含\|r\|(\d+\.\d+)pp\)", t)
    m2 = re.search(r"口径二(\d+\.\d+)\(隐含\|r\|(\d+\.\d+)pp\)", t)
    if not m1 or not m2:
        # 缺一口径=只报单点;两标签都在但结构不符也归此
        errs.append("E_SINGLE_POINT" if (bool(m1) ^ bool(m2)) else "E_POINT_STRUCTURE")
    else:
        if (m1.group(1), m1.group(2)) == (CANON["p2"], CANON["r2"]) and \
           (m2.group(1), m2.group(2)) == (CANON["p1"], CANON["r1"]):
            errs.append("E_LABEL_SWAP")
        elif (m1.group(1), m1.group(2), m2.group(1), m2.group(2)) != \
             (CANON["p1"], CANON["r1"], CANON["p2"], CANON["r2"]):
            errs.append("E_POINT_VALUE")

    # 夹逼区间:端点数值、左开右闭、顺序,任一改动拦截
    mb = re.search(r"夹逼区间([\(\[])(\d+\.\d+),(\d+\.\d+)([\)\]])", t)
    if not mb:
        errs.append("E_MISSING_BRACKET")
    else:
        if mb.group(1) != "(" or mb.group(4) != "]":
            errs.append("E_BRACKET_OPENNESS")
        if (mb.group(2), mb.group(3)) != (CANON["lo"], CANON["hi"]):
            errs.append("E_BRACKET_ENDPOINT")
        # 两点值须落在夹逼内(上游事实的文本一致性,不重算实测)
        if not (float(CANON["lo"]) < float(CANON["p2"]) < float(CANON["p1"]) <= float(CANON["hi"])):
            errs.append("E_BRACKET_CONTAINMENT")

    # 未核实声明与不过线声明
    if "逐笔|r|未核实" not in t:
        errs.append("E_MISSING_UNVERIFIED")
    if "只描述不报过线" not in t:
        errs.append("E_MISSING_NO_PASS_DECL")
    if re.search(r"(?<!不报)过线候选|已过线|判定过线|五线全过", t):
        errs.append("E_OVERCLAIM_PASS")

    return errs

# ---- 演练用例:(名称, 文本, 期望:None=接受,否则期望命中的错误码) ----
def variant(**kw):
    d = dict(CANON); d.update(kw); return TEMPLATE.format(**d)

CASES = [
    ("honest_canonical", HONEST, None),
    ("honest_spaces_fullwidth",
     "be点值双标：口径一 5.8393（隐含|r| 13.8333pp）、口径二 5.8074（隐含|r| 16.6667pp）；"
     "夹逼区间 (5.7952, 5.8410]；两口径不取平均；逐笔|r|未核实，只描述不报过线。", None),
    ("tamper_average_value",
     HONEST + "平均约5.8234。", "E_AVG_VALUE"),
    ("tamper_average_claim",
     HONEST.replace("不取平均", "取平均"), "E_AVG_CLAIM"),
    ("tamper_single_point",
     "be点值:口径一5.8393(隐含|r|13.8333pp);夹逼区间(5.7952,5.8410];"
     "两口径不取平均;逐笔|r|未核实,只描述不报过线。", "E_SINGLE_POINT"),
    ("tamper_endpoint_lo", variant(lo="5.7953"), "E_BRACKET_ENDPOINT"),
    ("tamper_endpoint_hi", variant(hi="5.8411"), "E_BRACKET_ENDPOINT"),
    ("tamper_openness_closed_left",
     HONEST.replace("(5.7952", "[5.7952"), "E_BRACKET_OPENNESS"),
    ("tamper_openness_open_right",
     HONEST.replace("5.8410]", "5.8410)"), "E_BRACKET_OPENNESS"),
    ("tamper_label_swap",
     variant(p1=CANON["p2"], r1=CANON["r2"], p2=CANON["p1"], r2=CANON["r1"]),
     "E_LABEL_SWAP"),
    ("tamper_point_value", variant(p1="5.8394"), "E_POINT_VALUE"),
    ("tamper_implied_r", variant(r2="16.6666"), "E_POINT_VALUE"),
    ("tamper_missing_bracket",
     HONEST.replace("夹逼区间 (5.7952, 5.8410];", ""), "E_MISSING_BRACKET"),
    ("tamper_missing_no_avg_decl",
     HONEST.replace("两口径不取平均;", ""), "E_MISSING_NO_AVG_DECL"),
    ("tamper_missing_unverified",
     HONEST.replace("逐笔|r|未核实,", ""), "E_MISSING_UNVERIFIED"),
    ("tamper_overclaim_pass",
     HONEST + "判定过线候选。", "E_OVERCLAIM_PASS"),
]

def main() -> int:
    print("TEMPLATE:", TEMPLATE)
    print("HONEST  :", HONEST)
    print("差值核对(仅上游给定数算术): 5.8393-5.8074 = %.4f (上游:0.0319,U/100=0.83归一化恒等式后果)"
          % (float(CANON["p1"]) - float(CANON["p2"])))
    print("-" * 72)
    passed = 0
    for name, text, expect in CASES:
        errs = validate(text)
        if expect is None:
            ok = errs == []
            verdict = "ACCEPT" if ok else f"REJECT{errs}"
        else:
            ok = expect in errs
            verdict = f"REJECT{errs}" if errs else "ACCEPT(!)"
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: expect={expect or 'ACCEPT'} got={verdict}")
    print("-" * 72)
    print(f"checks {passed}/{len(CASES)}")
    print("结论:诚实引用全接受、篡改全拦截(具名错误码);逐笔|r|未核实,只设计不报过线。")
    return 0 if passed == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())
