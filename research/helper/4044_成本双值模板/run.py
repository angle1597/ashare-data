#!/usr/bin/env python3
"""4044 纸面账本成本口径双值标注模板干跑（只模板不下单）。
P11 未裁定：3079 加性式 net=r-0.005 vs 4016 乘性式 net=(1+r)(1-0.005)-1，差=0.005r（4039）。
合成示例腿明确标注 SYNTHETIC，非真实纸面；真实纸面 0/30 不变。
输出 output.txt 与 template_ledger.csv（同目录）。"""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
COST = 0.005
SLOT_W = 1/8  # 3079 冻结 8 槽，每腿占 1 槽

def net_add(r): return r - COST                 # 3079 加性式（4039 建议，待确认）
def net_mul(r): return (1 + r) * (1 - COST) - 1 # 4016 乘性式

# 模板列：4016 十四列中「扣0.5%净收益」「累计净值」各展开为双值+差值，余列原样保留，
# 末尾加暂定/裁定列。原14列: 日期|信号日|候选数|爆发日门|进槽名单|买入价|次日结果|持仓|离场|
# 扣0.5%净收益|累计净值|滑点实测|isST状态|未核实标注
COLUMNS = ["date","signal_day","candidates","burst_gate","entries","buy_price_t1close",
 "next_day_result","holdings","exit","gross_r",
 "net_add_3079","net_mul_4016","net_diff_add_minus_mul",
 "nav_add_provisional","nav_mul_provisional","nav_diff_add_minus_mul","nav_formal",
 "slippage_measured","isst_status","unverified_note",
 "provisional","cost_formula_status","ruling_date","ruling_choice"]

# 合成示例腿（SYNTHETIC，非真实纸面、非信号、非下单）：覆盖大涨/小涨/零/小亏/大亏
LEGS = [("SYN01", 0.50), ("SYN02", 0.10), ("SYN03", 0.02), ("SYN04", 0.0),
        ("SYN05", -0.10), ("SYN06", -0.30), ("SYN07", 1.00), ("SYN08", -0.50)]

lines = []
def out(s=""): lines.append(s); print(s)

out("4044 dual-value ledger template dry-run (SYNTHETIC legs only, no orders, formal_pass=0)")
out("real_paper_legs=0/30 closed=0 nav_real=1.000000 (unchanged; synthetic rows never enter real ledger)")
out(f"formulas add_3079: net=r-{COST}  mul_4016: net=(1+r)(1-{COST})-1  diff_add_minus_mul=0.005r")
out(f"slot_weight={SLOT_W} (8 slots, NAV=1+sum(net_i/8), additive slot bookkeeping, no compounding across slots)")
out("")
out("GRID r net_add net_mul diff expected_0.005r")
for r in [-0.50, -0.10, 0.0, 0.02, 0.10, 0.50, 1.00]:
    d = net_add(r) - net_mul(r)
    assert abs(d - 0.005 * r) < 1e-12, (r, d)
    out(f"GRID r={r:+.2f} net_add={net_add(r):+.6f} net_mul={net_mul(r):+.6f} diff={d:+.6f} expected={0.005*r:+.6f}")
assert abs((net_add(0.10) - net_mul(0.10)) - 0.000500) < 1e-12  # 4023/4039 登记点
out("CHECK r=+0.10 diff=+0.000500 matches 4023/4039 registration OK")
out("")
out("LEGS synthetic_id gross_r net_add net_mul net_diff nav_add_prov nav_mul_prov nav_diff provisional")
rows, nav_a, nav_m = [], 1.0, 1.0
for sid, r in LEGS:
    na, nm = net_add(r), net_mul(r)
    nav_a += na * SLOT_W; nav_m += nm * SLOT_W
    assert abs((na - nm) - 0.005 * r) < 1e-12
    out(f"LEG {sid} r={r:+.6f} net_add={na:+.6f} net_mul={nm:+.6f} net_diff={na-nm:+.6f} "
        f"nav_add_prov={nav_a:.6f} nav_mul_prov={nav_m:.6f} nav_diff={nav_a-nav_m:+.6f} provisional=1")
    rows.append(dict(date="SYNTHETIC", signal_day="SYNTHETIC", candidates="SYNTHETIC",
        burst_gate="SYNTHETIC", entries=sid, buy_price_t1close="SYNTHETIC",
        next_day_result="SYNTHETIC", holdings="SYNTHETIC", exit="SYNTHETIC",
        gross_r=f"{r:+.6f}", net_add_3079=f"{na:+.6f}", net_mul_4016=f"{nm:+.6f}",
        net_diff_add_minus_mul=f"{na-nm:+.6f}", nav_add_provisional=f"{nav_a:.6f}",
        nav_mul_provisional=f"{nav_m:.6f}", nav_diff_add_minus_mul=f"{nav_a-nav_m:+.6f}",
        nav_formal="暂定(未裁定,双值并列)", slippage_measured="未核实(SYNTHETIC)",
        isst_status="SYNTHETIC", unverified_note="合成示例腿,非真实纸面;成本公式未裁定(4039建议3079式)",
        provisional=1, cost_formula_status="undecided_P11", ruling_date="", ruling_choice=""))

