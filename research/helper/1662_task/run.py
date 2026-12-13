#!/usr/bin/env python3
"""1662 candidate grading card v2: verbatim extraction checks only, no new backtest.
Reads ~/workspace/{1655,1656,1657}_task/{report.md,output.txt}."""
import pathlib, sys
WS = pathlib.Path.home() / "workspace"
src = {}
for n in (1655, 1656, 1657):
    for f in ("report.md", "output.txt"):
        p = WS / f"{n}_task" / f
        src[(n, f)] = p.read_text(encoding="utf-8")
        print(f"SOURCE {p} bytes={p.stat().st_size}")
checks = []
def chk(name, cond, detail=""):
    checks.append(cond)
    print(f"CHECK {'PASS' if cond else 'FAIL'} {name} {detail}")
def has(n, f, s): return s in src[(n, f)]
# 1657 base grading
for s in ["同一 62 族的三个变体（非三条独立策略）", "过线候选（带降格标注）",
          "1636 8槽1.8486/2.1979", "1645 1槽2.0377/1.5890", "1646 elig[t-1]改版1.8486/2.1900",
          "不是三条独立策略", "滑点未含"]:
    chk(f"1657_report {s[:24]}", has(1657, "report.md", s))
chk("1657_output_summary", has(1657, "output.txt", "SUMMARY checks=51 pass=51 fail=0"))
chk("1657_output_verdict", has(1657, "output.txt",
    "VERDICT one_62family_three_variants_all_both_halves_5of5_but_each_one_half_below2_grading=PASSING_CANDIDATE_WITH_DOWNGRADE_LABELS not_three_independent_strategies"))
# 1656 real-fee split-half: four cells 5/5, slippage not included
for s in ["ODD real_lot_10000 med=2.7301", "ODD real_lot_100000 med=2.9142",
          "EVEN real_lot_10000 med=2.1317", "EVEN real_lot_100000 med=2.2500",
          "VERDICT principal=10000 odd=5/5 even=5/5 both_halves_5of5=True PASSING_CANDIDATE_WITH_DOWNGRADE_LABEL_SLIPPAGE_NOT_INCLUDED",
          "VERDICT principal=100000 odd=5/5 even=5/5 both_halves_5of5=True PASSING_CANDIDATE_WITH_DOWNGRADE_LABEL_SLIPPAGE_NOT_INCLUDED"]:
    chk(f"1656_output {s[:40]}", has(1656, "output.txt", s))
for s in ["滑点/全仓冲击/收盘排队未成交未含", "可引用口径仍是含滑点缓冲的flat0.5%版（奇2.0377/偶1.5890）",
          "偶半终值跨≥2是口径产物", "滑点未含、未核实，终值为偏乐观上界，不升级引用"]:
    chk(f"1656_report {s[:24]}", has(1656, "report.md", s))
# 1655 slippage overlay vs flat0.5% assumption 2.3442
for s in ["VAR flat05 med=2.3442", "VAR slip01_lot_10k med=2.4260", "VAR slip02_lot_10k med=1.9305",
          "VAR slip01_lot_100k med=2.7549", "VAR slip02_lot_100k med=2.2613"]:
    chk(f"1655_output {s}", has(1655, "output.txt", s))
for s in ["单边滑点0.1%时两档终值（2.4260/2.7549）仍高于0.5%假设版2.3442",
          "单边0.2%时两档（1.9305/2.2613）均跌破2.3442",
          "未做分半不报过线候选", "真实滑点未核实"]:
    chk(f"1655_report {s[:24]}", has(1655, "report.md", s))
# arithmetic on extracted medians only (no new backtest)
flat = 2.3442
chk("slip01_above_flat_both", 2.4260 > flat and 2.7549 > flat, "2.4260/2.7549 > 2.3442")
chk("slip02_below_flat_both", 1.9305 < flat and 2.2613 < flat, "1.9305/2.2613 < 2.3442")
chk("realfee_ge2_all_four", all(x >= 2 for x in (2.7301, 2.9142, 2.1317, 2.2500)))
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
print("VERDICT grading_v2=one_62family_not_independent realfee_split_both_halves_5of5_slippage_not_included slip01_above_flat05 slip02_below_flat05 citable=flat0.5% PASSING_CANDIDATE_WITH_DOWNGRADE_LABELS")
sys.exit(0 if all(checks) else 1)
