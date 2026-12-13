# 1728 signal_price分歧传导清单：1723分歧字段逐项在裁法A/B下记录差异与校验影响（2026-12-13）

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（分歧传导清单，新增试次0；纸面样本0） | 记录日2026-12-13；对象为1723的23项字段（待12-14前冻结） | 主板3446 v2；isST止于2026-12-08，退市覆盖未核实 | 盘前/09:25竞价/收盘后；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 1723的23项中9项在裁法A/B下记录不同（含3项待明示传导、1项公共承接语义差异），14项两裁法处理相同；逐项差异与校验影响已记录，只记录待12-14前冻结，不替裁定、不判定就绪，校验见output.txt |

可复跑命令：`cd ~/workspace/1728_task && python3 run.py > output.txt 2>&1`（仓库内同目录 `python3 run.py` 亦可；本地有src/1723.json时额外校验A/B原文在1723报告中可找到）

只记录分歧传导、待12-14前冻结，不替裁定、不判定就绪、不报过线、不改1723原文、不动真钱、不下单。来源（PAT拉取核实，2026-12-13，200）：1723 `research/helper/1723_task/report.md`，且与本地 `~/workspace/1723_task/report.md` 逐字一致（6286字）。不编新字段来源；1723标待明示/未核实处原样保留。

## 逐字依据（1723原文）

- 分歧范围逐字：「真正受两裁法分歧影响的只有盘前已知组中的`signal_price`一系（`price_source`/`substitute_kind`/`recorder_signal_price`，及待明示的W4 `prev_close`/`limit_price`）与派生混合中的`dev_auction_signal_pct`（继承标记 vs 连锁missing）」
- 其余字段逐字：「其余当日不可补造/派生/收盘后字段在两裁法下处理相同（恒false、缺失留空、空≠0、四码承接）」
- 裁法A界限逐字：「例外必须限定字段（`signal_price`）、kind（`prev_close_raw`）、时点（官方preclose到源前）三界」
- `signal_price`定义逐字：「leg_date前一交易日收盘价（原始价不复权）」；「时点：盘前（信号日收盘后可填）」
- 共同项逐字：「无论哪种裁法：四码不变不新增、`route_unverified`不表已用替代源、冻结留痕、改定义=新编号（沿1718/1681）。」
- 结论逐字要点：「分歧实际只落在`signal_price`一系与`dev_auction_signal_pct`传导，其余字段两裁法处理相同」；「只记录待12-14前冻结，不替裁定、不判定就绪」

筛选漏斗（本项计数）：1723字段23项 → A/B记录不同9项（直接分歧5：`signal_price`/`price_source`/`substitute_used`/`substitute_kind`/`dev_auction_signal_pct`；待明示传导3：`prev_close（W4分列）`/`limit_price（W4分列）`/`recorder_signal_price`；公共承接语义差异1：`status/missing_reason/upstream_ref`）→ 两裁法处理相同14项（见文末清单，不逐项展开）。注：`substitute_used`/`status/missing_reason/upstream_ref`不在上引「signal_price一系」句内，但1723表中其A/B列确有差异，故本清单按表逐项收录，不扩大分歧范围。

## 分歧传导清单（逐项：A/B记录差异 × 校验影响）

校验影响为条件式记录（若冻结为该裁法，校验须按此分支），不是已生效规则；1723标待明示处校验口径未核实，冻结前不得据此判过/判不过。

