#!/usr/bin/env python3
"""1578 两线合成无杠杆收口：引用数字校验（只汇总不改权重）。

数字全部照引 1553/1558/1563/1573 report.md（2026-12-13 拉取，status 200），
本脚本不重跑引擎、不产生新回测，只校验引用数字的内部算术一致性与过线判据。
未核实项在 report.md 标注，本脚本不编数。
"""
import math
import sys

# 照引数字（来源项 -> 值）
C = {
    # 1553 两线合成 vs 三线/单线/等权（0.5%成本主列）
    "syn_final": 1.8793, "syn_p10": 1.7226, "syn_p90": 2.0461,
    "syn_dd": -14.91, "syn_t": 1.448, "syn_wk_excess": 0.287,
    "syn_cost025": 2.0322, "syn_cost1": 1.6066,
    "syn_norebal_final": 1.8605, "syn_norebal_dd": -13.65, "syn_norebal_t": 1.393,
    "tri_final": 1.6914, "tri_dd": -20.10, "tri_t": 0.989,
    "cold_final": 2.2559, "cold_dd": -26.18, "cold_t": 1.916,
    "panic_final": 1.4651, "panic_dd": -25.60, "panic_t": 0.454,
    "ew_final": 1.2354, "ew_dd": -29.13,
    "syn_minus_ew": 0.6439, "cold_minus_ew": 1.0205, "panic_minus_ew": 0.2297,
    "trades_total": 403, "trades_cold": 337, "trades_panic": 66, "panic_triggers": 43,
    "weeks": 142, "days": 666,
    "corr_daily": 0.0846, "corr_both_nonzero": 0.2435, "corr_weekly": 0.0604,
    # 1558 仓位暴露
    "pos_syn": 48.8, "pos_cold": 63.5, "pos_panic": 34.0,
    "one_leg_empty_pct": 72.9, "both_empty_pct": 8.7, "both_in_pct": 18.4,
    "dd_peak_trough": -14.63, "dd_cold_contrib": -1.37, "dd_panic_contrib": -14.07,
    # 1563 满仓归一诊断
    "norm_final": 1.5735, "norm_dd": -31.95, "norm_t": 0.828,
    "norm_lag_final": 1.7636, "norm_lag_dd": -35.48, "norm_lag_t": 1.268,
    "lev_bins_days": [83, 14, 46, 407, 33, 25, 58],
    "empty_days": 58, "lev_gt2_days": 156,
    "vol_syn_daily": 1.058, "vol_norm_daily": 2.261,
    # 1573 封顶摩擦（1568前日口径，0.5%腿成本）
    "cap15_final0": 2.1046, "cap15_dd0": -21.97, "cap15_t0": 1.855,
    "cap2_final0": 2.2027, "cap2_dd0": -29.59, "cap2_t0": 1.867,
    "cap15_cash010": 2.0232, "cap15_cash010_t": 1.722,
    "cap2_cash010": 2.1120, "cap2_cash010_t": 1.744,
    "cap15_6_025": 1.8519, "cap15_6_025_t": 1.426,
    "cap2_6_025": 1.8734, "cap2_6_025_t": 1.396,
    "cap15_9_050": 1.6543, "cap15_9_050_t": 1.049,
    "cap2_9_050": 1.6389, "cap2_9_050_t": 1.008,
}

checks = []
def chk(name, cond, detail):
    checks.append((name, bool(cond), detail))

# 1) 样本数加总
chk("trades 337+66=403", C["trades_cold"] + C["trades_panic"] == C["trades_total"],
    f'{C["trades_cold"]}+{C["trades_panic"]}={C["trades_total"]}')
# 2) 终值差（算术差，容差5e-5，报告4位小数）
for k, v, cited in [("syn-ew", C["syn_final"] - C["ew_final"], C["syn_minus_ew"]),
                    ("cold-ew", C["cold_final"] - C["ew_final"], C["cold_minus_ew"]),
                    ("panic-ew", C["panic_final"] - C["ew_final"], C["panic_minus_ew"])]:
    chk(f"final diff {k}", abs(v - cited) < 5e-5, f"calc={v:.4f} cited={cited}")
# 3) 合成仓位 = 0.5*冷门+0.5*恐慌（63.5/34.0 -> 48.75，报告48.8四舍五入）
pos = 0.5 * C["pos_cold"] + 0.5 * C["pos_panic"]
chk("syn position 0.5/0.5", abs(pos - C["pos_syn"]) <= 0.05, f"calc={pos:.2f}% cited={C['pos_syn']}%")
# 4) 在场状态占比加总=100
s = C["one_leg_empty_pct"] + C["both_empty_pct"] + C["both_in_pct"]
chk("presence pct sum=100", abs(s - 100.0) < 0.05, f"sum={s:.1f}%")
# 5) 最大回撤贡献和 -15.44pp vs 复利回撤 -14.63%（二阶差0.81pp，1558已标注）
cs = C["dd_cold_contrib"] + C["dd_panic_contrib"]
chk("dd contrib sum", abs(cs - (-15.44)) < 1e-9, f"sum={cs:.2f}pp vs dd={C['dd_peak_trough']}% gap={cs-C['dd_peak_trough']:.2f}pp")
chk("panic share of dd contrib ~91%", abs(abs(C["dd_panic_contrib"] / cs) - 0.91) < 0.01,
    f"share={abs(C['dd_panic_contrib']/cs)*100:.1f}%")
