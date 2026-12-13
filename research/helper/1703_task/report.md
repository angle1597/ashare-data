# 1703 冻结清单当日不可补造项清单：1698当日快照/首分钟4项记录字段与缺失标注法（2026-12-13）

只记录字段与标注法，不采集、不补造、不判定就绪、不动真钱、不下单。对象：1698「当日快照/首分钟」4项（E5-0925、E6-0932、E8-close-daily、E10-close-W4），均为2026-12-14当日窗口、错过不可事后补造（E8/E10收盘后只汇总，源头仍是当日上午快照/首分钟）。字段为本项拟定的最小记录集，非既有源表schema；各源可达性、09:25三路线哪条可达、首分钟脚本补齐时点仍全部未核实。

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（4项字段/标注表，新增试次0；纸面样本0） | 记录日2026-12-13；对象为2026-12-14当日不可补造4项（1698） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 09:25快照/09:31首分钟（09:32汇总截止）/收盘后汇总；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 4项记录字段与缺失标注法已列，来源可达性全部未核实，只记录，校验见output.txt |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1527-1213/1703_task && python3 run.py > output.txt 2>&1`

## 公共记录字段（4项共用）

`item_id`、`trade_date`、`capture_window`、`captured_at`（Asia/Shanghai，如实记实际采集时刻）、`source_route`、`raw_ref`（原始产物路径/引用，无则留空）、`status`、`missing_reason`、`substitute_used`、`recorded_at`。

## 逐项专属字段与缺失标注

| 条目 | 当日窗口（1698） | 专属记录字段 | 缺失时status | 缺失标注法 |
|---|---|---|---|---|
| E5-0925 | 2026-12-14 09:25当日采集 | snapshot_status、route_id（三路线哪条未核实）、row_count、universe_covered | missing | snapshot记missing，不插补；2026-12-11测试快照不替代；数值字段留空不填0 |
| E6-0932 | 脚本须盘前就绪；数据09:31后、09:32汇总截止前 | script_ready_at、first_min_status、extracted_at、row_count | missing_first_min | 记missing_first_min；脚本未盘前就绪与数据未到分别写missing_reason；不以09:32后数据冒充首分钟 |
| E8-close-daily | 快照09:25当日；计数汇总收盘后 | snapshot_ref（E5状态）、daily_ref、count_value、count_computed_at | missing | 无09:25快照则count_value留空、status记missing，不编计数；快照缺失与日线缺失分开记missing_reason |
| E10-close-W4 | 快照/首分钟当日上午；成交汇总收盘后 | auction_snapshot_ref（E5状态）、first_min_price_ref（E6状态）、fill_summary_status | missing | 竞价/首分钟任一缺失则只记缺失因，fill_summary_status记missing，不编成交价 |

## 缺失标注通则（本项拟定，非既有证据）

- status只用`missing`/`missing_first_min`（E6专用）表缺失；缺失时数值字段留空，空≠0，禁止以0、昨值或均值填充。
- `missing_reason`码：`not_captured`（当日未采到）、`route_unverified`（路线未验证可达）、`script_not_ready`（脚本未盘前就绪）、`upstream_missing`（上游E5/E6缺失传导，E8/E10用）；一因一码，多因并列不合并。
- `substitute_used`恒记false：禁止插补、禁止以测试快照/迟到数据替代、禁止事后补造；迟到采集如实记`captured_at`，不改标为窗口内。
- E8/E10的`snapshot_ref`/`first_min_price_ref`直接引E5/E6的status，上游缺失不另造新状态，只加`upstream_missing`因。

## 未核实（原样保留，不新增证据）

09:25三路线哪条可达、首分钟显式抽取脚本补齐时点、4项源可达性与责任线、字段是否与最终记录器（1672，20字段）兼容——均未核实。本表只定「记什么字段、缺了怎么标」，不说明当日能否采到。

## 结论

1698当日不可补造4项（E5/E6/E8/E10）的公共+专属记录字段与缺失标注法（missing/missing_first_min、空≠0、禁止替代插补）已列明，只记录，来源可达性全部未核实。
