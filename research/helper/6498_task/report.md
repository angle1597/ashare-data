# HELPER 6498 isST缺口回填源判定

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 主板日线最新2026-12-17；2026-12-09~12-17共7个交易日isST/amount/turnover缺口各22336行（逐日3192/3192/3191/3191/3191/3189/3190，12-08缺口0）；本项为回填源判定，不跑收益 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（本项不构造交易，不报收益数字） |
| 结论一句 | 22336行缺口无可核实PIT回填源（本地cninfo/tencent数据产物0、supplement不存在），维持fail-closed HOLD 0/30、停逐轮重复实查、新数据源过2824六项验收才重开,formal_pass=0（6498_task） |

## 判定依据（本地实查，未联网、未回填）

- 缺口实查：日线 `data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz` 最新2026-12-17，12-09起isST/amount/turnover三字段整段为空，合计22336行，与6493实查一致；PIT isST历史源bs_aligned_v2/turn_aligned_v2止2026-12-08（2816）。
- cninfo：本地文件名命中仅1份调研笔记（research_notes/.../source-07-announcements-cninfo-eastmoney.md），无数据产物；该笔记证cninfo只有announcementTime（公告日、午夜时间戳），无ST生效日字段——公告日≠生效日，用公告日冒充PIT生效日会错位戴帽/摘帽时点，不可核实，不采。
- Tencent：本地文件名命中0，无amount回填产物；既有探针证据（命中缺口行）全量限流未核实，本项未联网复探（按题面），探针≠全量可得源，不采。
- 补数通道：`data-3y/supplement/`不存在（ext_fields.csv/provenance.json均无），2824六项验收当前无从通过。

## 处置与重开条件

- 维持fail-closed：62/548/632纸面HOLD 0/30不变，未知isST不填False、不回填、不转正式。
- 停逐轮重复实查：后续轮次不再重复扫描同一缺口/同一两源；仅当出现新数据源时重开——新源须逐日给出PIT isST+isST_source（生效日口径）、amount/turnover同口径全覆盖，并过2824六项验收（覆盖漏斗、源标注、provenance入账、403/429停手记录），全过才解除HOLD且自次一信号日起记候选。
- 未核实：Tencent全量限流、cninfo公告正文内生效日可否结构化提取（需PDF解析，未做）、daily_bs.parquet延段内容（本机不可读，2816）。

可复跑：`python3 ~/workspace/6498_task/run.py`（exit=0），输出存同目录 output.txt。

```text
input /home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
asof 2026-12-18 08:50 Asia/Shanghai
2026-12-08 rows 3192 isST_gap 0 amount_gap 1 turnover_gap 1
2026-12-09 rows 3192 isST_gap 3192 amount_gap 3192 turnover_gap 3192
2026-12-10 rows 3192 isST_gap 3192 amount_gap 3192 turnover_gap 3192
2026-12-11 rows 3191 isST_gap 3191 amount_gap 3191 turnover_gap 3191
2026-12-14 rows 3191 isST_gap 3191 amount_gap 3191 turnover_gap 3191
2026-12-15 rows 3191 isST_gap 3191 amount_gap 3191 turnover_gap 3191
2026-12-16 rows 3189 isST_gap 3189 amount_gap 3189 turnover_gap 3189
2026-12-17 rows 3190 isST_gap 3190 amount_gap 3190 turnover_gap 3190
max_date 2026-12-17 total_isST_gap_from_1209 22336
cninfo filename_hits 1 ['research_notes/ashare-weekly-top-gainers-deep-research-20261210-2034/notes/source-07-announcements-cninfo-eastmoney.md']
tencent filename_hits 0 []
supplement_dir_exists False ext_fields False provenance False
exists 18w-work/bs_aligned_v2.npz True 28960007
exists 18w-work/turn_aligned_v2.npz True 16213104
exists helper2816_2820/2816_isST延段通道/report.md True 6973
exists helper2821_2825/2824_isST验收器/report.md True 6542
exists 6493_task/report.md True 1612
cninfo_tencent_data_products 0 [] (md notes/library code excluded)
verifiable_PIT_backfill_source_on_disk False
verdict: isST gap 22336 rows 2026-12-09..2026-12-17, no cninfo/tencent backfill product and no supplement on disk; cninfo announcement date != ST effective date and Tencent amount probe full-volume rate-limit unverified (prior evidence, not re-probed); no verifiable PIT backfill source, maintain fail-closed HOLD 0/30, stop per-round re-checks, reopen only on new data source passing 2824 six-item acceptance
formal_pass=0
```
formal_pass=0。
