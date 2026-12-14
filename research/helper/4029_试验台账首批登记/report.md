# 4029 试验台账首批登记（4021–4028 按 4024 模板，只登记不重算）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 登记行数=8（4021-01 至 4028-01，无交易笔数/独立周数，本项只登记） | 登记日 2026-12-15（4021–4025 retrospective 回填，4026–4028 预登记） | 不适用（不跑回测；各行宇宙/PIT 口径见 ledger.csv universe_pit 列） | 不适用（不跑回测；各行时点见 ledger.csv entry_exit 列） | 不适用（不重算；各行成本档见 ledger.csv cost_slippage 列） | 不适用（无策略终值） | 不适用（无净值曲线） | 不适用（无回测） | 不适用（无回测） | 不适用（无周收益序列） | 不适用（无策略对照） | 不适用（无定参/测参） | 首批 8 行登记完成：已完成 5 行完整校验 PASS、预登记 3 行待回填，已核展开数之和=0、N 下限维持 15000，formal_pass=0 |

可复跑命令：`cd ~/workspace/4029_task && python3 run.py > output.txt`（自包含，登记数据内嵌 run.py；同目录生成 ledger.csv 19 列台账表；数字从 output.txt 复制）

## 1. 登记口径

- 模板：4024 的 19 字段（必填 16／条件必填 2／选填 1），一行 = 一个试验族；校验规则沿用 4024（必填非空、param_cells=网格积、seeds 不许留空、已跑须有 result_pointer、in_sample_flag 须 0/1），并加一条显式例外：`trial_count_expanded=0` 仅当 selection_rule 标注「非收益试验,不计入N」时合法——4024 公式（cells×种子×成本档）适用于收益试验族，本批八项均为记账/字段可行性/判据台账/规范/汇总/验收/记录表，无新规则、无选优，源报告明示试验计数=0 者（4021、4023）按 0 登记，其余已完成项同理记 0，不把汇总与记账虚增进多重检验 N。
- 4021–4025 以其 report.md/output.txt 为准 retrospective 登记（registered_at=retrospective 2026-12-15）；4026–4028 尚在并行，仅按 HELPER_TODO 题面预登记，数字字段（param_grid/param_cells/seeds/cost_slippage/trial_count_expanded）写「未核实待回填」，不编数字，待其 report 完成后回填核对并复验。
- 计数（4024 规则）：N = max(15000, 存量回填可核展开数未核实) + 启用后新试验展开数之和；本批已核展开数之和=0，4026–4028 展开数未核实未计入，N 下限维持 15000。

## 2. 登记结果（output.txt 原样）

```
登记行数=8 trial_id唯一=True ids=['4021-01', '4022-01', '4023-01', '4024-01', '4025-01', '4026-01', '4027-01', '4028-01']
4021-01 status=已跑 字段键覆盖19/19 mechanism已填=True param_cells=1 seeds=deterministic expanded=0 pending=[] -> PASS
4022-01 status=已跑 字段键覆盖19/19 mechanism已填=True param_cells=1 seeds=deterministic expanded=0 pending=[] -> PASS
4023-01 status=已跑 字段键覆盖19/19 mechanism已填=True param_cells=1 seeds=deterministic expanded=0 pending=[] -> PASS
4024-01 status=已跑 字段键覆盖19/19 mechanism已填=True param_cells=1 seeds=[4024] expanded=0 pending=[] -> PASS
4025-01 status=已跑 字段键覆盖19/19 mechanism已填=True param_cells=1 seeds=deterministic expanded=0 pending=[] -> PASS
4026-01 status=预注册 字段键覆盖19/19 pending_fields=['cost_slippage', 'param_grid', 'param_cells', 'seeds', 'trial_count_expanded'] -> PRE_REGISTERED_PENDING
4027-01 status=预注册 字段键覆盖19/19 pending_fields=['entry_exit', 'cost_slippage', 'param_grid', 'param_cells', 'seeds', 'trial_count_expanded'] -> PRE_REGISTERED_PENDING
4028-01 status=预注册 字段键覆盖19/19 pending_fields=['cost_slippage', 'param_grid', 'param_cells', 'seeds', 'trial_count_expanded'] -> PRE_REGISTERED_PENDING
已完成登记(4021-4025)=5 预登记待回填(4026-4028)=3
已核展开数之和=0 (五项均为非收益试验: 记账/字段/台账/规范/汇总)
N下限维持: max(15000,未核实)+0=15000 (4026-4028展开数未核实未计入, 待回填确认)
ledger_csv=ledger.csv rows=8 cols=19
ledger_validation=PASS (已完成5行完整校验通过; 预登记3行pending字段如上, 待report回填后复验)
formal_pass=0
```

