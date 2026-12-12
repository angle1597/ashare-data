#!/usr/bin/env python3
"""1348 eps两腿真纸面判别线预注册校验。

只做三件事: (1) 由1339已报数字推导参照量; (2) 校验退役/维持/灰区三区
互斥且完备(边界合成用例, 非回测); (3) 打印冻结线。0新参数搜索,
不读行情, 不联网。阈值在看到任何真纸面数据前写死于本文件与report.md。
"""
import math

# ---- 1339 已报数字 (原样引用, 不重跑) ----
REF = dict(
    days_2026=228, nav_fresh_050=0.9941, nav_slice_050=1.0506,
    nav_fresh_100=0.9410, nav_slice_100=0.9948, ew_2026=0.8507,
    nav_full_050=2.1780, ew_full=1.3572,
    dd_full=-0.2332, dd_2026_fresh=-0.1562, dd_2026_slice=-0.1629,
    dd_ew_full=-0.3080,
    t_full_self=1.52, t_full_vs=1.16, weeks_full=297,
    t_2026fresh_self=-0.15, t_2026fresh_vs=1.29, weeks_2026=46,
    gate_open=103, eps_candidates=538, eps_trades_med=77.0,
    panic_trades=36, panic_signal_days=27, panic_entry_days=12,
    yearly_min=1.0206, yearly_max=1.3676,  # 2021-2026切片逐年因子极值
)

# ---- 冻结判别线 (2026-12-14首个信号前预注册; 观察期240交易日) ----
WINDOW_DAYS = 240          # 主判定点: 第240个交易日收盘
INTERIM_DAYS = 120         # 中途只查风险退役, 不许提前宣称维持
EXTEND_DAYS = 360          # 灰区只许延长一次至360, 同线终判, 不再延长
RETIRE = dict(nav050_lt=0.90, vs_ew_lt=0.95, dd_lt=-0.30, nav100_lt=0.85)
MAINTAIN = dict(nav050_ge=1.00, vs_ew_ge=1.00, dd_ge=-0.25, nav100_ge=0.95,
                eps_closed_ge=40, panic_closed_ge=18,
                panic_signal_days_ge=10, gate_open_ge=50)
INTERIM_RETIRE = dict(nav050_lt=0.80, dd_lt=-0.30)


def classify(nav050, vs_ew, dd, nav100, eps_closed, panic_closed,
             panic_signal_days, gate_open):
    """返回 retire / maintain / grey。退役优先于活动量不足。"""
    if (nav050 < RETIRE["nav050_lt"] or vs_ew < RETIRE["vs_ew_lt"]
            or dd < RETIRE["dd_lt"] or nav100 < RETIRE["nav100_lt"]):
        return "retire"
    if (nav050 >= MAINTAIN["nav050_ge"] and vs_ew >= MAINTAIN["vs_ew_ge"]
            and dd >= MAINTAIN["dd_ge"] and nav100 >= MAINTAIN["nav100_ge"]
            and eps_closed >= MAINTAIN["eps_closed_ge"]
            and panic_closed >= MAINTAIN["panic_closed_ge"]
            and panic_signal_days >= MAINTAIN["panic_signal_days_ge"]
            and gate_open >= MAINTAIN["gate_open_ge"]):
        return "maintain"
    return "grey"


def interim(nav050, dd):
    if nav050 < INTERIM_RETIRE["nav050_lt"] or dd < INTERIM_RETIRE["dd_lt"]:
        return "retire_risk"
    return "continue_no_verdict"


