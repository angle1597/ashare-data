# 1713 missing_reason承接字段补齐设计：1708缺口7条逐条字段定义与1681/1703同步改法（2026-12-13）

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（7条字段定义表，新增试次0；纸面样本0） | 记录日2026-12-13；对象为1708缺口7条（待12-14前冻结） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 09:25竞价/09:31首分钟（09:32汇总截止）/收盘后逐腿；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 7条逐条字段定义与1681/1703同步改法已列，只记录待12-14前冻结，不判定就绪，校验见output.txt |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-20261213-1557/1713_task && python3 run.py > output.txt 2>&1`

只记录设计、待12-14前冻结，不采集、不补造、不判定就绪、不报过线、不改1665预注册、不改1681/1703原文、不动真钱、不下单。来源（PAT拉取核实）：1708 `research/helper/1708_task/report.md`（缺口7条：无码无字段3条+有字段无码4条，四码`not_captured`/`route_unverified`/`script_not_ready`/`upstream_missing`）；1703 `research/helper/1703_task/report.md`（公共字段含`status`/`missing_reason`/`substitute_used`，`substitute_used`恒false通则）；1681 `research/helper/1681_task/report.md`（`signal_price`/`price_source`/`first_min_price`/`close_price`/`slippage_pct`/`dev_close_first_pct`/`notes`等，残余明标3项）。1672记录器20字段是否已含公共三字段未核实（1708原样保留），下表「增字段」在冻结时若已含则改为「确认已含并留痕」，二选一，不预断。

## 公共承接字段（缺口3先行，其余各条引用）

| 字段名 | 类型 | 取值域 | 缺失标注 |
|---|---|---|---|
| `status` | enum | `ok`/`missing`/`missing_first_min`（E6/首分钟专用） | 缺失必填后二者；正常`ok` |
| `missing_reason` | enum[]（一因一码、多因并列不合并，沿1703） | 子集 of 四码；正常留空 | `status≠ok`时必填非空；正常留空，空≠无因未填（靠status区分） |
| `substitute_used` | bool | `true`/`false` | 缺失且未替代=`false`；已用替代源见缺口4（与1703恒false冲突待冻结） |
| `upstream_ref` | ref\|null | 上游腿/条目引用（如E5/E6或竞价/首分钟腿） | `upstream_missing`时必填，其余留空 |

## 1708缺口7条逐条字段定义

| # | 缺口（1708） | 字段名 | 类型 | 取值域 | 缺失标注 | 与1703四码同步 | 与1681字段同步改法（冻结时执行，本项不改原文） |
|---|---|---|---|---|---|---|---|
| 1 | `script_not_ready`无字段，与`not_captured`塌缩为`missing_first_min` | `script_ready_at`+`missing_reason` | timestamp\|null / enum[] | 时刻或空；码见公共表 | 脚本未盘前就绪：`status=missing_first_min`+`script_not_ready`+`script_ready_at`留空（或记实际就绪时刻并标迟到）；脚本就绪但数据未到：`not_captured`。两者不再塌缩 | 主码`script_not_ready`，对照`not_captured`；1703 E6已有`script_ready_at`/`first_min_status`，直接沿用不新造 | 1681残余文字「首分钟无抽取脚本」改字段：首分钟行增`script_ready_at`，`first_min_source`为空时`missing_reason`必填 |
| 2 | `upstream_missing`无字段，`slippage_pct`上游缺失无记法 | `slippage_status`+`missing_reason`+`upstream_ref` | enum / enum[] / ref\|null | `ok`/`missing`；四码子集；上游腿引用 | 竞价或首分钟任一缺失：`slippage_pct`留空、`slippage_status=missing`、`missing_reason=upstream_missing`、`upstream_ref`引缺失腿；空≠0 | 主码`upstream_missing`（1703 E8/E10传导法推广到派生量） | 1681 `slippage_pct`定义后增状态三字段；`print_slippage_pct`禁止填入62腿纪律不变，公式/晨间代理定性不改 |
| 3 | 四码承接字段`missing_reason`及`substitute_used`在1681文本不存在 | `missing_reason`+`substitute_used`+`status` | enum[] / bool / enum | 见公共表 | `status=missing`/`missing_first_min`时`missing_reason`必填；禁止替代以`substitute_used=false`留痕，替代散文纪律 | 四码全承接：`not_captured`/`route_unverified`/`script_not_ready`/`upstream_missing`；`route_unverified`落点=`missing_reason`+1703 `source_route`/`route_id`（1681 `price_source`/`first_min_source`记已用路线，状态本身由本字段记） | 1681每腿行增公共三字段（或确认1672的20字段已含，未核实）；不用日线价冒充首分钟、不编价等散文纪律改为布尔+码留痕 |
| 4 | `price_source=prev_close_raw`替代源已用无码 | `substitute_used`+`substitute_kind`+`price_source` | bool / enum\|null / enum | `true`/`false`；`prev_close_raw`\|null；`prev_close_raw`/`official_preclose` | 非缺失：`status`不记`missing`、`missing_reason`留空；已用替代源`substitute_used=true`+`substitute_kind=prev_close_raw`；官方preclose到源后`false`+`official_preclose`。联动校验：`price_source=prev_close_raw`⇔`substitute_kind=prev_close_raw` | 不新增码；`route_unverified`不套用（只表路线未验证，不表已用替代源）；与1703「`substitute_used`恒false」通则冲突——冻结时二选一对齐（改通则为例外条款，或改`signal_price`口径），本项不预断、不改口径 | 1681 `signal_price`行`price_source`二选一保留，增`substitute_kind`联动；除权日差异未核实原样保留 |
| 5 | `close_price`缺失记法未给，1703无收盘专属码 | `close_status`+`missing_reason` | enum / enum[] | `ok`/`missing`；四码子集 | `close_price`留空、`close_status=missing`、`missing_reason=not_captured`（源未到）或`upstream_missing`（传导，填`upstream_ref`）；空不填0；`notes`的`entry_close`/`exit_close`标签仍必填 | 主码`not_captured`（泛用，不新造收盘专属码），传导时`upstream_missing` | 1681 `close_price`逐腿行增`close_status`；`side`+`strategy_id`定角色、逐腿拆行不变 |
| 6 | `notes`标签与晨间代理定性属口径标注、正常无码 | （无新增字段）`notes` | enum标签 | `entry_close`/`exit_close`/`morning_proxy`（62腿） | 不记`missing`、不填`missing_reason`；标签本身缺失才对`notes`记`not_captured`（字段级，非价格缺失） | 四码不覆盖，正常无码，不新增码 | 1681 `notes`纪律不变；冻结校验清单增必填检查一项 |
| 7 | `dev_close_first_pct`上游缺失记法未核实（同第2条） | `dev_close_first_status`+`missing_reason`+`upstream_ref` | enum / enum[] / ref\|null | `ok`/`missing`；四码子集；上游腿引用 | `close_price`或`first_min_price`任一缺失：`dev_close_first_pct`留空、状态`missing`、`missing_reason=upstream_missing`、`upstream_ref`指明缺哪腿；只记录不判死沿1665 | 主码`upstream_missing` | 1681 `dev_close_first_pct`旁增状态三字段；定义与不判死口径不改 |

## 冻结时同步清单（只记录，执行人/时点未核实）

1. 1681侧：按上表增字段/状态字段（或确认1672的20字段已含后留痕），旧稿不静默改写、改动留痕；冻结后改任一定义=新编号（沿1681）。
2. 1703侧：四码不变、不新增码；仅缺口4须对齐`substitute_used`恒false通则与替代源已用情形，二选一留痕。
3. 校验：`status≠ok`⇒`missing_reason`非空；`upstream_missing`⇒`upstream_ref`非空；数值缺失留空不填0；`price_source`与`substitute_kind`联动（缺口4对齐后生效）。

## 未核实（原样保留，不新增证据）

1672记录器20字段全表及公共三字段是否已含、09:25三路线与首分钟源12-14可达性、官方preclose到源时点与除权差异、冻结执行人、缺口4冲突最终对齐方式——均未核实。本项只给字段定义设计，不判定就绪、不改1665预注册。

## 结论

1708缺口7条逐条字段定义完成：公共承接三字段（`status`/`missing_reason`/`substitute_used`，加`upstream_ref`）承接1703四码，`script_not_ready`/`upstream_missing`/`close_price`/`dev_close_first_pct`各有状态字段与缺失记法，替代源已用（缺口4）明标与1703恒false通则冲突待冻结对齐，`notes`正常无码不新增字段/码；checks 10/10 PASS，只记录待12-14前冻结，不判定就绪。
