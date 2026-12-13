# 1708 缺失标注法与记录器字段联动：1703四码与1681修复稿字段映射校验（2026-12-13）

只记录映射校验，不采集、不补造、不判定就绪、不报过线、不改1665预注册、不动真钱、不下单。1703四码为`not_captured`/`route_unverified`/`script_not_ready`/`upstream_missing`（公共字段含`status`/`missing_reason`/`substitute_used`）；1681修复稿于2026-12-13用PAT成功拉取（`research/helper/1681_task/report.md`，结论：映射错位4→0、checks 23/23、完全消除1项`close_price`、残余明标3项`signal_price`/`first_min_price`/`slippage_pct`、只记录待12-14开盘前冻结不改1665预注册）。校验口径：以1681 report文本实际出现的字段名为准；1672记录器20字段未在1681中逐一列名，故`status`/`missing_reason`/`substitute_used`是否已含在20字段内未核实，下表「无落点」指1681文本内无落点，不等于记录器内不存在。

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（4码×字段映射校验表，新增试次0；纸面样本0） | 记录日2026-12-13；对象为1703四码与1681修复稿字段（待12-14开盘前冻结） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 09:25竞价/09:31首分钟（09:32汇总截止）/收盘后逐腿；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 四码在1681文本内均无`missing_reason`落点字段，缺口逐条见下，只记录，校验见output.txt |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1547-1213/1708_task && python3 run.py > output.txt 2>&1`

## 1681文本实际出现的字段/取值（拉取核实）

`signal_price`、`price_source`（`prev_close_raw`/`official_preclose`二选一）、`recorder_signal_price`、`prev_close`、`limit_price`、`first_min_price`、`first_min_source`、`first_min_time`、`close_price`、`side`、`strategy_id`、`notes`（`entry_close`/`exit_close`/`morning_proxy`标签）、`slippage_pct`、`print_slippage_pct`、`dev_auction_signal_pct`、`dev_close_first_pct`、`leg_date`；缺失取值仅`missing_first_min`（首分钟无源）与泛称`missing`（数据源未就绪腿照1665记）。1681文本内`status`/`missing_reason`/`substitute_used`/`route`/`script`英文词出现次数均为0（脚本核数，见output.txt）。

## 四码逐一映射（1703 → 1681）

| 1703码 | 1703落点（公共/专属字段） | 1681对应字段/取值 | 映射判定 |
|---|---|---|---|
| `not_captured`（当日未采到） | `missing_reason` + `status=missing`/`missing_first_min`，数值留空 | `first_min_price`无源记`missing_first_min`；未就绪腿记`missing`；`signal_price`/`close_price`/`slippage_pct`无各自缺失取值 | 部分落点：只有状态取值、无`missing_reason`字段承接此码，`signal_price`/`close_price`缺失时记法未核实 |
| `route_unverified`（路线未验证可达） | `missing_reason` + `source_route`/`route_id` | `price_source`二选一、`first_min_source`（来源+时间戳+`bar_close`/`last_trade`）；竞价/首分钟源12-14可达性明标未核实 | 部分落点：来源字段可记「用了哪条」，无字段记「路线未验证」这一状态本身 |
| `script_not_ready`（脚本未盘前就绪） | `missing_reason` + E6`script_ready_at`/`first_min_status` | 残余明标「首分钟无数据无抽取脚本（1663），12-14可得性未核实」；无脚本就绪字段 | 无落点：1681只在残余文字中提及，无字段区分「脚本未就绪」与「数据未到」，两者在1681同记`missing_first_min` |
| `upstream_missing`（上游缺失传导） | `missing_reason` + E8/E10的`snapshot_ref`/`first_min_price_ref`引上游status | `slippage_pct`须竞价+首分钟齐才可算（09:31后）；`dev_auction_signal_pct`依赖`signal_price`口径 | 无落点：依赖关系在定义中写明，但上游缺失时`slippage_pct`记什么状态/原因，1681未给字段或取值 |

公共字段对照：1703的`status`在1681只有取值（`missing`/`missing_first_min`）无字段名；`missing_reason`、`substitute_used`在1681文本内均无对应字段——禁止替代在1681以散文纪律出现（不用日线价冒充首分钟、不编价、`print_slippage_pct`禁止填入62腿`slippage_pct`），无布尔字段留痕。`captured_at`/`recorded_at`/`raw_ref`在1681的对应物仅`first_min_source`内含时间戳，其余未核实。

## 缺口逐条（无码无字段 / 有字段无码）

无码无字段（1703有码、1681文本无落点字段）：
1. `script_not_ready`无字段：与`not_captured`同塌缩为`missing_first_min`，事后无法区分脚本问题与数据问题。
2. `upstream_missing`无字段：`slippage_pct`上游（竞价/首分钟）缺失时的状态与原因无记法。
3. 四码共同的承接字段`missing_reason`在1681文本内不存在（是否在1672的20字段内未核实）；`substitute_used`同。

有字段无码（1681有字段/残余、1703四码覆盖不到）：
4. `signal_price`的`price_source=prev_close_raw`（非官方preclose）是「替代源已用」情形，四码中无码对应（`route_unverified`只表路线未验证，不表已用替代源）；与`substitute_used=false`通则的关系未核实，待冻结时对齐，不在本项改口径。
5. `close_price`完全消除映射错位后，1681未给其缺失记法；1703侧E8/E10亦无收盘价专属码，只有泛用`not_captured`。
6. `notes`标签（`entry_close`/`exit_close`/`morning_proxy`）与`slippage_pct`晨间代理定性属口径标注，非缺失，四码不覆盖，属正常无码，不记为缺陷。
7. `dev_close_first_pct`只记录不判死（1665），其上游缺失记法同第2条，未核实。

## 未核实（原样保留，不新增证据）

1672记录器20字段全表（1681未逐一列名）、`status`/`missing_reason`/`substitute_used`是否已在20字段内、09:25三路线与首分钟源12-14可达性、官方preclose到源时点、1681冻结执行人——均未核实。本项只校验「码与字段对不对得上」，不判定就绪、不改1665预注册；缺口是否在12-14开盘前冻结时补字段，属冻结清单事项，本项不预断。

## 结论

1703四码与1681修复稿字段映射校验完成：`not_captured`/`route_unverified`部分落点（有状态取值/来源字段、无`missing_reason`承接），`script_not_ready`/`upstream_missing`在1681文本内无落点字段，另有`price_source`替代源与`close_price`缺失记法两处有字段无码；只记录，来源可达性全部未核实，不判定就绪、不改1665预注册。
