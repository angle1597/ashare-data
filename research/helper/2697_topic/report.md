# 2697 新浪快照落盘小闭环：2026-12-14全量sh_a+sz_a串行落盘成功，漏斗5222=5222、主板3193只全在3446宇宙内、amount/turnover非零3191/3193、ticktime无串日证据，给每日落盘脚本与格式（不接cron、不改面板）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | network_calls=56（计数2+sh_a分页24+sz_a分页30），串行间隔1.2s，fetch_window_cst=18:14:09~18:17:11 elapsed_s=181.4；fetched_rows=5222 dedup_rows=5222 dup_rows=0；试验数=1个落盘配置，回测0、参数0 |
| 区间 | 当前日2026-12-14收盘后快照（snapshot_date=2026-12-14，拉取18:14 CST）；不补历史 |
| 宇宙与 ST/退市口径 | count[sh_a]=2317、count[sz_a]=2905，counts_sum=5222；主板前缀（600/601/603/605/000/001/002/003）mainboard_prefix_rows=3193，非主板2029（sz300=936、sh688=617、sz301=475、sz302=1）；3446宇宙（data-3y/gap_20261214_done.txt）map3446 matched=3193/3446、snapshot_mainboard_not_in_universe=0、universe_not_in_snapshot=253（逐只原因未核实）；mainboard_ST_name_n=140，名称ST语义等价isST未核实（观察层） |
| 入场与离场时点 | 不适用（数据落盘，不产生信号/持仓） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用；分段对照：面板2026-12-14 amount/turnover全空 vs 本快照主板amount/turnoverratio非零3191/3193（99.94%），volume>0者3191/3191全非零 |
| 逐年 | 不适用（非回测） |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | 不适用；一致性对照：面板2026-12-14行3191只与快照主板matched=3191、close_eq=3191（close_maxdiff=0.0000）、volume_eq=3191、panel_rows_not_in_snapshot_mainboard=0 |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | 按2694口径全量落盘小闭环成立：sh_a 24页+sz_a 30页串行1.2s共56次调用无403/429（stopped_403_429=False），漏斗计数5222=拉取5222=去重5222（dup=0）逐级对平，主板3193只全部落在3446宇宙内（宇宙外0、宇宙内未上市/退市等253只不在快照，逐只原因未核实），主板amount/turnoverratio非零3191/3193且有成交3191只全非零（2只零量行sh603213/sz002305保留标注），ticktime全在15:00:00~15:36:00、无上午时点且close/volume与面板当日3191只逐值全等、无串日证据，usable=True；快照落盘本地（372119字节csv.gz+manifest，不推仓），每日脚本run.py与格式已给，不接cron、不改面板，turnoverratio与baostock turn等价性仍未核实、只作观察层，formal_pass=0（正式过线0）。 |

可复跑命令：`python3 run.py --outdir ~/workspace/2697_task/snapshot`（同目录；每日默认 `python3 run.py` 落 `~/workspace/sina-snapshot/`，收盘后≥15:40 CST跑，串行≥1.2s、403/429立即停并记录，写output.txt/results.json+快照csv.gz+manifest.json；只读本地宇宙/面板对账，不改面板）

## 漏斗（output.txt原样）

- 计数端点：count[sh_a]=2317、count[sz_a]=2905，counts_sum=5222。
- 分页：sh_a num=100 page1~24（末页17行，sh688808~sh688981），funnel node=sh_a count=2317 fetched=2317；sz_a page1~30（末页5行，sz301707~sz302132），funnel node=sz_a count=2905 fetched=2905。sort=symbol升序。
- fetched_rows=5222 dedup_rows=5222 dup_rows=0，fetch_window_cst=18:14:09~18:17:11 elapsed_s=181.4（含1.2s间隔×56；2694估算2~3分钟，本次全量实测约3分钟）。
- network_calls=56 stopped_403_429=False——2694未核实项「全量54页限速」本次单日实测通过（单日样本，多日连续拉取限速行为未核实）。

## 主板3446映射（output.txt原样）

- mainboard_prefix_rows=3193，prefix_dist={'sh600': 747, 'sh601': 225, 'sh603': 616, 'sh605': 112, 'sz000': 411, 'sz001': 123, 'sz002': 917, 'sz003': 42}；non_mainboard_rows=2029（创业板/科创板，快照保留、主板过滤在映射层做）。
- universe_n=3446（~/workspace/data-3y/gap_20261214_done.txt）；map3446 matched=3193/3446、snapshot_mainboard_not_in_universe=0、universe_not_in_snapshot=253，universe_not_in_snapshot_prefix={'sh600': 105, 'sh601': 7, 'sh603': 9, 'sh605': 1, 'sz000': 75, 'sz002': 56}。即快照主板是3446宇宙的真子集、无宇宙外新码；253只不在快照（多为退市/未上市，逐只原因未核实，与data-3y manifest「255只无12-14行」差2只=下条零量行）。
- 与面板对账：panel_rows_on_snapshot_date=3191，matched=3191 close_eq=3191 close_maxdiff=0.0000 volume_eq=3191，panel_rows_not_in_snapshot_mainboard=0。快照主板3193=面板3191+零量2只（本地快照复核：sh603213镇洋发展 trade=settlement=14.750 volume=0、sz002305 *ST南置 trade=0.000 settlement=1.860 volume=0；停牌原因未核实，零行保留不丢）。