sum_r = sum(r for _, r in LEGS)
nav_diff = nav_a - nav_m
assert abs(nav_diff - sum(0.005 * r for _, r in LEGS) * SLOT_W) < 1e-12
out(f"TOTAL synthetic_legs={len(LEGS)} sum_gross_r={sum_r:+.6f} nav_add_prov={nav_a:.6f} "
    f"nav_mul_prov={nav_m:.6f} nav_diff={nav_diff:+.6f} expected_nav_diff={0.005*sum_r*SLOT_W:+.6f}")
out(f"CHECK nav_diff == 0.005*sum(r)/8 == {0.005*sum_r*SLOT_W:+.6f} OK (diff scales with sum of r, sign follows r)")
# 空仓行示例（真实账本当前形态：无平仓，双值列不适用、provisional 仍标 1 因口径未裁定）
rows.append(dict(date="EXAMPLE_EMPTY", signal_day="EXAMPLE", candidates="正式0(示例)",
    burst_gate="示例", entries="—", buy_price_t1close="—(无进槽)", next_day_result="待/不适用(无持仓)",
    holdings="空仓现金8/8槽", exit="—", gross_r="—(无平仓)", net_add_3079="—(无平仓)",
    net_mul_4016="—(无平仓)", net_diff_add_minus_mul="—(无平仓)",
    nav_add_provisional="1.000000", nav_mul_provisional="1.000000",
    nav_diff_add_minus_mul="+0.000000", nav_formal="暂定(未裁定,双值并列)",
    slippage_measured="未核实(0腿)", isst_status="示例", unverified_note="成本公式未裁定(4039建议3079式)",
    provisional=1, cost_formula_status="undecided_P11", ruling_date="", ruling_choice=""))
out("EMPTY_ROW nav_add_prov=1.000000 nav_mul_prov=1.000000 nav_diff=+0.000000 provisional=1 (no close, unaffected)")
out("")
# 裁定后回填干跑：两种裁定各模拟一遍（不预设结果）
for choice, nav_formal in [("add_3079", nav_a), ("mul_4016", nav_m)]:
    out(f"RULING_SIM choice={choice} nav_formal={nav_formal:.6f} provisional_formal=0 "
        f"history_dual_values_retained=1 net_columns_unchanged=1")
out("RULING_RULES: ruling day fills ruling_date/ruling_choice on all rows; nav_formal switches to chosen "
    "formula's provisional column value (recomputed from stored gross_r/buy/exit prices, must match); "
    "dual net/nav columns and nav_diff retained permanently, never overwritten; provisional 1->0 only "
    "for nav_formal semantics (history rows keep provisional=1 as-booked plus ruling fields appended); "
    "E2/E3/E6 judged only after ruling on nav_formal; no re-choosing formula after seeing outcomes.")
out("ASSERTIONS all_pass=1 (grid diff=0.005r, r=0.10 diff=0.000500, per-leg diff, nav_diff identity)")
out("SUMMARY synthetic_legs=8 real_paper_legs=0/30 orders=0 frozen_spec_changed=0 formal_pass=0")

with open(os.path.join(HERE, "template_ledger.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLUMNS); w.writeheader(); w.writerows(rows)
out(f"CSV template_ledger.csv rows={len(rows)} cols={len(COLUMNS)}")
with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
