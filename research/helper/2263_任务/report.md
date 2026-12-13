# 2263 2258下一轮重判输入清单构成判据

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

可复跑命令：python research/helper/2263_任务/run.py

## 输出（原样）
```
L1_T4签字时戳 missing_drop=research/helper/2263_任务/missing_1
L2_C5验收独立性 missing_drop=research/helper/2263_任务/missing_2
L3_v3明示定版 missing_drop=research/helper/2263_任务/missing_3
L4_B1-B8检测证据 missing_drop=research/helper/2263_任务/missing_4
0000 missing=L1_T4签字时戳,L2_C5验收独立性,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0001 missing=L1_T4签字时戳,L2_C5验收独立性,L3_v3明示定版 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0010 missing=L1_T4签字时戳,L2_C5验收独立性,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0011 missing=L1_T4签字时戳,L2_C5验收独立性 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0100 missing=L1_T4签字时戳,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0101 missing=L1_T4签字时戳,L3_v3明示定版 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0110 missing=L1_T4签字时戳,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
0111 missing=L1_T4签字时戳 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1000 missing=L2_C5验收独立性,L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1001 missing=L2_C5验收独立性,L3_v3明示定版 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1010 missing=L2_C5验收独立性,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1011 missing=L2_C5验收独立性 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1100 missing=L3_v3明示定版,L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1101 missing=L3_v3明示定版 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1110 missing=L4_B1-B8检测证据 KEEP_NO_GO_STOP_MISSING_NOT_TRIGGERED
1111 missing=- REJUDGE_TRIGGERED_NOT_AUTO_GO
('1111', False, True) KEEP_NO_GO_STOP_NO_FROZEN_HASH_NOT_TRIGGERED
('1111', True, False) KEEP_NO_GO_STOP_UNVERIFIED_NOT_TRIGGERED
checks 6 / 6
conclusion: 下一轮输入清单四项逐项+冻结哈希齐备且已核实才触发重判,任一缺项/无冻结哈希/未核实不触发维持NO_GO+STOP,全清仅重判不自动GO、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