## amount/turnover非零率（output.txt原样）

- all（5222）：trade非零5220（99.96%）、volume/amount/turnoverratio非零各5218（99.92%），amount/turnoverratio在volume>0者中5218/5218全非零；zero_trade=2（sz002305、sz301611）。
- mainboard/matched3446（3193）：trade非零3192（99.97%）、volume/amount/turnoverratio非零各3191（99.94%），volume>0者3191/3191全非零。
- mainboard amount/(volume*trade) n=3191 min=0.9309 median=1.0014 max=1.0593，与「amount=成交额（元）」一致；与baostock amount逐值等价性未核实。turnoverratio单位%推定、与baostock turn等价性未核实，只作观察层、不进正式规则（承2694）。

## ticktime串日校验（output.txt原样）

- payload无日期字段（承2694），snapshot_date由拉取方盖戳：fetch_date_cst=2026-12-14、snapshot_date_arg=2026-12-14、same_day=True、after_close_fetch=True。
- ticktime_distinct=11，top=[('15:34:58', 1639), ('15:35:15', 726), ('15:35:30', 726), ('15:35:45', 726), ('15:35:00', 450), ('15:36:00', 277), ('15:00:01', 236), ('15:00:02', 218)]，ticktime_min=15:00:00 ticktime_max=15:36:00 empty_or_bad=0；分桶all={'1130_1500': 217, 'gt_1500': 5005}、mainboard={'1130_1500': 121, 'gt_1500': 3072}（≤15:00者本地复核全为恰15:00:00）。无上午/盘中时点、无空值。
- 串日判定：收盘后同日拉取+ticktime全在15:00后+close/volume与面板2026-12-14的3191只逐值全等，三重证据下本快照为2026-12-14当日数据、无串日迹象；但次日盘前拉取是否仍回前一日数据未核实（未做次日探针），每日脚本须≥15:40跑并保留逐行ticktime+manifest漏斗，任一级对不上标usable=False（fail-closed）。

## 每日落盘脚本与格式（run.py，本项交付，不接cron）

- 脚本：run.py（同目录）。默认 `python3 run.py`：日期取Asia/Shanghai当日、落盘 `~/workspace/sina-snapshot/`；可 `--date/--outdir/--universe/--panel/--interval` 覆盖。本次实跑 `--outdir ~/workspace/2697_task/snapshot`。
- 流程：计数端点→sh_a/sz_a串行分页（num=100、sort=symbol、间隔1.2s、403/429立即停记不重试）→漏斗打印（计数→拉取→去重→主板前缀→3446映射）→amount/turnover非零率→ticktime分布→面板当日close/volume对账→落盘。退出码0仅当漏斗对平且未触发403/429，否则2且manifest usable=false。
- 格式：`snapshot_YYYYMMDD.csv.gz`（全5222行含非主板，零行保留），列 snapshot_date,fetch_time_cst,symbol,code,name,trade,settlement,open,high,low,volume,amount,turnoverratio,ticktime,changepercent,pricechange,mktcap,nmc,per,pb,buy,sell；同名 `.manifest.json` 存漏斗/映射/非零率/ticktime/对账/sha256/usable。本次：snapshot_20261214.csv.gz bytes=372119 sha256=72ea84ff184a29e5380e94fb61c5dc51ce7d801977819a5184a336eefaaa4bbb rows=5222 usable=True，本地 `~/workspace/2697_task/snapshot/`，大文件不推仓。
- 接cron/改面板/回填amount-turnover到面板均不在本项范围，未做；turnoverratio/名称ST（mainboard_ST_name_n=140）与baostock回测核对前只作观察层，不解锁fail-closed。

## 边界

- 只做当前日全量快照落盘小闭环+映射/非零率/串日核验；只新增research/helper/2697_topic/（report.md+run.py+output.txt），不改HELPER_TODO.md与已有文件，快照大文件只本地不推仓。
- 串行1.2s，403/429停规则内嵌run.py，本轮56次未触发；不绕过验证、不自动注册。
- 未核实项：253只宇宙内不在快照逐只原因、2只零量行停牌原因、turnoverratio/amount与baostock逐值等价性、名称ST与isST等价性、次日盘前串日行为、多日连续全量拉取限速。
- 纸面only，不动真钱、不下单；无令牌/密码/邮件/持仓；formal_pass=0，正式过线0，不报过线。
