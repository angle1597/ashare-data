# 4779 评分板首采迟到数据处置演练（续4774）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成3例/0周，无交易 | 合成时点；真实台账0行 | 主板、点时isST缺失fail-closed；评分只排除 | 09:25截止/09:27选股 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 迟到整日拒绝、可用0行、paper-empty不替补，formal_pass=0 |

## 结果（抄output.txt）
- board_arrives_0926：榜单09:26到，usable_rows=0，FAIL_CLOSED_WHOLE_DAY_REJECT，paper-empty_no_substitute。
- ledger_backfilled_0928：榜单09:24但台账09:28（09:27选股后）补，usable_rows=0整日拒绝，retroactive_change=0，不得回改已作选股记录。
- on_time_control（合成对照）：09:20/09:24，PASS_EXCLUSION_ONLY，只排除<60不作买信号。
- 记录格式冻结：date,board_ts,ledger_ts,rows_received,rows_usable,reject_reason,pick_action；迟到行仅审计保留。
- 真实：score_ledger_files_found=0，首采窗2026-12-16 09:00-09:25本轮未到。

可复跑：`python3 research/helper/4779_item/run.py`
未核实：真实榜单到达时点与字段。无过线候选，formal_pass=0。
