#!/usr/bin/env python3
"""2916 TO替代源影子验证设计自校验:只校验设计要素齐全,不抓取、不启动纸面、不算收益。
数字来源:2911 report.md/output.txt(引用2906实测);设计阈值沿2911转述的2906建议值,冻结前不生效。
"""
# 2911事实(源报告)
FACTS = dict(panel_rows=2316429, to_finite=2301535, to_rate_pct=99.3570,
             last_finite="2026-12-08", sina_rows=12766, sina_finite=0,
             zero_days=4, zero_dates="2026-12-09,2026-12-10,2026-12-11,2026-12-14",
             p50=1.6773, p99=20.5054, to_max=91.6783, q33=1.5241, q67=2.5640,
             jump_median_pct=0.0016, jump_gt1_pct=0.1585, jump_gt20_pct=0.0424)
# 七项未核实源(S0已排除,不入选源池);S7为伴随必备、非TO替代
SOURCES = [
    ("S1", "local_v2_cache原渠道续供", "TO", 1),
    ("S2", "Tushare daily_basic turnover_rate", "TO", 2),
    ("S3", "BaoStock turn", "TO", 2),
    ("S4", "东财push2系换手字段", "TO", 5),
    ("S5", "交易所/行情商日线接口换手字段", "TO", 3),
    ("S6", "自算 volume/流通股本x100", "TO", 4),
    ("S7", "伴随字段 isST/amount 逐日源", "伴随必备", 0),
]
EXCLUDED = [("S0", "现行新浪K线补数", "已证无turnover字段")]
# 选源硬门(fail-closed:任一无证据=未核实=不得进入影子,更不得启动纸面)
SELECT_GATES = ["G1可得性证据(接通/权限/限速实测留痕)", "G2口径可对齐(分母/百分数单位/除权日处理可查)",
                "G3重叠段可回补(优先2026-12-01..08逐股比对)", "G4时点可留痕(到货时刻可记录)",
                "G5合规纪律(403/429停并记录不绕过)", "G6伴随S7同步(isST/amount同通)"]
# 口径对齐判据
ALIGN_CHECKS = ["单位=百分数(p50量级对照1.6773,防小数口径差100倍)", "分母=流通股本定义与历史一致",
                "零/负/>100计数(历史均为0,新源出现须逐条解释)", "停牌行语义(历史为空,新源给0须转缺失并计数)",
                "重叠段逐股相对差>1%占比", "隐含流通股本相邻日跳变>20%占比",
                "除权/股本变动日分母时点处理", "分布分位p50/p99对照(仅代理证据,弱于重叠段)"]
# 通过线(沿2911转述2906建议值;本项建议冻结为下值,抓取前冻结、事后不降线不扫阈值)
PASS_LINES = dict(shadow_days=5, coverage_min_pct=99.0, arrival_deadline="t日14:30(Asia/Shanghai)",
                  internal_target="s日21:00", median_lo=0.5, median_hi=5.0,
                  jump_gt20_max_pct=0.1, overlap_reldiff_gt1_max_pct=1.0)
FAIL_CLOSED = ["任一日任一线不过=整轮不过,修源/换源后5日重新计数", "缺证据=未核实=不过,不以推测补齐",
               "403/429立即停并记录,不绕过不重试风暴", "影子期不生成名单不记纸面成交",
               "不挑日/不删异常股救活,不事后改阈值", "S7未通则TO全过也不启动(2906 F4)",
               "全过前纸面维持BLOCKED,formal_pass=0"]

def main():
    assert len(SOURCES) == 7 and len(EXCLUDED) == 1
    assert PASS_LINES["shadow_days"] == 5
    assert "14:30" in PASS_LINES["arrival_deadline"]
    assert len(SELECT_GATES) == 6 and len(ALIGN_CHECKS) == 8 and len(FAIL_CLOSED) == 7
    assert FACTS["sina_finite"] == 0 and FACTS["zero_days"] == 4
    print("item=2916_TO影子验证设计")
    print(f"facts panel_rows={FACTS['panel_rows']} to_finite={FACTS['to_finite']} rate={FACTS['to_rate_pct']:.4f}% last_finite={FACTS['last_finite']}")
    print(f"facts sina_rows={FACTS['sina_rows']} sina_finite={FACTS['sina_finite']} zero_days={FACTS['zero_days']} dates={FACTS['zero_dates']}")
    print(f"facts p50={FACTS['p50']} p99={FACTS['p99']} max={FACTS['to_max']} q33={FACTS['q33']} q67={FACTS['q67']}")
    print(f"facts jump_median={FACTS['jump_median_pct']}% gt1={FACTS['jump_gt1_pct']}% gt20={FACTS['jump_gt20_pct']}%")
    for sid, name, role, prio in SOURCES:
        print(f"source {sid} {name} role={role} priority_tier={prio} status=未核实")
    print(f"sources_unverified={len(SOURCES)} excluded={len(EXCLUDED)} verified_available=0")
    for g in SELECT_GATES: print(f"select_gate {g}")
    for a in ALIGN_CHECKS: print(f"align_check {a}")
    print(f"shadow_days={PASS_LINES['shadow_days']} coverage_min={PASS_LINES['coverage_min_pct']}% arrival_deadline={PASS_LINES['arrival_deadline']} internal_target={PASS_LINES['internal_target']}")
    print(f"pass_median_range=[{PASS_LINES['median_lo']},{PASS_LINES['median_hi']}] jump_gt20_max={PASS_LINES['jump_gt20_max_pct']}% overlap_reldiff_gt1_max={PASS_LINES['overlap_reldiff_gt1_max_pct']}%")
    for f in FAIL_CLOSED: print(f"fail_closed {f}")
    print("fetching=none paper_started=0 design_only=1")
    print("VERDICT design only; no fetching; paper BLOCKED; formal_pass=0")
    print("DONE")

if __name__ == "__main__":
    main()
