# 2204 任务

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实样本0；仓库定位扫描见正文，trials=0 |
| 区间 | 不适用/未核实：代码定位，不取行情 |
| 宇宙与ST/退市口径 | 不适用/未核实：不选股 |
| 入场离场时点 | 不适用：不下单 |
| 成本0.25/0.5/1%三列 | 不适用/不适用/不适用 |
| 终值中位p10p90 | 不适用/未核实 |
| 最大回撤 | 不适用/未核实 |
| 两段2021-23/2024-26 | 不适用/未核实；292分半门槛不变 |
| 逐年 | 不适用/未核实 |
| 按周等权t | 不适用/未核实 |
| 对照组及差值t | 2199演练落点为对照（非生产），差t不适用 |
| 滚动样本外 | 不适用/未核实 |
| 结论一句 | 只在angle1597/ashare-data内定位对账/分母判定生产文件：生产面37文件内容扫描关键词命中0、文件名扫描83条命中0，生产路径/函数/字段未核实，维持fail-closed，只定位不改代码，正式过线0。 |

可复跑命令：`python research/helper/2204_任务/run.py`（纯本地重算已核实扫描漏斗并生成output.txt，不联网不下单）

## 定位漏斗（PAT get-file，仅此仓库，2026-12-14，无403/429）
- 文件名扫描83条：根9 + `crawl/`5 + `.github/workflows/`11 + `research/crawl_draft/`15 + `research/`顶层43；无 reconcile/denominator/对账/分母 命名文件，命中0。`research/scripts/`（131条）、`research/all/`（181条）、`research/18w/`、`research/data/` 仅取清单未逐文件读内容，其生产属性未核实，不计入落点。
- 内容扫描37文件（全部status=200）：根`fetch_bs.py`/`fetch_fin.py`/`README.md`、`research/paper_tracking.md`/`performance.md`/`README.md`、`crawl/`5文件、workflows11文件、`research/crawl_draft/`15文件；关键词14个（对账/分母/denominator/reconcil/record_id/UNVERIFIED/ATTEMPTS_ONLY/EMPTY_RECORD/go_code/gap_flag/判定表/值域/fail-closed/fail_closed）命中文件0。
- 相邻生产函数已核实但无关：`crawl/common.py:upsert/publish/fetch_asset`、`fetch_bs.py:merge/shard`、`fetch_fin.py:merge/shard` 均为数据抓取/合并/发布，无分母判定字段，不算对账落点。
- `research/helper/` 为演练/规格区（2194 gate等），非生产，不计落点，与2199结论一致。

## 判定
生产对账/分母判定文件路径=未核实、函数=未核实、字段=未核实；定位不到不猜路径、不爬其他仓库。维持fail-closed：值域层未入生产门（2199判未采纳继续有效），不得宣称门已修复。采纳前置：给出生产文件/函数/字段三者齐备的落点后另项验收。正式过线0。
