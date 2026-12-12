# 第1160项：12-14首日真竞价核对清单脚本

| P2 固定表 | 值 |
|---|---|
| 类型 | 纸面记录器核对清单＋可复跑校验脚本（非回测，不下单、不改规则、不推仓库） |
| 样本数（笔数／独立周数） | 不适用（无新回测）；dry-run校验对象：1152 output.txt＋正式 cold_auction_2026-12-09.json（rows=2，持仓2只） |
| 区间 | dry-run证据信号日2026-12-09；真实核对日2026-12-14 09:25（当日未到，真实结果未核实） |
| 宇宙与 ST/退市口径 | 不适用（沿用63/64既有口径未改） |
| 入场与离场时点 | 不适用（纸面记录）；持仓2只入场2026-12-09、卖出日2026-12-23未到期 |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值，未核实） |
| 终值中位 p10 p90 | 不适用（未核实） |
| 最大回撤 | 不适用（未核实） |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用 |
| 滚动样本外（前3年定参测下一年） | 不适用 |
| 试了多少组参数 | 0组（未调参、未改规则） |
| 结论一句 | 校验脚本dry-run通过（1152双exit=0、正式64字段/计数/proxy重算全PASS），但真实9:25竞价仍未核实（real_0925=0/2），12-14须用live模式带真实auction parquet复跑、n_real_0925==rows>0才算过。 |

可复跑命令：dry-run `python3 run.py`（本目录，PAT只读拉1152 output.txt与正式cold_auction_2026-12-09.json，stdout存output.txt）；12-14 live `python3 run.py --mode live --signal <cold信号日> --cold-json <cold_<信号日>.json> --auction-parquet <auc_202612.parquet> --paper-dir <输出目录>`（子进程用`~/workspace/venv-paper/bin/python`跑64原记录器，不覆盖正式记录除非paper-dir指向正式目录）。

## 12-14 9:25真实竞价核对清单（脚本逐项判定，任一FAIL即不过）

1. 真实快照落地：`--auction-parquet` 指向 #2 crawl/auction.py 产出的 auc_YYYYMM.parquet 且文件存在（缺失/省略=proxy模式，verdict必为FAIL/UNVERIFIED，live分支已实测如此）。
2. 记录器exit码：64原记录器（PAT拉 `research/helper/64_auction_paper/auction_paper.py`，venv-paper解释器，1152已验fastparquet修复）exit=0，stdout/stderr原样打印。
3. 输出文件存在/字段：`cold_auction_<signal>.json`＋`.csv` 均存在；JSON顶层8字段、gap_stats 8字段、每行14字段齐全，CSV表头含全部行字段。
4. real_0925计数：逐行重数 `auction_source=real_0925 且 auction_price_0925 非空`，与 gap_stats.n_real_0925 交叉核对；PASS要求 n_real_0925==n_rows>0。
5. 与proxy差异：逐行算 real−proxy_open 与 (real/proxy_open−1)*100%，并重算 gap_pct_proxy=(proxy_open/preclose−1)*100% 防字段漂移；无真实价时差异标UNVERIFIED、绝不拿proxy_open冒充9:25价。
6. 未匹配量：auction_unmatched_vol 无源时保持null（未核实），脚本只打印不编造。

## 证据（数字原样引 output.txt）

- dry-run exit=0，`verdict dry_checker=PASS real_0925_auction=unverified_until_2026-12-14 no_rule_change=True repo_writes=none`。
- exit码解析：`dry.recorder_exit_codes PASS parsed={'63_original_venv': '0', '64_original_venv': '0'}`；1152行 `real_0925/proxy_gap/missing_gap=('0','2','0')`。
- 字段/计数：顶层8字段全、rows=2 missing=[]、`recount=0 gap_stats.n_real_0925=0 n_rows=2`、proxy重算PASS（001234 gap 0.2004、002999 gap -0.1908）。
- 差异未核实：`real_vs_proxy_diff UNVERIFIED computed=0/2`，两行 auction_0925/vol/orders/unmatched 均为None，status=proxy_only_auction_未核实。
- live分支负向实测（/tmp，不入output.txt）：无parquet跑正式cold_2026-12-09.json，记录器exit=0、输出文件/字段/CSV表头PASS，但 verdict=FAIL_or_UNVERIFIED、脚本exit=1——证明proxy模式不会误报PASS。

## 未核实/边界

- 2026-12-14真实9:25竞价价/量/订单/未匹配量：未核实（当日未到，real_0925=0），本项只交付清单与脚本，不宣称系统就绪。
- 12-14当日cold信号日/候选名单、auction parquet落地路径与触发责任人：未核实，live命令参数届时按实际文件填。
- 无过线候选（本项为核对工具，不产生候选）；只读仓库、未推文件、未改HELPER_TODO、不下单不动真钱。
