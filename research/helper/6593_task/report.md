# 6593 静默到期复核结果行格式冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 | 见各线；PIT isST缺口22336行fail-closed（引用） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 静默到期复核行silent-review-v1冻结合成7/7顺延须有据 |

机制=6588到期复核须留痕防顺延无据。复核行格式冻结`silent-review-v1`：字段顺序line,review_at,trigger_present,postponed_to,basis,rule_version；line∈{62,548,632,W4,96,scoreboard}；trigger_present=yes时postponed_to须空（转入该线重开流程）、=no时postponed_to须晚于review_at且basis必填（写明未触发证据）；去重键(line,review_at)重复REJECT；顺延只能按6588表既定步长、不得无据改期。合成7/7。未核实：各线触发均未现、首个到期点96项今日16:45后；只定格式不实查。

可复跑：`python3 run.py`，output.txt为其实跑输出。formal_pass=0，无过线候选，不动真钱。
