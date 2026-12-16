# 5661 632 raw补数第一步验收：窄窗回填只能走 crawl-ann 的 start/end（backfill-ann 只有整年 years），输入清单与12条验收标准已核、未执行

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 管道验收项，不新增回测样本。本地只读核查30项（A01–A16/B01–B04/C组8项/D01–D02）全对齐、验收标准12条（E01–E12）；本地12月raw 16,643行/10列/去重键重复0；纸面0/30，独立周 n/a |
| 区间 | 回填目标窗2026-12-01~12-07（12-01~06逐日0行、12-07周一106行）；量级基准12-07~12-16相邻日（12-17当日未完250行不入基准）；核查日2026-12-17 |
| 宇宙与 ST/退市口径 | 沿632冻结口径，不筛股、不改定义；ann.py主板前缀过滤（600/601/603/605/000/001/002/003）；PIT isST/amount缺失沿5640、fail-closed |
| 入场与离场时点 | n/a（只验收不执行回填、不dispatch workflow） |
| 成本 0.25%/0.5%/1% | n/a（验收项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真OOS；632纸面 HOLD 0/30不变 |
| 结论一句 | 5655五步第一步验收通过但须纠正载体：backfill-ann.yml只有years整年矩阵、无法窄窗回填12-01~07，确切输入是手工dispatch crawl-ann.yml填start=2026-12-01/end=2026-12-07（date空、force=0），其inputs与ann.py的START/END env对齐；最高风险是common.fetch_asset下载旧资产不查返回码、失败时publish --clobber会以部分数据覆盖现有16,643行，故执行前必须先快照，验收按12条（E01–E12）逐项过才算补数成功；本项未执行回填、未dispatch，632 HOLD 0/30，formal_pass=0 |

可复跑命令：`cd ~/workspace/5661_task && python3 run.py > output.txt`（exit=0，复跑逐字一致已验；纯本地只读解析，源文件哈希前后不变）。

formal_pass=0（管道验收项，不涉及过线候选，不跑五线/分半，不改冻结定义；未推仓库、未改HELPER_TODO/DAILY、未执行回填、未联网爬取、未动真钱/未下单）。

## ann.py / common.py 实核（output.txt A01–A16）

- **START/END解析**：`START`非空才进回填分支，`fromisoformat`解析（须`YYYY-MM-DD`）；`END`缺省=`today_cn()`——只填start会一路回填到今天，必须双填。`start>end`或格式错：前者全窗0行`SystemExit("no rows")`不发布、后者抛错，均不写资产（安全）。
- **迭代与过滤**：回填分支不做交易日检查，[s,e]闭区间逐自然日fetch（含周末）；日常分支才`exit_if_not_trading`（FORCE=1可跳过），窗为DATE前4天~后1天。回填时date/force被忽略。
- **notice_date口径不对称**：em取API返回`notice_date[:10]`（非强制=查询日），cninfo强制`notice_date=查询日`（seDate=day~day）。分月按notice_date年月分组upsert——em跨日/跨月notice_date会生成相邻日/相邻月行甚至`ann_202611.parquet`并改写该月资产（月份边界风险，E07/E09盯）。
- **去重/输出/发布**：Release `ann`的`ann_YYYYMM.parquet`，旧+新concat后按`[art_code,code]`去重keep=last（新覆盖旧、旧行不因本次未抓到被删）；publish仅GitHub Actions内`gh release upload --clobber`（无版本），本地跑只写`data/`不发布。schema 10列：art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source。
- **403/429缺口**：ann.py/common.py均无状态码检查与立停逻辑；`retry`通用重试4次（2/4/6s）后，`fetch`把单源失败只打印`fail:`便继续另一源、照常发布部分数据且退出码0。单日/单源0行无校验——双源缺一靠E02/E05人工验收兜底，与「403/429立停记录」纪律不完全一致，执行时日志出现`fail:`/`retry:`即停下记录、不判过。

## workflow 对照（output.txt B01–B04、C组）

| 项 | backfill-ann.yml | crawl-ann.yml |
|---|---|---|
| inputs | 仅`years`（JSON列表，默认[2021..2026]，无required标记） | `date`/`force`/`start`/`end`（默认空/0，无required标记） |
| env传递 | START/END由年份矩阵硬编码`{y}-01-01`/`{y}-12-31` | DATE/FORCE/START/END全透传，与ann.py接口对齐 |
| 窄窗12-01~07 | **不能**；years=[2026]即整年重抓（含未来日、timeout340、整年12个月资产全改写） | **能**：dispatch填start/end即窄窗回填 |
| 权限/并发 | contents:write；**无concurrency组**，可与crawl-ann并发竞态同一资产（下载-合并-上传clobber，后写覆盖先写） | contents:write；concurrency组crawl-ann、cancel-in-progress=false；timeout120 |
| 依赖 | requests/pandas/pyarrow（回填分支不调is_trading，够用） | 另含eltdx/baostock（日常分支交易日判断用） |
| classify | 无 | 无（均无自动接线，沿5655） |
| schedule | 无（仅dispatch） | UTC11:00周一至五=北京19:00日常跑，inputs为空走日常分支 |

