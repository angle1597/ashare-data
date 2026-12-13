# 2211 三前置真实落盘字段定位（只定位不真抓取）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；仓库内字段定位973个文本文件（非helper644+helper≥2100的329），trials=0 |
| 区间 | 不适用/未核实：字段定位，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 已知词对照（code search对已知存在词返0，证明索引不可用）见output.txt，非收益对照，差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 三前置真实落盘字段在已扫描范围内均未定位到（仅helper规格词与TODO提及、账本模板无对应列，未扫描范围未核实），维持首窗不可判、filled_verified=None不填0，checks 12/12，正式过线0。 |

可复跑命令：`python3 research/helper/2211_任务/run.py`（纯本地复核已落盘扫描证据，不联网不抓取不下单；output.txt为实际输出，exit 0）

## 定位方法与范围（PAT API，全部status 200，无403/429）

- GitHub code search不可用：对已知存在于2206 report的`NO_GO_REFUSE_DENOM`及`HELPER_TODO`/`isST`均返回total=0，索引未建；其0不作不存在证据，改逐文件扫描。
- `git/trees/main?recursive=1`：truncated=False，共7999个blob；`git/blobs`逐文件取文本扫描九词（main_counted/classification_explicit/reconciliation_pass/filled_verified/filled_downgraded/逐行分类/对账PASS/attempt_filled/NO_GO_REFUSE_DENOM）。
- 已扫描：非helper全部文本644个（md/py/txt/json/yml/csv/jsonl/log，bad=0）+ helper编号≥2100文本329个（bad=0）。未扫描：二进制/parquet/gz、helper<2100正文——该范围未核实，不声称全仓不存在。
- 另做全仓文件名检索与纸面账本模板表头核对。

## 逐位定位结果

| 位 | 候选真实字段名 | 定位结果 | 证据 |
|---|---|---|---|
| P1 逐行分类 | classification_explicit / filled_verified / filled_downgraded | **未定位到真实落盘字段（未核实）** | classification_explicit仅见于2185/2201/2205/2206规格目录（10文件）；filled_verified见于52个helper规格文件；非helper仅HELPER_TODO提及；无csv/json数据文件命中 |
| P2 main_counted | main_counted / main_counted_explicit | **未定位到真实落盘字段（未核实）** | main_counted见于31个helper规格文件（2167起）；全仓文件名含main_counted为0；账本模板无此列 |
| P3 对账PASS | reconciliation_pass | **未定位到真实落盘字段（未核实）** | reconciliation_pass仅见于2185/2201/2205/2206规格目录（10文件）；对账PASS见于18个helper规格文件；无对账器真实输出文件定位到 |

- helper≥2100命中94个文件，扩展名仅py32/txt31/md31（report/run/output规格三件套），无csv/json数据落盘命中。
- 真实账本候选表头均无三前置列：`research/helper/127_paper_ledger/ledger_template.csv`表头为date/discrimination_id/rule_version/candidate_count/gate_state/signal_code/fill_status/.../notes（20列，无classification/main_counted/reconciliation/filled_verified）；`research/paper_tracking.md`仅日期/股票/买入价/状态/备注；287示例filled.csv亦无三前置列（非helper扫描与表头核对，status 200）。

## 判定

- 三位均未定位到真实落盘字段名与文件，按题面明示未核实，维持首窗不可判：`first_window_judgeable=False`，filled_verified=None落NO_GO_REFUSE_DENOM，不填0；与2206「三位无已核实命令」一致，本项未推翻。
- checks 12/12 PASS。只定位不真抓取、不下单、不动真钱；正式过线0，本项不涉及策略过线候选，无五线/分半判定。
- 后续若首日真实账本落盘含三前置列，须以该文件路径+列名为准重新定位，不得以helper规格词充当真实字段。
