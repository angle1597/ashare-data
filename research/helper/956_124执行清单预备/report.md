# 956 12-13的124执行清单预备（只预备不执行）

## P2固定表
|项|内容|
|---|---|
|样本/区间|清单13项（候选生成3/竞价快照5/到期回填3/汇总判定2，output.txt原样）；执行日2026-12-13（周日，dry-run用最近交易日数据）、目标开盘2026-12-14|
|宇宙/ST/退市|不适用（清单预备，无回测）；各记录器口径引63/64/120报告：主板、时点isST剔除、价≥3|
|入离场|不适用；时序口径：9:20前120候选、9:25竞价快照、9:26落带[0.96,0.97]判定、15:30后63生成次日候选|
|成本三档终值中位/p10/p90|不适用（无回测、不下单）|
|回撤/两段/周t/对照/滚动OOS|不适用（同上）|
|路径核对（PAT get-file，2026-12-12）|research/helper/63_paper_track/（paper_track.py/report.md/output.txt）、64_auction_paper/（auction_paper.py/report.md/output.txt）、120_w4_paper/（run.py/report.md/output.txt）、paper/（cold_2026-12-09.json、w4_2026-12-09.json、cold_auction_2026-12-09.json/csv、README.md）均status 200；.github/workflows/crawl-auction.yml与auction-0930.yml在册；crawl/auction.py在册（产物auc_YYYYMM.parquet）|
|124原文|「124. 12-14开盘前纸面系统就绪复核（12-13执行）：63/64/120记录器与9:25竞价工作流dry-run，候选生成/竞价快照/到期回填三链路各验一次，失败写原因不改规则。」|
|结论一句|13项一页纸清单已备齐（每项命令/预期输出/失败判据齐全，incomplete_items=0），本项dry_run_executed=0，12-13照单执行、失败写原因不改规则。|

可复跑自检：`cd ~/workspace/helper956 && python3 run.py > output.txt`（只计数校验，不执行dry-run、不联网）

## 执行清单（12-13照此逐项跑，逐项记pass/fail+证据）
|编号|链路|事项|命令|预期输出|失败判据|
|---|---|---|---|---|---|
|A1|候选生成|63冷门记录器 dry-run(信号日=最近交易日)|python3 research/helper/63_paper_track/paper_track.py --paper-dir research/helper/paper --seed-candidates <62_cold_final/candidates.csv>|退出码0;打印信号日/候选数/持仓数/纸面净值;paper/cold_<信号日>.json 更新|退出码非0;信号日不是最近交易日;候选数与漏斗末级不一致;净值缺失 -> 记原因,不改规则|
|A2|候选生成|120 W4记录器 dry-run(入场日=12-14)|python3 research/helper/120_w4_paper/run.py --date 2026-12-14 --out-dir research/helper/paper|退出码0;打印漏斗 3446->...->候选数;生成 w4_2026-12-14.json 候选段(竞价段标未核实)|缓存止日<12-11导致T-1不是12-11;漏斗任一级为0且无说明;候选含ST/价<3 -> 记原因|
|A3|候选生成|候选文件字段抽查|python3 -c "import json;print(json.load(open('research/helper/paper/cold_<信号日>.json')).keys())" 及 w4 同法|两文件可解析;含日期/候选列表/漏斗或计数段|JSON 解析失败;日期字段与文件名不一致;候选为空且无薄池说明|
|B1|竞价快照|9:25竞价工作流存在性与触发方式核对(只读)|PAT get-file .github/workflows/crawl-auction.yml 与 auction-0930.yml;list-runs 看最近一次|两文件 status 200;最近一次 run 有结论(success/failure 均记录)|文件404;最近 run 无结论且超时;403/429 立即停并记录,不重试|
|B2|竞价快照|crawl/auction.py 入口与产物名核对(只读,不运行采集)|PAT get-file crawl/auction.py 看头部说明|产物 auc_YYYYMM.parquet(09:25撮合价/量/笔数)与 aucseries_YYYYMM.parquet 说明在|脚本缺失或产物名变更未同步64的 --auction-parquet 参数 -> 记原因|
|B3|竞价快照|64竞价接入 dry-run(无真实快照=开盘代理)|python3 research/helper/64_auction_paper/auction_paper.py --cold-json research/helper/paper/cold_<信号日>.json --daily-bs ~/workspace/18w-work/data/daily_bs.parquet --paper-dir research/helper/paper|退出码0;输出行数=候选+持仓;真实竞价行0时明确标代理/未核实;生成 cold_auction_<日期>.json/csv|把开盘价冒充9:25竞价;行数对不上候选+持仓;daily_bs 缺信号日 -> 记原因|
|B4|竞价快照|64真实快照接入预演参数(12-14盘后才用,12-13只核对参数)|同 B3 加 --auction-parquet <auc_202612.parquet>|12-13只确认参数存在(--help 可见);不实际跑真实快照|参数不存在/拼写与脚本不一致 -> 记原因,12-14前修|
|B5|竞价快照|120竞价带判定预演(样本价注入,不用真实竞价)|python3 research/helper/120_w4_paper/run.py --date 2026-12-14 --auction-json '{"<候选代码>":<前收*0.965>}' --auction-time 09:26 --out-dir /tmp/w4_dryrun|样本候选判落带[0.96,0.97];其余标未核实;产物只写 /tmp 不污染 paper/|落带判定与手算不一致;未注入者被默认判成交 -> 记原因|
|C1|到期回填|63到期/持仓回填检查|同 A1 命令重跑后查 paper/cold_<信号日>.json 持仓段:首批2只到期日(12-23)与已持有天数|持仓2只在册;到期日/持有天数与交易日历一致;未到期不提前平仓记账|持仓丢失/重复;到期日算错;12-10/11收盘仍缺却已记收益 -> 标未核实|
|C2|到期回填|120次日收盘回填检查|查 paper/w4_2026-12-09.json 结果段:竞价/次日收盘字段|无数据字段全标未核实;有日线后才填毛收益与净收益(毛-0.5%)|未核实字段被填0或估算值冒充 -> 记原因,不改规则|
|C3|到期回填|64竞价表现回填检查|查 paper/cold_auction_<日期>.json:每行竞价/代理标记|每行标记真实竞价或开盘代理;缺口%可复算|标记缺失;缺口%与(开盘/昨收-1)对不上|
|D1|汇总判定|三链路结论汇总写124报告|汇总 A/B/C 每项 pass/fail+证据路径,写 research/helper/124_*/report.md(P2表开头)|每项有结论与证据;失败项写原因不改规则;未核实不编|任一项无结论;失败被写成通过;数字无出处|
|D2|汇总判定|12-14开盘前时序确认|核对:9:20前120候选/9:25竞价快照/9:26落带判定/15:30后63生成次日候选|时序表与63/64/120报告口径一致;冲突项列明|时序冲突未列明;把12-13(周日)dry-run误当真实竞价日|

## 注意
- 12-13为周日，无真实9:25竞价；竞价链路只验工作流/脚本/参数与样本注入（B5），真实快照12-14盘后经64的`--auction-parquet`接入，之前一律标未核实/开盘代理，不冒充。
- 命令中`<信号日>`=执行时最近交易日、`<候选代码>`取A2产物首只；B5产物只写/tmp，不污染paper/。
- 403/429立即停并记录，不重试不绕；失败写原因不改规则（124原文）；纸面only，不下单、不动真钱。
- 未核实：crawl-auction.yml与auction-0930.yml的触发时刻/最近run结论本项未读（B1在12-13核对）；63的seed candidates.csv路径以62目录实际文件为准（A1执行时确认）。
