#!/usr/bin/env python3
"""4066 回购事件研究预注册规格校验:只校验规格完整性+样本量估算,不测收益。"""
SPEC = {
    "item": 4066,
    "trial_count": 1,  # 预注册单一配置,禁止阈值扫描/分档挑优
    "mechanism": "价上限溢价=管理层估值信号;金额上限=真金买盘支撑;定位排雷/催化,大概率不能10日+50%",
    "event_source": "4041 merged_fields_600 (4026+4036), category=buyback & stage=plan, title_group=keep(strict)",
    "fields_required": ["announce_date", "code", "art_code", "title_group", "amt_high_wan", "cap_yuan"],
    "signal_gate": {"cap_premium_min": 0.20, "amt_high_wan_min": 5000},
    "cap_premium_def": "cap_yuan / close(last trading day <= announce_date) - 1",
    "knowable_at": "announce_date盘后视为可知(无披露时戳字段,保守假设,未核实逐篇时点)",
    "entry": "announce_date之后第一个交易日收盘买入(T+1可执行);入场日封涨停/停牌/不合格跳过并计漏斗,不替补",
    "exit": "入场后第10个交易日收盘卖出;封跌停/停牌顺延至可成交日并计数",
    "hold_trading_days": 10,
    "cost_roundtrip": 0.005,
    "universe": "主板前缀600/601/603/605/000/001/002/003,上市>=120日,PIT isST<0.5,价>=3(公告日及入场复核),含面板内退市股",
    "dedup": "同code持仓期内新事件抑制(不重复进槽),art_code唯一;同日同code多篇只取首篇",
    "portfolio": "8槽等权,空槽现金;候选>空槽时30种子(0-29)随机抽选,报种子中位;逐事件10日净收益/命中+50%仅诊断",
    "controls": ["主板elig日等权(同窗)", "同期随机:同入场日同数量随机elig非事件股,30种子"],
    "five_lines": {
        "L1": "终值中位>1.44", "L2": "两段(2021-23/2024-26)终值均>1",
        "L3": "终值p10>1", "L4": "相对同期随机增量>0.2", "L5": "交易bootstrap终值p10>1",
    },
    "split_half_gate": "全样本五线全过后必须续跑代码末位奇/偶分半,每半单独五线全过才报过线候选;任一半不过降级观察,不换分半方式、不扫阈值救活",
    "funnel_print": True,
    "formal_pass": 0,
}
# 4041覆盖率(引用其report/output,非本项重算收益)
COV = {"subset_total": 2101, "parsed": 600, "main_both": (560, 585), "strict_both": (557, 577),
       "main_n": 585, "strict_n": 577}

def main():
    req = ["trial_count","signal_gate","knowable_at","entry","exit","hold_trading_days",
           "cost_roundtrip","universe","controls","five_lines","split_half_gate","formal_pass"]
    missing = [k for k in req if k not in SPEC or SPEC[k] in (None, "", [])]
    assert not missing, f"missing spec fields: {missing}"
    assert SPEC["trial_count"] == 1 and SPEC["hold_trading_days"] == 10
    assert SPEC["cost_roundtrip"] == 0.005 and SPEC["formal_pass"] == 0
    assert len(SPEC["five_lines"]) == 5 and len(SPEC["controls"]) == 2
    assert SPEC["signal_gate"]["cap_premium_min"] == 0.20
    print("SPEC_FIELDS_OK", ",".join(req))
    for k, v in SPEC.items():
        print(f"SPEC {k}={v}")
    # 样本量估算:已解析600篇为实数;2101全量为按覆盖率外推(未核实,剩余1501篇未解析)
    mb, mn = COV["main_both"]; sb, sn = COV["strict_both"]
    print(f"COVERAGE4041 main_both={mb}/{mn}={mb/mn:.4f} strict_both={sb}/{sn}={sb/sn:.4f}")
    print(f"SAMPLE parsed600 strict_usable={sb} main_usable={mb}")
    est_main = COV["subset_total"] * mb / COV["parsed"]
    est_strict = COV["subset_total"] * sb / COV["parsed"]
    print(f"SAMPLE_EST subset2101 main_usable~{est_main:.0f} strict_usable~{est_strict:.0f} (外推未核实)")
    print("SAMPLE_EST gate_pass_rate=未核实(溢价/金额门通过率须解析全量后由漏斗打印,本项不测)")
    print("SAMPLE_EST universe_filter_attrition=未核实(ST/价>=3/上市120日/封板跳过/同code抑制)")
    print("TRIAL_COUNT=1 preregistered, no threshold scan")
    print("RETURNS_NOT_TESTED formal_pass=0 SPEC_OK")

if __name__ == "__main__":
    main()
