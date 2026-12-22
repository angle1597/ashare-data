# 7263 接入说明（给 17:40 单写者）

顺序（同一写者、串行，勿并行改账）：
1. gap-fill 补齐当日三字段后，先跑 formal_append.py <date> --apply 追加当日信号；
2. 再跑 settle.py --apply 结算全部存量腿（入场/离场/状态转移）；
3. 打印 SETTLE 行入日志：entry_filled_now/closed_now/waiting_entry/waiting_exit/hold/inconsistent；
4. hold>0 或 inconsistent>0 只记录不手工改账，下一轮 HELPER 核查；
5. 幂等：同日重跑 changed_rows 应为 0，非 0 即异常停写并记录。

注意：settle.py 只结算 62 行；548/632 出现正式腿时须按各自冻结口径另加结算分支，
不得套用 62 的 T+1/持10日。真实账本路径与主文件路径为脚本默认值，可用
--ledger/--daily 覆盖。首次接入前先不带 --apply 干跑一遍核对计数。
