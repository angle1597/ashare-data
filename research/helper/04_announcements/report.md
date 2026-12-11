# 第4项 历史公告分类表（2021–2026 主板六类）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值 t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 分类行 45598／独立周数不适用（数据表，非交易） | 公告日 2021-01-04..2026-11-30；爬取日历日 2021-01-01..2026-11-30 共 2160 天，done 2160，缺 0 | 沪深主板代码前缀 600/601/603/605/000/001/002/003；不剔 ST、不剔退市（公告时点原样保留，下游回测按 point-in-time isST 自行过滤）；原始主板公告 2235859 行、3197 只代码 | 不适用（无入场/离场）；给出 disclose_ts、bucket（盘前/盘中/盘后）、signal_date（首个可交易日）供第7/8/103项用 | 不适用 | 不适用 | 不适用 | 见逐年表（2021–23 合计 8591+8355+7652；2024–26 合计 7437+7436+6127） | 见 §3 逐年表 | 不适用 | 不适用 | 不适用 | 六类公告表已全量建成（2160/2160 天、45598 行、时间戳 100% ei_time），但业绩预增类只认标题明示方向、严重低估真实预增数，第8项用前须补方向数据。 |

可复跑命令：`python3 research/helper/04_announcements/run.py --raw-glob 'data_raw*/ann_raw_*.parquet' --out classified`（原始分片为本地爬取产物、未入仓；爬取脚本 backfill2.py / fill_missing.py 同目录，403/429 立停并写 checkpoint）。表内数字从同目录 output.txt 原样复制。

## 1. 工单原文

HELPER_TODO 第4项：「历史公告分类表：2021–2026 主板「控股权变更／实控人变更」「业绩预增／扭亏」「回购方案」「增持计划」「重大合同」「资产重组」，含公告日和公告时间（盘前／盘中／盘后）。」

## 2. 数据源与覆盖漏斗

- 源：东方财富公告接口 np-anotice-stock.eastmoney.com/api/security/ann（ann_type=SHA,SZA），按日历日逐日爬，page_size=100；只留主板前缀代码。字段：art_code, code, name, title, type_name, type_code, notice_date, display_time, ei_time, source。
- 爬取覆盖：expected_days=2160 done_days=2160 missing_days=0（2021-01-01..2026-11-30；2026 年止于 11-30，12 月未爬）。中途缺的 13 个 3 月峰值日（2021-03-25/31、2022-03-22/30/31、2023-03-25/28/31、2024-03-27/28、2025-03-28/29、2026-03-28）已用 fill_missing.py 补齐；全程未遇 403/429（blocked=null）。
- 漏斗：原始分片合并去重（art_code+code）2235859 行、3197 只代码 → 标题关键词六类命中 45598 行（2.04%），合并后重复 0。逐月 raw/classified 见 coverage_by_month.csv。
- 时间质量：time_quality 全部 ei_time（45598/45598），无 date-only 回退。disclose_ts 范围 2020-12-31 15:33:05..2026-11-30 22:00:01（notice_date 为 2021-01-04 起，披露在前一晚属正常）。

## 3. 六类计数（output.txt 原样）

```
CAT ctrl_change 控股权变更/实控人变更 rows=4029 codes=885 range=2021-01-04..2026-11-28 codes_cov=885/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=37 bucket_intra=58 bucket_post=3934 stage={'other': 1482, 'plan': 1382, 'progress': 906, 'done': 259}
CAT earn_up 业绩预增/扭亏 rows=2734 codes=971 range=2021-01-04..2026-10-21 codes_cov=971/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=5 bucket_intra=15 bucket_post=2714 stage={'other': 2716, 'plan': 17, 'progress': 1}
CAT buyback 回购方案 rows=4838 codes=1406 range=2021-01-04..2026-11-28 codes_cov=1406/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=21 bucket_intra=38 bucket_post=4779 stage={'plan': 2646, 'other': 1941, 'done': 130, 'progress': 121}
CAT increase 增持计划 rows=4212 codes=1041 range=2021-01-04..2026-11-28 codes_cov=1041/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=27 bucket_intra=51 bucket_post=4134 stage={'plan': 1736, 'progress': 1257, 'done': 1219}
CAT contract 重大合同 rows=7703 codes=1026 range=2021-01-04..2026-11-28 codes_cov=1026/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=63 bucket_intra=179 bucket_post=7461 stage={'other': 6062, 'plan': 1037, 'progress': 591, 'done': 13}
CAT restructure 资产重组 rows=22082 codes=1093 range=2021-01-04..2026-11-30 codes_cov=1093/3197 time_not_ei_rate=0.0000 signal_null=0 bucket_pre=280 bucket_intra=162 bucket_post=21640 stage={'other': 15472, 'progress': 3145, 'plan': 3061, 'done': 404}
```

