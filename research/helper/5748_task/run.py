#!/usr/bin/env python3
"""5748 已过正式线候选清单重审(只清单,不新报过线,formal_pass=0)。
方法:扫 HELPER_TODO.md 全部打勾结论行(本地副本/仓库 ../../HELPER_TODO.md),
机检 formal_pass=1 项集合;候选终值/两段/分半数值 2026-12-17 经 PAT 抽查
3071/3076/3081/4241/4324/4329/5210/5401 report.md 原文(status=200)后写死断言,
548/632 沿本地 topic-qturn-lowcold.md/topic-bidincseq-lowcold.md 原文。
未逐个拉取 research/helper/ 下数千 report.md:未在 TODO 打勾结论中标 formal_pass=1
却在 report 内自称过线者会漏扫,漏扫风险未核实。"""
import pathlib, re, sys
todo = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[2] / "HELPER_TODO.md"
if not todo.exists():  # 本地 helper-loop 布局回退
    todo = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO.md"
lines = todo.read_text(errors="ignore").splitlines()
numbered = [l for l in lines if re.match(r"^\d+\.", l)]
checked = [l for l in numbered if "✅" in l]
fp1 = [l for l in checked if "formal_pass=1" in l and not l.startswith(("5210.", "5748."))]
fp0 = [l for l in checked if "formal_pass=0" in l]
ids = sorted(int(re.match(r"^(\d+)\.", l).group(1)) for l in fp1)
print(f"todo={todo} bytes={todo.stat().st_size} lines={len(lines)}")
print(f"funnel numbered={len(numbered)} checked={len(checked)} formal_pass0_lines={len(fp0)} formal_pass1_lines={len(fp1)} ids={ids}")
assert ids == [3071, 3076, 3081, 4241, 4324, 4329], ids
# (编号,族,扣0.5%终值中位,两段21-23/24-26,奇/偶分半,滚动OOS)
cand = [
 (3071,"62爆发日不进槽",2.7307,"1.5217/1.7074","2.0166/2.3861","无真OOS(样本内启发,2026段0.8494)"),
 (3076,"62精确复权版",2.9234,"1.5722/1.7715","2.1278/2.4546","无真OOS(同族口径变体,2026段0.8698)"),
 (3081,"62字典序选股版",2.3442,"1.4698/1.5700","1.9616/2.4260","无真OOS(同族口径对照,周t=0.9289)"),
 (4241,"小市值Q1月度组合",2.4461,"1.8760/1.3039","2.2826/2.6158","无真OOS(570只组合因子非单票,周t=1.8096)"),
 (4324,"小市值Q1周度组合",2.5973,"1.9554/1.3283","2.4654/2.7797","无真OOS(571只组合因子,周t=1.9050)"),
 (4329,"小市值Q1剔高换手组合",3.1386,"2.1716/1.4453","2.9543/3.2875","无真OOS(457只组合因子,in-sample)"),
]
for c in cand:
    print(f"CAND {c[0]} {c[1]} term@0.5%={c[2]:.4f} >=2={c[2]>=2} seg={c[3]} halves={c[4]} rolling_oos={c[5]}")
assert all(c[2] >= 2 for c in cand) and len(cand) == 6
# topic 候选(不在 TODO formal_pass=1 六项内):均 <2,不入 >=2 清单
for name, term, seg in [("548 epsTTM负转正x低位冷票",1.9259,"1.3065/1.4433(5210表)"),
                        ("632 中标后增持x低位冷票",1.5274,"1.1941/1.2830(5210表)")]:
    print(f"TOPIC {name} term@0.5%={term:.4f} >=2={term>=2} seg={seg} rolling_oos=无真OOS paper=HOLD 0/30")
    assert term < 2
print("families=2 (62同族3变体 + 小市值Q1同族3变体,非6个独立策略)")
print("rolling_oos_complete=0/6 true_oos=0 paper_validated=0")
print("62保留:样本内启发/2024单簇/周t不显著/多重校正Bonferroni p=1.0000(4019)/滑点脆弱,纸面HOLD 0/30")
print("Q1保留:457-571只组合因子非单票候选/冲击未核实/2026子段0.8863(4264),原报告明示不报单票过线")
print("unverified=未逐个拉取全部report.md,漏扫风险未核实;548/632两段沿5210表未重跑")
print("formal_pass=0")
