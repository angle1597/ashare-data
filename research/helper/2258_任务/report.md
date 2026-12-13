# 2258 2253下一轮重判触发判据

| 项 | 值 |
|---|---|
| 样本数（笔数／独立周数） | 判据枚举（见 output.txt）／不适用，未核实真实事件 |
| 区间 | 2026-12-14 开盘前判据 |
| 宇宙与 ST/退市口径 | 不适用（执行判据，非回测） |
| 入场与离场时点 | 不下单 |
| 成本 0.25%/0.5%/1% | 不适用 |
| 终值中位 p10 p90 | 不适用，未核实 |
| 最大回撤 | 不适用 |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组及差值 t | 不适用 |
| 滚动样本外 | 不适用 |
| 结论一句 | 见 output.txt conclusion；正式过线 0，维持 fail-closed / NO_GO+STOP |

可复跑命令：python research/helper/2258_任务/run.py

## 输出（原样）
```
input_list_frozen: L1_T4签字时戳,L2_C5验收独立性,L3_v3明示定版,L4_B1-B8检测证据
0000 missing=L1_T4签字时戳,L2_C5验收独立性,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0001 missing=L1_T4签字时戳,L2_C5验收独立性,L3_v3明示定版 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0010 missing=L1_T4签字时戳,L2_C5验收独立性,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0011 missing=L1_T4签字时戳,L2_C5验收独立性 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0100 missing=L1_T4签字时戳,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0101 missing=L1_T4签字时戳,L3_v3明示定版 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0110 missing=L1_T4签字时戳,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
0111 missing=L1_T4签字时戳 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1000 missing=L2_C5验收独立性,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1001 missing=L2_C5验收独立性,L3_v3明示定版 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1010 missing=L2_C5验收独立性,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1011 missing=L2_C5验收独立性 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1100 missing=L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1101 missing=L3_v3明示定版 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1110 missing=L4_B1-B8检测证据 KEEP_NO_GO_STOP_NOT_TRIGGERED earliest=NONE
1111 missing=- NEXT_ROUND_REJUDGE_NOT_AUTO_GO earliest=NEXT_ROUND_08:30:00_FREEZE
('1111', '08:30:00', True, True) REJUDGE_AT_FREEZE_NOT_AUTO_GO 08:30:00_FREEZE
('1111', '08:30:01', True, True) NEXT_ROUND_REJUDGE_NOT_AUTO_GO NEXT_ROUND_08:30:00_FREEZE
('1111', '08:30:01', False, True) KEEP_NO_GO_STOP_WAIT_INPUT_FREEZE NONE
('1111', '08:30:01', True, False) KEEP_NO_GO_STOP_UNVERIFIED NONE
checks 10 / 10
conclusion: 截止后四线证据齐备且输入清单冻结核实,最早于下一轮08:30冻结时重判;任一线未清/未冻结/未核实维持NO_GO+STOP,全清仅重判不自动GO、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
