#!/usr/bin/env python3
"""2496 袖内往返成本构成估算: 佣金/印花税/滑点公开费率口径估袖内单笔往返总成本,
与2489跨点区间0.40-0.61pp对照。

事前写定口径(任务给定, 常识公开口径, 出处类型/未核实如实标):
- 印花税: 卖出单边0.05%(2023-08-28后口径, 政策公开口径; 本轮未逐条核原文, 未核实)。
  副读: 2023-08-28前卖出0.10%口径(常识公开口径, 未核实), 因2489净值区间
  2021-01-04..2026-11-30跨该时点, 全期套0.05%会低估前段显性成本。
- 佣金: 双边各万2.5-万5, 即单边0.025%-0.05%, 往返0.05%-0.10%
  (券商公开费率区间常识口径; 具体账户费率/最低佣金未核实, 不编实际成交)。
- 过户费: 万0.1双边, 即单边0.001%, 往返0.002%(公开费率常识口径, 未核实)。
- 滑点: 情景0/0.05/0.10/0.20%, 主读定义为往返合计滑点(买+卖两腿合计);
  副读同时给"单边滑点"解释(往返=2x情景值), 防口径误读。真实滑点/冲击未核实,
  情景表不是实际成交测量。经手费/证管费等是否已含在佣金内未核实, 不重复计。
- 对照锚(2489, 原样引用): 基线往返成本假设0.5%; Delta=+0.40pp(总0.90%)两半
  中位仍高于等权(奇比值1.1570/偶1.1512), Delta=+0.61pp(总1.11%)两半同时高于
  等权不成立(奇0.9841/偶1.0008贴线); 奇半跨点括号Delta in (0.40,0.61]pp,
  偶半(0.61,0.80]pp。任务对照区间取0.40-0.61pp(总0.90-1.11%)。
- 本项只做成本构成算术估算, 不重跑回测、不改规则、不重判五线, 正式过线=0。
  费率出处与实际成交未核实; 纸面, 不动真钱、不下单。滚动样本外未核实(本项未做)。
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

# ---- 费率输入(单位: %, 往返口径除非注明单边) ----
STAMP_SELL_POST = 0.05      # 2023-08-28后卖出单边
STAMP_SELL_PRE = 0.10       # 2023-08-28前卖出单边(副读)
COMM_SIDE_LO, COMM_SIDE_HI = 0.025, 0.05   # 万2.5 / 万5 单边
TRANSFER_SIDE = 0.001       # 万0.1 单边
SLIP_SCEN = (0.0, 0.05, 0.10, 0.20)        # 主读: 往返合计滑点情景
BASE_PCT = 0.5              # 2489基线往返成本假设
CROSS_LO_PCT, CROSS_HI_PCT = 0.90, 1.11    # 2489 Delta0.40/0.61pp对应总成本

def explicit(comm_side, stamp_sell):
    """显性往返成本(%): 佣金双边 + 印花税卖出单边 + 过户费双边。"""
    return 2*comm_side + stamp_sell + 2*TRANSFER_SIDE

log("INPUT rates_pct stamp_sell_post20230828=0.0500 stamp_sell_pre=0.1000(副读) "
    "commission_side=0.0250-0.0500(万2.5-万5) transfer_side=0.0010(万0.1) "
    "slip_scenarios_roundtrip=0/0.05/0.10/0.20 base2489=0.5000 cross2489_total=0.9000-1.1100")
log("SOURCE_TYPE 印花税=政策公开口径(2023-08-28后) 佣金=券商公开费率区间常识口径 "
    "过户费=公开费率常识口径 滑点=情景假设非测量; 费率原文/具体账户费率/最低佣金/"
    "实际成交滑点冲击 全部未核实")
log("TRIALS arithmetic_only: explicit(2commission x 2stamp-period) + slip_grid"
    "(2commission x 4slip x 2slip-definition) + breakeven_slip; "
    "backtest_rerun=0 param_search=0 rule_change=0")
log("NOTE 只估成本构成不改规则不升级; 正式过线=0; 滚动样本外未核实（本项未做）")

results = dict(
    task="2496 袖内往返成本构成估算(佣金/印花税/过户费公开费率+滑点情景 vs 2489跨点0.40-0.61pp)",
    rates_pct=dict(stamp_sell_post20230828=STAMP_SELL_POST, stamp_sell_pre=STAMP_SELL_PRE,
                   commission_side_lo=COMM_SIDE_LO, commission_side_hi=COMM_SIDE_HI,
                   transfer_side=TRANSFER_SIDE, slip_scenarios=list(SLIP_SCEN),
                   slip_main_definition="往返合计(买+卖两腿合计); 副读为单边解释(往返=2x)",
                   base2489=BASE_PCT, cross2489_total=[CROSS_LO_PCT, CROSS_HI_PCT],
                   cross2489_delta_pp=[0.40, 0.61]),
    source_type="印花税政策公开口径/佣金券商公开区间常识口径/过户费公开常识口径/滑点情景假设",
    unverified="费率原文未逐条核; 具体账户佣金与最低佣金未核实; 实际成交滑点/冲击未核实; "
               "经手费/证管费是否含在佣金内未核实(未重复计)",
    anchor2489=dict(base_pct=0.5,
                    delta040=dict(total_pct=0.90, odd_ratio_vs_eqw=1.1570, even_ratio_vs_eqw=1.1512,
                                  both_above_eqw=True),
                    delta061=dict(total_pct=1.11, odd_ratio_vs_eqw=0.9841, even_ratio_vs_eqw=1.0008,
                                  both_above_eqw=False),
                    odd_bracket_pp="(0.40,0.61]", even_bracket_pp="(0.61,0.80]"),
    explicit={}, scenarios=[], scenarios_perside_slip=[], breakeven_slip={},
    rolling_oos="未核实（本项未做滚动样本外）")

for label, comm in (("comm_lo_wan2.5", COMM_SIDE_LO), ("comm_hi_wan5", COMM_SIDE_HI)):
    for period, stamp in (("post20230828", STAMP_SELL_POST), ("pre20230828", STAMP_SELL_PRE)):
        e = explicit(comm, stamp)
        results["explicit"][f"{label}_{period}"] = dict(
            commission_roundtrip_pct=2*comm, stamp_sell_pct=stamp,
            transfer_roundtrip_pct=2*TRANSFER_SIDE, explicit_total_pct=e,
            delta_vs_base_pp=e-BASE_PCT, headroom_to_cross_lo_pp=CROSS_LO_PCT-e,
            headroom_to_cross_hi_pp=CROSS_HI_PCT-e, multiple_of_explicit_in_base=BASE_PCT/e)
        log(f"EXPLICIT {label} {period} commission_rt={2*comm:.4f}% stamp_sell={stamp:.4f}% "
            f"transfer_rt={2*TRANSFER_SIDE:.4f}% explicit_total={e:.4f}% "
            f"delta_vs_base0.5={e-BASE_PCT:+.4f}pp headroom_to_0.90={CROSS_LO_PCT-e:.4f}pp "
            f"headroom_to_1.11={CROSS_HI_PCT-e:.4f}pp base/explicit={BASE_PCT/e:.4f}x")

# 主读情景: 滑点=往返合计; 2023-08-28后印花税口径
for label, comm in (("comm_lo_wan2.5", COMM_SIDE_LO), ("comm_hi_wan5", COMM_SIDE_HI)):
    e = explicit(comm, STAMP_SELL_POST)
    for slip in SLIP_SCEN:
        total = e + slip
        rec = dict(commission=label, explicit_pct=e, slip_roundtrip_pct=slip,
                   total_pct=total, delta_vs_base_pp=total-BASE_PCT,
                   headroom_to_cross_lo_pp=CROSS_LO_PCT-total,
                   headroom_to_cross_hi_pp=CROSS_HI_PCT-total,
                   reaches_cross_lo=bool(total >= CROSS_LO_PCT))
        results["scenarios"].append(rec)
        log(f"SCENARIO {label} slip_rt={slip:.2f}% explicit={e:.4f}% total={total:.4f}% "
            f"delta_vs_base0.5={total-BASE_PCT:+.4f}pp headroom_to_0.90={CROSS_LO_PCT-total:.4f}pp "
            f"headroom_to_1.11={CROSS_HI_PCT-total:.4f}pp reaches_cross_lo={total >= CROSS_LO_PCT}")

# 副读情景: 滑点=单边(往返=2x), 含2023-08-28前印花税的最不利组合
for label, comm in (("comm_lo_wan2.5", COMM_SIDE_LO), ("comm_hi_wan5", COMM_SIDE_HI)):
    for period, stamp in (("post20230828", STAMP_SELL_POST), ("pre20230828", STAMP_SELL_PRE)):
        e = explicit(comm, stamp)
        for slip_side in SLIP_SCEN:
            total = e + 2*slip_side
            rec = dict(commission=label, period=period, explicit_pct=e,
                       slip_per_side_pct=slip_side, slip_roundtrip_pct=2*slip_side,
                       total_pct=total, delta_vs_base_pp=total-BASE_PCT,
                       headroom_to_cross_lo_pp=CROSS_LO_PCT-total,
                       reaches_cross_lo=bool(total >= CROSS_LO_PCT))
            results["scenarios_perside_slip"].append(rec)
            log(f"SCENARIO_PERSIDE {label} {period} slip_side={slip_side:.2f}% slip_rt={2*slip_side:.2f}% "
                f"explicit={e:.4f}% total={total:.4f}% delta_vs_base0.5={total-BASE_PCT:+.4f}pp "
                f"headroom_to_0.90={CROSS_LO_PCT-total:.4f}pp reaches_cross_lo={total >= CROSS_LO_PCT}")

# 反解: 滑点要多大才吃到跨点(显性成本之外还需的往返滑点)
for label, comm in (("comm_lo_wan2.5", COMM_SIDE_LO), ("comm_hi_wan5", COMM_SIDE_HI)):
    for period, stamp in (("post20230828", STAMP_SELL_POST), ("pre20230828", STAMP_SELL_PRE)):
        e = explicit(comm, stamp)
        rec = dict(explicit_pct=e,
                   slip_rt_to_base_pct=BASE_PCT-e,
                   slip_rt_to_cross_lo_pct=CROSS_LO_PCT-e,
                   slip_rt_to_cross_hi_pct=CROSS_HI_PCT-e,
                   slip_perside_to_cross_lo_pct=(CROSS_LO_PCT-e)/2,
                   slip_perside_to_cross_hi_pct=(CROSS_HI_PCT-e)/2)
        results["breakeven_slip"][f"{label}_{period}"] = rec
        log(f"BREAKEVEN_SLIP {label} {period} explicit={e:.4f}% "
            f"slip_rt_to_base0.5={BASE_PCT-e:.4f}% slip_rt_to_0.90={CROSS_LO_PCT-e:.4f}% "
            f"slip_rt_to_1.11={CROSS_HI_PCT-e:.4f}% slip_perside_to_0.90={(CROSS_LO_PCT-e)/2:.4f}% "
            f"slip_perside_to_1.11={(CROSS_HI_PCT-e)/2:.4f}%")

# 验收assert: 算术恒等 + 情景网格内无一触及跨点下沿
assert abs(explicit(COMM_SIDE_LO, STAMP_SELL_POST) - 0.102) < 1e-12
assert abs(explicit(COMM_SIDE_HI, STAMP_SELL_POST) - 0.152) < 1e-12
assert abs(explicit(COMM_SIDE_HI, STAMP_SELL_PRE) - 0.202) < 1e-12
assert max(r["total_pct"] for r in results["scenarios"]) < CROSS_LO_PCT
assert max(r["total_pct"] for r in results["scenarios_perside_slip"]) < CROSS_LO_PCT
worst = max(results["scenarios_perside_slip"], key=lambda r: r["total_pct"])
log(f"WORST_CASE 单边滑点0.20%+佣金万5+2023-08-28前印花税0.10%: total={worst['total_pct']:.4f}% "
    f"delta_vs_base0.5={worst['delta_vs_base_pp']:+.4f}pp headroom_to_0.90={worst['headroom_to_cross_lo_pp']:.4f}pp")
log("VERDICT 显性往返成本0.102-0.152%(2023-08-28后口径), 加往返滑点情景0-0.20%后总成本"
    "0.102-0.352%, 均低于2489基线假设0.5%(Delta为负), 距跨点下沿总0.90%尚有0.548-0.798pp; "
    "即使滑点按单边0.20%(往返0.40%)且用2023-08-28前印花税, 总成本最高0.602%仍低于0.90%; "
    "要吃到跨点需往返滑点约0.70-1.01%量级(视佣金/印花税口径), 真实滑点未核实, "
    "本估算不能证明真实Delta落点; 正式过线=0")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
