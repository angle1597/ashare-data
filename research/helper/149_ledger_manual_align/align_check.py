#!/usr/bin/env python3
"""149 台账(127,20列) vs 首日手册(139,时间线/记录器) 字段对齐核对。
数据源(2026-12-11 PAT get-file, 均 status 200):
  research/helper/127_paper_ledger/report.md + ledger_template.csv(表头) + validate.py
  research/helper/139_paper_day1_manual/report.md
非回测: 固定表核对, 样本分割/成本敏感性等回测口径不适用; 不改冻结阈值。
用法: python3 align_check.py
"""
# 127 ledger_template.csv 表头原样(20列)
LEDGER = ["date","discrimination_id","rule_version","candidate_count","gate_state",
 "signal_code","fill_status","fill_price","open_ratio","rp60","pledge_ratio_total",
 "notional_cny","auction_snapshot_0925","slippage_bps","cost_assumption",
 "net_return_after_0p5pct","weekly_t","terminal_value","max_drawdown","notes"]

# 台账列 -> (手册步骤/记录器, 状态, 说明) 状态: 对齐/部分/手册无
MAP = {
 "date": ("09:20候选/15:30回填; 主键=代码+信号日", "部分", "台账只有date一列, 手册区分信号日/快照日/次日回填日, 无signal_date/exit_date分列"),
 "discrimination_id": ("92/96/99判别; 94首日不接入", "对齐", "94行首日无记录器产生, 属设计如此"),
 "rule_version": ("手册只述规则冻结, 无版本标识字段", "手册无", "记录器JSON是否带版本未核实"),
 "candidate_count": ("09:20候选数; 15:30 99逐日记", "对齐", ""),
 "gate_state": ("15:30 99门状态", "对齐", "两边均未给枚举定义(127明示沿用原口径)"),
 "signal_code": ("09:20候选代码/09:25快照代码", "对齐", ""),
 "fill_status": ("09:26落入带=纸面信号/未落入=只记录", "部分", "手册无filled/unfilled/no_signal枚举; 冷门填充状态未述"),
 "fill_price": ("09:25竞价价(非填充价明示)", "部分", "手册未明示填充价取竞价价还是开盘价"),
 "open_ratio": ("09:26竞价价/昨收96-97%带判定", "部分", "口径错位风险: 台账定义=开盘价/前收, 手册判定=竞价价/昨收且禁开盘价冒充竞价价; 同名异义须标注来源"),
 "rp60": ("09:20 W4候选rp60<=0.5", "对齐", ""),
 "pledge_ratio_total": ("94首日不接入任何记录器", "手册无", "设计如此, 纸面期另行"),
 "notional_cny": ("64/96判别5万/20万两档", "部分", "09:25采集步骤未述按金额档记录, 首日只采集不判"),
 "auction_snapshot_0925": ("09:25竞价价", "对齐", "但台账无快照时点/昨收/数据来源列, 无法复算带判定"),
 "slippage_bps": ("96满20日判填充与滑点", "部分", "手册无滑点公式/参照价, 首日不产生"),
 "cost_assumption": ("扣0.5%口径(92/99/冷门累计)", "对齐", ""),
 "net_return_after_0p5pct": ("15:30 99净收益; W4次日收盘回填; 冷门累计收益", "部分", "台账无exit_date/exit_price, 单笔净收益不可复算"),
 "weekly_t": ("92满50笔/94对照才判", "手册无", "首日时间线无计算步骤, 到期才填"),
 "terminal_value": ("94汇总行; 冷门只记累计收益", "手册无", "94不接入; 冷门累计收益!=终值列口径未对齐"),
 "max_drawdown": ("15:30冷门累计回撤", "部分", "94汇总回撤无记录器; 冷门累计回撤与94口径是否同列未述"),
 "notes": ("失败记录法(追加不覆盖)", "部分", "手册失败字段远多于notes一列, 结构化字段无列承接"),
}
# 手册字段 -> 台账承接 状态: 台账无/部分
REVERSE = [
 ("signal_date 信号日(主键一半)", "台账无", "只有date, 与记录日/回填日混同风险"),
 ("入选依据(T-1涨停/T-2未涨停等)", "台账无", "rp60只承接一项"),
 ("昨收 prev_close", "台账无", "open_ratio/竞价涨幅不可复算"),
 ("竞价涨幅", "台账无", "可由竞价价+昨收算, 但昨收未存"),
 ("快照时点", "台账无", "09:25真实性无字段证明"),
 ("数据来源/工作流口径(auction-0930 vs crawl-auction)", "台账无", "139硬缺口3无列承接"),
 ("开盘代理标注", "台账无", "与open_ratio错位叠加, 冒充风险无标记位"),
 ("覆盖率 应覆盖/实覆盖/缺失清单", "台账无", "candidate_count不能替代"),
 ("运行日志 输入路径/行数/报错数", "台账无", "空清单vs没跑无法在台账区分"),
 ("记录器id 63/64/120", "台账无", "discrimination_id不等于记录器(63同时服务99/冷门)"),
 ("exit_date/exit_price 次日收盘", "台账无", "净收益不可复算"),
 ("在持到期日(如冷门持至2026-12-23)", "台账无", ""),
 ("累计胜率", "台账无", "15:30冷门产出无列"),
 ("失败记录结构字段 链路/checklist编号/期望/实际/影响/处置/负责人", "部分", "只能挤进notes自由文本"),
 ("09:26判定结果枚举", "部分", "fill_status近似但语义不全等"),
]

def main():
    assert len(LEDGER) == 20, len(LEDGER)
    assert set(MAP) == set(LEDGER), (set(LEDGER) ^ set(MAP))
    from collections import Counter
    c = Counter(v[1] for v in MAP.values())
    rc = Counter(v[1] for v in REVERSE)
    print("台账列数:", len(LEDGER))
    print("正向映射(台账列->手册):", dict(c), "合计", sum(c.values()))
    for col in LEDGER:
        step, st, note = MAP[col]
        print(f"  {col:26s} [{st}] {step}" + (f" | {note}" if note else ""))
    print("反向(手册字段->台账):", dict(rc), "合计", len(REVERSE))
    for f, st, note in REVERSE:
        print(f"  {f} [{st}]" + (f" | {note}" if note else ""))
    print("结论: 对齐", c["对齐"], "/ 部分", c["部分"], "/ 手册无对应", c["手册无"],
          "; 手册有而台账无列", rc["台账无"], "项, 部分承接", rc["部分"], "项")
    print("冻结阈值未改; 本项非回测, 固定表核对, 回测口径不适用")

if __name__ == "__main__":
    main()