| 字段（1723类别） | 裁法A记录（1723原文） | 裁法B记录（1723原文） | 差异类型 | 校验影响（条件式，只记录） |
|---|---|---|---|---|
| `signal_price`（盘前已知） | 例外核心：prev_close_raw可用，substitute_used=true+kind标记（三界内） | 禁用prev_close_raw，官方preclose未到源则留空+missing/not_captured（语义拉伸） | 直接分歧：有值（替代源）vs 留空记缺失 | A：校验三界（字段/kind/官方preclose到源前时点）与true+kind标记联动，替代有值不记缺失；越界true应判违规。B：出现prev_close_raw来源值应判违规，官方未到源时空值+missing/not_captured为预期、空≠0，且连锁下游`dev_auction_signal_pct`。官方到源时点与除权日差异未核实，两分支均不得凭空判时点 |
| `price_source`（盘前已知） | 二选一保留，prev_close_raw⇔kind⇔true三方联动 | 不得填prev_close_raw；官方未到源时随signal_price留空（填法待冻结明示） | 直接分歧：二选一枚举 vs 禁一值且可留空 | A：枚举校验保留两值，并做三方联动等价校验（任一不一致即不一致记录）。B：prev_close_raw为禁用值；留空填法待冻结明示，明示前空值校验口径未核实，不得先判过/不过 |
| `substitute_used`（公共承接（作用域待裁）） | 仅白名单情形true，其余恒false | 恒false，无例外 | 直接分歧：白名单例外 vs 无例外 | A：校验须带白名单作用域，白名单外true判违规、白名单内true为预期。B：任一true即违规，无作用域分支。白名单最终范围（含W4两字段与否）待冻结明示，未明示前A分支校验范围未核实 |
| `substitute_kind`（盘前已知（标记字段）） | prev_close_raw或null，与price_source联动 | 恒空或删字段（1713缺口4 true分支作废） | 直接分歧：标记字段保留 vs 恒空/删字段 | A：值域校验（prev_close_raw/null）+与price_source联动校验。B：恒空则非空判违规；删字段则属schema变更，校验须先确认字段存在性口径——删或恒空待冻结明示，明示前不得按任一口径判 |
| `prev_close（W4分列）`（盘前已知） | 是否纳入例外白名单待冻结明示；未明示则不自动适用A | 是否同禁待冻结明示；不明示则与signal_price口径不一致 | 待明示传导：A白名单含否、B同禁否均未定 | 两分支校验范围均未核实：A未明示不自动适用例外（不得默认放行替代源），B未明示则与signal_price口径不一致风险须留痕；冻结明示前本字段替代/禁用校验不得先判 |
| `limit_price（W4分列）`（盘前已知（派生）） | A下是否纳入例外白名单待冻结明示 | B下同prev_close同禁与否待冻结明示 | 待明示传导：随prev_close口径未定 | 同prev_close：A白名单、B同禁均待明示，校验范围未核实；另1723注其公式未在本项核实，派生值复算校验口径未核实，不得凭空复算判错 |
| `recorder_signal_price`（盘前已知） | 与signal_price同源，例外适用与否随signal_price口径待冻结明示 | 同左随B口径待冻结明示 | 待明示传导：随signal_price口径未定 | A/B均待明示是否随signal_price同口径；明示前不得默认与signal_price同放行/同禁用，也不得默认做两字段一致性校验（是否要求一致未核实） |
| `dev_auction_signal_pct`（派生混合（盘前signal+当日竞价）） | 按冻结定义算；是否继承substitute标记待冻结明示 | signal_price缺失则不可算，记upstream_missing+upstream_ref指signal_price行 | 直接分歧（传导）：可算 vs 连锁不可算 | A：值可算，校验重点为标记继承与否（待明示，明示前继承校验未核实）。B：signal_price缺失时本字段须留空+upstream_missing且upstream_ref指向signal_price行，有值即与上游缺失矛盾。竞价价本身当日不可补造，两分支不变 |
| `status/missing_reason/upstream_ref`（公共承接） | 四码不变不新增；替代已用非缺失，missing_reason留空 | 四码不变；not_captured被迫承接来源被禁（语义拉伸待明示） | 公共承接语义差异：替代非缺失 vs not_captured拉伸 | A：替代已用行missing_reason须留空，填缺失码与替代标记矛盾。B：not_captured承接「来源被禁」属语义拉伸，待明示；明示前不得把该用法判为误用、也不得扩到其他字段。两分支四码不变不新增 |

## 两裁法处理相同（14项，只列名核对完整性）

`auction竞价价（slippage_pct公式中的auction）`、`E5-0925 snapshot（snapshot_status/route_id/row_count/universe_covered）`、`first_min_price`、`first_min_source`、`script_ready_at`、`E6-0932（first_min_status/extracted_at/row_count）`、`slippage_pct`（1723明示：同A（1718明示不受signal_price传导））、`print_slippage_pct`、`close_price`、`dev_close_first_pct`、`E8-close-daily count_value`、`E10-close-W4 fill_summary_status`、`captured_at/source_route/raw_ref`、`notes标签（entry_close/exit_close/morning_proxy）`。以上1723的B列均为「同A」系，校验影响不随裁法分支：恒false、缺失留空、空≠0、四码承接（逐字见上）；A例外若越出三界才会波及，属越界违规而非裁法本身差异。

## 冻结时待定（沿1723，只记录，执行人/时点未核实）

1. 二选一裁定本身（A或B），12-14前冻结留痕；本清单只供对照，不替裁定。
2. 若A：例外三界原文是否含W4 `prev_close`/`limit_price`与`recorder_signal_price`、`dev_auction_signal_pct`标记继承、官方到源后已记录行回写与否——回写与否直接影响已记录行校验是否追溯，未核实。
3. 若B：`not_captured`拉伸承接明示、W4两字段同禁与否、`substitute_kind`删或恒空、`price_source`留空填法。
4. 共同：`close_price`事后补录允许与否、1672记录器20字段是否已含公共字段（未核实，沿1713）。

## 未核实（原样保留，不新增证据）

官方preclose到源时点与除权日差异、09:25三路线与首分钟源12-14可达性、1672记录器20字段全表、`close_price`事后补录口径、`limit_price`派生公式、冻结执行人与最终裁法——均未核实。本项只记录分歧传导与校验影响，不判定就绪、不改1665预注册。

## 结论

signal_price分歧传导清单完成：1723的23项中9项A/B记录不同（直接分歧5、待明示传导3、公共承接语义差异1），逐项记录了A/B原文差异与条件式校验影响，14项两裁法处理相同（含`slippage_pct`不受传导）；checks见output.txt，只记录待12-14前冻结，不替裁定、不判定就绪。