def main():
    r = REF
    scale = WINDOW_DAYS / r["days_2026"]
    print("== 1339参照量推导 (240日窗按228日等比缩放, 仅作活动量参照) ==")
    print(f"vsEW因子 2026新鲜 {r['nav_fresh_050']/r['ew_2026']:.4f} "
          f"切片 {r['nav_slice_050']/r['ew_2026']:.4f} "
          f"全期 {r['nav_full_050']/r['ew_full']:.4f}")
    print(f"NAV100/NAV050 2026新鲜 {r['nav_fresh_100']/r['nav_fresh_050']:.4f} "
          f"切片 {r['nav_slice_100']/r['nav_slice_050']:.4f}")
    print(f"240日期望活动量(等比): 门开 {r['gate_open']*scale:.1f}日 "
          f"eps候选 {r['eps_candidates']*scale:.0f}只次 "
          f"eps笔数中位 {r['eps_trades_med']*scale:.1f} "
          f"恐慌笔数 {r['panic_trades']*scale:.1f} "
          f"恐慌信号日 {r['panic_signal_days']*scale:.1f} "
          f"恐慌入场日 {r['panic_entry_days']*scale:.1f}")
    print(f"活动量下限/期望: eps {MAINTAIN['eps_closed_ge']/(r['eps_trades_med']*scale):.2f} "
          f"恐慌笔 {MAINTAIN['panic_closed_ge']/(r['panic_trades']*scale):.2f} "
          f"恐慌信号日 {MAINTAIN['panic_signal_days_ge']/(r['panic_signal_days']*scale):.2f} "
          f"门开 {MAINTAIN['gate_open_ge']/(r['gate_open']*scale):.2f}")
    # 周t功效: 若真实效应=全期水平, 48周期望t
    for name, t, w in [("全期自身", r["t_full_self"], r["weeks_full"]),
                       ("全期vsEW", r["t_full_vs"], r["weeks_full"]),
                       ("2026新鲜vsEW", r["t_2026fresh_vs"], r["weeks_2026"])]:
        print(f"周t功效 {name}: 历史t={t}@{w}周 -> 48周期望t="
              f"{t*math.sqrt(48/w):.2f} (故周t只报告不作维持门槛)")
    print(f"回撤参照: 全期 {r['dd_full']} 2026新鲜 {r['dd_2026_fresh']} "
          f"切片 {r['dd_2026_slice']} 等权全期 {r['dd_ew_full']}")
    print(f"逐年因子极值(切片): min {r['yearly_min']} max {r['yearly_max']}")

    print("\n== 三区边界合成用例校验 (非回测, 只验分区逻辑) ==")
    base = dict(nav050=1.05, vs_ew=1.10, dd=-0.15, nav100=0.99,
                eps_closed=80, panic_closed=36, panic_signal_days=27,
                gate_open=108)
    cases = [
        ("全达标", {}, "maintain"),
        ("NAV恰1.00/dd恰-0.25/活动恰下限",
         dict(nav050=1.00, vs_ew=1.00, dd=-0.25, nav100=0.95,
              eps_closed=40, panic_closed=18, panic_signal_days=10,
              gate_open=50), "maintain"),
        ("NAV0.95灰区", dict(nav050=0.95), "grey"),
        ("NAV0.90不退役(灰)", dict(nav050=0.90), "grey"),
        ("NAV0.8999退役", dict(nav050=0.8999), "retire"),
        ("vsEW0.97灰区", dict(vs_ew=0.97), "grey"),
        ("vsEW0.9499退役", dict(vs_ew=0.9499), "retire"),
        ("dd-0.28灰区", dict(dd=-0.28), "grey"),
        ("dd-0.3001退役", dict(dd=-0.3001), "retire"),
        ("NAV100=0.90灰区", dict(nav100=0.90), "grey"),
        ("NAV100=0.8499退役", dict(nav100=0.8499), "retire"),
        ("恐慌未测(笔数5)不许维持", dict(panic_closed=5), "grey"),
        ("eps笔数39不许维持", dict(eps_closed=39), "grey"),
        ("退役优先于活动不足", dict(nav050=0.85, panic_closed=0), "retire"),
    ]
    for name, over, want in cases:
        got = classify(**{**base, **over})
        status = "OK" if got == want else "FAIL"
        print(f"{status} {name}: {got} (期望{want})")
        assert got == want, name
    # 网格完备性: 任一组合必落三区之一, 且maintain与retire条件不重叠
    n = {"retire": 0, "maintain": 0, "grey": 0}
    for nav050 in [0.8, 0.9, 0.95, 1.0, 1.1]:
        for vs in [0.9, 0.95, 1.0, 1.1]:
            for dd in [-0.35, -0.3, -0.25, -0.1]:
                for n100 in [0.8, 0.85, 0.95, 1.0]:
                    n[classify(nav050, vs, dd, n100, 80, 36, 27, 108)] += 1
    print(f"网格320组合分区计数: {n} 合计{sum(n.values())}")
    assert sum(n.values()) == 320 and all(v > 0 for v in n.values())
    assert interim(0.79, -0.10) == "retire_risk"
    assert interim(0.85, -0.31) == "retire_risk"
    assert interim(1.30, -0.05) == "continue_no_verdict"
    print("中途120日: NAV<0.80或dd<-0.30才风险退役; 大涨也不许提前维持 OK")
    print("\n冻结线: 主判定240交易日; 灰区延长一次至360同线终判; "
          "维持=继续纸面观察, 不等于过线/不动真钱。")
    print("ALL CHECKS PASS")


if __name__ == "__main__":
    main()
