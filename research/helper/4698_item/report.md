# 4698 isST补数源只读探针（续4694）

| 项 | 内容 |
|---|---|
| 题目 | 4698 isST补数源只读探针（续4694） |
| 日期 | 2026-12-16 |
| 数据 | PAT只读列 research/data/（19项）+本地data-3y文件（output.txt） |
| 口径 | 403/429停不绕过；无可核实源HOLD，不前向填充 |
| 试验数 | 0（审计/量化，非策略扫参） |
| formal_pass | 0 |

## 结果（数字复制自 output.txt）
- PAT get-file research/data status=200，19项无 isST/is_st 点时新文件（名称含st的仅 cache_bkflow_hist.pkl、cache_inst_res.pkl，非ST状态表，未核实其内容含点时isST）。
- 本地 gap_20261215.csv 表头 date,symbol,open,high,low,close,volume_shares,prev_close，无 isST 列；data-3y 无独立ST表。
- 外部源本轮未探（已知403/429风险、无绕过授权），按4694 G1-G6门无可核实候选源。
## 结论
formal_pass=0。无可核实补数源，HOLD，纸面0/30，不前向填充；待新源出现再按G1-G6校验入账。