## 确切输入清单（未执行，待批准后照此dispatch）

1. **执行前快照**（E01）：下载Release `ann`的`ann_202612.parquet`留档，记行数/逐日/双源/schema/键集hash；无快照不dispatch（防fetch_asset下载失败静默clobber，见下）。
2. **载体**：`crawl-ann.yml` workflow_dispatch（**不用**backfill-ann.yml）。
3. **inputs**：`start=2026-12-01`、`end=2026-12-07`、`date=''`、`force='0'` → env `START=2026-12-01 END=2026-12-07`。
4. **时机**：避开北京19:00日常crawl-ann在跑时段（concurrency组会排队不取消，但避免与日常窗重叠混淆对账）；确认backfill-ann无在跑任务（无concurrency组，E11）。
5. **不做**：不改workflow/脚本、不顺带跑classify（5655步2–4另行）、不扩窗到12-08以后（END填错到今天会重抓12-08~17并改写当日未完的12-17）。

## 验收标准12条（output.txt E01–E12，量级依据D01–D02）

量级基准（本地12月raw实测，output.txt逐日双源）：周二~周六全量日1,756~3,319行/日（12-08~12、15、16共7日）、周一106/189行（12-07/14）、周日1行（12-13）；双源每日量级接近（差<2%）。故5655「逐日>0」须按星期分档修正：12-06周日≈0是正常、12-07周一106行其实已在周一正常量级内（em59/cninfo47双源齐全），存疑程度低于5655表述，但纳入回填窗去重合并无害、且可验证是否漏抓。

- E01 执行前快照齐全（行数/逐日/双源/schema/键集hash），无快照不dispatch。
- E02 日志7天逐日fetch计数齐全且无`fail:`/`retry:`行；有则停并记录，不判过（403/429纪律）。
- E03 notice_date逐日：12-01~05（周二~周六）各≥1,000行（相邻全量日min 1,756留余量）。
- E04 12-06（周日）允许0~数行不以>0判；12-07（周一）最终≥106且与周一106~189量级可比，若回填后仍恰106且日志fetch计数亦小，记「未证漏抓」不强判失败。
- E05 双源齐全：12-01~05每日em与cninfo均>0且量级接近；单源缺失=不过（fetch吞失败的兜底）。
- E06 总行数≥16,643且旧键集⊆新键集（零丢失）；`[art_code,code]`重复=0。
- E07 schema与现10列全等（列名/顺序）；notice_date无空、无2026-12外日期（有则逐条说明em溢出）。
- E08 12-08~17逐日行数与快照一致；em跨日notice_date溢出致增须逐条对账，减少=不过。
- E09 发布日志只出现`ann_202612.parquet`；出现`ann_202611`等相邻月=停下核对跨月溢出后再验收。
- E10 upsert日志最终行数≥16,643；小于即下载合并失败已被clobber，立即用E01快照恢复并记录。
- E11 执行窗无backfill-ann/日常crawl-ann并发。
- E12 本步只验收raw；搬运改名/续日历/classify（5655步2–4）与632纸面append不在本步，HOLD不因本步解除，PIT isST/amount补齐后另行判定。

## 缺口/风险汇总

1. **最高**：`common.fetch_asset`下载旧资产不查返回码（gh check=False），下载失败→old=None→只写新抓行→publish --clobber覆盖16,643行。E01快照+E10行数闸是唯一防线（脚本内无）。
2. backfill-ann无窄窗inputs且无concurrency组：误用即整年重抓+与日常竞态；本步明确禁用该载体。
3. 单源失败静默发布（退出码0）、403/429无立停：靠E02/E05日志与双源验收兜底。
4. END缺省今天、start/end单填不对称（只填end被忽略走日常）：输入清单双填并复核。
5. em notice_date溢出跨日/跨月：E07–E09对账；cninfo无此问题。
6. Release线上`ann_202612`现状与本地16,643行副本是否一致：未核实（本项不联网）；E01快照时以线上为准重记基准，E06/E10的16,643随之更新。

## 未核实与边界

- Release线上资产现状、回填实际产出行数/耗时、em查询日与notice_date的精确对应关系、12-01~06缺口成因：未核实。
- 本项纯本地只读：ann.py/common.py/两workflow/12月raw五文件sha256前后不变（output.txt），未执行回填、未dispatch、未联网、未推仓库、未改HELPER_TODO/DAILY。

## 结论

5661完成：第一步验收30项全对齐、验收标准12条定版，关键纠正为窄窗回填走crawl-ann的start/end而非backfill-ann整年years，确切输入start=2026-12-01/end=2026-12-07，执行前快照防clobber覆盖16,643行；未执行回填，632 HOLD 0/30，formal_pass=0，不报过线。
