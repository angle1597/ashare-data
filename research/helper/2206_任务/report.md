# 2206 三前置明示位数据源命令补齐（只清单不真抓取）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；逐位清单3位（P1/P2/P3）+构造值域自测，trials=0 |
| 区间 | 不适用/未核实：规格核实，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 构造对照（补齐1/2/3位判定逻辑）见output.txt，非收益对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | P1/P2/P3逐位均无真实已核实数据源命令（未核实、不编命令），维持首窗不可判：filled_verified=None落NO_GO_REFUSE_DENOM不填0，checks 12/12，正式过线0。 |

可复跑命令：`python3 research/helper/2206_任务/run.py`（纯本地构造，不联网不抓取不下单；output.txt为实际输出，exit 0）

## 逐位清单（命令/期望值域/缺失落点）

| 位 | 明示位 | 期望值域 | 数据源候选 | 真实已核实命令 | 缺失落点 |
|---|---|---|---|---|---|
| P1 逐行分类 | classification_explicit + 每条filled行终类 | classification_explicit is True 且每行终类∈{filled_verified, filled_downgraded}（逐行，非汇总数） | 首日纸面账本逐行终类落盘字段（候选，未核实） | **无（未核实）**：2166仅attempt_filled、无verified/downgraded单列；2179/2185明示真实落盘字段未核实 | filled_verified=None→NO_GO_REFUSE_DENOM，不填0 |
| P2 main_counted明示 | main_counted_explicit + 每条verified行main_counted | main_counted_explicit is True 且type(main_counted) is bool；denom=count(verified且main_counted=True) | 首日纸面账本verified行main_counted落盘字段（候选，未核实） | **无（未核实）**：2166无main_counted字段；2179明示落盘字段未核实 | 同上 |
| P3 对账PASS | reconciliation_pass + issued/attempts/denom | reconciliation_pass is True 且issued>=attempts>=denom>=0（三段逐段成立，PASS标签不能覆盖不等式破裂） | 对账器R1-R4输出（2160/2166规格/演练，首日真实运行未核实） | **无（未核实）**：对账器仅规格与构造演练，首日真实数据源命令未核实 | 同上 |

溯源依据（PAT只读核实，status 200）：2185三前置齐备才可记、缺任一恒None，且明示边界「未核实真实首日数据源是否能提供三前置明示位」；2202判三前置明示位无已核实命令、首窗不可判；2179逐源溯源2166无verified单列/main_counted、首日真实终类枚举与main_counted落盘字段未核实。本项逐位复核后无新增已核实命令，不编造命令充数。

## 判定

- 任一位仍无命令即维持首窗不可判——本项三位皆无，`first_window_judgeable=False`，missing=[P1,P2,P3]，filled_verified=None落NO_GO_REFUSE_DENOM，不填0（明示0与缺失None不混，2185/2192口径）。
- 构造逻辑验收：假设补齐1位或2位仍不可判，三位全有已核实命令才可判（仅逻辑演示，占位非真实命令）。
- 值域校验器自测：P1拒attempt_filled/None、P2严格bool拒整数1/None、P3拒不等式破裂，均PASS。
- checks 12/12 PASS。只清单不真抓取、不下单、不动真钱；正式过线0，本项不涉及策略过线候选，无五线/分半判定。首窗若仍无明示位来源，按上表记None，不得以filled汇总数或降级0代填。
