# 2259 2254 L1/L2来源降级触发判据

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

可复跑命令：python research/helper/2259_任务/run.py

## 输出（原样）
```
system L1 0000 broken=origin_id,timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0001 broken=origin_id,timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0010 broken=origin_id,timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0011 broken=origin_id,timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0100 broken=origin_id,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0101 broken=origin_id,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0110 broken=origin_id,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 0111 broken=origin_id DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1000 broken=timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1001 broken=timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1010 broken=timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1011 broken=timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1100 broken=hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1101 broken=hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1110 broken=signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
system L1 1111 broken=- ACCEPTED_L1
exchange L1 0000 broken=origin_id,timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0001 broken=origin_id,timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0010 broken=origin_id,timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0011 broken=origin_id,timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0100 broken=origin_id,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0101 broken=origin_id,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0110 broken=origin_id,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 0111 broken=origin_id DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1000 broken=timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1001 broken=timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1010 broken=timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1011 broken=timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1100 broken=hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1101 broken=hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1110 broken=signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
exchange L1 1111 broken=- ACCEPTED_L1
signed_log L2 0000 broken=origin_id,timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0001 broken=origin_id,timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0010 broken=origin_id,timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0011 broken=origin_id,timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0100 broken=origin_id,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0101 broken=origin_id,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0110 broken=origin_id,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 0111 broken=origin_id DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1000 broken=timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1001 broken=timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1010 broken=timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1011 broken=timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1100 broken=hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1101 broken=hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1110 broken=signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
signed_log L2 1111 broken=- ACCEPTED_L2
manual_claim L3 0000 broken=origin_id,timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0001 broken=origin_id,timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0010 broken=origin_id,timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0011 broken=origin_id,timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0100 broken=origin_id,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0101 broken=origin_id,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0110 broken=origin_id,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 0111 broken=origin_id DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1000 broken=timestamp,hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1001 broken=timestamp,hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1010 broken=timestamp,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1011 broken=timestamp DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1100 broken=hash_link,signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1101 broken=hash_link DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1110 broken=signer DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
manual_claim L3 1111 broken=- DOWNGRADED_MANUAL_CLAIM_NOT_ACCEPTED_KEEP_UNLANDED
('system', '1111', '08:30:01', True) LATE_NOT_ACCEPTED_KEEP_UNLANDED
('signed_log', '1111', '08:30:00', False) KEEP_UNLANDED_UNVERIFIED
('exchange', '1111', '08:30:00', True) ACCEPTED_L1
checks 7 / 7
conclusion: L1/L2四环(origin_id/timestamp/hash_link/signer)任一断裂即降至manual_claim不采信维持未落地;仅三源整链且<=08:30:00且已核实才采信,真实证据未核实按未落地、不下单。
```
说明：真实签字/验收/证据当前未核实，一律按缺位 fail-closed；不改代码、不下单、不扫阈值、不换分半方式。无策略过线候选，不触发分半门槛。
