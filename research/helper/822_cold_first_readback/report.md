# 822 冷门首记回读校验件

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场离场 | 成本三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 不适用（校验件，无回测） | 校验脚本+20列误用当日标注模板已交付，12-14首记落盘后可直接回读跑，自测5/5 PASS |

可复跑命令：

```bash
cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage/822_cold_first_readback
python3 run.py            # 自测：21列正例+20列反例+3附加反例
python3 check_first_row.py <12-14首记csv路径>   # 首记当日回读，退出码0=PASS
```

## 依据（PAT 拉取核实，2026-12-12）

- `research/helper/817_cold_template21_adopt/output.txt`（sha 4cf1e8e7…）：
  `cols812=21 formal_nav_1pct_index=16 prev=formal_nav_0.5pct
  next=shadow_and_nav_0.5pct`；清单第5项「首行落盘后回读表头21列+
  formal_nav_1pct在index16」、第6项「若仍20列则c2事后重构有偏，须当日
  标注不得事后补」——本项即给这两项补执行件。
- `research/helper/812_cold_template21/cold_shadow_template21.csv`
  （sha 26136305…）：表头21列，顺序为 entry_date, signal_date,
  signal_gate_open, entry_gate_open, and_gate_open, signal_index_level,
  signal_ma20, entry_index_level, entry_ma20, formal_candidates,
  formal_buys, shadow_and_buys, shadow_entry_buys_descriptive,
  blocked_by_and, exits_due_today, formal_nav_0.5pct, formal_nav_1pct
  (index16), shadow_and_nav_0.5pct, shadow_and_nav_1pct,
  data_source_and_timestamp, notes；第2行为 CONVENTION_FROZEN 行。

## 交付件

- `check_first_row.py`：读首记 csv，校验表头恰21列、列名顺序与812模板
  一致、formal_nav_1pct 在 index16、CONVENTION 行存在且21字段、首数据行
  21字段且 formal_nav_1pct 可解析为浮点；20列时报错并提示当日用标注
  模板、不得事后补。退出码 0=PASS / 1=FAIL。
- `mislabel_20col_template.md`：20列误用当日标注模板（标注日期、文件
  路径、缺列事实、c2缺失处置、次日纠正动作），明文禁止事后补造。
- `run.py` + `output.txt`：自造21列正例、20列反例及列序错位/缺
  CONVENTION/非浮点3个附加反例，自测 5/5 PASS（见 output.txt）。

## 边界

不改 792/812 原文件、不改规则、无回测、未推仓库、未改 HELPER_TODO。
首记执行方是否采用21列模板仍未核实（817 结论 adoption NOT_CONFIRMED），
本件只保证落盘后能当场判明。
