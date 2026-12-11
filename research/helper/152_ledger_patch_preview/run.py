#!/usr/bin/env python3
"""152 ledger patch preview: deterministic column-definition table.

Non-backtest. Reads no market data, changes no frozen threshold and no
existing file. Definitions are a preview only, effective only if approved.
"""
# (manual_gap_149, proposed_columns[(name,type,required,source_timing,rule)])
GROUPS = [
 ("1 signal_date（主键一半）",
  [("signal_date","date (YYYY-MM-DD)","信号行必填；纯日汇总行留空","09:20前候选冻结（W4）/前一交易日15:30后生成（冷门）","与 signal_code+discrimination_id 组成主键；不得用记录日 date 冒充")]),
 ("2 入选依据",
  [("selection_basis","string（枚举前缀+自由文本）","信号行必填","候选冻结时（09:20前/15:30后）","记实际触发条件原文要点；枚举词表未核实，待批准时定版，不事后改写")]),
 ("3 昨收 prev_close",
  [("prev_close","decimal >0","竞价判定行必填","09:25快照随附（T-1收盘）","竞价比率分母；缺失则比率留空标未核实，不用开盘价反推")]),
 ("4 竞价涨幅",
  [("auction_change_pct","decimal（小数，如-0.035）","有竞价价时必填","09:26判定前派生","=auction_snapshot_0925/prev_close-1，脚本派生不手填；与 auction_ratio 互校")]),
 ("5 快照时点",
  [("snapshot_time","timestamp (Asia/Shanghai)","竞价行必填","09:25采集实际时刻","记实际抓取时刻非名义09:25；错过窗口据实记，不回填伪造")]),
 ("6 数据来源/工作流口径",
  [("data_source","string（枚举）","竞价行必填","09:25采集时","记工作流/文件口径原文；两条9:30工作流以哪条为准未核实，批准/确认前据实记实际来源，不择优改数")]),
 ("7 开盘代理标注",
  [("is_open_proxy","bool 0/1","竞价/判定行必填，默认0","09:26判定及开盘后回填","1=开盘价代理、非真实9:25竞价；代理行不得计入96真实快照天数")]),
 ("8 覆盖率（应覆盖/实覆盖/缺失清单）",
  [("coverage_expected_count","int >=0","每日快照汇总行必填","09:25采集后","应覆盖候选数"),
   ("coverage_covered_count","int >=0","每日快照汇总行必填","09:25采集后","实覆盖数；校验 <=coverage_expected_count"),
   ("coverage_missing_codes","string（代码清单，分号分隔）","缺失>0时必填","09:25采集后","逐只列明；清单个数应=应覆盖-实覆盖")]),
 ("9 运行日志（输入路径/行数/报错数）",
  [("run_input_path","string","每条记录器产出行必填","各记录器运行时","输入文件路径+信号日/快照时点；区分候选0只与没跑"),
   ("run_input_rows","int >=0","每条记录器产出行必填","各记录器运行时","输入行数"),
   ("run_error_count","int >=0","每条记录器产出行必填","各记录器运行时","报错数；>0 时失败详情入 notes/失败记录，不覆盖原记录")]),
 ("10 记录器 id（63/64/120）",
  [("recorder_id","enum {63,64,120}","全部行必填","行生成时","标明产出记录器；94首日不接入，不填94")]),
 ("11 exit_date/exit_price",
  [("exit_date","date (YYYY-MM-DD)","到期回填行必填；未到期留空","15:30后到期回填/次日收盘回填","实际离场日；未到期留空不填0"),
   ("exit_price","decimal >0","到期回填行必填；未到期留空","同 exit_date","实际离场价；与 fill_price+cost_assumption 复算 net_return_after_0p5pct")]),
 ("12 在持到期日",
  [("holding_due_date","date (YYYY-MM-DD)","在持行必填","信号/入场登记时","计划到期日，与实际 exit_date 分列；提前/延迟离场差由此可见")]),
 ("13 累计胜率",
  [("cumulative_win_rate","decimal [0,1]","15:30汇总行必填（已平仓>0时）；否则留空","15:30后回填汇总","派生值不手填；无已平仓留空不填0"),
   ("closed_trade_count","int >=0","15:30汇总行必填","15:30后回填汇总","累计胜率分母（13项的必要子列，无此列胜率不可审计）")]),
]

