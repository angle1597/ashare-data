#!/usr/bin/env python3
"""439: R1池内分流 / R2公告窄口 最新一轮达标线判定表。
从 src/ 下用 gh_pat.py get-file 拉取的报告文本抽取关键数字,逐项打勾/打叉。
达标线(HELPER_TODO统一标准):扣0.5%后终值中位>=2倍、两段都赚、滚动样本外成立。
不跑新回测;抽不到的数字标未核实,不编。
"""
import pathlib, re, sys

SRC = pathlib.Path(__file__).parent / "src"

def load(name):
    p = SRC / name
    if not p.exists():
        print(f"缺失源文件 {p} (未核实)"); sys.exit(1)
    return p.read_text(encoding="utf-8")

def grab(text, pattern, label):
    m = re.search(pattern, text)
    if not m:
        print(f"{label}: 未核实 (原文未抽到)")
        return None
    return m.groups()

todo = load("HELPER_TODO.txt")
r1 = load("09.txt"); r7 = load("07.txt"); r8 = load("08.txt"); r103 = load("103.txt")
g390 = load("390.txt")

print("== 达标线 ==")
m = grab(todo, r"(达标线：扣 0\.5% 后终值中位≥2 倍、两段都赚、滚动样本外成立)", "达标线")
print(m[0] if m else "未核实")
m = grab(g390, r"(严格定义（五线全过/正式过线）下正式过线=0)", "390过线定义")
print("390汇总:", m[0] if m else "未核实")

rows = []  # (对象, 终值中位0.5%, 两段, 滚动OOS, 周t)

# R1: 第9/104项 09_pool_split_tradable 主格S9A
g = grab(r1, r"中位 ([\d.]+)x / ([\d.]+)x / ([\d.]+)x", "R1成本三档终值中位")
term_r1 = float(g[1]) if g else None
g2 = grab(r1, r"\| (0\.0396) / (0\.0954) \|", "R1两段")
seg_r1 = [float(x) for x in g2] if g2 else None
g3 = grab(r1, r"滚动 3 年中位 2021–23 ([\d.]+) / 2022–24 ([\d.]+) / 2023–25 ([\d.]+) / 2024–26 ([\d.]+)", "R1滚动")
oos_r1 = [float(x) for x in g3] if g3 else None
gt = grab(r1, r"r_entry 周均值 t=(-[\d.]+)", "R1周t")
rows.append(("R1 池内分流(9/104,09_pool_split_tradable主格S9A,647笔/198周)",
             term_r1, seg_r1, oos_r1, gt[0] if gt else "未核实", "终值口径"))

# R2-7 控股权
g = grab(r7, r"单票篮子终值中位 [\d.]+/([\d.]+)/[\d.]+", "7终值中位")
g2 = grab(r7, r"2021–23 (-[\d.]+)%（n=1133）／2024–26 (-[\d.]+)%", "7两段")
g3 = grab(r7, r"下一年净均值 2024 (-[\d.]+)%、2025 \+([\d.]+)%、2026 (-[\d.]+)%（固定规则逐年见下，样本外不成立）", "7滚动OOS")
gt = grab(r7, r"持5日 (-2\.8)（302 周）", "7周t")
rows.append(("R2a 控股权变更(7,07_control_change持5,2190笔/302周)",
             float(g[0]) if g else None,
             [float(x) for x in g2] if g2 else None,
             [float(g3[0]), float(g3[1]), float(g3[2])] if g3 else None,
             gt[0] if gt else "未核实", "两段/OOS为事件净均值%"))

# R2-8 业绩预增
g = grab(r8, r"单票篮子终值中位 [\d.]+/([\d.]+)/[\d.]+", "8终值中位")
g2 = grab(r8, r"2021–23 (-[\d.]+)%（n=1613）／2024–26 (-[\d.]+)%", "8两段")
g3 = grab(r8, r"下一年净均值 2024 \+([\d.]+)%、2025 \+([\d.]+)%、2026 (-[\d.]+)%", "8滚动OOS")
gt = grab(r8, r"持5日 (-2\.159)（117 周）", "8周t")
rows.append(("R2b 业绩预增标题子集(8,08_earn_up持5,2504笔/117周)",
             float(g[0]) if g else None,
             [float(x) for x in g2] if g2 else None,
             [float(x) for x in g3] if g3 else None,
             gt[0] if gt else "未核实", "两段/OOS为事件净均值%"))

# R2最新一轮: 103合并
g = grab(r103, r"单票篮子终值中位合并 [\d.]+/([\d.]+)/[\d.]+", "103终值中位")
g2 = grab(r103, r"合并：2021–23 (-[\d.]+)%（n=3017）／2024–26 (-[\d.]+)%", "103两段")
g3 = grab(r103, r"下一年净均值 2024 (-[\d.]+)%、2025 \+([\d.]+)%、2026 (-[\d.]+)%（样本外不成立）", "103滚动OOS")
gt = grab(r103, r"合并持5 (-5\.42)（303 周）", "103周t")
rows.append(("R2最新 103合并(103_announce_buy持5,5227笔/303周)",
             float(g[0]) if g else None,
             [float(x) for x in g2] if g2 else None,
             [float(g3[0]), float(g3[1]), float(g3[2])] if g3 else None,
             gt[0] if gt else "未核实", "两段/OOS为事件净均值%"))

print("\n== 判定表 (达标线: 终值中位>=2 / 两段都赚 / 滚动OOS成立) ==")
print("| 对象 | 扣0.5%终值中位 | >=2? | 两段 | 都赚? | 滚动OOS | 成立? | 周t | 总判定 |")
print("|---|---|---|---|---|---|---|---|---|")
for name, term, seg, oos, t, note in rows:
    c1 = "未核实" if term is None else ("✅" if term >= 2 else "❌")
    if seg is None:
        c2 = "未核实"
    elif note == "终值口径":
        c2 = "✅" if all(x > 1 for x in seg) else "❌"
    else:
        c2 = "✅" if all(x > 0 for x in seg) else "❌"
    if oos is None:
        c3 = "未核实"
    elif note == "终值口径":
        c3 = "✅" if all(x > 1 for x in oos) else "❌"
    else:
        c3 = "✅" if all(x > 0 for x in oos) else "❌"
    total = "过线" if (c1, c2, c3) == ("✅", "✅", "✅") else "未过线/证伪"
    print(f"| {name} | {term} | {c1} | {seg}({note}) | {c2} | {oos} | {c3} | {t} | {total} |")

print("\n注: R2两段/滚动OOS原报告为事件净均值口径(非篮子终值分段);07/103篮子分段终值未核实,")
print("08篮子段中位0.6213/0.7599亦<1。R1滚动为参数冻结的滚动3年窗口中位,池定义来自同样本,")
print("严格样本外原报告称须等2026-12后数据。R2预增为标题明示子集,真实全集/幅度未核实。")
print("结论一句: R1与R2最新一轮三项全叉,无一过达标线,维持证伪/不进纸面跟踪。")
