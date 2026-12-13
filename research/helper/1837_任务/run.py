#!/usr/bin/env python3
"""1837 容量p*判定口径裁定表 checks（只准备，不替裁定、不取证、不回测）。

素材转录自 1832 report.md/output.txt（gh_pat.py get-file 拉取核对）。
本脚本只核对 report.md 中 D01-D12 逐项转录、☐待裁定、覆盖未核实标注，
并 Decimal 复算继承数字；不拉新数据、不重估 p*、不作任何裁定。
"""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
report = (HERE / "report.md").read_text(encoding="utf-8")

# 1832 判定口径 12 条：(编号, 判定项, 口径要求转录)
ITEMS = [
    ("D01", "桶外对象定义", "Amt*约1170万档的带宽须预注册，未核实；不得事后挑带宽"),
    ("D02", "p*重估样本纳入/排除", "在桶外档重估p*的纳入规则须先写死，未核实"),
    ("D03", "与0.648%比对容差", "容差须预注册，未核实；不扫阈值救活"),
    ("D04", "最小样本量", "股日数/只数/日期跨度门槛未核实，取证前定"),
    ("D05", "f/sigma分层一致性", "分层内p*是否一致的判定法未核实"),
    ("D06", "覆盖率门槛", "现73/3446=2.12%覆盖未核实，达标线未核实"),
    ("D07", "ST/退市/停牌/封板剔除", "point-in-time口径，退市纳入，未核实待执行"),
    ("D08", "成本/滑点敏感性", "若后续回测须报0.25/0.5/1%三档，本项不适用"),
    ("D09", "时间切分与样本外", "2021-23/2024-26两段与滚动OOS，本项不适用"),
    ("D10", "策略过线分半门槛", "若涉过线候选须代码末位奇偶分半、两半各五线全过才报，任一半不过降级观察"),
    ("D11", "缺失与限流处理", "缺失标注不填充；403/429停并记录，不绕过"),
    ("D12", "结论分级", "适用/不适用/未核实三级；证据不足只写未核实、观察不报过线"),
]

def q2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

p_star = Decimal("0.00648")          # 0.648%，本桶[1500,3500)万，1832/1827转录
amt_star = Decimal("1170")           # 万，p10档
a_p10 = q2(amt_star * p_star)        # 7.58万
b_lo = q2(Decimal("1500") * p_star)  # 9.72万
b_hi = q2(Decimal("3500") * p_star)  # 22.68万
cover = q2(Decimal(73) / Decimal(3446) * 100)  # 2.12%

print("== 1837 checks（只准备，不替裁定、不取证、不回测）==")
print(f"判定口径条数: {len(ITEMS)}（D01-D12，逐项☐待裁定）")
for code, name, req in ITEMS:
    print(f"  {code} {name}: {req} | ☐待裁定")
print(f"p*引用: p*=0.648%（本桶[1500,3500)万，1832转录，适用性未核实）")
print(f"  A p10 = 1170万×0.648% = {a_p10}万（1832: 7.58万）")
print(f"  B = [1500,3500)万×0.648% = [{b_lo},{b_hi})万（对p10档不可比禁用）")
print(f"覆盖: 73/3446 = {cover}%（覆盖未核实，1832继承）")

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"  check[{name}]: {'PASS' if ok else 'FAIL'}")

# 逐项转录齐全：编号+判定项+口径要求原文均在 report 中
for code, name, req in ITEMS:
    check(f"{code}转录({name})", code in report and name in report and req in report)
# 逐项 ☐待裁定：每条 D 行内含 ☐待裁定，且总数>=12；不得出现已勾选 ☑/✅裁定
d_lines = [ln for ln in report.splitlines() if re.search(r"\|\s*D\d{2}\s*\|", ln)]
check("D行数=12", len(d_lines) == 12)
check("每行含☐待裁定", all("☐待裁定" in ln for ln in d_lines))
check("☐总数>=12", report.count("☐") >= 12)
check("无已勾选(☑/✔)", "☑" not in report and "✔" not in report)
check("覆盖2.12%未核实标注", "73/3446=2.12%" in report and "覆盖未核实" in report)
check("p*适用性未核实标注", "p*=0.648%" in report and "适用性未核实" in report)
check("A p10=7.58万引用", a_p10 == Decimal("7.58") and "7.58万" in report)
check("B口径不可比禁用标注", b_lo == Decimal("9.72") and b_hi == Decimal("22.68") and "不可比禁用" in report)
check("只准备不替裁定声明", "只准备" in report and "不替裁定" in report)
check("无回测不适用标注", "不适用（无新回测）" in report)
check("分半门槛(D10)", "代码末位奇偶分半" in report and "两半各五线全过" in report)
check("不报过线声明", "不报过线" in report)
check("可复跑命令", "1837hf_task" in report and "python3 run.py" in report)
check("P2固定表", "## P2固定表" in report and "终值中位p10p90" in report)

failed = [n for n, ok in checks if not ok]
print(f"checks: {len(checks)-len(failed)}/{len(checks)} PASS")
if failed:
    print("FAIL项:", ", ".join(failed))
    sys.exit(1)
print("结论: 12条判定口径裁定表备齐（逐项☐待裁定），覆盖2.12%未核实、p*适用性未核实，只准备不替裁定，观察不报过线。")
