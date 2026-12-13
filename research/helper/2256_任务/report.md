# 2256 2251明示照发回执判据

| 项 | 值 |
|---|---|
| 样本数（笔数／独立周数） | 判据枚举 2^3 齐缺组合＋迟发/不符 3 例（见 output.txt）／不适用，未核实真实事件 |
| 区间 | 2026-12-14 09:00 照发回执判据 |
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
| 结论一句 | 见 output.txt conclusion；三证据缺一视为未照发，维持 fail-closed |

可复跑命令：python research/helper/2256_任务/run.py

## 输出（原样）
```
ts=1 hash=1 rcpt=1 SENT_AS_INSTRUCTED_FAIL_CLOSED
ts=1 hash=1 rcpt=0 NOT_SENT_FAIL_CLOSED
ts=1 hash=0 rcpt=1 NOT_SENT_FAIL_CLOSED
ts=1 hash=0 rcpt=0 NOT_SENT_FAIL_CLOSED
ts=0 hash=1 rcpt=1 NOT_SENT_FAIL_CLOSED
ts=0 hash=1 rcpt=0 NOT_SENT_FAIL_CLOSED
ts=0 hash=0 rcpt=1 NOT_SENT_FAIL_CLOSED
ts=0 hash=0 rcpt=0 NOT_SENT_FAIL_CLOSED
late_ts_09:00:01 NOT_SENT_FAIL_CLOSED
hash_mismatch NOT_SENT_FAIL_CLOSED
rcpt_mismatch NOT_SENT_FAIL_CLOSED
checks 6 / 6
conclusion: 09:00照发回执须时戳（≤09:00:00）、原文哈希、接收人三证据齐备且相符，缺一/迟发/不符视为未照发维持fail-closed，只判据不下单。
```
说明：三证据位为照发回执时戳（≤09:00:00）、明示原文哈希（与2251冻结原文一致）、接收人（与指定接收人一致）；真实回执时戳/哈希/接收人当前未核实，一律按缺位 fail-closed，缺一、迟发或不符均视为未照发；即使三证据齐备也仅判照发成立、仍 fail-closed，不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
