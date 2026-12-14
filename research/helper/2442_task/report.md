# 2442 全部已完成项索引

| 样本数（笔数／独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权t值 | 对照组（主板等权＋同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未核实（本项为索引生成，非回测） | 未核实 | 未核实 | 未核实 | 未核实 | 未核实（各行终值见00_index） | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 未核实 | 已完成2439行索引已生成，正式过线0，终值中位仅45项可从本地results.json提取、余写未核实。 |

可复跑命令：`python3 research/helper/2442_task/run.py`（本地需先备 ~/workspace/helper2442/HELPER_TODO.md 与 ~/workspace/helper*/results.json；脚本默认读该路径）

## 方法与覆盖（数字原样复制 output.txt）

- 数据源：PAT get-file 拉 research/HELPER_TODO.md（文件1048646字节、>1MB 故 Contents API content为空，改用其 download_url raw 拉取，200）；本地 ~/workspace/helper*/results.json。
- 解析：编号行或 P/K 前缀行含 ✅ 者入索引，主题取 ✅ 前首句（截80字），一句结论取 ✅ 后原文（去时间戳）；重复编号（761–765、1835–1839）保留两行。
- 终值中位：results.json 内尽力提取——med 字段、同级含 p10/p90、父路径以 0.005/term/baseline/cold/summary/full 等结尾，排除 rand/eqw/bench/seg/year/halves/roll/trades/price/rho/icc/sd 等非终值路径，量级限 0.001–20；括号内记 JSON 来源路径，多变体取该一格不代表最优；取不到写「未核实」。
- 是否过线：按 TODO/报告口径正式过线0；第62项注记「冷门八槽候选，降级注记；正式过线0」。
- 覆盖（output.txt 原样）：todo_bytes=1048646；completed_rows=2439；prefix_rows=7；numbered_rows=2432；local_results_json_files=60；completed_with_results_json=58；completed_with_terminal_median=45；formal_passing=0；index_lines=2448；index_bytes=838690。
- 注：本地 results.json 60 个中，helper94 与 helper2441 在 TODO 快照中未打勾，故已完成项有 results.json 为58；有文件但无合格终值字段者终值写未核实。绝大多数早期项本地无 results.json（仅仓库有交付），终值未核实，不编造——这是本索引的主要缺口，后续可从仓库各目录 results.json 回填。
- 交付：research/helper/00_index.md（2439行表）＋ research/helper/2442_task/（report.md、run.py、output.txt、results.json）。未改 HELPER_TODO，未动真钱。