逐年（coverage_by_year.csv）：

```
year         2021  2022  2023  2024  2025  2026
buyback       583   591   698  1488   685   793
contract     1576  1610  1474  1228  1068   747
ctrl_change   663   630   624   579   834   699
earn_up       625   729   405   317   304   354
increase      432   520   549  1173   835   703
restructure  4712  4275  3902  2652  3710  2831
```

分年分片行数：2021 8591、2022 8355、2023 7652、2024 7437、2025 7436、2026 6127（2026 止 11-30）。每分片 parquet+csv 各一份，单文件 <2.5MB。

bucket 总体：post 44662、intra 503、pre 433。盘中/盘前占比极低与披露时点分布一致（ei_time 小时分布以 15–22 时为主）。09:15–09:30 竞价窗交易日行仅 3 行，现规则归 post（signal 推下一交易日，保守）。

## 4. 分类规则（标题关键词，优先级）

优先级：ctrl_change > restructure > earn_up > buyback > increase > contract；all_matches 列保留全部命中（多重命中仅 12 行）。stage 列：plan（预案/方案/计划/提议/筹划/提示性）/ progress（进展/实施情况）/ done（完成/完毕/实施结果）/ other，下游事件研究应按 stage 过滤（如第7项取 ctrl_change 的 plan+提示性首披露，剔 progress/done 的重复事件）。

- ctrl_change：实际控制人变更/实控人变更/控股股东变更/控制权变更/控制权转移/要约收购/表决权委托/控制权拟发生变更等；排除变更名称/住所/工商登记/免于要约/变更承诺。裸「协议转让」不算（未必易主）。
- restructure：重大资产重组/资产重组/发行股份购买资产/重组预案/草案/报告书/吸收合并。含业绩承诺核查、持续督导等后续文件（stage=other 占 15472/22082），用时须过滤。
- earn_up：业绩预告/预增/快报标题含预增/扭亏/增长/上升/盈利且不含预减/预亏/首亏/下降/亏损；或扭亏为盈。
- buyback：回购股份方案/回购公司股份/股份回购 + 方案/预案/报告书/提议/计划等。
- increase：增持 + 计划/预案（含进展/完成类，stage 区分）。
- contract：重大合同/中标（排除纠纷/诉讼/仲裁/解除/中标土地/竞得土地），或签订…合同（排除监管协议等）。

时间口径：disclose_ts=ei_time；bucket：pre <09:15、intra 09:30–15:00、post ≥15:00 或非交易日；signal_date：交易日盘前=当日，其余=下一交易日（交易日历 trading_days.txt，v2 cache 2020-09-28..2026-12-08）。announce_date=notice_date（与 disclose 日期可差一天，以 disclose_ts 为准做 PIT）。

## 5. 已知缺口与限制（未核实处明示）

1. **earn_up 严重低估**：原始标题含「业绩预告」共 15970 行，但绝大多数标题不写方向（如「2024年度业绩预告」），本表只收标题明示预增/扭亏的 2734 行。真实预增/扭亏数未核实。第8/103项用前须从公告正文或业绩预告结构化数据补方向与幅度，不能直接用本类计数当事件全集。
2. 分类只看标题、不看正文：标题不含关键词的同类事件漏检（如控制权变更只写「股份转让协议」者）；含关键词的督导/核查/更正类文件会混入（靠 stage 与标题二次过滤）。抽检 2024-04 分片六类标题均对题，但全量精确率/召回率未核实（无人工标注集）。
3. 2026 年只到 2026-11-30；2026-12 公告未爬（与回测区间止于 11-30 一致）。
4. 原始分片（约 75MB）未入仓，只入仓分类表与脚本；复跑 run.py 需先用 backfill2.py/fill_missing.py 重爬原始数据（逐日、约数小时量级，未核实）。
5. ei_time 为东财披露时间，未与巨潮/交易所官方时间逐条核对（cninfo 抽检脚本上一轮已写、未在本轮跑完，结果未核实）。

## 6. 文件清单

- ann_classified_2021..2026.parquet / .csv：分类表分年分片（列：code, name, announce_date, disclose_ts, time_quality, bucket, signal_date, category, category_cn, stage, all_matches, title, type_name, type_code, art_code, source）
- coverage_by_month.csv / coverage_by_year.csv：覆盖漏斗
- run.py：合并+分类+分片+覆盖统计（一键复跑）；backfill2.py / fill_missing.py：原始爬取与补缺（403/429 立停）
- trading_days.txt：signal_date 用交易日历
- output.txt：run.py 完整输出（本报告数字出处）
