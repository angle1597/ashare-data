# 第1152项：63/64记录器 venv 重跑（fastparquet 修复验证）

| P2 固定表 | 值 |
|---|---|
| 类型 | 纸面记录器 dry-run 重跑验证（非回测，不下单、不改规则、不推仓库） |
| 样本数（笔数／独立周数） | 不适用（无新回测）；重跑对象2个原记录器（63/64），正式记录信号日2026-12-09：63候选0只/持仓2只，64 rows=2（output.txt） |
| 区间 | 信号日2026-12-09（daily_bs max 2026-12-09，面板2020-09-28..2026-12-09，T=1501 N=3446）；重跑run_date=2026-12-12（脚本`date.today()`取本机时区，正式记录为2026-12-11） |
| 宇宙与 ST/退市口径 | 不适用（沿用63/64既有口径未改）；63漏斗main=3446 traded=3192 eligible=2814 |
| 入场与离场时点 | 不适用（纸面记录）；持仓2只入场2026-12-09、卖出日2026-12-23未到期，未结算 |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值）；63记账cost_assumed=0.005（既有口径，未改） |
| 终值中位 p10 p90 | 不适用（closed_n=0，win_rate/mean/median均为null） |
| 最大回撤 | 不适用（equity_latest=1.0、equity_max_drawdown=0.0，closed_n=0/open_n=2） |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用 |
| 滚动样本外（前3年定参测下一年） | 不适用（本项为纸面记录器环境修复验证） |
| 试了多少组参数 | 0组（未调参、未改规则） |
| 结论一句 | fastparquet修复成立：63/64原记录器用venv-paper重跑均exit=0，输出与正式记录一致（63仅run_date一字段异、64零差异），但真实9:25竞价仍未核实（real_0925=0）、待12-14首验，不宣称系统就绪。 |

可复跑命令：`python3 run.py`（本目录；PAT只读get-file拉63/64脚本与正式paper记录，子进程用`~/workspace/venv-paper/bin/python`跑原记录器，dry输出写临时目录不覆盖正式记录；stdout原样存同目录output.txt）

## 证据（数字原样引 output.txt）

- 环境：`venv=/home/hatch/workspace/venv-paper/bin/python exit=0 python=3.12.3 fastparquet=2026.11.0 pandas=3.1.2 numpy=2.5.5`。124失败原因为系统python缺fastparquet（两脚本均exit=1，ImportError），本项只换解释器、脚本未改：63脚本sha=62052002c6a6、64脚本sha=b2b44f70c75b，与124 output.txt记录一致。
- 63重跑：`63_original_venv exit=0`；`cache 2020-09-28..2026-12-08 (1500d x 3446); daily_bs max 2026-12-09; extending ['2026-12-09']`；`FUNNEL 2026-12-09: main=3446 traded=3192 eligible=2814 r20>0.6=1126 +amt<=0.2=108 +off<=0.2=0; gate(signal day, info only) above20=True`；`CANDIDATES signal=2026-12-09 pool=0 earnings_excluded=0 kept=0 free_slots=6`；持仓001234入场19.72、002999入场5.11，卖出日均2026-12-23，status=open。
- 63一致性：`compare63 diff_fields=1`，唯一差异`.run_date: formal='2026-12-11' regenerated='2026-12-12'`（运行日期字段，预期差异）；`identical_except_run_date=True`。漏斗/候选/持仓/累计（closed_n=0、open_n=2、equity_latest=1.0）与正式记录逐字段相同。
- 64重跑（输入正式cold json，与124命令一致）：`64_original_venv exit=0`；`signal=2026-12-09 rows=2 candidate=0 position=2`；`real_0925=0 proxy_gap=2 missing_gap=0`；`gap_pct median=0.0048 mean=0.0048 min=-0.1908 max=0.2004 gt5=0 lt-5=0 sealed_like=0`。
- 64一致性：`compare64 diff_fields=0`，`identical=True`，gap_stats与正式记录完全相同。
- 判定行：`verdict fastparquet_fix=PASS_both_exit0 real_0925_auction=unverified_not_tested_here no_rule_change=True formal_records_untouched=True`。

## 未核实/边界

- 真实9:25竞价价/量/未匹配量：未核实（64仍为proxy_open代理，real_0925=0），待2026-12-14首验，本项不解除124该项未核实。
- 数据缺口照旧：`DATA GAPS: ['2026-12-10 …', '2026-12-11 …']`，daily_bs上限2026-12-09，最新信号日候选生成仍依赖数据落地，未核实。
- 12-14当日触发方式/责任人、记录器是否已切换到venv-paper解释器：未核实（本项只验证venv可跑通，未改任何cron/规则）。
- 无过线候选（本项为环境修复验证，不产生候选）。
