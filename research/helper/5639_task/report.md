# 5639 isST替代源小闭环探活3：本地既有venv/工具链akshare/baostock可用环境+5只样本探活

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 环境探活：find命中10路径→可执行解释器7个（.venv-realtime 3别名+venv-paper 3别名+/usr/bin/python3），逐个试import akshare/baostock各1次（限时15s）；样本探活5只主板（001234/600053/600079/600000/000001，沿5629/5634，600053与600079为本地12-08 isST=1样本），实际查5只；逐日isST行0行，名称变更史共18行（0+8+5+2+3）；纸面入账0笔、62/548/632各0/30；独立周数n/a（探活项） |
| 区间 | 拟查2026-12-09..2026-12-16逐日isST；探活时点2026-12-17 06:13-06:17 CST（盘前）；实际返回无日期字段，日期覆盖0天 |
| 宇宙与ST/退市口径 | 主板5只样本；可用环境仅akshare 1.20.76（~/workspace/.venv-realtime），baostock全环境未装；akshare ST相关函数仅stock_zh_a_st_em（当前快照口径，未调用充历史）；stock_info_change_name返回(index,name)无日期名称序列，末名600053=*ST九鼎、600079=ST人福、600000=浦发银行、000001=平安银行、001234空表，与12-08本地isST方向一致但无逐日日期，不构成point-in-time逐日isST，不回填 |
| 入场与离场时点 | n/a（探活项）；无入账、无入场/离场，冻结口径未改，不全量不解冻 |
| 成本0.25%/0.5%/1% | n/a（0笔入账，纸面净值恒1.0000） |
| 终值中位p10p90 | n/a/未核实（0笔） |
| 最大回撤 | 纸面0.0000（净值恒1.0000） |
| 两段（2021-23/2024-26） | n/a/未核实（本项不跑回测） |
| 逐年 | n/a/未核实 |
| 按周等权t值 | n/a/未核实 |
| 对照组及差值t | n/a/未核实（0入账） |
| 滚动样本外 | 未核实（HOLD 0/30未解除，无真OOS） |
| 结论一句 | 本地.venv-realtime有akshare 1.20.76可用、baostock全未装，5只探活无403/429但akshare无逐日isST（ST函数仅当前快照、名称史无日期），补不了12-09后缺口，62/548/632纸面HOLD 0/30维持，formal_pass=0 |

可复跑：`cd ~/workspace/5639_task && python3 run.py > output.txt`（exit=0；不新装不pip，pip_install_attempted=0；有可用环境自动5只探活，403/429/连接失败立停不重试）。

formal_pass=0（只探活、不全量、不回填、不解冻、不入账、不报过线；不涉及过线候选）。

## 探活实测（原样出自output.txt）

- 漏斗：`found=10 interpreters=7`；.venv-realtime三别名import akshare均rc=0 version=1.20.76，import baostock均ModuleNotFoundError；venv-paper三别名与/usr/bin/python3两包均ModuleNotFoundError。
- 接口清单（本地内省，不发网）：akshare_funcs=989，st_funcs=['stock_zh_a_st_em']，has_stock_zh_a_hist=False（1.20.76无此名，未核实其替代名日线字段）。
- 5只stock_info_change_name均rc=0，无403/429/连接失败：001234 shape(0,0)空表；600053 (8,2)末名*ST九鼎；600079 (5,2)末名ST人福；600000 (2,2)末名浦发银行；000001 (3,2)末名平安银行。列仅index/name，无日期列。
- 脚本结论行：`samples_queried=5 rows=0 snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0`（rows=逐日isST行数）。

## 判读

5634「akshare本地未装」只对系统python成立：既有.venv-realtime里有akshare 1.20.76，本轮不新装即完成探活。但口径不合用：唯一ST函数是当前快照名单，名称变更史只有无日期的序列、末名至多证明查询时点状态，两者都给不出2026-12-09..12-16逐日point-in-time isST；以末名/快照回填六天即前视，明确不做。baostock（有逐日isST字段的那条，沿5629）全环境未装、按约束不pip，故逐日源仍未接通，缺口不变、解冻条件未满足、HOLD 0/30不动。

## 未核实清单（明说）

- akshare 1.20.76日线类函数（stock_zh_a_hist已无此名）替代名及其字段有无逐日isST——未核实（本轮未逐个试989函数、未发日线请求）。
- stock_zh_a_st_em快照字段/更新时点——未核实（未调用，快照本就不充历史）。
- baostock逐日isST在12-09后是否已更新——未核实（未装未查；5629登录连接重置记录沿用）。
- 本项未推仓库、未改HELPER_TODO、未改冻结、未动真钱/未下单；交付仅本地三文件，父级统一推。
