# 1718 缺口4替代源冲突裁定清单：1713替代源与1703恒false通则冲突的两种裁法及对四码映射影响（2026-12-13）

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（冲突裁定清单，新增试次0；纸面样本0） | 记录日2026-12-13；对象为1713缺口4与1703恒false通则（待12-14前冻结） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 盘前signal_price/09:25竞价/09:31首分钟（09:32汇总截止）；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 两种裁法及对四码/1681字段/记录器校验影响已逐项列，只记录待12-14前冻结，不替裁定、不判定就绪，校验见output.txt |

可复跑命令：`cd ~/workspace/helper1718 && python3 run.py > output.txt 2>&1`

只记录冲突与两种裁法、待12-14前冻结，不替裁定、不判定就绪、不报过线、不改1665预注册、不改1681/1703/1708/1713原文、不动真钱、不下单。来源（PAT拉取核实，2026-12-13，12文件均200）：1713 `research/helper/1713_task/`、1703 `research/helper/1703_task/`、1708 `research/helper/1708_task/`、1681 `research/helper/1681_task/` 各 report.md+run.py+output.txt。1713结论锚点：缺口7条字段定义已列、公共承接`status`/`missing_reason`/`substitute_used`/`upstream_ref`承接四码、缺口4替代源与1703恒false通则冲突明标待冻结、checks 10/10；1708判定四码部分落点2（`not_captured`/`route_unverified`）、无落点2（`script_not_ready`/`upstream_missing`）、缺口7条。

## 逐字原文（冲突三方）

1713缺口4定义（1713 report 缺口表第4行，逐字）：

| 4 | `price_source=prev_close_raw`替代源已用无码 | `substitute_used`+`substitute_kind`+`price_source` | bool / enum\|null / enum | `true`/`false`；`prev_close_raw`\|null；`prev_close_raw`/`official_preclose` | 非缺失：`status`不记`missing`、`missing_reason`留空；已用替代源`substitute_used=true`+`substitute_kind=prev_close_raw`；官方preclose到源后`false`+`official_preclose`。联动校验：`price_source=prev_close_raw`⇔`substitute_kind=prev_close_raw` | 不新增码；`route_unverified`不套用（只表路线未验证，不表已用替代源）；与1703「`substitute_used`恒false」通则冲突——冻结时二选一对齐（改通则为例外条款，或改`signal_price`口径），本项不预断、不改口径 | 1681 `signal_price`行`price_source`二选一保留，增`substitute_kind`联动；除权日差异未核实原样保留 |

1713公共承接字段（逐字）：

| `substitute_used` | bool | `true`/`false` | 缺失且未替代=`false`；已用替代源见缺口4（与1703恒false冲突待冻结） |

1703恒false通则（1703 report 缺失标注通则，逐字）：

- `substitute_used`恒记false：禁止插补、禁止以测试快照/迟到数据替代、禁止事后补造；迟到采集如实记`captured_at`，不改标为窗口内。

1703四码定义（逐字）：

- `missing_reason`码：`not_captured`（当日未采到）、`route_unverified`（路线未验证可达）、`script_not_ready`（脚本未盘前就绪）、`upstream_missing`（上游E5/E6缺失传导，E8/E10用）；一因一码，多因并列不合并。

1681 `signal_price`冻结定义（逐字节录）：leg_date前一交易日收盘价（原始价不复权）；62买腿=t-1收盘、卖腿=离场日前一交易日收盘、W4腿=执行日前收；price_source必填标注`prev_close_raw`/`official_preclose`二选一。时点：盘前（信号日收盘后可填）。

## 冲突本体与作用域问题（只记录）

- 本体：1713缺口4要求已用替代源时`substitute_used=true`；1703通则要求恒`false`。同一字段同一行不能同真，冻结前必须二选一（1713冻结清单第2条原话：二选一留痕）。
- 作用域：1703恒false通则的对象是1698当日不可补造4项（E5/E6/E8/E10，当日窗口错过不可补造），禁的是测试快照/迟到数据/事后补造冒充当日数据；1681 `signal_price`是盘前已知的前一交易日收盘价，`prev_close_raw`与`official_preclose`是同一价格的两个来源标注，除权日两者差异未核实。冲突有一部分是通则作用域（当日不可补造项）与`signal_price`（盘前已知量）是否同辖的问题——两种裁法实质是对作用域的两种划法，本项只记录、不替裁定。
- 无论哪种裁法：四码本身不变、不新增码（沿1713冻结清单第2条）；`route_unverified`不表已用替代源；数值缺失留空、空≠0；冻结后改任一定义=新编号（沿1681）。

## 裁法A：替代源允许但`substitute_used=true`且单独标记（改通则为例外条款）

