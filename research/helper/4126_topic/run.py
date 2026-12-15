#!/usr/bin/env python3
"""4126 回购 premLT20 排雷过滤预注册规格。

只内嵌 4121 已核实数字并打印规格/判据；不测收益、不扫阈值、
不作买入信号。确定性、可复跑：python3 run.py > output.txt
"""
# 依据：4121_report.md 分格结果（0.5% 往返成本，事件超额口径）
EVIDENCE = {
    "H20": {"n": 164, "excess_mean": -0.0101, "weekly_t": -1.0012,
            "seg2021_23": -0.0232, "seg2024_26": -0.0022},
    "H60": {"n": 158, "excess_mean": -0.0254, "weekly_t": -3.0297,
            "seg2021_23": -0.0307, "seg2024_26": -0.0220},
}
THRESHOLD = 0.20  # 4066 既有门槛，4121 沿用；本项不扫描、不改动

print("4126 回购premLT20排雷过滤预注册规格（只写规格，不测收益）")
print("formal_pass=0")
print("role=exclusion_only_not_buy_signal")
print(f"threshold_premium_lt={THRESHOLD:.2f} (frozen, no scanning)")
print("premium_def=cap_yuan/公告日含前最近收盘-1（公告时可知，沿4121）")
print()
print("== 4121 已核实证据（0.5%成本，事件超额=个股收益-0.5%-同期主板elig等权）==")
for h, d in EVIDENCE.items():
    print(f"premLT20 {h} n={d['n']} excess_mean={d['excess_mean']:.4f} "
          f"weekly_t={d['weekly_t']:.4f} "
          f"seg2021-23={d['seg2021_23']:.4f} seg2024-26={d['seg2024_26']:.4f}")
checks = {
    "both_horizons_excess_negative":
        all(d["excess_mean"] < 0 for d in EVIDENCE.values()),
    "both_horizons_weekly_t_negative":
        all(d["weekly_t"] < 0 for d in EVIDENCE.values()),
    "all_four_segments_negative":
        all(d[s] < 0 for d in EVIDENCE.values()
            for s in ("seg2021_23", "seg2024_26")),
}
for k, v in checks.items():
    print(f"check {k}={v}")
assert all(checks.values()), "4121 证据与预注册前提不一致，停并复核"
print("evidence_gate=PASS（仅支持预注册排雷假设，不等于未来有效）")
print()
print("== 排除口径（写死）==")
print("exclude_if: 回购公告事件 premium < 0.20（严格小于；=0.20 不排除）")
print("apply_at: 公告日后首交易日收盘入场决策点（T+1，沿4121）")
print("scope: 仅当候选来源/论据是该回购公告事件时排除该事件候选；")
print("       其他策略在其他时点选中同一股票，不自动否决（未测，未核实）")
print("complement: premium>=0.20 不排除 != 买入信号；不得反向作买入/加分")
print("missing_fields: cap/premium 缺失或解析异常 -> 规则不适用，标未核实，不插补")
print()
print("== 适用宇宙（沿4121，逐项写死）==")
print("board=主板前缀600/601/603/605/000/001/002/003")
print("listing_age>=120日; PIT isST<0.5（点时口径，不按现名删历史）; price>=3")
print("fields=keep+双字段（金额上限与价格上限齐全）; 剔hard_anomaly")
print("含面板内退市股; 入场封涨停/不合格跳过; 离场封跌停/停牌顺延")
print("announcement_types=4121七格标准方案/报告书子集；子集外公告类型未核实，不外推")
print()
print("== 未来验证判据（预注册，事后不得改）==")
print("new_sample=2026-12-16起新公告事件（4121样本外；公告日>=2026-12-16）")
print("paper_only=纸面记录，不下单、不动真钱")
print("entry_exit=公告后首交易日收盘入场，持20/60交易日收盘离场（同4121）")
print("metric=事件超额（0.5%往返成本，减同期主板elig等权）；另报0.25%/1%仅作敏感性，不作判据")
print("weekly_t=入场周周均超额跨周t（同4121；重叠相关未消除，显著性偏乐观）")
print("min_sample=premLT20完整事件 H20与H60各n>=60 且入场周>=40；未达标只报计数，结论=未核实/继续积累")
print("review_timing=达min_sample且最后一笔H60走完后一次性判定；中途不看收益改规则")
print("retain_if_all: (1)H20与H60 excess_mean均<0; (2)两持有期weekly_t均<=-1.0;")
print("               (3)新样本按公告日中位分前后两段，两段x两持有期4格excess_mean均<0;")
print("               (4)同期premGE20 excess_mean > premLT20（两持有期均成立，仅作相对对照）")
print("retain_meaning=保留为排雷排除过滤（仍非买入信号，formal_pass仍=0）")
print("retire_if: 任一持有期excess_mean>=0，或weekly_t>-1.0，或任一段>=0 -> 降级观察/停用")
print("no_rescue=不得扫阈值（如改15%/25%）、不得换分段/分半方式、不得只挑单持有期救活；")
print("          改阈值或口径=新假设，须另行预注册并计入试验计数")
print("trial_count: 本项新测收益0次；未来验证计1个假设族/2个持有期检验")
print()
print("== 未核实 ==")
print("premLT20子集入场周数、0.25%/1%成本下子集超额：4121未单独报告，未核实")
print("公告披露时戳逐篇、解析值与原文逐字一致、真封单、精确复权/分红：未核实（沿4121边界）")
print("排除过滤对组合终值/其他策略的增量：未测，未核实；本项不声称组合改善")
print("conclusion=premLT20两持有期全负（H20 -0.0101/t=-1.0012，H60 -0.0254/t=-3.0297），只预注册为排雷排除、非买入信号，formal_pass=0")
