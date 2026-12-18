# 6569_task 本批汇总

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6565-6568四项（非交易样本） | 2026-12-18 11:07-11:11 | 见各子项 | 不适用（汇总） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 四项全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新 |

可复跑命令: `python3 run.py`（只打印汇总计数，来源为各子项已核实结论）

- 6565 aucseries修复实施前检查表C01-C09冻结改动仅common.py两处加可选6场景复跑dates只增不减回滚revert授权门合成全PASS未改源码，formal_pass=0。
- 6566 评分榜12-21首采执行包七场景合成演练7/7 PASS真账本未碰不采集不真落，formal_pass=0。
- 6567 isST解封首日合成演练PASS仅次一信号日起计数gap首日回填贡献0 REJECT/STOP维持HOLD真源不存在，formal_pass=0。
- 6568 548四月窗备账模板落盘合成校验8/8未接源未跑收益纸面0/30，formal_pass=0。

无新过线候选；62/548/632 纸面 HOLD 0/30，W4 判别 0/50，96项积累 1/20。DAILY_2026-12-18 已更新，续写 6570-6574 已入 HELPER_TODO。

## output.txt

```
6565|checked|aucseries修复实施前检查表C01-C09冻结改动仅common.py两处加可选6场景复跑dates只增不减回滚revert授权门合成全PASS未改源码|formal_pass=0
6566|checked|评分榜12-21首采执行包七场景合成演练7/7 PASS真账本未碰不采集不真落|formal_pass=0
6567|checked|isST解封首日合成演练PASS仅次一信号日起计数gap首日回填贡献0 REJECT/STOP维持HOLD真源不存在|formal_pass=0
6568|checked|548四月窗备账模板落盘合成校验8/8未接源未跑收益纸面0/30|formal_pass=0
new_pass_candidate=none formal_pass_all=0
paper_hold=62/548/632 0/30
formal_pass=0
```