逐行要点（机制/格数/种子/展开数，全字段见 ledger.csv）：

| trial_id | 机制一句 | param_cells | seeds | expanded | status |
|---|---|---|---|---|---|
| 4021-01 | 纸面首行记账钉死候选数/爆发日门/isST/净值防事后改口径 | 1（冻结单配置，param_grid={}） | deterministic（字典序） | 0（源报告试验计数=0） | 已跑，正式候选 0 净值 1.000000 纸面 0/30 |
| 4022-01 | 回购正文金额上限/价上限可解析性验证 | 1（确定性等距抽样 60 篇） | deterministic | 0（只验字段） | 已跑，双字段 54/60=0.9000 |
| 4023-01 | 3071 纸面 18 条冻结判据台账对照 0/30 进度 | 1 | deterministic | 0（NEW_TRIALS=0） | 已跑，缺口 9 项 |
| 4024-01 | 19 字段台账模板校验+存量回填抽样 | 1（单抽样配置；示例 A/B/C 展开 136 非真实试验不计） | [4024]（抽 30 份 report） | 0（规范项） | 已跑，模板 PASS |
| 4025-01 | DAILY_2026-12-15 汇总 | 1 | deterministic | 0（汇总项） | 已跑，今日打勾 240 |
| 4026-01 | 回购双字段批量解析只落字段不测收益（题面） | 未核实待回填 | 未核实待回填 | 未核实待回填 | 预注册（并行中） |
| 4027-01 | isST 补数验收，补齐按 4021 重跑记账（题面） | 未核实待回填 | 未核实待回填 | 未核实待回填 | 预注册（并行中） |
| 4028-01 | 3071 纸面滑点逐腿记录表干跑（题面） | 未核实待回填 | 未核实待回填 | 未核实待回填 | 预注册（并行中） |

血缘（parent_trial_id）：4021←3071/3079+4016、4022←4017/39 缺口、4023←3071/3079+4016、4024←4019、4025←4016–4024 汇总、4026←4022-01、4027←4021-01、4028←4023-01。in_sample_flag：4021/4023/4027/4028=1（父候选 3071 样本内启发，保守标记），4022/4024/4025/4026=0。

## 3. 完整性校验与未核实

- 已完成 5 行：字段键覆盖均 19/19、pending=[]、校验 PASS；trial_id 8 行全局唯一。
- 预登记 3 行：字段键覆盖 19/19，但每行 5–6 个数字/时点字段为 pending（见上），状态 PRE_REGISTERED_PENDING，不冒充已校验通过；其 report 完成后须回填 param_grid/param_cells/seeds/cost_slippage/trial_count_expanded/result_pointer 并复跑本脚本复验，展开数确认前不计入 N。
- 未核实：4026–4028 全部结果数字；各行 data_snapshot 的 hash（源报告未给，台账如实标 hash 未核实）；存量回填可核展开数（4024 已标未核实，本项不改变）。
- 本项只登记不重算、不测新规则、不报过线候选：formal_pass=0。台账表 ledger.csv（rows=8 cols=19）随本目录一并交付，后续新试验按 4024 模板跑前预注册、展开数累加进 N。

formal_pass=0
