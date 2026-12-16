# 4954 62 历史逐笔导出补齐（续 4948）

机制一句：62 是 8 槽×30 种子随机抽选模拟，`ntr=675` 是 30 条路径成交数的中位数而非一条唯一台账，本项在隔离副本完整复跑冻结脚本导出 30 种子全量逐笔并与汇总对账，不改规则、不调参。

| P2 固定表 | 内容 |
|---|---|
| 样本 | 导出 `ledger_62_full_30seeds.csv` 20245 行 = 30 种子已平仓成交合计；各种子 670–679 笔、中位 675.0、恰 675 笔的种子 10 个（3,5,7,10,12,13,20,24,25,27）（output.txt） |
| 区间 | 面板 2020-09-28..2026-12-09（T=1501、N=3446）；台账 signal 2021-03-30..2026-09-22、入场 2021-03-31..2026-09-23、离场 2021-04-15..2026-10-15 |
| 宇宙/ST/退市 | 冻结脚本原口径未改（主板、点时 isST 等在原脚本内）；本项不重筛，附加 isST/sealed 字段未导 |
| 入离场 | signal 后 1 交易日收盘入场（lag1），入场+10 交易日收盘离场、跌停封死/未交易顺延；status：closed 20177、deferred_exit 68、forced_end 0、期末未平仓 0；entry/exit_price 为前填收盘价 Cf，net_ret=gross_r−0.005，gross_r=P[exit]/P[entry]−1 |
| 成本 0.25/0.5/1% | 终值中位 3.119/2.535/1.676（与原 json 全等）；30 种子合并逐笔 net mean 0.016/0.0135/0.0085、med 0.0049/0.0024/−0.0026、hit 0.5308/0.518/0.474（描述值，json 无逐笔均值可对） |
| 终值中位 p10 p90 | 0.5% 成本：med 2.535、p10 2.185、p90 2.947、cagr 0.171（隔离复跑与原 json 全等，仅复现冻结汇总、不作过线判定）；formal_pass=0 |
| 回撤 | mdd_med −0.216（0.5% 成本，与原 json 全等） |
| 两段 | 2021-23 med 1.175、ntr 中位 330；2024-26 med 2.247、ntr 中位 344（均与原 json 全等） |
| 逐年 | 2021–2026 中位年收益 −0.009/0.092/0.078/0.22/0.618/0.095（0.5% 成本，与原 json 全等） |
| 周 t | n_weeks 303、mean_wk_excess 0.0017、t 1.11、p 0.2694（与原 json 全等） |
| 对照差 t | 随机对照 med 0.885（0.5%）、ntr 中位 815；选择贡献 1.650；对照差 t 未核实（原脚本未算） |
| 滚动 OOS | 不适用：本项只导出与对账，无拟合、无新参数（新策略参数 0、隔离 patch 9 处） |
| 结论一句 | 隔离复跑与原 selected_version.json 64 个扁平字段全对上、675 中位口径查清并导出 30 种子全量 20245 行 9 字段台账，原目录未动；formal_pass=0 |

## 做法与对账（数字出自 output.txt）

- **隔离方式**：只读原目录 8 文件并记录 sha256/size/mtime；原 `run.py` 复制到 /tmp 临时目录，9 处最小 patch（每处断言恰命中 1 次）：OUT 改指隔离目录、run() 加 tag 与成交/期末未平仓记录、分段与随机对照 tag、3 处 parquet→CSV IO 层。选股/槽位/随机/成本逻辑零改动；原脚本的 candidates/selected_version 只写隔离目录。
- **IO 层缺口与处置**：系统 python 无 fastparquet/pyarrow，`~/workspace/venv-paper` 有 fastparquet 但无 scipy；先用 venv-paper 把 3 个 parquet 以 %.17g 转 CSV 到隔离目录（daily_bs 总 6648798 行、脚本只用 2026-12-09 切片 3194 行；fin_bs 110761 行；zt_pool 59 行），隔离脚本改读 CSV。对账全等证明该替换未改变结果。
- **对账1 汇总全字段**：隔离复跑 selected_version.json 与原文件扁平字段各 64 个、不一致字段无；三档成本 med/p10/p90/cagr/mdd_med/ntr、逐年、两段、周 t、随机对照全等。隔离 candidates.csv 复现 2 行（001234、002999），与 4948 纸面首批一致。
- **对账2 笔数**：各种子成交数中位 675.0、int 后 675 = json ntr；min/max 670/679。单条「675 笔台账」不存在——10 个种子恰 675 笔但任选一条都是任意指定，故不挑种子、导全量 20245 行，candidate_id 编码为 `62_s00`…`62_s29` 区分路径。
- **对账3 分段/对照笔数**：2021-23 中位 330、2024-26 中位 344、随机对照中位 815，均与 json ntr 全等（分段/对照逐笔未导出，只对笔数）。
- **完整性**：9 字段非空均 20245/20245；同种子重复 (code,entry_date)=0；entry/exit_price≤0 均为 0；|exit/entry−1 − gross_r|>1e-9 为 0 笔（最大差 8.88e-16），价格比与引擎收益口径一致。
- **原目录未动**：复跑后 8 文件 sha256/size/mtime 与复跑前全等，变化文件无。

## 缺口（不造数）

1. 「675 笔」是中位数统计量不是台账：下游三段重算/纸面跟踪若需单路径，须先预注册选种子规则（如固定 seed 或中位路径定义），本项不代选。
2. json 无逐笔均值/命中率，逐笔 mean/med/hit 只能描述、无法与汇总对账；终值靠隔离复跑引擎全字段对账，不由台账逐笔复利反推（8 槽并行+随机抽选）。
3. 附加字段（slot_weight/isST_entry/sealed_entry 等）未导；分段与随机对照逐笔未导出（记录已在隔离复跑中生成但按本项范围只导 main 全量）。
4. 本项只证明冻结脚本可复现其历史汇总，不重新验证策略有效性；formal_pass=0。

## 交付与复跑

- 文件：`report.md`、`run.py`、`output.txt`、`ledger_62_full_30seeds.csv`（20245 行，9 字段 `candidate_id,code,signal_date,entry_date,entry_price,exit_date,exit_price,net_ret,status_label`）。
- 复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-1007-1216/4954_62_ledger_full && python3 run.py > output.txt`（只读原目录与本地面板，隔离产物在 /tmp 临时目录，台账只写本目录；依赖 venv-paper 的 fastparquet 做 parquet→CSV）。
