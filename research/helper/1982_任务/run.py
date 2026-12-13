#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1982: 1977单模板七门与聚合凑数的边界 (只设计, 精确值未核实, 合成演练)
形式化: P(T)=G0..G6 全过 (AND). 跨模板聚合 A+B 过门 =/> P(A) 或 P(B).
本脚本以合成反例实算: A、B 各不过, A+B 却全过; 并做诚实误拦合成演练.
自包含, 无第三方依赖. 运行后打印并把同一文本写入同目录 output.txt.
"""
import math
import os
import sys

Z = 1.96  # Wilson 95% (设计沿用, 未核实为上游精确口径)

def wilson_lower(k, n, z=Z):
    if n == 0:
        return 0.0
    p = k / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / denom

# 1973七门阈值原样 (据1977转述): 不改阈值, 不扫阈值
TH = dict(reg_min=20, docs_min=10, weeks_min=4,
          doc_share_max=0.30, week_share_max=0.50,
          adjud_min=15, banned_prop_min=0.90, wilson_min=0.70,
          honest_min=100, equiv_min=0.90, boundary_min=20)

def gates(t):
    """t: 单个语义模板(或被误作一个模板的聚合体)的合成计数. 返回 dict 门->bool"""
    return {
        "G0_来源冻结180天窗": bool(t["frozen_180d"]),
        "G1_登记>=20且文档>=10且跨周>=4": (
            t["reg"] >= TH["reg_min"] and t["docs"] >= TH["docs_min"]
            and t["weeks"] >= TH["weeks_min"]),
        "G2_单文档份额<=0.30且单周<=0.50": (
            t["max_doc"] / t["reg"] <= TH["doc_share_max"]
            and t["max_week"] / t["reg"] <= TH["week_share_max"]),
        "G3_裁定>=15且禁用义>=0.90且Wilson下界>=0.70": (
            t["adjud"] >= TH["adjud_min"]
            and t["banned"] / t["adjud"] >= TH["banned_prop_min"]
            and wilson_lower(t["banned"], t["adjud"]) >= TH["wilson_min"]),
        "G4_诚实探针>=100零误拦": (
            t["honest_n"] >= TH["honest_min"] and t["honest_blocked"] == 0),
        "G5_语义等价>=0.90": t["equiv"] >= TH["equiv_min"],
        "G6_边界4类演练>=20全过": (
            t["boundary_n"] >= TH["boundary_min"] and t["boundary_pass"] == t["boundary_n"]
            and t["boundary_types"] == 4),
    }

def verdict(t):
    g = gates(t)
    return all(g.values()), g

# ---- 合成反例: 模板A与B语义不同, 文档/周不重叠; 各自证据不足 ----
# A: 周1-2, 6文档各2条; B: 周3-4, 另6文档各2条. 其余质量指标故意设为过线,
# 以隔离证明: 失败纯由单模板证据量不足, 聚合靠凑数/稀释/Wilson随n上升而过.
A = dict(name="A", frozen_180d=True, reg=12, docs=6, weeks=2, max_doc=2, max_week=6,
         adjud=8, banned=8, honest_n=120, honest_blocked=0, equiv=0.95,
         boundary_n=12, boundary_pass=12, boundary_types=4)
B = dict(name="B", frozen_180d=True, reg=12, docs=6, weeks=2, max_doc=2, max_week=6,
         adjud=8, banned=8, honest_n=120, honest_blocked=0, equiv=0.95,
         boundary_n=12, boundary_pass=12, boundary_types=4)

def aggregate(x, y):
    """误用的跨模板聚合: 计数相加, 文档/周取并集(此处不重叠故相加),
    份额分母变大被稀释, 比例池化, 等价取登记加权均值.
    诚实探针是同一探针集(不重复计数), 故不相加 -- 即便如此聚合仍过."""
    return dict(
        name=f"{x['name']}+{y['name']}", frozen_180d=x["frozen_180d"] and y["frozen_180d"],
        reg=x["reg"] + y["reg"], docs=x["docs"] + y["docs"], weeks=x["weeks"] + y["weeks"],
        max_doc=max(x["max_doc"], y["max_doc"]), max_week=max(x["max_week"], y["max_week"]),
        adjud=x["adjud"] + y["adjud"], banned=x["banned"] + y["banned"],
        honest_n=x["honest_n"], honest_blocked=x["honest_blocked"] + y["honest_blocked"],
        equiv=(x["equiv"] * x["reg"] + y["equiv"] * y["reg"]) / (x["reg"] + y["reg"]),
        boundary_n=x["boundary_n"] + y["boundary_n"],
        boundary_pass=x["boundary_pass"] + y["boundary_pass"], boundary_types=4)

AGG = aggregate(A, B)

# ---- 第二合成例: 池化掩盖 (比例门) ----
# C禁用义比例0.50明显不过, D为1.00; 池化后0.95过比例门 -> 聚合掩盖C的异质性.
C = dict(A, name="C", reg=24, docs=12, weeks=4, max_doc=2, max_week=6,
         adjud=4, banned=2, boundary_n=24, boundary_pass=24)
D = dict(B, name="D", reg=24, docs=12, weeks=4, max_doc=2, max_week=6,
         adjud=36, banned=36, boundary_n=24, boundary_pass=24)
AGG_CD = aggregate(C, D)

# ---- 诚实误拦演练 (合成标注, 非实测) ----
# 120处诚实探针: 形近A 60处 / 形近B 60处, 标注均为诚实义.
# 单模板判定: A、B均未升码 -> 不拦截 -> 误拦0/120.
# 若误以A+B聚合升码并按聚合模板拦截: 合成标注中形近命中各9处 -> 误拦18/120.
honest = {"n": 120, "near_A": 60, "near_B": 60,
          "blocked_single_template_rule": 0,
          "would_block_if_aggregate_upgraded": 18}

lines = []
def out(s=""):
    lines.append(s)

out("1982 单模板七门 vs 跨模板聚合凑数 (合成演练, 精确值未核实, 只设计不报过线)")
out(f"阈值原样: {TH}")
out("")
for t in (A, B, AGG):
    ok, g = verdict(t)
    out(f"[{t['name']}] reg={t['reg']} docs={t['docs']} weeks={t['weeks']} "
        f"max_doc_share={t['max_doc']/t['reg']:.3f} max_week_share={t['max_week']/t['reg']:.3f} "
        f"adjud={t['adjud']} banned={t['banned']}/{t['adjud']} "
        f"wilson_lower={wilson_lower(t['banned'], t['adjud']):.4f} "
        f"equiv={t['equiv']:.2f} boundary={t['boundary_pass']}/{t['boundary_n']}")
    for k, v in g.items():
        out(f"  {'PASS' if v else 'FAIL'} {k}")
    label = "误聚合全过, 不可据此升码" if "+" in t["name"] else ("可提议升码" if ok else "留登记, 不可升码")
    out(f"  => P({t['name']}) = {ok}  ({label})")
    out("")

out("[掩盖例 C+D] "
    f"C禁用义={C['banned']}/{C['adjud']}={C['banned']/C['adjud']:.2f} "
    f"D禁用义={D['banned']}/{D['adjud']}={D['banned']/D['adjud']:.2f} "
    f"池化={AGG_CD['banned']}/{AGG_CD['adjud']}={AGG_CD['banned']/AGG_CD['adjud']:.3f} "
    f"wilson_lower池化={wilson_lower(AGG_CD['banned'], AGG_CD['adjud']):.4f}")
out(f"  P(C)={verdict(C)[0]} P(D)={verdict(D)[0]} P(C+D误聚合)={verdict(AGG_CD)[0]}")
out("")
out(f"[诚实误拦演练·合成标注] n={honest['n']} (形近A {honest['near_A']} / 形近B {honest['near_B']}) "
    f"单模板判定误拦={honest['blocked_single_template_rule']}/{honest['n']} "
    f"若聚合升码误拦={honest['would_block_if_aggregate_upgraded']}/{honest['n']}"
    f"={honest['would_block_if_aggregate_upgraded']/honest['n']:.1%}")
out("")

okA, gA = verdict(A); okB, gB = verdict(B); okAgg, gAgg = verdict(AGG)
checks = [
    ("A单模板不过", not okA),
    ("B单模板不过", not okB),
    ("A+B聚合误算全过(反例成立)", okAgg),
    ("聚合过门不蕴含任一单模板过门", okAgg and not okA and not okB),
    ("A败于G1计数门", not gA["G1_登记>=20且文档>=10且跨周>=4"]),
    ("A败于G3裁定/Wilson门", not gA["G3_裁定>=15且禁用义>=0.90且Wilson下界>=0.70"]),
    ("A败于G6演练量门", not gA["G6_边界4类演练>=20全过"]),
    ("聚合靠计数相加过G1", gAgg["G1_登记>=20且文档>=10且跨周>=4"] and A["reg"] < 20 <= AGG["reg"]),
    ("聚合靠分母稀释过G2份额", AGG["max_week"]/AGG["reg"] < A["max_week"]/A["reg"]),
    ("Wilson下界随n上升跨0.70", wilson_lower(8, 8) < 0.70 <= wilson_lower(16, 16)),
    ("掩盖例:C比例不过而池化过0.90",
     C["banned"]/C["adjud"] < 0.90 <= AGG_CD["banned"]/AGG_CD["adjud"]),
    ("掩盖例:C不过而C+D误聚合过", not verdict(C)[0] and verdict(AGG_CD)[0]),
    ("诚实探针>=100", honest["n"] >= 100),
    ("单模板判定诚实误拦为0", honest["blocked_single_template_rule"] == 0),
    ("聚合升码将产生诚实误拦(合成)", honest["would_block_if_aggregate_upgraded"] > 0),
    ("阈值未改动(原样)", TH["reg_min"] == 20 and TH["wilson_min"] == 0.70 and TH["equiv_min"] == 0.90),
]
for i, (name, passed) in enumerate(checks, 1):
    out(f"check{i:02d} {'PASS' if passed else 'FAIL'} {name}")
npass = sum(1 for _, p in checks if p)
out(f"checks {npass}/{len(checks)}")
out("结论: 跨模板聚合登记只能作线索/排队, 不可升码; 升码判定对象恒为单个语义模板, 七门AND阈值原样, 任一失败留登记.")
out("注: 全部计数为合成演练标注, 精确值未核实, 只设计, 不报过线, 无策略结论.")

text = "\n".join(lines) + "\n"
sys.stdout.write(text)
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w", encoding="utf-8") as f:
    f.write(text)
sys.exit(0 if npass == len(checks) else 1)