| 影响面 | 逐项影响 |
|---|---|
| `not_captured` | 不套用：替代源已用属非缺失，`status`不记`missing`、`missing_reason`留空（沿1713缺口4） |
| `route_unverified` | 不套用：只表路线未验证，不表已用替代源；官方preclose路线未验证可另行并列记录与否待冻结明示 |
| `script_not_ready` | 不受影响：仍只表E6脚本未盘前就绪 |
| `upstream_missing` | 不因替代源触发；`dev_auction_signal_pct`等派生量是否继承substitute标记（而非记upstream_missing）待冻结明示，否则派生量来源不可追 |
| 1681字段 | `signal_price`保留`prev_close_raw`值，`price_source`二选一保留，增`substitute_kind`联动（1713缺口4原设计生效）；`dev_auction_signal_pct`按冻结定义算；官方preclose到源后切`false`+`official_preclose`，已记录行不回写（回写与否待冻结明示）；除权日差异未核实原样保留，两种来源样本混算的偏差未核实 |
| 记录器校验 | `price_source=prev_close_raw`⇔`substitute_kind=prev_close_raw`⇔`substitute_used=true`三方联动；`official_preclose`⇒`false`+kind留空；白名单外`true`一律拒；汇总须能按`substitute_used`分层/剔除并计数 |
| 通则改法 | 1703恒false改为例外条款，例外必须限定字段（`signal_price`）、kind（`prev_close_raw`）、时点（官方preclose到源前）三界；不限界则E5/E6以测试快照/迟到数据替代也可自称例外，1703禁令被掏空 |

## 裁法B：恒false通则优先、替代源禁用/只记missing（改`signal_price`口径）

| 影响面 | 逐项影响 |
|---|---|
| `not_captured` | 被迫承接：官方preclose未到源时`status=missing`+`missing_reason=not_captured`，但语义被拉伸——`prev_close_raw`本身并非未采到，缺的是官方来源；四码中无一码专表「来源被禁」，此为B的新增码义缺口，冻结时须明示接受拉伸或另议 |
| `route_unverified` | 仅当官方preclose路线本身未验证时并列（一因一码、多因并列），不表禁用本身 |
| `script_not_ready` | 不受影响：仍只表E6脚本未盘前就绪 |
| `upstream_missing` | 传导新增：`signal_price`缺失使`dev_auction_signal_pct`不可算，记`upstream_missing`+`upstream_ref`指`signal_price`行（沿1713缺口2/7传导法）；`slippage_pct`不依赖`signal_price`，不受此传导 |
| 1681字段 | 官方preclose到源前`signal_price`留空（空≠0）、`price_source`不得填`prev_close_raw`；等于把1681冻结定义由「前一交易日收盘原始价」改成「官方preclose专属」，属口径变更须留痕、冻结后改=新编号；W4分列的`prev_close`/`limit_price`是否同禁待冻结明示（同源不同字段，不明示则口径不一致）；官方preclose若12-14盘前未到源，`signal_price`全行missing（到源时点未核实） |
| 记录器校验 | `substitute_used=true`一律拒；`price_source=prev_close_raw`一律拒；`signal_price`空⇒`status=missing`且`missing_reason`非空；`substitute_kind`恒空或删字段（1713缺口4的true分支与kind设计作废） |
| 通则改法 | 1703恒false通则不改、作用域扩至`signal_price`；改动全在1681/1713侧 |

## 两裁法对照（一眼版，只记录）

| 对照项 | 裁法A | 裁法B |
|---|---|---|
| `substitute_used` | 白名单情形`true`+单独标记 | 恒`false` |
| `signal_price`（官方未到源时） | 有值，标`prev_close_raw` | 留空，记`missing` |
| 四码 | 不新增、不套用，缺口4无码状态以布尔+kind承接 | 不新增，但`not_captured`语义被拉伸承接 |
| 改哪边 | 改1703通则为例外条款（三界限定） | 改1681 `signal_price`口径+1713缺口4设计作废 |
| 主要风险 | 例外不限界掏空1703禁令；两来源混算偏差未核实 | 官方未到源则signal全缺、派生量连锁missing；码义拉伸 |
| 共同 | 四码不变、空≠0、冻结留痕、改定义=新编号 | 同左 |

## 冻结时待定清单（只记录，执行人/时点未核实）

1. 二选一裁定本身（A或B），12-14前冻结并留痕；本项不替裁定。
2. 若A：例外三界（字段/kind/时点）原文、派生量标记继承、官方到源后已记录行回写与否、汇总分层/剔除口径。
3. 若B：`not_captured`拉伸承接明示、W4 `prev_close`/`limit_price`同禁与否、`substitute_kind`删或恒空。
4. 两裁法共同：1672记录器20字段是否已含公共三字段未核实，冻结时确认并留痕（沿1713）。

## 未核实（原样保留，不新增证据）

官方preclose到源时点与除权日差异、1672记录器20字段全表及公共三字段是否已含、09:25三路线与首分钟源12-14可达性、冻结执行人、最终裁法——均未核实。本项只列两种裁法及影响，不判定就绪、不改1665预注册。

## 结论

缺口4冲突裁定清单完成：逐字抽出1713缺口4定义、1703恒false通则与四码定义，两种裁法（A替代源允许但`substitute_used=true`单独标记／B恒false优先、替代源禁用只记missing）对四码映射、1681字段、记录器校验的影响逐项列明，作用域问题（1703辖当日不可补造项 vs `signal_price`盘前已知量）明标；checks见output.txt，只记录待12-14前冻结，不替裁定、不判定就绪。
