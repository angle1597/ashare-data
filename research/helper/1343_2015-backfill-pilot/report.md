# 1343 2015回填小闭环：五门核查清单＋可复跑脚本（沙箱live被reset，未核实项不编）

建议仓库目录名：`1343_2015-backfill-pilot`（本项只本地交付，不推仓库、不改HELPER_TODO）。

## P2 固定表（数字原样复制 output.txt；本项为数据小闭环非回测，不适用格写未核实/n=0＋理由）

| 项 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | n=0笔（非回测）；小样本计划5只（sh.600000浦发银行、sz.000001平安银行、sh.601021春秋航空ipoDate=2015-01-21、sh.600432退市吉恩outDate=2018-07-13、sz.000511烯碳退outDate=2018-07-18，均出自本地meta rows=3397）；live实际取回0行（login即失败，见下） |
| 区间 | 计划抓取2015-01-01..2018-08-31（覆盖2015压力段＋2016–2017连续性＋2018-01重叠段＋两只退市股末行）；实际取回区间 n=0，未核实 |
| 宇宙与ST/退市口径 | 沿fetch_bs.py口径：主板前缀sh.60/sz.000/sz.001/sz.002/sz.003、type=1、outDate为空或≥START；isST为baostock点时字段（计划核查，未核实2015真实性）；严禁用现名推历史ST |
| 入场与离场时点 | 未核实/n=0（无交易信号） |
| 成本0.25%/0.5%/1%三列 | 未核实/n=0（无回测） |
| 终值中位p10p90 | 未核实/n=0（同上） |
| 最大回撤 | 未核实/n=0（同上） |
| 两段2021–23／2024–26 | 未核实/n=0（同上） |
| 逐年 | 未核实/n=0（同上；计划输出rows_by_year/isST_true_by_year，live未取回） |
| 按周等权t值 | 未核实/n=0（无收益序列） |
| 对照组（主板等权＋同期随机）及差值t | 未核实/n=0（无策略收益可对照） |
| 滚动样本外 | 未核实/n=0（非参数/策略验证） |
| 结论一句 | 沙箱内baostock小样本验证未能执行（login连接被reset，error_code=10002007，只试一次不重试不绕限），五门全部未核实；可复跑脚本已就绪（默认dry-run，--live抓5只），须在GitHub Actions或可连baostock的环境跑--live定性后再决定是否dispatch fetch-daily start=2015-01-01全量。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0557-1213/1343_2015-backfill-pilot && python3 -u run.py > output.txt 2>&1`（dry-run不联网）；live：先`pip install --target /tmp/bs_pkg baostock`再`PYTHONPATH=/tmp/bs_pkg python3 -u run.py --live > output.txt 2>&1`。

## 本轮实测（output.txt）

- dry-run通过：5只样本在本地meta全部命中（ipo/out日期见P2表）；daily_bs.parquet存在（门4比对源就绪）；默认环境无baostock模块（output.txt自报FAIL并给出安装命令；本轮已装到/tmp/bs_pkg隔离目录，未改系统环境）。
- live单次尝试：`[Errno 104] Connection reset by peer`，login error_code=10002007「网络接收错误」，脚本按纪律STOP、不重试。结论：与既有TDX TCP 7709 reset同类——沙箱直连baostock不通，未核实是沙箱出口限制还是服务端拒绝，不绕限。
- 因此1342留下的两项未核实（2015年isST真实性、2015–2017退市股覆盖）本轮仍未核实，不能据此放行全量回填。

## 五门核查清单（run.py --live自动输出，判定标准写死在脚本GATES）

| 门 | 核查 | 过线标准 | 本轮状态 |
|---|---|---|---|
| 门1 行数对账 | 2015年5只union交易日数、每只2015行数与缺日数 | 缺日可由停牌/未上市（601021上市2015-01-21）/已退市解释，无 unexplained 大面积缺失 | 未核实（n=0行） |
| 门2 isST真实性 | 样本isST_true总数、逐月/逐年分布（退市吉恩/烯碳退为历史ST候选样本） | isST_true>0且逐月变动；全0/全1判占位未过 | 未核实 |
| 门3 退市覆盖 | query_stock_basic主板outDate最小值、outDate落在2015–2017的只数、2015年在市数（对本地meta推2313）；两只退市样本末行日期 vs outDate | 2015–2017退市只数>0且2015年在市数≥2313；末行≤outDate且接近 | 未核实（basic查询未发出即login失败） |
| 门4 2018重叠一致 | 2018-01样本行 vs 本地daily_bs.parquet逐值比对close/preclose/isST/tradestatus | compared>0且exact_match=compared | 未核实（本地源已确认存在） |
| 门5 停牌占比 | tradestatus=0行数/总行数 | 0..30%量级；全0或异常高判字段不可信 | 未核实 |

## 脚本口径（与仓库fetch_bs.py/fetch-daily.yml对齐，只读核对未改）

- FIELDS=`date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg`，adjustflag="3"不复权，frequency="d"，与fetch_bs.py一致；全量路径仍是fetch-daily.yml dispatch时start=2015-01-01（10分片、timeout 340min/片），本脚本只做5只定性、不替代全量。
- 限速与停机：请求间隔≥1s、共1次basic+5次K线查询；error_code≠0或403/429立即STOP不重试（本轮已实际触发）。
- 样本设计：2只长寿主板对照＋1只2015新股（测上市前缺日）＋2只2018退市股（兼测历史isST与退市末行）；2015年ST股与2016–2017退市股的确定名单本地无源，故用basic查询的outDate分布（门3）替代预选，避免编造名单。

## 下一步（需父级/用户批准，不在本项执行）

1. 在Actions环境跑本脚本--live（或等价小样本job），五门全过才dispatch fetch-daily start=2015-01-01；门3若显示2015–2017退市只数=0，则baostock宇宙本身缺早期退市股，全量回填仍有幸存者偏差，须另找退市名单源，未核实有无现成源。
2. 全量产物与现daily_bs在2018重叠段逐值一致前，不替换现有面板（1342既定）。
