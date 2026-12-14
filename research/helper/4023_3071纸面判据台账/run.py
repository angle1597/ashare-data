#!/usr/bin/env python3
"""4023 3071候选纸面判据台账: consistency checks + counts only. No tuning, no backtest.
Sources (repo angle1597/ashare-data, read 2026-12-15):
  research/helper/3071_爆发日不进槽/report.md
  research/helper/3079_3071纸面规格/report.md
  research/helper/4016_纸面跟踪日报模板/report.md
"""
# --- frozen criteria transcribed verbatim-in-substance, each with source ---
CRITERIA = [
    # (id, criterion, source)
    ("S1", "滑点判定时点: >=30有效腿 且 买>=10 且 卖>=10 后才判", "4016 滑点判据行"),
    ("S2", "滑点降级线: 单边滑点中位 >0.0015 (0.15%) 降级", "4016 滑点判据行"),
    ("S3", "滑点未测逐腿写未核实, 不填数", "4016 滑点判据行/填表规则"),
    ("E1", "评估时点: 2027-12-14(满12个月)且已平仓>=80笔; 满12个月<80笔顺延至满80笔或2028-06-14孰先, 届时无论笔数都评估并注明笔数不足", "3079 三"),
    ("E2", "通过: 净值(0.5%成本)>1.10 且 >同期基准净值 且 已平仓笔均净收益>0, 三者全满足", "3079 三"),
    ("E3", "证伪: 净值<=1.0 或 净值<=同期基准净值 或 已平仓笔均净收益<=0, 任一即证伪降级观察", "3079 三"),
    ("E4", "中间带: 净值(1.0,1.10]且跑赢基准且笔均>0 -> 延长6个月按同一判据再评一次, 仅此一次", "3079 三"),
    ("E5", "爆发日成分: 跟踪期爆发日<3个 -> 爆发日规则成分记未核实/未检验, 整体通过也不得归因于爆发日规则", "3079 三"),
    ("E6", "中途熔断(只停报告不停记账): 净值回撤>40%, 或已平仓>=50笔且笔均净收益<=-0.5% -> 立即降级观察并报告", "3079 三"),
    ("E7", "中途不因短期净值好提前宣布通过; 月度只记账不下结论", "3079 三"),
    ("F1", "fail-closed: 信号日isST非空<3000或isST最新非空日早于信号日 -> NO_SIGNAL_isST_unverified, 候选仅入shadow_proxy", "3079 四.1"),
    ("F2", "fail-closed: 数据最新日!=预期信号日/当日成交<3000/elig<300 -> 无正式信号", "3079 四.2"),
    ("F3", "fail-closed: 输入sha256与昨日冲突且无法解释 -> 停记账并报告", "3079 四.3"),
    ("F4", "fail-closed: 单只入场日复核不过(转ST/停牌/封涨停/价<3) -> 该只作废不递补", "3079 四.4"),
    ("F5", "fail-closed: 持仓到期日数据缺失 -> 顺延标stale, 不按旧价假装卖出", "3079 四.5"),
    ("P1", "冻结参数: 8槽各1/8/持10日/T+1收盘买/往返成本0.5%卖出时扣/候选>20爆发日不进槽/字典序选股/isST缺失不出正式信号; 改任一格=新策略, 样本外时钟清零", "3079 一/定位"),
    ("P2", "影子候选不进槽不计净值, isST补齐后不得回填为正式信号", "3079 二.shadow_proxy"),
    ("P3", "空仓期计入评估期, 不顺延起始日(2026-12-15首个入场日, 净值1.0起步)", "3079 五"),
]
# --- current progress, repo-file evidence only ---
PROGRESS = dict(
    paper_legs=0, paper_legs_target=30, buy_legs=0, sell_legs=0,
    closed_trades=0, closed_target=80, formal_signals=0,
    nav=1.0, cash_slots=8, total_slots=8,
    isst_nonnull_20261214=0, universe_20261214=3282, isst_last_nonnull="2026-12-08",
    proxy_candidates_20261214=2,
)
GAPS = [
    "滑点腿数缺口 30-0=30腿 (买缺10/卖缺10), 单边滑点中位未核实(无实测腿)",
    "已平仓缺口 80-0=80笔, 评估判据E2/E3均不可判",
    "isST逐日PIT未补齐: 2026-12-14非空0/3282, 最近非空2026-12-08 -> F1触发, 正式信号0",
    "爆发日成分: 纸面期爆发日计数尚无日报行入账, 未核实(E5的<3判定待跟踪期数据)",
    "基准净值: isST缺失日记缺失不插值(3079一), 同期基准序列未核实",
    "字典序单路径 vs 3071的30种子随机中位2.7307期望等价性未核实(3079一明示)",
    "nhist自2023-12-12起计 vs 全历史上市>=120日判定差异未核实(3079五)",
    "滑点判据(S1/S2)在3079原文无此条, 三份来源中仅4016载明; 其上溯出处(62号预注册)本项未核实",
    "成本公式两处不一致(见下COST_FORMULA_DIFF), 台账只登记不裁定, 须冻结口径方裁定后才可记第一笔",
]

