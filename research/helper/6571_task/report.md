# 6571 632增持公告备账模板落盘

## 机制
中标后31-365日内增持计划×低位冷票重定价；按6563清单落632披露清单模板并合成校验，只备模板不接源不跑收益。632引用终值1.5274x、35笔、纸面0/30，非十日翻倍选股器。

## 模板（版本号 `632-increase-template-v1`，首列入账本表头）
表头：`template_version,code,bid_pub_date,increase_plan_pub_date,signal_date,interval_days,is_revision,original_pub_date,revision_pub_date,revision_seq`
去重键：`code+bid_pub_date+increase_plan_pub_date`（6563 632-A4）；同键重复只记一次留痕，内容冲突整键剔除不计数。
信号日规则：信号日=增持计划公告日（632-A5），不用中标日/实施日冒充；盘后次日可记、时点不可区分保守次日（6563 PREP-4）。
间隔校验：`interval_days = increase_plan_pub_date - bid_pub_date`，须 31≤间隔≤365，界外拒绝不计数；信号日须等于增持计划公告日。
未核实：低位冷票判定字段衔接（632-A8）、PIT isST（632-A9缺口22336行fail-closed）、公告源字段源端有无、真实交易日历衔接；不得据模板单独计数。

## P2固定表（13列，本项不跑收益）
| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
| 0笔/0周（合成校验） | 未核实（不跑收益） | 主板；PIT isST缺口22336行fail-closed，退市口径未核实 | 无入场/离场 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 632备账模板落盘合成校验全过未接源，formal_pass=0 |
可复跑命令：`python research/helper/6571_task/run.py`

## output.txt（实跑，exit=0）
```
ACCEPT间隔31
ACCEPT间隔365
REJECT间隔30界外
REJECT间隔366界外
REJECT冒充信号日
[PASS] 去重键code+中标日+增持日重复只记一次
6571 632备账模板合成校验 6/6，未接源未跑收益纸面0/30
formal_pass=0
```
结论：632备账模板落盘合成校验全过未接源，formal_pass=0，不报过线、不动真钱。
