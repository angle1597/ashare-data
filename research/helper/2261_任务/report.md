# 2261 2256回执哈希基准冻结判据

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

可复跑命令：python research/helper/2261_任务/run.py

## 输出（原样）
```
00000 missing=baseline_frozen_before_send,generator_recorded,verbatim_match,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00001 missing=baseline_frozen_before_send,generator_recorded,verbatim_match,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00010 missing=baseline_frozen_before_send,generator_recorded,verbatim_match,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00011 missing=baseline_frozen_before_send,generator_recorded,verbatim_match KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00100 missing=baseline_frozen_before_send,generator_recorded,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00101 missing=baseline_frozen_before_send,generator_recorded,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00110 missing=baseline_frozen_before_send,generator_recorded,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
00111 missing=baseline_frozen_before_send,generator_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01000 missing=baseline_frozen_before_send,verbatim_match,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01001 missing=baseline_frozen_before_send,verbatim_match,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01010 missing=baseline_frozen_before_send,verbatim_match,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01011 missing=baseline_frozen_before_send,verbatim_match KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01100 missing=baseline_frozen_before_send,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01101 missing=baseline_frozen_before_send,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01110 missing=baseline_frozen_before_send,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
01111 missing=baseline_frozen_before_send KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10000 missing=generator_recorded,verbatim_match,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10001 missing=generator_recorded,verbatim_match,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10010 missing=generator_recorded,verbatim_match,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10011 missing=generator_recorded,verbatim_match KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10100 missing=generator_recorded,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10101 missing=generator_recorded,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10110 missing=generator_recorded,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
10111 missing=generator_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11000 missing=verbatim_match,receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11001 missing=verbatim_match,receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11010 missing=verbatim_match,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11011 missing=verbatim_match KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11100 missing=receipt_ts_le_0900,recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11101 missing=receipt_ts_le_0900 KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11110 missing=recipient_recorded KEEP_FAIL_CLOSED_RECEIPT_NOT_ACCEPTED
11111 missing=- RECEIPT_ACCEPTED_NOT_AUTO_GO
('11111', False) KEEP_FAIL_CLOSED_UNVERIFIED
checks 6 / 6
conclusion: 哈希基准须照发前冻结且生成人/逐字相符/回执<=09:00:00/接收人五门齐备回执才采信,基准未冻结或任一缺失维持fail-closed,真实回执未核实按不采信、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