# 附带：149「部分承接」2项 + fill_price 口径（不在13项内，单独批准）
EXTRA = [
 ("band_decision_0926","enum {in_band,out_band,no_auction,proxy_only}","92判定行必填","09:26","09:26判定结果枚举（149部分承接）；proxy_only 不得冒充真实竞价判定"),
 ("fill_price_basis","enum {auction,open,close,other}","fill_price 非空时必填","成交登记时","fill_price 取价口径（149部分项）；other 须在 notes 说明"),
 ("failure_link","enum {candidate,auction_snapshot,expiry_backfill,none}","失败行必填；无失败填 none","失败发生时","失败记录结构字段（149部分承接）：链路；详情仍按139模板入 notes"),
]

FROZEN_UNCHANGED = [
 "92: 开盘带[0.96,0.97]、rp60<=0.5、持1日、扣0.5%、满50笔净均值<0.005退役/>=0.01且周t>2维持观察",
 "94: 仅剔总质押>30%一格、扣0.5%、双样本外回撤不劣且终值差>=0才列排雷候选",
 "96: 真实9:25快照满20交易日一次性判定、5万/20万两档、不满足成本上调至实测95分位、平衡成本<1%降级",
 "99: 62规则冻结纸面3个月、累计净收益<=0或候选枯竭日占比>=50%降级",
]

def main():
    assert len(GROUPS) == 13, len(GROUPS)
    cols = [c for _, cs in GROUPS for c in cs]
    names = [c[0] for c in cols] + [e[0] for e in EXTRA] + ["auction_ratio"]
    assert len(names) == len(set(names)), "duplicate proposed column"
    print("152_ledger_patch_preview")
    print("nature=patch_preview_non_backtest; original_files_changed=0; frozen_thresholds_changed=0; effective_only_if_approved=1")
    print(f"manual_gap_groups={len(GROUPS)} proposed_new_columns_for_13={len(cols)} extra_partial_columns={len(EXTRA)} open_ratio_split_new_columns=1")
    print(f"ledger_columns_before=20 ledger_columns_after_if_approved={20+len(cols)+len(EXTRA)+1}")
    print()
    print("| 149缺口 | 建议新增列 | 类型 | 必填 | 来源时点 | 口径/校验 |")
    print("|---|---|---|---|---|---|")
    for gap, cs in GROUPS:
        for name, typ, req, timing, rule in cs:
            print(f"| {gap} | {name} | {typ} | {req} | {timing} | {rule} |")
    print()
    print("extra_partial_149_not_in_13:")
    for name, typ, req, timing, rule in EXTRA:
        print(f"- {name} | {typ} | {req} | {timing} | {rule}")
    print()
    print("open_ratio_correction_preview:")
    print("- before_127: open_ratio=开盘价/前收, 92须落在[0.96,0.97]")
    print("- before_139: 09:26判定=竞价价/昨收落入96-97%带, 开盘价只能作代理并标注、不得冒充竞价价")
    print("- conflict: 同列异义, 分子(开盘价vs竞价价)与判定时点(开盘后vs09:26)均不一致")
    print("- preview: 新增 auction_ratio=auction_snapshot_0925/prev_close (decimal, 09:26派生, 竞价判定行必填); open_ratio 保留127原义=开盘价/前收 (开盘后回填, 审计列)")
    print("- decision_needed: 批准时须二选一写明92判定分子: (i)竞价价(139口径, 推荐, 09:26可执行判定) 或 (ii)开盘价(127字面, 09:26仅预判、开盘后终判且139措辞须另行修订)")
    print("- before_approval: 双记 auction_ratio 与 open_ratio 原始分子, 判定口径未定行标未核实, 禁止事后择优; 带宽[0.96,0.97]本身不变")
    print()
    print("frozen_thresholds_unchanged:")
    for f in FROZEN_UNCHANGED:
        print(f"- {f}")
    print("migration_if_approved: 只在原20列后追加新列, 不改名/不删列/不重排; 旧行新列留空; validate.py 与模板同步更新须另行批准后执行; 本预览不改127/139/149原文件")
    print("conclusion: 13项缺口建议19列承接(+附带3列+auction_ratio1列), open_ratio拆列消歧, 全部待批准才生效, 冻结阈值未改, 无过线候选")

if __name__ == "__main__":
    main()