def main():
    print("ITEM=4023 3071候选纸面判据台账")
    print(f"CRITERIA_N={len(CRITERIA)}")
    for cid, text, src in CRITERIA:
        print(f"CRITERION {cid} [{src}] {text}")
    by_prefix = {}
    for cid, _, _ in CRITERIA:
        by_prefix[cid[0]] = by_prefix.get(cid[0], 0) + 1
    print("CRITERIA_BY_GROUP=" + ",".join(f"{k}:{v}" for k, v in sorted(by_prefix.items())))
    assert by_prefix == {"S": 3, "E": 7, "F": 5, "P": 3}
    # threshold sanity (transcription guards)
    assert 0.0015 == 0.15 / 100
    p = PROGRESS
    print(f"PAPER_LEGS={p['paper_legs']}/{p['paper_legs_target']} BUY_LEGS={p['buy_legs']}/10 SELL_LEGS={p['sell_legs']}/10")
    print(f"CLOSED_TRADES={p['closed_trades']}/{p['closed_target']} FORMAL_SIGNALS={p['formal_signals']}")
    print(f"NAV={p['nav']:.6f} CASH_SLOTS={p['cash_slots']}/{p['total_slots']}")
    print(f"ISST_20261214_NONNULL={p['isst_nonnull_20261214']}/{p['universe_20261214']} ISST_LAST_NONNULL={p['isst_last_nonnull']}")
    print(f"PROXY_CANDIDATES_20261214={p['proxy_candidates_20261214']} (不进槽/不计腿数/不计净值)")
    assert p["paper_legs"] == p["buy_legs"] + p["sell_legs"] == 0
    assert p["paper_legs"] < p["paper_legs_target"] and p["closed_trades"] < p["closed_target"]
    print(f"LEG_GAP={p['paper_legs_target']-p['paper_legs']} CLOSED_GAP={p['closed_target']-p['closed_trades']}")
    print("SLIPPAGE_JUDGEABLE=0 (腿数未达S1, 中位未核实, 不得判降级也不得判不降级)")
    print("EVAL_JUDGEABLE=0 (平仓未达E1, E2/E3/E4均不可判)")
    # cost-formula discrepancy between the two frozen sources, gross=+10% example from 4016
    net_4016 = 11.00 / 10.00 * (1 - 0.005) - 1          # 4016: 卖价/买价*(1-0.005)-1
    net_3079 = (1 + 0.10 - 0.005) - 1                    # 3079: 槽资金*=(1+持有收益-0.005)
    print(f"COST_NET_4016_FORMULA={net_4016:.6f} COST_NET_3079_FORMULA={net_3079:.6f} COST_FORMULA_DIFF={net_3079-net_4016:.6f}")
    assert abs(net_4016 - 0.0945) < 1e-9 and abs(net_3079 - 0.095) < 1e-9
    print(f"GAPS_N={len(GAPS)}")
    for i, g in enumerate(GAPS, 1):
        print(f"GAP{i} {g}")
    print("PARAM_CHANGES=0 NEW_TRIALS=0")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