# 6) 杠杆分箱天数加总=666；空仓58/666=8.71%；>2倍156/666=23.42%
chk("lev bins sum=666", sum(C["lev_bins_days"]) == C["days"], f"sum={sum(C['lev_bins_days'])}")
chk("empty pct", abs(C["empty_days"] / C["days"] * 100 - 8.71) < 0.01,
    f"{C['empty_days']}/{C['days']}={C['empty_days']/C['days']*100:.2f}%")
chk("lev>2 pct", abs(C["lev_gt2_days"] / C["days"] * 100 - 23.42) < 0.01,
    f"{C['lev_gt2_days']}/{C['days']}={C['lev_gt2_days']/C['days']*100:.2f}%")
# 7) 归一差于原合成（终值/回撤/t三项）
chk("norm worse than syn", C["norm_final"] < C["syn_final"] and C["norm_dd"] < C["syn_dd"]
    and C["norm_t"] < C["syn_t"],
    f"final {C['norm_final']}<{C['syn_final']}, dd {C['norm_dd']}<{C['syn_dd']}, t {C['norm_t']}<{C['syn_t']}")
chk("norm lag worse than syn", C["norm_lag_final"] < C["syn_final"] and C["norm_lag_t"] < C["syn_t"],
    f"final {C['norm_lag_final']}<{C['syn_final']}, t {C['norm_lag_t']}<{C['syn_t']}")
chk("norm vol ~2.14x syn", abs(C["vol_norm_daily"] / C["vol_syn_daily"] - 2.14) < 0.01,
    f"ratio={C['vol_norm_daily']/C['vol_syn_daily']:.3f}")
# 8) 封顶摩擦单调衰减：终值与t随摩擦递增而递减
for cap in ["cap15", "cap2"]:
    finals = [C[f"{cap}_final0"], C[f"{cap}_cash010"], C[f"{cap}_6_025"], C[f"{cap}_9_050"]]
    ts = [C[f"{cap}_t0"], C[f"{cap}_cash010_t"], C[f"{cap}_6_025_t"], C[f"{cap}_9_050_t"]]
    chk(f"{cap} friction monotone final", all(a > b for a, b in zip(finals, finals[1:])), str(finals))
    chk(f"{cap} friction monotone t", all(a > b for a, b in zip(ts, ts[1:])), str(ts))
# 9) 6%+0.25%列两封顶终值≈原合成（差<0.03）
chk("cap 6%+0.25% approx syn", abs(C["cap15_6_025"] - C["syn_final"]) < 0.03
    and abs(C["cap2_6_025"] - C["syn_final"]) < 0.03,
    f"cap15 diff={C['cap15_6_025']-C['syn_final']:+.4f}, cap2 diff={C['cap2_6_025']-C['syn_final']:+.4f}")
# 10) 过线判据：全部候选口径周t<2（无过线）
t_all = {k: C[k] for k in ["syn_t", "syn_norebal_t", "tri_t", "cold_t", "panic_t",
                           "norm_t", "norm_lag_t", "cap15_t0", "cap2_t0",
                           "cap15_cash010_t", "cap2_cash010_t"]}
chk("all t<2 (no pass)", all(v < 2 for v in t_all.values()),
    "max t=" + f"{max(t_all.values()):.3f} ({max(t_all, key=t_all.get)})")
# 11) 成本列单调：0.25%>0.5%>1%
chk("syn cost monotone", C["syn_cost025"] > C["syn_final"] > C["syn_cost1"],
    f"{C['syn_cost025']}>{C['syn_final']}>{C['syn_cost1']}")
# 12) 去W4优于三线（终值/回撤/t）
chk("two-line beats three-line", C["syn_final"] > C["tri_final"] and C["syn_dd"] > C["tri_dd"]
    and C["syn_t"] > C["tri_t"],
    f"final {C['syn_final']}>{C['tri_final']}, dd {C['syn_dd']}>{C['tri_dd']}, t {C['syn_t']}>{C['tri_t']}")

print("1578 cited-number verification (sources: 1553/1558/1563/1573 report.md)")
print("weights unchanged: cold 1/2 + panic 1/2, no leverage, no new backtest")
for name, ok, detail in checks:
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
n_fail = sum(1 for _, ok, _ in checks if not ok)
print(f"TOTAL {len(checks)} checks, {len(checks)-n_fail} PASS, {n_fail} FAIL")
print("VERDICT: no line passes (all weekly t<2); unleveled two-line synthesis is observation-only, "
      "not a candidate, no paper-trading entry, weights unchanged.")
sys.exit(1 if n_fail else 0)
