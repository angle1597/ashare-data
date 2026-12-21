# 7158 12-21 62首日正式纸面18条待入场预注册核验

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-21 20:11:47 CST（output.txt同刻复算） |
| 正式账本 | 共18条，全部 line=62 / status=pending_entry；548=0/30、632=0/30（账本内无此两线行） |
| 唯一性 | 18条 code 唯一18、leg_id 唯一18，无重复腿 |
| 入场冻结 | entry_kind 全为 T+1_close；entry/exit/net_ret 字段全空，missing/proxy 字段18/18全空，无提前填价 |
| 信号字段 | note 四字段（pct_amt20/pct_r20/pct_off60/close）18/18齐；pct_amt20 max=0.1889、pct_off60 max=0.1995、close min=7.34 |
| 信号日主数据 | 18/18 在主文件2026-12-21行中命中，miss_isST/amount/turnover=0/0/0，isST 全为0，note close 与主文件 close 不一致0只 |
| 旧未勾 | 11项：3/5/17/39/41/51/92/94/96/99/100，条件未到 |
| 过线候选 | 无，formal_pass=0 |

结论：7157 入账的62首日18条正式纸面腿预注册完整——唯一、无重复、信号字段与主数据对回、入场价未提前填；累计18/30但全部 pending_entry、无收益，不构成过线证据。待2026-12-22收盘后按冻结规则落 T+1 入场价再判。纸面only，不动真钱、不下单、不推持仓。

可复跑命令：python research/helper/7158_task/run.py
