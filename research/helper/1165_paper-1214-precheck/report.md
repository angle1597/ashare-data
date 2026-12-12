# 第1165项：纸面候选12-14前置核对

| P2 固定表 | 值 |
|---|---|
| 类型 | 纸面候选前置核对（只读，非回测，不改规则、不下单、不推仓库、不改TODO） |
| 样本数（笔数／独立周数） | 未核实（无新回测）；核对对象1152+1160共6文件（report/run/output，PAT get-file全status=200，output.txt），63持仓2只/空槽6 |
| 区间 | 正式信号日2026-12-09；目标日2026-12-14（周一）；持仓卖出日2026-12-23未到期 |
| 宇宙与 ST/退市口径 | 未核实（沿用63既有口径未改）；2026-12-09漏斗main=3446 traded=3192 eligible=2814 |
| 入场与离场时点 | 未核实（纸面记录）；持仓入场2026-12-09、卖出2026-12-23；12-14新候选入场时点未核实（真实竞价未核实） |
| 成本 0.25%/0.5%/1% 三列 | 未核实（无回测终值）；63记账cost_assumed=0.005（既有口径，未改） |
| 终值中位 p10 p90 | 未核实（closed_n=0，win_rate/mean/median均为null，equity_latest=1.0） |
| 最大回撤 | 未核实（equity_max_drawdown=0.0，closed_n=0/open_n=2） |
| 两段（2021–23／2024–26） | 未核实 |
| 逐年 | 未核实 |
| 按周等权 t 值 | 未核实 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 未核实 |
| 滚动样本外（前3年定参测下一年） | 未核实 |
| 试了多少组参数 | 0组（未调参、未改规则） |
| 结论一句 | 12-14前置未就绪（未核实）：63持仓2只未到期、空槽6、末信号2026-12-09候选0，但2026-12-11信号数据/新cold json/真实9:25竞价/触发责任人均未核实，不得编候选。 |

可复跑命令：`python3 run.py`（本目录；PAT只读get-file拉1152/1160的report.md+run.py+output.txt共6文件，解析持仓/空槽/前置清单，stdout原样存同目录output.txt；不推仓库、不改TODO）

## 63记录器当前持仓/空槽（数字原样引 output.txt，源1152）

- 持仓2只open：001234 泰慕士 signal=2026-12-08 entry=2026-12-09@19.72 sell=2026-12-23 latest=2026-12-09@19.72 mtm_ret=0.0；002999 天禾股份 entry=2026-12-09@5.11 sell=2026-12-23 latest=2026-12-09@5.11 mtm_ret=0.0。12-14前无到期卖出。
- 空槽：`candidates_line signal=2026-12-09 pool=0 earnings_excluded=0 kept=0 free_slots=6`；`cumulative closed_n=0 open_n=2 equity_latest=1.0`。8槽账本容量不阻塞（空槽现金，既有口径未改）。
- 漏斗（2026-12-09，仅当日）：main=3446 traded=3192 eligible=2814 r20=1126 amt=108 off=0 gate_above20=True；零候选日，无待入场候选带入12-14。
- 记录器可跑：63/64 venv exit均0（1152 fastparquet修复，identical_except_run_date=True、compare64 identical=True）；1160 dry_checker=PASS、live模式与6项清单在run.py/report.md中。

## 12-14候选生成前置条件清单（脚本逐项判定）

| # | 前置条件 | 状态 | 证据 |
|---|---|---|---|
| 1 | 63/64记录器可跑（venv-paper） | PASS | exit={'63_original_venv':'0','64_original_venv':'0'}（1152）；但触发/cron是否已切venv未核实 |
| 2 | 持仓未到期、无被迫卖出 | PASS | open=2，sell均2026-12-23>2026-12-14 |
| 3 | 空槽容量 | PASS | free_slots=6，open_n=2 |
| 4 | 无旧候选积压 | PASS | 末信号2026-12-09 pool=0 kept=0 |
| 5 | 新信号日收盘数据落地 | UNVERIFIED（阻塞） | 1152 DATA GAPS：2026-12-10/2026-12-11收盘不在本地数据，daily_bs max 2026-12-09；12-14入场需前一交易日2026-12-11信号，其收盘/池/gate在1152/1160证据中均无 |
| 6 | 新信号cold json生成 | UNVERIFIED（阻塞） | 无cold_2026-12-11.json证据；1160 live模式需其作--cold-json |
| 7 | 真实9:25竞价快照 | UNVERIFIED（阻塞） | real_0925=0 proxy_gap=2；12-14须auction parquet落地且n_real_0925==n_rows>0（1160清单），proxy_open不得冒充9:25价，未匹配量无源保持null |
| 8 | 12-14触发方式/责任人/时点 | UNVERIFIED | 1152/1160均未写明 |
| 9 | 不改规则/不下单 | PASS | 1152/1160均no_rule_change=True，本项只读纸面 |

判定行（output.txt）：`summary checks=10 pass=6 fail=0 unverified=4`；`verdict precheck=NOT_READY_UNVERIFIED holdings=2_open free_slots=6 last_signal=2026-12-09_pool0 blockers=data_2026-12-11_signal+real_0925_auction+trigger real_0925=unverified no_rule_change=True repo_writes=none`。

## 未核实/边界

- 真实竞价未核实：2026-12-14真实9:25价/量/订单/未匹配量未核实（当日未到），本项不宣称系统就绪。
- 数据时效未核实：本项只核1152/1160证据；其后数据是否已补齐2026-12-10/11不在本项证据内，12-14前须以届时正式记录复核，不得用本报告代替。
- 无过线候选（本项为前置核对，不产生候选）；只读仓库、未推文件、未改HELPER_TODO、不下单不动真钱。
