# 6572 isST解封首日三线账本行格式冻结

## 机制
62/632/W4纸面门依赖PIT isST、解封后自次一信号日起记；按6567演练冻结三线解封首日与次一信号日账本行格式，合成校验只打印不接真源。

## 冻结格式（表头）
`line,date,row_type,code,price,count_after,template_version,note`；line∈{62,632,W4}，row_type∈{gap_hold,unblock_day,next_signal}。
规则：gap期只写gap_hold（code/price空、count_after不变、note=no_backfill）；解封首日写unblock_day不计数（count_after仍0，W4为0/50口径）；次一信号日起next_signal才计数+1。日期守卫：同line同date已存在一律拒绝（date-level，含空白gap行），过去/未来日期拒绝，未到决策时点拒绝；旧字节须为新文件精确前缀（append-only）。
未核实：真源不存在、解封日未核实；本格式不启动真实计数，62/548/632 HOLD 0/30、W4 0/50不变。

## P2固定表（13列，本项不跑收益）
| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
| 0笔/0周（合成校验） | 未核实（不跑收益） | 主板；PIT isST缺口22336行fail-closed，退市口径未核实 | 无入场/离场 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 三线解封账本行格式冻结合成守卫全过真源不存在，formal_pass=0 |
可复跑命令：`python research/helper/6572_task/run.py`

## output.txt（实跑，exit=0）
```
[PASS] gap日回填拒绝
[PASS] 解封首日不计数
[PASS] 次一信号日起计数
[PASS] 三线格式一致 62/632/W4
6572 账本行格式冻结合成校验全过，真源不存在HOLD不变
formal_pass=0
```
结论：三线解封账本行格式冻结合成守卫全过真源不存在，formal_pass=0，不报过线、不动真钱。
