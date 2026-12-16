# 4944 候选逐笔台账模式与可得性审计（续4932）

机制先行：牛熊震荡三段重算的最小输入是逐笔台账（入场日定状态、逐笔净收益做段内统计）；本项只定字段并审计 62/548/632/W4 本地脚本能否导出，不跑回测、不造三段数字。

台账字段定版：`candidate_id, code, signal_date, entry_date, entry_price, exit_date, exit_price, net_ret, status_label`；三段附加（4932 预注册）：`gross_ret, cost_rate, slot_weight, isST_entry, sealed_entry`。状态标签枚举建议 `closed/sealed_unfilled/deferred_exit/suspended/paper_open`（各脚本现有标签未核实统一）。

| P2 固定表 | 内容 |
|---|---|
| 样本 | 文件系统审计：4 候选 + 4927 纸面跟踪，共核 15 个文件，全部存在、0 缺失（output.txt） |
| 区间 | 不适用：未跑回测；各脚本历史区间未核实（本项不复述终值） |
| 宇宙/ST/退市 | 不适用/HOLD：重算时须主板、含退市、点时 isST 缺失 fail-closed，台账须带 isST_entry；四脚本字段关键词中 isST_entry/sealed_entry 计数均为 0，须导出层补齐 |
| 入离场 | 字段已定（signal/entry/exit 日期与价格）；现有可导样例：62 candidates.csv 2 数据行（25 列表头，含 signal_date/entry_date/entry_price/sell_date，缺 exit_price/net_ret/status_label）；548b events.csv 153 数据行（表头 date,sym,gap,open,amt_approx,defer_days,r，缺 signal_date/exit_date/exit_price，r 是否净收益未核实） |
| 成本 0.25/0.5/1% | 不适用：无统一逐笔 net_ret，三档不可重算，未核实；cost_rate 字段四脚本计数均为 0 |
| 终值中位 p10 p90 | 不适用：审计项，无终值；formal_pass=0 |
| 回撤 | 不适用，未核实 |
| 两段 | 不适用：待台账齐备后按 4932 预注册（入场前 r60 分牛/熊/震荡）跑 |
| 逐年 | 不适用 |
| 周 t | 不适用：无逐笔/逐周收益 |
| 对照差 t | 不适用：对照组（主板等权+同期随机）待台账后构造 |
| 滚动 OOS | 不适用：无拟合对象 |
| 结论一句 | 62/548 有部分 CSV 样例（2 行/153 行）但字段不齐，632/W4 只有汇总 JSON（548/632 JSON keys 均为 funnel/grids/split_half）与脚本内计算、无逐笔导出文件，三段重算仍 HOLD，先按定版 schema 给四脚本加导出层；formal_pass=0 |

## 逐候选可得性（数字出自 output.txt）

- **62**：run.py 289 行，含 to_csv×2/json.dump×1，字段词 signal_date 14/entry_date 32/entry_price 4/net_ret 5；candidates.csv 2 数据行可映射 code/signal_date/entry_date/entry_price，缺 exit_price/net_ret/status_label 与附加五字段。判定：部分可导（纸面首批），历史全期逐笔未核实存在。
- **548**：脚本 186 行，仅 json.dump×2，汇总 JSON keys=funnel/grids/split_half，无逐笔容器导出；548b 审计 events.csv 153 数据行是最近的逐笔样例，缺 signal/exit 两列与状态标签。判定：改导出层可导（事件循环在脚本内，未核实逐笔变量完整性）。
- **632**：脚本 193 行，json.dump×3，汇总 JSON 同为 funnel/grids/split_half，无 events CSV。判定：不可直接导，缺逐笔导出，须加导出层后重跑（重跑须守原预注册、不扫参）。
- **W4**：29_waylon_dig.py 415 行 json.dump×4；116_w4_exec run 392 行 json.dump×9，报告含「逐笔」×3，但本地无逐笔 CSV/JSON 文件核到。判定：不可直接导，缺导出文件，须加导出层。
- **4927 纸面跟踪**：run.py 含 ledger×10，纸面台账模式可作 status_label/paper_open 参考；历史台账与纸面台账不可混用。

## 缺口与下一步（备料清单）

1. 四脚本统一加导出层：逐笔写定版 9 字段 + 附加 5 字段，status_label 用定版枚举，sealed_entry/isST_entry 点时填写、缺失 fail-closed 标 HOLD 不填假值。
2. 548b events.csv 的 `r` 口径（毛/净、成本档）未核实，导出时须显式写 gross_ret/cost_rate/net_ret 三列，支撑 0.25/0.5/1% 三档重算。
3. 台账齐备后按 4932 预注册跑牛/熊/震荡三段（入场前 r60 ±10% 分档、周等权 t、两段、对照组）；过线判定仍须代码末位奇偶分半、两半各五线，否则 formal_pass=0。
4. 试验数：审计 15 文件、导出关键词 8 类、字段关键词 14 类；新策略参数 0。未核实：各脚本逐笔变量完整性、历史全期台账行数、r 口径。
