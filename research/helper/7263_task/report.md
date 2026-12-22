# 7263 结算步补丁（settle.py 就绪待 17:40 写者接入，真实账本未触碰）

| 项 | 结果 |
|---|---|
| 快照时点 | 2026-12-22 23:11 CST（output.txt 同轮复算） |
| 决策问题 | 7262 已判根因：formal_append.py 无结算逻辑、等待不自愈，12-23 17:40 前必须补结算步。本项交付可直接接入的结算脚本并在账本副本上验收，17:40 写者只需调用，不必临场写代码 |
| 交付 | settle.py（独立脚本，默认 dry-run，--apply 才写）+ run.py（验收）+ output.txt + INTEGRATION.md（接入顺序） |
| 口径 | 冻结规格 paper-shadow/SPEC.md#62：T 信号、T+1 收盘买、持 10 日收盘卖、成本 0.5%；行偏移与 shadow_ledger.py 一致（入场=该股信号行+1、离场=信号行+11，停牌无行跳过）；net_ret=exit/entry-1-0.005 |
| 状态转移 | pending_entry→open（填 entry_date/entry_price）→closed（填 exit_date/exit_price/net_ret）；只改六个结算字段；已填字段永不覆盖；缺行 HOLD 原样保留并打印，不顶替、不补造；非 62 行跳过（548/632 入场口径不同，另行结算） |
| 副本验收 | 真实账本 33 行副本：entry_filled_now=18（全为 2026-12-22 收盘、逐腿价与主文件一致）、open=18、pending_entry=15（12-22 信号 waiting_entry）、waiting_exit=18、hold=0、inconsistent=0；非结算字段零变化；第二遍零变化（幂等） |
| 合成验收 | 信号 2026-12-01 的 000001 腿正确 closed（入场 12-02@12.11、离场 12-16@11.85、net_ret=-0.026470）；不存在代码 999999 腿 HOLD 保持 pending_entry；548 行跳过；合成第二遍幂等 |
| 真实账本 | 未触碰，sha256 64e8619729c1… 前后一致；本项不代填、不改账，落账仍归 17:40 单写者 |
| 接入验收（12-23 17:40） | 写者按 INTEGRATION.md 顺序跑 settle --apply 后应见 entry_filled=18/open=18（12-22 信号 15 条同日入场则 open 增至 33、pending=0，以当日主文件 maxdate=12-23 为前提，未核实）；重跑 changed_rows=0 |
| 旧未勾 | 11 项（3/5/17/39/41/51 数据阻塞，92/94/96/99 样本积累，100 周期）条件未到，不动 |
| 结论 | 结算补丁就绪且验收全过，formal_pass=0，无过线候选；队列继续暂停无新输入复查，待 12-23 17:40 写者接入落账后验收 |
