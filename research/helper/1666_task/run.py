#!/usr/bin/env python3
"""1666 candidate grading card v3: verbatim checks only, no new backtest.
Reads ~/workspace/{1660,1661,1662}_task/report.md and verifies every key
number quoted in this card exists verbatim in its source report."""
import pathlib, sys
WS = pathlib.Path.home() / "workspace"
src = {}
for n in (1660, 1661, 1662):
    p = WS / f"{n}_task" / "report.md"
    src[n] = p.read_text(encoding="utf-8")
    print(f"SOURCE {p} bytes={p.stat().st_size}")
checks = []
def chk(name, cond, detail=""):
    checks.append(cond)
    print(f"CHECK {'PASS' if cond else 'FAIL'} {name} {detail}")
def has(n, s): return s in src[n]

# 1662 v2 baseline grading carried into v3
for s in ["仍是同一62族、非独立策略的「过线候选（带降格标注）」",
          "可引用口径仍是flat0.5%",
          "31项CHECK全PASS",
          "1655显示单边滑点0.1%时终值仍高于flat0.5%假设版、单边0.2%时跌破",
          "奇2.0377/偶1.5890",
          "周t约1.0",
          "多重检验未校正（0/19未核实）"]:
    chk(f"1662_report {s[:28]}", has(1662, s))

# 1660 slippage 0.1% split-half: four cells 5/5, even half <2, odd front thin
for s in ["奇半1万2.2633/10万2.4006、偶半1万1.8616/10万1.8718，四格五线全5/5",
          "偶半中位<2（≥2目标NO）",
          "奇半2021-23段仅1.0686/1.0973薄边际",
          "滑点0.1%为假设档且真实滑点未核实",
          "周t vs半内等权中位0.816–1.303",
          "总成本率中位0.3169%–0.3798%",
          "回撤中位-39.60%~-47.99%",
          "终值高于同半flat0.5%（奇2.0377/偶1.5890）不升级引用",
          "规则历史筛选试次总数未核实"]:
    chk(f"1660_report {s[:28]}", has(1660, s))

# 1661 slippage 0.2% split-half: odd 4/5, even 5/5, downgrade observation
for s in ["奇半1万1.8919/10万1.9776五线4/5（L2前段0.9615/0.9957挂）",
          "偶半1万1.4791/10万1.5609五线5/5",
          "四格≥2全NO",
          "降级观察、不称过线候选",
          "总成本率中位0.5250%–0.5848%",
          "回撤中位-42.99%至-50.92%",
          "必须继续带标注，不得升级",
          "真实单边滑点/全仓冲击/收盘买入排队成交比例：未实测、未核实"]:
    chk(f"1661_report {s[:28]}", has(1661, s))

# arithmetic on extracted medians only (no new backtest)
chk("slip01_odd_ge2_even_lt2", 2.2633 >= 2 and 2.4006 >= 2 and 1.8616 < 2 and 1.8718 < 2,
    "odd 2.2633/2.4006 >=2, even 1.8616/1.8718 <2")
chk("slip02_all_lt2", all(x < 2 for x in (1.8919, 1.9776, 1.4791, 1.5609)),
    "1.8919/1.9776/1.4791/1.5609 all <2")
chk("odd_front_slip01_above1_slip02_below1",
    1.0686 > 1 and 1.0973 > 1 and 0.9615 < 1 and 0.9957 < 1,
    "front 1.0686/1.0973 >1 at 0.1%, 0.9615/0.9957 <1 at 0.2%")
chk("total_cost_brackets_flat05", 0.3798 < 0.5 < 0.5250,
    "slip01 cost max-median 0.3798% < flat0.5% < slip02 min-median 0.5250%")

fails = len(checks) - sum(checks)
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fails={fails}")
print("VERDICT grading_v3=maintain_1662 one_62family_not_independent PASSING_CANDIDATE_WITH_DOWNGRADE_LABELS "
      "slip01_split_four_cells_5of5_even_below2 slip02_odd_4of5_downgrade_observation "
      "candidate_life_depends_on_real_slippage_unverified citable=flat0.5%")
sys.exit(0 if fails == 0 else 1)
