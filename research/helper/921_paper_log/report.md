# 921 冷门池v2 纸面跟踪日志（模板+示例行，trials=0，不选股不立规则）

| P2固定表 | 值 |
|---|---|
| 样本数 | 不适用（建日志非回测）；模板26列，示例行1行（最近信号日2026-12-08，pool=1） |
| 区间 | 面板2020-09-28～2026-12-08（1500×3446）；2026-12-09起未核实（任务称12-10/11未核实） |
| 宇宙ST/退市 | 主板面板3446；elig逐日point-in-time isST排除、价≥3、上市≥120日等（913/902口径原样）；退市股保留完整性未核实 |
| 入场离场 | 纸面假设：信号日D 09:32记录、D+1开盘价假设成交、计划离场=成交后第10个交易日；引擎回测口径为D收盘入场持10日，两者差未核实，日志ret按纸面假设价算并标注 |
| 成本三列 | 不适用（未回测）；日志cost_assumed字段预填0.005（往返0.5%，913中列），ret_net=ret_gross−cost_assumed |
| 终值中位p10p90 | 不适用（本项不复算；锚引913：0.5%成本中位2.5349、p10=2.1854、p90=2.9467、每seed中位675笔） |
| 最大回撤 | 不适用（引913中位曲线-0.1956，未复算） |
| 两段 | 不适用 |
| 逐年 | 不适用 |
| 按周t | 不适用 |
| 对照组及差值t | 不适用 |
| 滚动样本外 | 不适用（本日志即为前向纸面样本外记录工具，尚无累计数据） |
| 结论一句 | 纸面日志模板（26列，双记门时点+eps占位）与最近信号日2026-12-08示例行（pool=1，sz001234，次日开盘价未核实）已交付，875未定版（门时点/eps过滤）定版前rules_version标DRAFT，不下单、无过线候选。 |

复现命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-1907/921/run.py`（数据目录由`W4_DATA_DIR`指定，默认`~/workspace/18w-work`；生成同目录`paper_log_template.csv`+`paper_log_example.csv`，stdout即`output.txt`）

## ⚠️ 未定版问题（875，首记前须定版）

- 875核查：`frozen_rules.json`与62定稿在**门时点**（信号日vs入场日）与**eps过滤**（epsTTM<0是否剔除）2处不一致；877已交定版草案（提案信号日门+含eps过滤+影子记录，DRAFT_NOT_RATIFIED），待确认后12-14首记前定版。
- 本模板按**913引擎口径**（门`above[t]`同日收盘、elig无eps过滤）并做影子双记：`gate_above_prev`（09:32时已知）与`gate_above_engine`（信号日收盘后回填）同行并存，`eps_ttm`占位写未核实，`rules_version=913引擎口径_DRAFT未定版`。定版后无论选哪一口径，历史行可回溯判定，不必改表结构。
- **示例行本身即实证门时点影响**：2026-12-08 `gate_above_prev=False`（09:32按前日门=关，不发信号）而`gate_above_engine=True`（913口径=开，pool=1）。定版前该行只能标EXAMPLE，不得当正式信号累计。

## 模板字段（paper_log_template.csv，26列，一行=一笔纸面仓位）

| 列 | 含义/填法 |
|---|---|
| record_id / row_type | 唯一键（正式行建议`信号日-sym`）；row_type=EXAMPLE_非实盘／SIGNAL／NO_SIGNAL_DAY（无信号日也记一行占位，sym留空，防漏记） |
| signal_date / record_time / data_through | 信号日D／固定09:32／数据截止=D-1收盘 |
| gate_above_prev / gate_above_engine | 门双记（见上）；engine列D收盘后回填，09:32先留空 |
| pool_n_provisional_0932 / pool_n_engine | 09:32暂定池数（mask[D-1]&elig[D-1]）／D收盘后913口径池数（mask[D-1]&traded[D]&~luS[D]&elig[D]，未剔已持有） |
| free_slots_before / slot_id | 入场前空槽数（8槽制）／本行槽位1-8 |
| sym / pick_method | 代码／选法（pool≤空槽全取；pool>空槽随机抽取须记seed，如`rng_seed=YYYYMMDD`，保证可复现） |
| eps_ttm | 未定版占位，定版含eps过滤后填值 |
| signal_close_prev | D-1收盘价（参考锚） |
| assumed_exec_date / assumed_exec_open / exec_status | D+1交易日／其开盘价（纸面成交假设价）／假设成交或未核实（如一字涨停不可成交须标注，规则未定版前只记录不改判） |
| planned_exit_date / exit_price | 成交后第10个交易日／离场价（封跌停/停牌顺延时改实际日并在notes说明，仿引擎顺延口径） |
| ret_gross / cost_assumed / ret_net | exit/exec_open−1／0.005／ret_gross−cost_assumed |
| status / rules_version / notes | open/closed/EXAMPLE_open／口径版本（定版后换正式版本号，旧行不改）／自由备注 |

## 示例行（paper_log_example.csv，真实运行生成，非实盘）

最近10个面板交易日漏斗：2026-11-25～12-02门关（mask前日候选0-5只），12-03门开pool=2，12-04/12-07门关，**12-08门开pool=1**（sz001234，信号前日收盘19.30，provisional池数1）。示例假设8槽全空（实际空槽/在持未核实），pool全取1行；次日（面板外）开盘成交假设价**未核实**，计划离场日未核实，ret留空待数据落地回填。面板止2026-12-08，其后交易日（含12-10/11）未核实，不编数。

## 每日09:32记录流程

1. **09:32（信号日D）**：用D-1收盘数据算mask[D-1]与gate_above_prev、provisional池数；查在持仓位得free_slots_before；门/池/空槽任一不满足→记一行NO_SIGNAL_DAY（写明原因：门关/pool=0/无空槽），满足→按pick_method选股逐笔建行（status=open，exec列留空）。定版前门判定用哪一时点未定：双记两列，正式信号判定待定版，影子行照记。
2. **D收盘后**：回填gate_above_engine、pool_n_engine；与09:32暂定不一致在notes标注（不删行、不改判，留作定版后审计）。
3. **D+1开盘后**：回填assumed_exec_date/open与exec_status；一字涨停/停牌等不可成交情形只标注未核实/不可成交，不临时改规则。
4. **离场日**：planned_exit_date到齐后填exit_price（顺延改实际日+notes）、ret三列、status=closed。
5. **累计表**：正式启用后累计CSV放`research/helper/921_paper_log/`（本项只交模板与示例，协调者统一推送；本地文件在交付目录）。每行只追加/回填本行字段，历史行不重写；rules_version变更只影响新行。
6. **红线**：paper only不下单；数字无数据写未核实；不推令牌/密码/邮件/持仓。

## 局限

- 纸面次日开盘假设≠引擎信号日收盘入场（锚2.5349为后者口径），两口径收益差未核实，累计ret不可直接与锚对比。
- 示例行空槽假设全空、选法pool全取，均非正式运行状态；正式首记前须完成875定版（门时点+eps）并确认在持仓位基线。
- 滑点未核实；cost_assumed仅0.5%往返假设。
